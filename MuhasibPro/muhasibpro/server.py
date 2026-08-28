# -*- coding: utf-8 -*-
"""HTTP serveri və JSON API. Yalnız Python standart kitabxanası."""

import json
import mimetypes
import os
import re
import socket
import sqlite3
import sys
import threading
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core, db, documents as D, export, importer, reports, xlsx

LOCK = threading.RLock()
STATE = {"conn": None, "db_path": None}

# İstifadəçi xətası sayılan istisnalar (HTTP 400) - proqram xətası deyil
BUSINESS_ERRORS = (core.PostingError, D.DocError, ValueError, TypeError,
                   KeyError, sqlite3.IntegrityError)

CRUD_TABLES = {
    "organizations", "counterparties", "employees", "items", "warehouses",
    "bank_accounts", "cash_desks", "fixed_assets", "accounts",
}

CODE_TABLES = {"counterparties", "employees", "items", "warehouses",
               "bank_accounts", "cash_desks", "fixed_assets"}

MINOR_COLUMNS = {
    "employees": ["salary_minor", "deduction_minor"],
    "items": ["price_minor", "cost_minor"],
    "fixed_assets": ["cost_minor", "accumulated_minor", "monthly_minor"],
}


def resource_dir():
    """web/ qovluğunun yolu (PyInstaller .exe daxilində də işləyir)."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "web")


# ====================================================================
#  API köməkçiləri
# ====================================================================

def _table_columns(conn, table):
    return [r["name"] for r in conn.execute("PRAGMA table_info(%s)" % table).fetchall()]


def _raw_bytes(b):
    """İdxal üçün ikili məlumat: base64 (Excel) və ya düz mətn."""
    import base64
    if b.get("raw_b64"):
        try:
            return base64.b64decode(b["raw_b64"])
        except Exception:      # noqa: BLE001
            return None
    if isinstance(b.get("raw"), str):
        return b["raw"].encode("latin-1", "ignore")
    return None


def crud_list(conn, table):
    if table not in CRUD_TABLES:
        raise ValueError("Cədvəl icazə verilmir: %s" % table)
    order = "code" if table == "accounts" else "id"
    rows = conn.execute("SELECT * FROM %s ORDER BY %s" % (table, order)).fetchall()
    return [db.row_to_dict(r) for r in rows]


def crud_create(conn, table, data):
    cols = _table_columns(conn, table)
    payload = {k: v for k, v in data.items() if k in cols and k != "id"}
    if table in CODE_TABLES and not payload.get("code"):
        payload["code"] = db.next_code(conn, table)
    if table in MINOR_COLUMNS:
        for c in MINOR_COLUMNS[table]:
            if c in data and not str(data[c]).isdigit():
                payload[c] = db.to_minor(data[c])
    keys = list(payload.keys())
    cur = conn.execute(
        "INSERT INTO %s(%s) VALUES(%s)" % (table, ",".join(keys),
                                           ",".join("?" * len(keys))),
        tuple(payload.values()))
    conn.commit()
    return cur.lastrowid


def crud_update(conn, table, pk, data):
    cols = _table_columns(conn, table)
    pkcol = "code" if table == "accounts" else "id"
    payload = {k: v for k, v in data.items() if k in cols and k != pkcol}
    if table in MINOR_COLUMNS:
        for c in MINOR_COLUMNS[table]:
            if c in data and not str(data[c]).isdigit():
                payload[c] = db.to_minor(data[c])
    if not payload:
        return 0
    conn.execute("UPDATE %s SET %s WHERE %s=?" % (
        table, ",".join("%s=?" % k for k in payload), pkcol),
        tuple(payload.values()) + (pk,))
    conn.commit()
    return 1


def crud_delete(conn, table, pk):
    pkcol = "code" if table == "accounts" else "id"
    conn.execute("DELETE FROM %s WHERE %s=?" % (table, pkcol), (pk,))
    conn.commit()
    return 1


def bootstrap(conn):
    S = db.get_settings(conn)
    return {
        "version": __import__("muhasibpro").__version__,
        "settings": S,
        "organizations": crud_list(conn, "organizations"),
        "accounts": crud_list(conn, "accounts"),
        "counterparties": crud_list(conn, "counterparties"),
        "employees": crud_list(conn, "employees"),
        "items": crud_list(conn, "items"),
        "warehouses": crud_list(conn, "warehouses"),
        "bank_accounts": crud_list(conn, "bank_accounts"),
        "cash_desks": crud_list(conn, "cash_desks"),
        "fixed_assets": crud_list(conn, "fixed_assets"),
        "doc_types": D.DOC_TYPES,
        "sections": D.SECTIONS_ORDER,
        "reports": reports.REPORTS,
        "dims": core.DIM_LABELS,
        "import_targets": importer.IMPORT_TARGETS,
        "opening": [db.row_to_dict(r) for r in
                    conn.execute("SELECT * FROM opening_balances ORDER BY account")
                    .fetchall()],
        "stats": db_stats(conn),
    }


def db_stats(conn):
    q = lambda s: conn.execute(s).fetchone()[0]  # noqa: E731
    return {
        "documents": q("SELECT COUNT(*) FROM documents"),
        "posted": q("SELECT COUNT(*) FROM documents WHERE status='posted'"),
        "drafts": q("SELECT COUNT(*) FROM documents WHERE status='draft'"),
        "postings": q("SELECT COUNT(*) FROM doc_lines"),
        "counterparties": q("SELECT COUNT(*) FROM counterparties"),
        "employees": q("SELECT COUNT(*) FROM employees WHERE active=1"),
        "items": q("SELECT COUNT(*) FROM items"),
    }


def list_documents(conn, doc_type=None, date_from=None, date_to=None,
                   org_id=None, status=None, q=None):
    sql = ["1=1"]
    args = []
    if doc_type and doc_type != "all":
        sql.append("doc_type=?")
        args.append(doc_type)
    if date_from:
        sql.append("doc_date>=?")
        args.append(date_from)
    if date_to:
        sql.append("doc_date<=?")
        args.append(date_to)
    if org_id:
        sql.append("org_id=?")
        args.append(org_id)
    if status:
        sql.append("status=?")
        args.append(status)
    if q:
        sql.append("(number LIKE ? OR comment LIKE ?)")
        args += ["%" + q + "%", "%" + q + "%"]
    rows = conn.execute(
        "SELECT * FROM documents WHERE %s ORDER BY doc_date DESC, id DESC LIMIT 2000"
        % " AND ".join(sql), args).fetchall()
    out = []
    for r in rows:
        d = db.row_to_dict(r)
        d["type_name"] = D.doc_type_title(r["doc_type"])
        d["amount"] = db.to_major(r["total_minor"])
        d["org_name"] = core.dim_name(conn, "org", r["org_id"])
        d["party_name"] = core.dim_name(conn, "party", r["party_id"])
        try:
            d["data"] = json.loads(d.get("data") or "{}")
        except ValueError:
            d["data"] = {}
        out.append(d)
    return out


# ====================================================================
#  HTTP handler
# ====================================================================

class Handler(BaseHTTPRequestHandler):
    server_version = "MuhasibPro/1.0"
    protocol_version = "HTTP/1.1"

    # ---------------- servis ----------------
    def log_message(self, fmt, *args):
        if os.environ.get("MUHASIB_DEBUG"):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, body, ctype="application/json; charset=utf-8",
              extra=None, filename=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if filename:
            self.send_header("Content-Disposition",
                             "attachment; filename=\"%s\"" % filename)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, obj)

    def _error(self, msg, code=400):
        self._send(code, {"error": str(msg)})

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        if not raw:
            return {}
        ctype = (self.headers.get("Content-Type") or "").split(";")[0]
        if ctype == "application/json":
            try:
                return json.loads(raw.decode("utf-8"))
            except ValueError as e:
                raise ValueError("JSON xətası: %s" % e)
        if ctype == "text/plain":
            return {"text": raw.decode("utf-8", errors="replace")}
        return {"raw": raw}

    # ---------------- marşrutlar ----------------
    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_HEAD(self):
        self._route("GET")

    def _route(self, method):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        try:
            with LOCK:
                self._dispatch(method, path, query)
        except BUSINESS_ERRORS as exc:
            # Uçot qaydasının pozulması: aydın mesaj, stacktrace yox
            self._error(exc, 400)
        except Exception as exc:      # noqa: BLE001
            traceback.print_exc()
            self._error(exc, 500)

    def _dispatch(self, method, path, query):
        conn = STATE["conn"]

        # ---- statik ----
        if path in ("/", "/index.html"):
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if not path.startswith("/api/"):
            return self._static(path.lstrip("/"))

        # ---- API ----
        if method == "GET" and path == "/api/bootstrap":
            return self._json(bootstrap(conn))

        if method == "GET" and path == "/api/stats":
            return self._json(db_stats(conn))

        # GET /api/crud/<cədvəl>            -> siyahı
        # GET /api/crud/<cədvəl>/<id>        -> bir sətir
        # POST /api/crud/<cədvəl>            -> yarat / yenilə (id=0 -> yeni)
        # POST /api/crud/<cədvəl>/<id>/delete -> sil
        m = re.match(r"^/api/crud/(\w+)(?:/(\d+)(?:/(delete))?)?$", path)
        if m:
            table, pk, action = m.group(1), m.group(2), m.group(3)
            if table not in CRUD_TABLES:
                return self._error("Cədvəl icazə verilmir: %s" % table)
            if method == "GET":
                if pk:
                    row = conn.execute("SELECT * FROM %s WHERE id=?" % table,
                                       (int(pk),)).fetchone()
                    if not row:
                        return self._error("Tapılmadı", 404)
                    return self._json(db.row_to_dict(row))
                return self._json(crud_list(conn, table))
            if method == "POST":
                if action == "delete":
                    crud_delete(conn, table, int(pk))
                    return self._json({"ok": True})
                b = self._body()
                rec_id = b.pop("id", None) or pk
                if rec_id:
                    crud_update(conn, table, int(rec_id), b)
                    return self._json({"ok": True, "id": int(rec_id)})
                return self._json({"ok": True, "id": crud_create(conn, table, b)})

        # köhnə üslub: POST /api/crud  {table, action, data}
        if method == "POST" and path == "/api/crud":
            b = self._body()
            table = b.get("table")
            if table not in CRUD_TABLES:
                return self._error("Cədvəl icazə verilmir")
            if b.get("action") == "delete":
                crud_delete(conn, table, b.get("id"))
                return self._json({"ok": True})
            if b.get("action") == "update":
                crud_update(conn, table, b.get("id"), b.get("data", {}))
                return self._json({"ok": True})
            return self._json({"ok": True, "id": crud_create(conn, table, b.get("data", {}))})

        if method == "GET" and path == "/api/documents":
            return self._json(list_documents(
                conn, query.get("type"), query.get("from"), query.get("to"),
                int(query["org"]) if query.get("org") else None,
                query.get("status"), query.get("q")))

        m = re.match(r"^/api/document/(\d+)$", path)
        if m and method == "GET":
            doc = D.get_document(conn, int(m.group(1)))
            if not doc:
                return self._error("Sənəd tapılmadı", 404)
            doc["lines"] = core.doc_lines(conn, doc["id"])
            doc["type_name"] = D.doc_type_title(doc["doc_type"])
            doc["amount"] = db.to_major(doc["total_minor"])
            return self._json(doc)

        if method == "POST" and path == "/api/document":
            b = self._body()
            did = D.save_document(conn, b.get("doc_type"), b.get("number") or "",
                                  b.get("doc_date"), b.get("org_id"), b.get("party_id"),
                                  b.get("comment", ""), b.get("data", {}),
                                  b.get("id"))
            return self._json({"ok": True, "id": did})

        m = re.match(r"^/api/document/(post|unpost|delete)/(\d+)$", path)
        if m and method == "POST":
            action, did = m.group(1), int(m.group(2))
            if action == "post":
                D.post_document(conn, did)
            elif action == "unpost":
                D.unpost_document(conn, did)
            else:
                D.delete_document(conn, did)
            doc = D.get_document(conn, did) if action != "delete" else None
            return self._json({"ok": True, "doc": doc})

        if method == "POST" and path == "/api/next_number":
            b = self._body()
            return self._json({"number": db.next_number(conn, b.get("doc_type", "manual"),
                                                        b.get("date", ""))})

        m = re.match(r"^/api/report/(\w+)$", path)
        if m and method == "POST":
            b = self._body()
            org = b.pop("org_id", None)
            b = {k: v for k, v in b.items() if v not in (None, "")}
            return self._json(reports.run(conn, m.group(1), org_id=org, **b))

        m = re.match(r"^/api/export/report/(\w+)$", path)
        if m and method == "GET":
            org = int(query["org"]) if query.get("org") else None
            params = {k: v for k, v in query.items() if k != "org"}
            data = export.export_report_bytes(conn, m.group(1), org_id=org, **params)
            return self._send(200, data,
                              "application/vnd.openxmlformats-officedocument."
                              "spreadsheetml.sheet",
                              filename="MuhasibPro_%s.xlsx" % m.group(1))

        m = re.match(r"^/api/export/journal/(\w+)$", path)
        if m and method == "GET":
            org = int(query["org"]) if query.get("org") else None
            data = export.export_journal_bytes(conn, m.group(1), query.get("from"),
                                               query.get("to"), org)
            return self._send(200, data,
                              "application/vnd.openxmlformats-officedocument."
                              "spreadsheetml.sheet",
                              filename="MuhasibPro_%s.xlsx" % m.group(1))

        if method == "POST" and path == "/api/import/detect":
            b = self._body()
            raw = _raw_bytes(b)
            if raw:
                return self._json(importer.detect_format_bytes(raw))
            return self._json(importer.detect_format(b.get("text", "")))

        if method == "POST" and path == "/api/import/run":
            b = self._body()
            kw = {}
            if b.get("target") == "opening_balances":
                kw = {"org_id": int(b.get("org_id") or 1),
                      "replace": bool(b.get("replace"))}
            if b.get("target") == "documents":
                kw = {"doc_type": b.get("doc_type") or "manual",
                      "org_id": int(b.get("org_id") or 1)}
            text = b.get("text")
            raw = _raw_bytes(b)
            return self._json(importer.run_import(conn, b.get("target"),
                                                  text=text, raw=raw, **kw))

        if method == "POST" and path == "/api/payroll/preview":
            from . import azrules
            b = self._body()
            year = int(b.get("year") or 2026)
            profile = b.get("profile") or db.setting(conn, "payroll_profile",
                                                     "private_non_oil")
            out = []
            for r in b.get("rows", []):
                calc = azrules.calc_payroll(
                    r.get("gross") or 0, year, r.get("profile") or profile,
                    r.get("work_type") or "main", r.get("bonus") or 0,
                    r.get("sick") or 0, r.get("advance") or 0, r.get("deduction") or 0)
                calc["emp_id"] = r.get("emp_id")
                out.append(calc)
            return self._json({"rows": out,
                               "rate_table": azrules.rate_table_html(profile, year)})

        if method == "POST" and path == "/api/settings":
            for k, v in (self._body().get("settings") or {}).items():
                db.set_setting(conn, k, v)
            return self._json({"ok": True})

        if method == "POST" and path == "/api/opening":
            b = self._body()
            org = int(b.get("org_id") or 1)
            conn.execute("DELETE FROM opening_balances WHERE COALESCE(org_id,?)=?",
                         (org, org))
            for r in b.get("rows", []):
                if not r.get("account"):
                    continue
                dt = db.to_minor(r.get("debit", r.get("dt")))
                ct = db.to_minor(r.get("credit", r.get("ct")))
                if dt == 0 and ct == 0:
                    continue
                conn.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                             "VALUES(?,?,?,?,?)",
                             (org, r["account"], dt, ct, r.get("note", "")))
            conn.commit()
            return self._json({"ok": True,
                               "check": core.check_balance(conn, org, None)})

        if method == "GET" and path == "/api/backup":
            with open(STATE["db_path"], "rb") as f:
                data = f.read()
            from datetime import date
            return self._send(200, data, "application/octet-stream",
                              filename="MuhasibPro_%s.db" % date.today().isoformat())

        if method == "POST" and path == "/api/demo":
            from . import demo
            demo.seed(conn)
            return self._json({"ok": True, "stats": db_stats(conn)})

        if method == "GET" and path == "/api/accounts/tree":
            return self._json(core.all_accounts(conn))

        return self._error("Tapılmadı: %s" % path, 404)

    def _static(self, rel):
        base = resource_dir()
        target = os.path.normpath(os.path.join(base, rel))
        if not target.startswith(base) or not os.path.isfile(target):
            return self._error("Fayl tapılmadı: %s" % rel, 404)
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        with open(target, "rb") as f:
            self._send(200, f.read(), ctype)


# ====================================================================

def free_port(start=8765, tries=40):
    for p in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", p))
                return p
            except OSError:
                continue
    return 0


def serve(db_path, host="0.0.0.0", port=None, open_browser=True, quiet=False):
    db_path = os.path.abspath(db_path)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    STATE["conn"] = db.connect(db_path)
    STATE["db_path"] = db_path
    port = port or free_port()
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    url = "http://127.0.0.1:%d/" % port
    if not quiet:
        print("=" * 62)
        print("  MuhasibPro - muhasibat ve maliyye proqrami")
        print("  Baza : %s" % db_path)
        print("  Unvan: %s" % url)
        print("  Dayandirmaq ucun: Ctrl+C")
        print("=" * 62)
    if open_browser:
        try:
            import webbrowser
            threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        except Exception:      # noqa: BLE001
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nDayandirildi.")
    finally:
        httpd.shutdown()
        httpd.server_close()
    return url
