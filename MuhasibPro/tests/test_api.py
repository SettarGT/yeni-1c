# -*- coding: utf-8 -*-
"""HTTP API inteqrasiya testləri.

Burada `web/app.js` faylının göndərdiyi HƏR bir sorğu eyni formada təkrarlanır —
interfeyslə server arasındakı müqavilə (contract) pozularsa test qırmızı olur.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from muhasibpro import db, demo, reports, server   # noqa: E402


def db_stats0(conn):
    return conn.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"]


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = tempfile.mktemp(suffix=".db")
        conn = db.connect(cls.path)
        demo.seed(conn)
        cls.n_docs = db_stats0(conn)
        conn.close()

        cls.port = server.free_port(18800)
        server.STATE["conn"] = db.connect(cls.path)
        server.STATE["db_path"] = cls.path
        from http.server import ThreadingHTTPServer
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", cls.port), server.Handler)
        cls.httpd.daemon_threads = True
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        server.STATE["conn"].close()
        try:
            os.unlink(cls.path)
        except OSError:
            pass

    # ---- köməkçilər ----
    def get(self, path, expect=200):
        req = urllib.request.Request(self.base + path)
        try:
            with urllib.request.urlopen(req) as r:
                body = r.read()
                self.assertEqual(r.status, expect, path)
                return r.status, body
        except urllib.error.HTTPError as e:
            if expect != e.code:
                raise
            return e.code, e.read()

    def post(self, path, body, expect=200):
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read()
                self.assertEqual(r.status, expect, path)
        except urllib.error.HTTPError as e:
            raw = e.read()
            if expect != e.code:
                self.fail("%s -> HTTP %d: %s" % (path, e.code, raw[:300]))
        return json.loads(raw.decode("utf-8"))

    # ---- statik ----
    def test_static_files(self):
        for path, needle in (("/", b"<div id=\"view\">"),
                             ("/static/app.js", b"function go("),
                             ("/static/styles.css", b"--bd")):
            code, body = self.get(path)
            self.assertEqual(code, 200, path)
            self.assertIn(needle, body, "%s tərkibi gözlənilməzdir" % path)

    def test_unknown_api_path_404(self):
        code, _ = self.get("/api/yoxdur", expect=404)
        self.assertEqual(code, 404)

    def test_forbidden_table_blocked(self):
        r = self.post("/api/crud", {"table": "doc_lines", "action": "create",
                                    "data": {"amount": 1}}, expect=400)
        self.assertIn("error", r)

    # ---- bootstrap: JS-in oxuduğu hər açar ----
    def test_bootstrap_has_every_key_the_ui_reads(self):
        _, raw = self.get("/api/bootstrap")
        b = json.loads(raw.decode("utf-8"))
        for key in ("settings", "organizations", "accounts", "counterparties",
                    "employees", "items", "warehouses", "bank_accounts",
                    "cash_desks", "fixed_assets", "doc_types", "reports",
                    "dims", "import_targets"):
            self.assertIn(key, b, "bootstrap-da '%s' yoxdur" % key)
        self.assertEqual(len(b["accounts"]), 120)
        self.assertEqual(len(b["doc_types"]), 19)
        self.assertEqual(len(b["reports"]), 13)
        self.assertTrue(b["settings"].get("org_name") or b["organizations"])

    def test_stats(self):
        _, raw = self.get("/api/stats")
        s = json.loads(raw.decode("utf-8"))
        self.assertGreaterEqual(s["documents"], self.n_docs)
        self.assertEqual(s["documents"], s["posted"] + s["drafts"])
        self.assertGreater(s["postings"], 1000)

    # ---- dashboard ----
    def test_dashboard_calls(self):
        chk = self.post("/api/report/balance_check", {"org_id": 1, "date_to": "2026-07-31"})
        self.assertTrue(chk["balanced"], "Dashboard balans pozğunluğu: %s" % chk)
        inc = self.post("/api/report/income_statement",
                        {"org_id": 1, "date_from": "2026-01-01", "date_to": "2026-07-31"})
        self.assertIn("Ümumi mənfəət", inc["totals"])
        self.assertGreater(inc["totals"]["Gəlir cəmi"], 0)
        _, raw = self.get("/api/documents?org=1&from=2026-01-01&to=2026-07-31")
        docs = json.loads(raw.decode("utf-8"))
        self.assertEqual(len(docs), 360)
        for k in ("id", "doc_type", "number", "doc_date", "status", "amount",
                  "type_name", "party_name"):
            self.assertIn(k, docs[0], "jurnal siyahısında '%s' yoxdur" % k)

    # ---- jurnal ----
    def test_journal_filter_and_export(self):
        _, raw = self.get("/api/documents?org=1&from=2026-01-01&to=2026-07-31&type=sale")
        docs = json.loads(raw.decode("utf-8"))
        self.assertTrue(docs and all(d["doc_type"] == "sale" for d in docs))
        code, body = self.get("/api/export/journal/sale?org=1&from=2026-01-01&to=2026-07-31")
        self.assertEqual(body[:2], b"PK")

    # ---- sənəd dövrü: yarat -> keçir -> ləğv -> sil ----
    def test_document_lifecycle(self):
        n = self.post("/api/next_number", {"doc_type": "purchase", "date": "2026-08-27"})
        self.assertTrue(str(n["number"]).strip())

        did = self.post("/api/document", {
            "id": 0, "doc_type": "purchase", "number": n["number"],
            "doc_date": "2026-08-27", "org_id": 1, "party_id": 1,
            "comment": "API testi",
            "data": {"vat_included": False, "wh_id": 1,
                     "lines": [{"item_id": 1, "qty": 3, "price": 10.0,
                                "vat_rate": 0.18}]}})["id"]

        doc = json.loads(self.get("/api/document/%d" % did)[1])
        self.assertEqual(doc["status"], "draft")
        self.assertEqual(doc["type_name"], "Alış fakturası")
        self.assertEqual(len(doc["data"]["lines"]), 1, "mal sətri saxlanılmayıb")
        self.assertEqual(doc["lines"], [], "qaralamada keçid olmamalıdır")

        r = self.post("/api/document/post/%d" % did, {})
        self.assertEqual(r["doc"]["status"], "posted")
        self.assertEqual(r["doc"]["total_minor"], 3540, "30 + 5.40 = 35.40 AZN")
        doc = json.loads(self.get("/api/document/%d" % did)[1])
        pairs = sorted((l["dt"], l["ct"]) for l in doc["lines"])
        self.assertEqual(pairs, [("19.2", "60"), ("41.1", "60")],
                         "alış keçidləri gözlənilməzdir: %s" % pairs)
        amts = {(l["dt"], l["ct"]): l["amount"] for l in doc["lines"]}
        self.assertEqual(amts[("41.1", "60")], 3000, "netto 30.00 AZN")
        self.assertEqual(amts[("19.2", "60")], 540, "ƏDV 5.40 AZN")

        r = self.post("/api/document/unpost/%d" % did, {})
        self.assertEqual(r["doc"]["status"], "draft")

        r = self.post("/api/document/post/%d" % did, {})
        self.assertEqual(r["doc"]["status"], "posted")
        r = self.post("/api/document/delete/%d" % did, {})
        self.assertIsNone(r["doc"])
        code, _ = self.get("/api/document/%d" % did, expect=404)
        self.assertEqual(code, 404)

    def test_empty_manual_rejected(self):
        did = self.post("/api/document", {
            "id": 0, "doc_type": "manual", "number": "X1", "doc_date": "2026-08-27",
            "org_id": 1, "comment": "", "data": {"lines": []}})["id"]
        r = self.post("/api/document/post/%d" % did, {}, expect=400)
        self.assertIn("error", r)
        self.post("/api/document/delete/%d" % did, {})

    def test_group_account_rejected(self):
        did = self.post("/api/document", {
            "id": 0, "doc_type": "manual", "number": "X2", "doc_date": "2026-08-27",
            "org_id": 1, "comment": "",
            "data": {"lines": [{"dt": "51", "ct": "68", "amount": 1000}]}})["id"]
        r = self.post("/api/document/post/%d" % did, {}, expect=400)
        self.assertIn("error", r)
        self.post("/api/document/delete/%d" % did, {})

    def test_missing_lines_payload_rejected(self):
        did = self.post("/api/document", {
            "id": 0, "doc_type": "sale", "number": "X3", "doc_date": "2026-08-27",
            "org_id": 1, "party_id": 5, "comment": "", "data": {}})["id"]
        r = self.post("/api/document/post/%d" % did, {}, expect=400)
        self.assertIn("error", r)
        self.post("/api/document/delete/%d" % did, {})

    # ---- hesabatlar ----
    def test_every_report_endpoint(self):
        params = {
            "trial_balance": {}, "general_ledger": {}, "balance_sheet": {},
            "income_statement": {}, "vat_report": {}, "payroll_report": {},
            "cash_report": {}, "debtors_creditors": {}, "stock_report": {},
            "fixed_assets": {}, "balance_check": {},
            "account_analysis": {"account": "62", "dim": "party"},
            "counterparty_report": {"party": 6},
        }
        self.assertEqual(set(params), {r["id"] for r in reports.REPORTS})
        for rid, extra in params.items():
            body = {"org_id": 1, "date_from": "2026-01-01", "date_to": "2026-07-31"}
            body.update(extra)
            rep = self.post("/api/report/" + rid, body)
            self.assertTrue(rep.get("title"), "%s: başlıq yoxdur" % rid)
            self.assertIn("rows", rep, "%s: rows yoxdur" % rid)

    def test_balance_sheet_totals_for_dashboard(self):
        bs = self.post("/api/report/balance_sheet",
                       {"org_id": 1, "date_to": "2026-07-31"})
        self.assertTrue(bs["balanced"], "Balans pozğundur: %s" % bs)
        for k in ("UZUNMÜDDƏTLİ AKTİVLƏR CƏMİ", "QISAMÜDDƏTLİ AKTİVLƏR CƏMİ",
                  "AKTİV CƏMİ", "PASSİV CƏMİ", "AKTİVLƏR CƏMİ"):
            self.assertIn(k, bs["totals"], "Forma-1 cəmi yoxdur: %s" % k)
        self.assertAlmostEqual(bs["totals"]["AKTİVLƏR CƏMİ"],
                               bs["totals"]["PASSİV CƏMİ"], places=2)
        self.assertAlmostEqual(bs["totals"]["AKTİVLƏR CƏMİ"], bs["asset_total"],
                               places=2)

    def test_report_excel_exports(self):
        for r in reports.REPORTS:
            url = ("/api/export/report/%s?org=1&date_from=2026-01-01&date_to=2026-07-31"
                   % r["id"])
            if r["id"] == "account_analysis":
                url += "&account=62&dim=party"
            if r["id"] == "counterparty_report":
                url += "&party=6"
            code, body = self.get(url)
            self.assertEqual(body[:2], b"PK", "%s: xlsx deyil" % r["id"])
            self.assertGreater(len(body), 500, "%s: fayl boşdur" % r["id"])

    # ---- əmək haqqı kalkulyatoru ----
    def test_payroll_preview(self):
        r = self.post("/api/payroll/preview", {
            "year": 2026, "profile": "private_non_oil",
            "rows": [{"gross": 1500, "emp_id": 1}, {"gross": 9000}]})
        self.assertEqual(len(r["rows"]), 2)
        self.assertEqual(r["rows"][0]["net"], 1287.5)
        self.assertEqual(r["rows"][0]["income_tax"], 39.0)
        self.assertEqual(r["rows"][1]["net"], 7249.5)
        self.assertTrue(r["rate_table"])

    # ---- istinad kitabları ----
    def test_reference_books(self):
        tables = ["accounts", "bank_accounts", "cash_desks", "counterparties",
                  "employees", "fixed_assets", "items", "organizations",
                  "warehouses"]
        for t in tables:
            _, raw = self.get("/api/crud/" + t)
            rows = json.loads(raw.decode("utf-8"))
            self.assertIsInstance(rows, list, t)
            self.assertTrue(rows, "%s boşdur" % t)

    def test_reference_crud_cycle(self):
        r = self.post("/api/crud", {"table": "counterparties", "action": "create",
                                    "data": {"code": "APIT", "name": "API Test MMC",
                                             "tin": "5566778899", "kind": "supplier"}})
        cid = r["id"]
        self.assertTrue(cid)
        rows = json.loads(self.get("/api/crud/counterparties")[1])
        self.assertIn("API Test MMC", [x["name"] for x in rows])

        self.post("/api/crud", {"table": "counterparties", "action": "update",
                                "id": cid, "data": {"name": "API Test (dəyişdi)"}})
        rows = json.loads(self.get("/api/crud/counterparties")[1])
        self.assertIn("API Test (dəyişdi)", [x["name"] for x in rows])

        self.post("/api/crud", {"table": "counterparties", "action": "delete",
                                "id": cid})
        rows = json.loads(self.get("/api/crud/counterparties")[1])
        self.assertNotIn(cid, [x["id"] for x in rows])

    def test_accounts_keyed_by_code(self):
        r = self.post("/api/crud", {"table": "accounts", "action": "create",
                                    "data": {"code": "99.9", "name": "Test hesabı",
                                             "type": "A", "kind": "balance",
                                             "section": "Test"}})
        self.assertTrue(r["ok"])
        self.post("/api/crud", {"table": "accounts", "action": "update",
                                "id": "99.9", "data": {"name": "Test hesabı 2"}})
        rows = json.loads(self.get("/api/crud/accounts")[1])
        got = {x["code"]: x["name"] for x in rows}
        self.assertEqual(got.get("99.9"), "Test hesabı 2")
        self.post("/api/crud", {"table": "accounts", "action": "delete",
                                "id": "99.9"})
        rows = json.loads(self.get("/api/crud/accounts")[1])
        self.assertNotIn("99.9", [x["code"] for x in rows])

    # ---- başlanğıc qalıqlar ----
    def test_opening_balances_roundtrip(self):
        conn = server.STATE["conn"]
        before = [db.row_to_dict(r) for r in
                  conn.execute("SELECT * FROM opening_balances ORDER BY account")]
        rows = [{"account": b["account"], "debit": b["dt"] / 100.0,
                 "credit": b["ct"] / 100.0, "note": b.get("note", "")} for b in before]
        r = self.post("/api/opening", {"org_id": 1, "rows": rows})
        self.assertTrue(r["ok"])
        self.assertTrue(r["check"]["balanced"], "Başlanğıc balansı pozuldu: %s" % r["check"])
        after = [db.row_to_dict(x) for x in
                 conn.execute("SELECT * FROM opening_balances ORDER BY account")]
        self.assertEqual([(b["account"], b["dt"], b["ct"]) for b in before],
                         [(b["account"], b["dt"], b["ct"]) for b in after])

    # ---- idxal ----
    def test_import_detect_and_run(self):
        text = "Kod;Ad;VÖEN\nIT1;İdxal Test MMC;1122334455\nIT2;İkinci MMC;9988776655\n"
        d = self.post("/api/import/detect", {"text": text})
        self.assertEqual(d["delimiter"], ";")
        self.assertEqual(d["encoding"], "utf-8")
        r = self.post("/api/import/run", {"target": "counterparties", "text": text})
        self.assertEqual(r["total"], 2)
        self.assertEqual(r["mapped"]["name"], "Ad")
        rows = json.loads(self.get("/api/crud/counterparties")[1])
        names = [x["name"] for x in rows]
        self.assertIn("İdxal Test MMC", names)
        self.assertIn("İkinci MMC", names)
        for x in rows:
            if x["name"] in ("İdxal Test MMC", "İkinci MMC"):
                self.post("/api/crud", {"table": "counterparties",
                                        "action": "delete", "id": x["id"]})

    def test_import_cp1251_base64(self):
        import base64
        raw = "Код;Название;ИНН\nR1;Test Kontragent;1234567890\n".encode("cp1251")
        b64 = base64.b64encode(raw).decode("ascii")
        d = self.post("/api/import/detect", {"raw_b64": b64})
        self.assertEqual(d["delimiter"], ";")
        self.assertEqual(d["encoding"], "cp1251", "kodlaşdırma: %s" % d)
        self.assertEqual(d["columns"], 3)

    def test_import_xlsx_base64(self):
        import base64
        import io
        from muhasibpro import xlsx
        sheet = xlsx.Sheet("idxal", rows=[["Kod", "Ad", "VÖEN"],
                                          ["XL1", "Excel İdxal MMC", "4455667788"]])
        data = xlsx.save_bytes([sheet])
        b64 = base64.b64encode(data).decode("ascii")
        r = self.post("/api/import/run",
                      {"target": "counterparties", "text": "", "raw_b64": b64})
        self.assertEqual(r["total"], 1, "Excel idxalı işləmədi: %s" % r)
        rows = json.loads(self.get("/api/crud/counterparties")[1])
        for x in rows:
            if x["name"] == "Excel İdxal MMC":
                self.post("/api/crud", {"table": "counterparties",
                                        "action": "delete", "id": x["id"]})

    # ---- tənzimləmələr ----
    def test_settings_roundtrip(self):
        conn = server.STATE["conn"]
        old = db.setting(conn, "vat_rate")
        self.post("/api/settings", {"settings": {"vat_rate": "0.20"}})
        self.assertEqual(db.setting(server.STATE["conn"], "vat_rate"), "0.20")
        self.post("/api/settings", {"settings": {"vat_rate": old}})
        self.assertEqual(db.setting(server.STATE["conn"], "vat_rate"), old)

    # ---- yedək ----
    def test_backup_download(self):
        code, body = self.get("/api/backup")
        self.assertEqual(code, 200)
        self.assertEqual(body[:15], b"SQLite format 3")


if __name__ == "__main__":
    unittest.main(verbosity=2)
