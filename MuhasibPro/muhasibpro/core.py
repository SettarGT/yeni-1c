# -*- coding: utf-8 -*-
"""İkili yazılış (debit/kredit) mühərriki: keçidlər, dövriyyələr, qalıqlar."""

from . import db

DIMS = ("party", "item", "emp", "bank", "cash", "wh", "fa", "org")
DIM_LABELS = {
    "party": "Kontragent",
    "item": "Nomenklatura",
    "emp": "İşçi",
    "bank": "Bank hesabı",
    "cash": "Kassa",
    "wh": "Anbar",
    "fa": "Əsas vəsait",
    "org": "Təşkilat",
}


class PostingError(Exception):
    pass


# ------------------------------------------------------------------ hesablar

def get_account(conn, code):
    row = conn.execute("SELECT * FROM accounts WHERE code=?", (code,)).fetchone()
    return db.row_to_dict(row)


def account_title(conn, code):
    if not code:
        return ""
    r = conn.execute("SELECT name FROM accounts WHERE code=?", (code,)).fetchone()
    return ("%s %s" % (code, r["name"])) if r else code


def is_group(conn, code):
    """Qrup hesabıdırmı (alt hesabları varsa - bura yazılış qadağandır)."""
    r = conn.execute("SELECT COUNT(*) c FROM accounts WHERE parent_code=?", (code,)).fetchone()
    return bool(r and r["c"])


def all_accounts(conn):
    rows = conn.execute("SELECT * FROM accounts ORDER BY code").fetchall()
    return [db.row_to_dict(r) for r in rows]


# ------------------------------------------------------------------ keçidlər

def add_line(conn, doc_id, line_no, dt, ct, amount_minor, **dims):
    """Bir keçid sətri əlavə edir. amount_minor - qəpik."""
    amount_minor = int(amount_minor or 0)
    if amount_minor == 0:
        return None
    vals = {
        "document_id": doc_id, "line_no": line_no, "dt": dt, "ct": ct,
        "amount": amount_minor,
    }
    for d in DIMS:
        vals["dt_" + d] = dims.get("dt_" + d)
        vals["ct_" + d] = dims.get("ct_" + d)
    vals["note"] = dims.get("note", "")
    vals["tag"] = dims.get("tag", "")
    cols = ",".join(vals.keys())
    marks = ",".join("?" * len(vals))
    conn.execute("INSERT INTO doc_lines(%s) VALUES(%s)" % (cols, marks), tuple(vals.values()))
    return True


def clear_lines(conn, doc_id):
    conn.execute("DELETE FROM doc_lines WHERE document_id=?", (doc_id,))


def doc_lines(conn, doc_id):
    rows = conn.execute(
        "SELECT * FROM doc_lines WHERE document_id=? ORDER BY line_no, id", (doc_id,)
    ).fetchall()
    return [db.row_to_dict(r) for r in rows]


def validate_document(conn, doc):
    """Sənədin keçidlərini yoxlayır. Xəta varsa PostingError qaytarır."""
    lines = doc_lines(conn, doc["id"])
    if not lines:
        raise PostingError("Sənəddə heç bir keçid (provodka) yoxdur.")
    total_dt = sum(int(l["amount"]) for l in lines if l["dt"])
    total_ct = sum(int(l["amount"]) for l in lines if l["ct"])
    if total_dt != total_ct:
        raise PostingError(
            "Balans pozulub: DT %s <> KT %s" % (db.fmt(total_dt), db.fmt(total_ct))
        )
    for l in lines:
        for side in ("dt", "ct"):
            code = l[side]
            if not code:
                raise PostingError("Keçiddə hesab göstərilməyib.")
            acc = get_account(conn, code)
            if not acc:
                raise PostingError("Hesab tapılmadı: %s" % code)
            if is_group(conn, code):
                raise PostingError(
                    "Qrup hesabına yazılış mümkün deyil: %s. Alt hesab seçin." % code
                )
    return True


# ------------------------------------------------------------------ dövriyyə

def _where(org_id, date_from, date_to, extra=""):
    sql = ["d.status='posted'"]
    args = []
    if org_id:
        sql.append("COALESCE(l.dt_org, l.ct_org, d.org_id)=?")
        args.append(org_id)
    if date_from:
        sql.append("d.doc_date>=?")
        args.append(date_from)
    if date_to:
        sql.append("d.doc_date<=?")
        args.append(date_to)
    if extra:
        sql.append(extra)
    return " AND ".join(sql), args


def turnovers(conn, org_id=None, date_from=None, date_to=None):
    """Hesablar üzrə dövriyyə: {code: {'dt':..., 'ct':...}}"""
    where, args = _where(org_id, date_from, date_to)
    out = {}
    rows = conn.execute(
        """SELECT l.dt AS code, SUM(l.amount) AS s
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s AND l.dt<>'' GROUP BY l.dt""" % where, args).fetchall()
    for r in rows:
        out.setdefault(r["code"], {"dt": 0, "ct": 0})["dt"] = int(r["s"] or 0)
    rows = conn.execute(
        """SELECT l.ct AS code, SUM(l.amount) AS s
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s AND l.ct<>'' GROUP BY l.ct""" % where, args).fetchall()
    for r in rows:
        out.setdefault(r["code"], {"dt": 0, "ct": 0})["ct"] = int(r["s"] or 0)
    return out


def opening_map(conn, org_id=None):
    """İlkin qalıqlar: {(code, party, item, ...): {'dt':..,'ct':..}} -> sadəcə code üzrə"""
    sql = "SELECT account, SUM(dt) AS dt, SUM(ct) AS ct FROM opening_balances"
    args = []
    if org_id:
        sql += " WHERE COALESCE(org_id, ?)=?"
        args += [org_id, org_id]
    sql += " GROUP BY account"
    out = {}
    for r in conn.execute(sql, args).fetchall():
        out[r["account"]] = {"dt": int(r["dt"] or 0), "ct": int(r["ct"] or 0)}
    return out


def opening_map_dim(conn, org_id, dim):
    """İlkin qalıqlar analitika üzrə: {dim_value: {'dt':..,'ct':..}}"""
    if dim not in DIMS:
        return {}
    sql = ("SELECT %s AS k, SUM(dt) AS dt, SUM(ct) AS ct FROM opening_balances "
           "WHERE COALESCE(org_id,?)=? AND %s IS NOT NULL GROUP BY %s" % (dim, dim, dim))
    out = {}
    for r in conn.execute(sql, (org_id, org_id)).fetchall():
        out[r["k"]] = {"dt": int(r["dt"] or 0), "ct": int(r["ct"] or 0)}
    return out


def _net_saldo(acc_type, dt, ct):
    """(saldo_tərəf, məbləğ) qaytarır: 'dt' / 'ct' / '-'"""
    diff = dt - ct
    if acc_type == "A":
        return ("dt", diff) if diff >= 0 else ("ct", -diff)
    if acc_type == "P":
        return ("ct", -diff) if diff <= 0 else ("dt", diff)
    # AP: hər iki tərəf göstərilir
    if diff > 0:
        return ("dt", diff)
    if diff < 0:
        return ("ct", -diff)
    return ("-", 0)


def trial_balance(conn, org_id=None, date_from=None, date_to=None,
                  include_offbalance=False, level=None):
    """Dövriyyə-saldo ведомostu (OSV).

    Qayıdır: list of dict:
      code, name, type, kind, section, level,
      dt_in, ct_in, dt_turn, ct_turn, dt_out, ct_out
    """
    opens = opening_map(conn, org_id)
    before = turnovers(conn, org_id, None, _day_before(date_from)) if date_from else {}
    period = turnovers(conn, org_id, date_from, date_to)

    accounts = all_accounts(conn)
    rows = []
    for a in accounts:
        code = a["code"]
        if not include_offbalance and a["kind"] == "offbalance":
            continue
        if level is not None:
            lvl = code.count(".") + 1
            if lvl != level:
                continue
        o = opens.get(code, {"dt": 0, "ct": 0})
        b = before.get(code, {"dt": 0, "ct": 0})
        p = period.get(code, {"dt": 0, "ct": 0})
        dt_in_raw = o["dt"] - o["ct"] + b["dt"] - b["ct"]
        side_in, amt_in = _net_saldo(a["type"], max(dt_in_raw, 0), max(-dt_in_raw, 0))
        dt_in = amt_in if side_in == "dt" else 0
        ct_in = amt_in if side_in == "ct" else 0
        dt_turn, ct_turn = p["dt"], p["ct"]
        dt_out_raw = dt_in - ct_in + dt_turn - ct_turn
        side_out, amt_out = _net_saldo(a["type"], max(dt_out_raw, 0), max(-dt_out_raw, 0))
        dt_out = amt_out if side_out == "dt" else 0
        ct_out = amt_out if side_out == "ct" else 0
        if not any([dt_in, ct_in, dt_turn, ct_turn, dt_out, ct_out]):
            continue
        rows.append({
            "code": code, "name": a["name"], "type": a["type"], "kind": a["kind"],
            "section": a["section"], "level": code.count(".") + 1,
            "dt_in": dt_in, "ct_in": ct_in,
            "dt_turn": dt_turn, "ct_turn": ct_turn,
            "dt_out": dt_out, "ct_out": ct_out,
        })
    rows.sort(key=lambda r: r["code"])
    return rows


def _day_before(date_str):
    if not date_str:
        return None
    from datetime import date, timedelta
    y, m, d = [int(x) for x in date_str.split("-")]
    return (date(y, m, d) - timedelta(days=1)).isoformat()


def saldo_on_date(conn, org_id=None, date_to=None, include_offbalance=False):
    """Tarixə olan qalıqlar (qeyd: date_to daxil olmaqla)."""
    rows = trial_balance(conn, org_id, None, date_to, include_offbalance)
    return {r["code"]: r for r in rows}


def account_turnovers(conn, account, org_id=None, date_from=None, date_to=None):
    """Hesab üzrə dövriyyə (alt hesablar daxil)."""
    where, args = _where(org_id, date_from, date_to,
                         "(l.dt LIKE ? OR l.ct LIKE ?)")
    args += [account + "%", account + "%"]
    r = conn.execute(
        """SELECT SUM(CASE WHEN l.dt LIKE ? THEN l.amount ELSE 0 END) AS dt,
                  SUM(CASE WHEN l.ct LIKE ? THEN l.amount ELSE 0 END) AS ct
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s""" % where,
        tuple([account + "%", account + "%"] + args)).fetchone()
    return {"dt": int(r["dt"] or 0), "ct": int(r["ct"] or 0)}


def general_ledger(conn, org_id=None, date_from=None, date_to=None, limit=None):
    """Böyük kitab - bütün keçidlərin xronoloji siyahısı."""
    where, args = _where(org_id, date_from, date_to)
    sql = """SELECT l.id, d.id AS doc_id, d.doc_type, d.number, d.doc_date,
                    l.dt, l.ct, l.amount, l.note,
                    l.dt_party, l.ct_party, l.dt_item, l.ct_item,
                    l.dt_emp, l.ct_emp, l.dt_bank, l.ct_bank,
                    l.dt_cash, l.ct_cash, l.dt_wh, l.ct_wh, l.dt_fa, l.ct_fa
               FROM doc_lines l JOIN documents d ON d.id=l.document_id
              WHERE %s
           ORDER BY d.doc_date, d.id, l.line_no, l.id""" % where
    if limit:
        sql += " LIMIT %d" % int(limit)
    return [db.row_to_dict(r) for r in conn.execute(sql, args).fetchall()]


def account_statement(conn, account, org_id=None, date_from=None, date_to=None,
                      dim=None):
    """Hesab üzrə analiz: hər keçid + analitika üzrə qruplaşma."""
    where, args = _where(org_id, date_from, date_to,
                         "(l.dt LIKE ? OR l.ct LIKE ?)")
    args += [account + "%", account + "%"]
    rows = conn.execute(
        """SELECT l.*, d.doc_type, d.number, d.doc_date
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s
         ORDER BY d.doc_date, d.id, l.line_no""" % where, args).fetchall()
    entries = [db.row_to_dict(r) for r in rows]

    groups = {}
    if dim in DIMS:
        for e in entries:
            key = e.get("dt_" + dim) if (e["dt"] or "").startswith(account) else e.get("ct_" + dim)
            if key is None:
                continue
            g = groups.setdefault(key, {"dt": 0, "ct": 0})
            if (e["dt"] or "").startswith(account):
                g["dt"] += e["amount"]
            else:
                g["ct"] += e["amount"]
    return {"entries": entries, "groups": groups}


# Maliyyə nəticələrinə aid olan hesablar (dövr bağlanana qədər qalıq saxlayır).
# Xərc hesabları balansa "aktiv" kimi düşməməlidir, gəlir hesabları isə
# "passiv" kimi - onlar dövrün nəticəsinə (kapitala) daxildir.
EXPENSE_ACCOUNTS = ("26", "43", "44", "84")
REVENUE_ACCOUNTS = ("46", "47", "48")
# Passiv tipli, lakin aktivdən çıxılan (kontra-aktiv) hesablar
CONTRA_ASSET_ACCOUNTS = ("02", "05", "13", "42")
# Aktiv tipli, lakin kapitaldan çıxılan hesablar
CONTRA_EQUITY_ACCOUNTS = ("81",)
# Yalnız bu aktiv-passiv hesabları qalığın işarəsinə görə iki tərəfə bölünür
# (debitor qalığı -> aktiv, kreditor qalığı -> passiv). Kapital hesabları
# (80, 85-88) bölünmür: zərər kapitalı azaldır, aktivə keçmir.
SPLIT_ACCOUNTS = ("60", "62", "63", "71", "73", "75", "76", "78", "79")


def _in_group(code, groups):
    for g in groups:
        if code == g or code.startswith(g + "."):
            return True
    return False


def check_balance(conn, org_id=None, date_to=None):
    """Balans yoxlanışı: Aktiv = Öhdəliklər + Kapital.

    Dövr bağlanmasa da düzgün işləməsi üçün xərc hesabları (26, 43, 44, 84)
    aktivdən çıxarılır, gəlir hesabları (46, 47, 48) isə kapitala əlavə olunur.
    """
    saldos = saldo_on_date(conn, org_id, date_to)
    rows = conn.execute("SELECT code,type,kind FROM accounts").fetchall()
    meta = {r["code"]: r for r in rows}
    asset = liab_equity = expense = revenue = 0
    for code, s in saldos.items():
        m = meta.get(code)
        if not m or m["kind"] == "offbalance":
            continue
        net = s["dt_out"] - s["ct_out"]       # müsbət = debit qalığı
        if _in_group(code, EXPENSE_ACCOUNTS):
            expense += net
            continue
        if _in_group(code, REVENUE_ACCOUNTS):
            revenue += -net
            continue
        if _in_group(code, CONTRA_ASSET_ACCOUNTS):
            asset += net                     # net mənfidir -> aktivi azaldır
        elif _in_group(code, CONTRA_EQUITY_ACCOUNTS):
            liab_equity += -net
        elif m["type"] == "A":
            asset += net
        elif m["type"] == "P":
            liab_equity += -net
        elif _in_group(code, SPLIT_ACCOUNTS):
            asset += max(net, 0)               # debitor qalığı -> aktiv
            liab_equity += max(-net, 0)        # kreditor qalığı -> passiv
        else:                                  # digər AP (kapital) hesabları
            liab_equity += -net
    period_result = revenue - expense
    liab_equity += period_result
    return {"asset": asset, "liab_equity": liab_equity, "diff": asset - liab_equity,
            "period_result": period_result, "expense": expense, "revenue": revenue,
            "balanced": asset == liab_equity}



def profit_for_period(conn, org_id=None, date_from=None, date_to=None):
    """Dövr üzrə maliyyə nəticəsi (80-ci hesabın dövriyyəsi üzrə)."""
    t = turnovers(conn, org_id, date_from, date_to)
    row = t.get("80", {"dt": 0, "ct": 0})
    return {"profit_credit": row["ct"], "loss_debit": row["dt"],
            "net": row["ct"] - row["dt"]}


def tag_totals(conn, org_id=None, date_from=None, date_to=None, dt_like=None):
    """Keçidlərin təyinat etiketi (tag) üzrə cəmi (qəpik)."""
    where, args = _where(org_id, date_from, date_to)
    extra = ""
    if dt_like:
        extra = " AND l.dt LIKE ?"
        args = args + [dt_like + "%"]
    rows = conn.execute(
        "SELECT l.tag AS t, SUM(l.amount) AS s FROM doc_lines l "
        "JOIN documents d ON d.id=l.document_id WHERE %s%s GROUP BY l.tag" % (where, extra),
        args).fetchall()
    return {r["t"] or "": int(r["s"] or 0) for r in rows}


def dim_name(conn, dim, value):
    """Analitika ölçüsünün adını qaytarır."""
    if value in (None, ""):
        return "-"
    table = {"party": ("counterparties", "name"), "item": ("items", "name"),
             "emp": ("employees", "name"), "bank": ("bank_accounts", "name"),
             "cash": ("cash_desks", "name"), "wh": ("warehouses", "name"),
             "fa": ("fixed_assets", "name"), "org": ("organizations", "name")}.get(dim)
    if not table:
        return str(value)
    r = conn.execute("SELECT %s AS n FROM %s WHERE id=?" % (table[1], table[0]),
                     (value,)).fetchone()
    return r["n"] if r else ("#%s" % value)
