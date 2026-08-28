# -*- coding: utf-8 -*-
"""MuhasibPro - tam dövrəli (end-to-end) test dəsti.

İşə salmaq:  python3 -m unittest discover -s tests -v
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from muhasibpro import azrules, core, db, documents as D, importer, reports  # noqa: E402


def new_db():
    path = tempfile.mktemp(suffix=".db")
    conn = db.connect(path)
    return conn, path


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.path = new_db()
        c = self.conn
        c.execute("INSERT INTO counterparties(code,name,kind,tin) "
                  "VALUES('1','Təchizatçı MMC','supplier','1234567891')")
        c.execute("INSERT INTO counterparties(code,name,kind,tin) "
                  "VALUES('2','Alıcı ASC','customer','9876543219')")
        c.execute("INSERT INTO items(code,name,unit,kind,price_minor,cost_minor,vat_rate) "
                  "VALUES('1','Monitor','əd','goods',15000,10000,0.18)")
        c.execute("INSERT INTO items(code,name,unit,kind,price_minor,cost_minor,vat_rate) "
                  "VALUES('2','Konsultasiya xidməti','saat','service',20000,0,0.18)")
        c.execute("INSERT INTO employees(code,name,salary_minor,work_type,sector,position) "
                  "VALUES('1','Əliyev Vəli',150000,'main','private_non_oil','Mühasib')")
        c.execute("INSERT INTO employees(code,name,salary_minor,work_type,sector,position) "
                  "VALUES('2','Məmmədov Rəşad',900000,'main','private_non_oil','Direktor')")
        c.commit()
        # İlkin qalıq: bankda 100 000 AZN, nizamnamə kapitalı 100 000 AZN
        c.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                  "VALUES(1,'51',10000000,0,'Başlanğıc')")
        c.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                  "VALUES(1,'85',0,10000000,'Başlanğıc')")
        c.commit()

    def tearDown(self):
        self.conn.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass

    # ---------------- köməkçilər ----------------
    def make(self, doc_type, date, data, party=None, org=1):
        num = db.next_number(self.conn, doc_type, date)
        did = D.save_document(self.conn, doc_type, num, date, org, party, "", data)
        return did

    def post(self, did):
        return D.post_document(self.conn, did)

    def lines(self, did):
        return core.doc_lines(self.conn, did)


class TestChart(BaseTest):
    def test_chart_loaded(self):
        n = self.conn.execute("SELECT COUNT(*) c FROM accounts").fetchone()["c"]
        self.assertEqual(n, 120)
        for code in ("01", "46.1", "68.1", "85", "88.1", "001"):
            self.assertIsNotNone(core.get_account(self.conn, code),
                                 "Hesab tapılmadı: " + code)

    def test_group_account_blocked(self):
        # 68 qrup hesabıdır (68.1, 68.2 ... alt hesabları var)
        did = self.make("manual", "2026-01-05",
                        {"lines": [{"dt": "68", "ct": "51", "amount": 100}]})
        with self.assertRaises(core.PostingError):
            self.post(did)

    def test_unbalanced_blocked(self):
        did = self.make("manual", "2026-01-05",
                        {"lines": [{"dt": "60.1", "ct": "51", "amount": 100},
                                   {"dt": "60.2", "ct": "51", "amount": 50}]})
        with self.assertRaises(core.PostingError):
            self.post(did)


class TestPurchaseSale(BaseTest):
    def test_purchase_with_vat(self):
        did = self.make("purchase", "2026-01-10", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 10, "price": 100.0, "vat_rate": 0.18}],
        }, party=1)
        self.post(did)
        ls = self.lines(did)
        by_tag = {l["tag"]: l for l in ls if l["tag"]}
        self.assertEqual(by_tag["stock"]["amount"], 100000, "Netto 1000 AZN = 100000 qəpik")
        self.assertEqual(by_tag["stock"]["dt"], "41.1")
        self.assertEqual(by_tag["stock"]["ct"], "60")
        self.assertEqual(by_tag["vat_in"]["amount"], 18000, "ƏDV 180 AZN")
        self.assertEqual(by_tag["vat_in"]["dt"], "19.2")
        self.assertEqual(sum(l["amount"] for l in ls if l["ct"] == "60"), 118000)

    def test_sale_with_vat(self):
        did = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}],
        }, party=2)
        self.post(did)
        by_tag = {l["tag"]: l for l in self.lines(did) if l["tag"]}
        self.assertEqual(by_tag["revenue"]["amount"], 88500, "Brutto 885 AZN")
        self.assertEqual(by_tag["revenue"]["dt"], "62")
        self.assertEqual(by_tag["revenue"]["ct"], "46.1")
        self.assertEqual(by_tag["vat_out"]["amount"], 13500, "ƏDV 135 AZN")
        self.assertEqual(by_tag["cogs"]["amount"], 50000, "Maya dəyəri 500 AZN")
        self.assertEqual(by_tag["cogs"]["ct"], "41.1")

    def test_sale_vat_included_price(self):
        """Qiymət ƏDV daxil olduqda düzgün ayrılmalıdır: 1180 -> 1000 + 180."""
        did = self.make("sale", "2026-01-16", {
            "vat_included": True, "wh_id": 1,
            "lines": [{"item_id": 2, "qty": 5, "price": 236.0, "vat_rate": 0.18}],
        }, party=2)
        self.post(did)
        by_tag = {l["tag"]: l for l in self.lines(did) if l["tag"]}
        self.assertEqual(by_tag["revenue"]["amount"], 118000)
        self.assertEqual(by_tag["vat_out"]["amount"], 18000)

    def test_trial_balance_balanced_after_operations(self):
        d1 = self.make("purchase", "2026-01-10", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 10, "price": 100.0, "vat_rate": 0.18}]}, party=1)
        self.post(d1)
        d2 = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(d2)
        tb = core.trial_balance(self.conn, 1, None, None)
        dt_in = sum(r["dt_in"] for r in tb)
        ct_in = sum(r["ct_in"] for r in tb)
        dt_t = sum(r["dt_turn"] for r in tb)
        ct_t = sum(r["ct_turn"] for r in tb)
        dt_o = sum(r["dt_out"] for r in tb)
        ct_o = sum(r["ct_out"] for r in tb)
        self.assertEqual(dt_in, ct_in)
        self.assertEqual(dt_t, ct_t)
        self.assertEqual(dt_o, ct_o)

    def test_balance_sheet_balanced(self):
        d1 = self.make("purchase", "2026-01-10", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 10, "price": 100.0, "vat_rate": 0.18}]}, party=1)
        self.post(d1)
        d2 = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(d2)
        res = core.check_balance(self.conn, 1, None)
        self.assertTrue(res["balanced"],
                        "Balans pozuldu: %s" % json.dumps(res))

    def test_income_statement(self):
        d2 = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(d2)
        rep = reports.income_statement(self.conn, 1, "2026-01-01", "2026-01-31")
        vals = {r["label"]: r["value"] for r in rep["rows"]}
        self.assertEqual(vals["Satışdan gəlirlər (ƏDV-siz)"], 750.0)
        self.assertEqual(vals["Satılan malların (işlərin, xidmətlərin) maya dəyəri"], -500.0)
        self.assertEqual(vals["Ümumi mənfəət (zərər)"], 250.0)

    def test_vat_report_and_offset(self):
        d1 = self.make("purchase", "2026-01-10", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 10, "price": 100.0, "vat_rate": 0.18}]}, party=1)
        self.post(d1)
        d2 = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(d2)
        # Əvəzləşdirmədən əvvəl
        rep = reports.vat_report(self.conn, 1, "2026-01-01", "2026-01-31")
        self.assertEqual(rep["rows"][1]["value"], 135.0, "Satış ƏDV-si")
        self.assertEqual(rep["rows"][3]["value"], 180.0, "Alınmış ƏDV")
        self.assertEqual(rep["offset"], 0.0)

        # Ayın sonu ƏDV sənədi: alınmış ƏDV məxaricə çıxarılır
        va = self.make("vat_accrual", "2026-01-31", {"date_from": "2026-01-01"})
        self.post(va)
        ls = self.lines(va)
        self.assertEqual(len(ls), 1)
        self.assertEqual((ls[0]["dt"], ls[0]["ct"]), ("68.1", "19.2"))
        self.assertEqual(ls[0]["amount"], 13500, "Yalnız satış ƏDV-si qədər əvəzləşdirilir")
        data = D.get_document(self.conn, va)["data"]
        self.assertEqual(data["vat_payable"], 0.0)
        self.assertEqual(data["vat_carryforward"], 45.0, "45 AZN növbəti dövrə keçir")

        rep2 = reports.vat_report(self.conn, 1, "2026-01-01", "2026-01-31")
        self.assertEqual(rep2["offset"], 135.0)
        self.assertEqual(rep2["payable"], 0.0)
        # 19.2 hesabında 45 AZN qalıq qalmalıdır
        sal = core.saldo_on_date(self.conn, 1, "2026-01-31")
        self.assertEqual(sal["19.2"]["dt_out"], 4500)


class TestMoney(BaseTest):
    def test_payment_out_supplier(self):
        did = self.make("payment_out", "2026-01-11",
                        {"amount": 1180.0, "kind": "supplier", "bank_id": 1,
                         "purpose": "Faktura üzrə"}, party=1)
        self.post(did)
        ls = self.lines(did)
        self.assertEqual(len(ls), 1)
        self.assertEqual(ls[0]["dt"], "60")
        self.assertEqual(ls[0]["ct"], "51")
        self.assertEqual(ls[0]["amount"], 118000)

    def test_cash_in_out(self):
        d = self.make("cash_in", "2026-02-01",
                      {"amount": 500.0, "kind": "customer", "cash_id": 1,
                       "purpose": "Satışdan"}, party=2)
        self.post(d)
        self.assertEqual(self.lines(d)[0]["dt"], "50.1")
        d2 = self.make("cash_out", "2026-02-02",
                       {"amount": 120.0, "kind": "salary", "cash_id": 1,
                        "purpose": "Maaş"}, )
        self.post(d2)
        self.assertEqual(self.lines(d2)[0]["dt"], "70")
        self.assertEqual(self.lines(d2)[0]["ct"], "50.1")

    def test_transfer_bank_to_cash(self):
        d = self.make("transfer", "2026-02-03",
                      {"amount": 300.0, "direction": "bank_to_cash",
                       "bank_id": 1, "cash_id": 1})
        self.post(d)
        l = self.lines(d)[0]
        self.assertEqual((l["dt"], l["ct"]), ("50.1", "51"))

    def test_cash_report(self):
        d = self.make("cash_in", "2026-02-01",
                      {"amount": 500.0, "kind": "customer", "cash_id": 1}, party=2)
        self.post(d)
        rep = reports.cash_report(self.conn, 1, "2026-02-01", "2026-02-28")
        self.assertEqual(rep["totals"]["in"], 500.0)
        self.assertEqual(rep["totals"]["out"], 0.0)


class TestPayroll(BaseTest):
    def test_payroll_2026(self):
        did = self.make("payroll", "2026-01-31", {"period": "2026-01", "rows": [
            {"emp_id": 1, "gross": 1500.0},
            {"emp_id": 2, "gross": 9000.0},
        ]})
        self.post(did)
        ls = self.lines(did)
        # 1500: gross 1500, IT 39, SS 136, UI 7.5, ITS 30  -> 26 DT 1500 / 70 KT 1500
        by = {}
        for l in ls:
            by.setdefault((l["dt"], l["ct"]), 0)
            by[(l["dt"], l["ct"])] += l["amount"]
        self.assertEqual(by[("26", "70")], 1050000, "Gross cəmi 10 500 AZN")
        self.assertEqual(by[("70", "68.3")], 3900 + 73700, "Gəlir vergisi")
        self.assertEqual(by[("70", "69")], 13600 + 88600, "Sosial sığorta (işçi)")
        self.assertEqual(by[("26", "69")], 23900 + 136400, "Sosial sığorta (işəgötürən)")
        self.assertEqual(by[("70", "67.1")], 750 + 4500, "İşsizlikdən sığorta")
        self.assertEqual(by[("70", "67.2")], 3000 + 8250, "Tibbi sığorta")
        # Balanslaşma
        dt = sum(l["amount"] for l in ls if l["dt"])
        ct = sum(l["amount"] for l in ls if l["ct"])
        self.assertEqual(dt, ct)

    def test_payroll_report(self):
        did = self.make("payroll", "2026-01-31", {"period": "2026-01", "rows": [
            {"emp_id": 1, "gross": 1500.0}]})
        self.post(did)
        rep = reports.payroll_report(self.conn, 1, "2026-01-01", "2026-01-31")
        self.assertEqual(len(rep["rows"]), 1)
        self.assertEqual(rep["totals"]["gross"], 1500.0)
        self.assertEqual(rep["totals"]["net"], 1287.5)

    def test_payroll_payment(self):
        d = self.make("payroll", "2026-01-31", {"period": "2026-01", "rows": [
            {"emp_id": 1, "gross": 1500.0}]})
        self.post(d)
        p = self.make("payroll_payment", "2026-02-05",
                      {"source": "bank", "bank_id": 1,
                       "rows": [{"emp_id": 1, "net": 1287.5}]})
        self.post(p)
        self.assertEqual(self.lines(p)[0]["amount"], 128750)
        self.assertEqual(self.lines(p)[0]["dt"], "70")


class TestFixedAssets(BaseTest):
    def test_fa_receipt_and_depreciation(self):
        did = self.make("fa_receipt", "2026-01-05", {
            "name": "Printer HP", "inv_no": "INV-001", "group_code": "01.4",
            "cost": 6000.0, "vat": 0, "useful_months": 60,
            "start_date": "2026-01-01"}, party=1)
        self.post(did)
        ls = self.lines(did)
        capex = [l for l in ls if l["dt"] == "08"][0]
        self.assertEqual(capex["amount"], 600000)
        fa = self.conn.execute("SELECT * FROM fixed_assets").fetchone()
        self.assertEqual(fa["monthly_minor"], 10000)   # 6000/60 = 100 AZN

        dep = self.make("fa_depreciation", "2026-01-31", {})
        self.post(dep)
        dls = self.lines(dep)
        self.assertEqual(dls[0]["amount"], 10000)
        self.assertEqual((dls[0]["dt"], dls[0]["ct"]), ("26", "02"))

        # Depost -> amortizasiya geri qayıtmalıdır
        D.unpost_document(self.conn, dep)
        fa2 = self.conn.execute("SELECT accumulated_minor FROM fixed_assets").fetchone()
        self.assertEqual(fa2["accumulated_minor"], 0)

    def test_fa_sale(self):
        d = self.make("fa_receipt", "2026-01-05", {
            "name": "Printer", "group_code": "01.4", "cost": 6000.0, "vat": 0,
            "useful_months": 60, "start_date": "2026-01-01"}, party=1)
        self.post(d)
        fa_id = self.conn.execute("SELECT id FROM fixed_assets").fetchone()["id"]
        dep = self.make("fa_depreciation", "2026-01-31", {})
        self.post(dep)
        s = self.make("fa_sale", "2026-02-28",
                      {"fa_id": fa_id, "price": 7080.0, "vat_rate": 0.18}, party=2)
        self.post(s)
        dt = sum(l["amount"] for l in self.lines(s) if l["dt"])
        ct = sum(l["amount"] for l in self.lines(s) if l["ct"])
        self.assertEqual(dt, ct)
        st = self.conn.execute("SELECT status FROM fixed_assets WHERE id=?",
                               (fa_id,)).fetchone()["status"]
        self.assertEqual(st, "sold")


class TestPeriodClose(BaseTest):
    def test_full_cycle_close(self):
        p = self.make("purchase", "2026-01-10", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 10, "price": 100.0, "vat_rate": 0.18}]}, party=1)
        self.post(p)
        s = self.make("sale", "2026-01-15", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 5, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(s)
        # Xidmət satışı: 20 saat x 200 AZN = 4000 AZN gəlir (maya dəyəri yoxdur)
        s2 = self.make("sale", "2026-01-20", {
            "vat_included": False,
            "lines": [{"item_id": 2, "qty": 20, "price": 200.0, "vat_rate": 0.18}]}, party=2)
        self.post(s2)
        pay = self.make("payroll", "2026-01-31", {"period": "2026-01", "rows": [
            {"emp_id": 1, "gross": 1500.0}]})
        self.post(pay)

        close = self.make("period_close", "2026-01-31",
                          {"date_from": "2026-01-01", "calc_profit_tax": True})
        self.post(close)
        ls = self.lines(close)
        tags = [l["tag"] for l in ls]
        self.assertIn("close", tags)
        self.assertIn("profit_tax", tags)
        # Bağlanışdan sonra 80-ci hesab sıfırlanmalıdır
        t = core.turnovers(self.conn, 1, "2026-01-01", "2026-01-31")
        r80 = t.get("80", {"dt": 0, "ct": 0})
        self.assertEqual(r80["dt"], r80["ct"], "80-ci hesab sıfırlanmayıb")
        # Balans hələ də doğru olmalıdır
        self.assertTrue(core.check_balance(self.conn, 1, None)["balanced"])
        # Bölüşdürülməmiş mənfəətdə müsbət qalıq olmalıdır
        sal = core.saldo_on_date(self.conn, 1, None)
        self.assertGreater(sal["88.1"]["ct_out"], 0)
        # Mənfəət vergisi: (250 + 4000 - 1776.50) * 20% = 494.70
        self.assertEqual(sal["68.2"]["ct_out"], 49470)


class TestTaxEngine(unittest.TestCase):
    def test_2026_private_1500(self):
        c = azrules.calc_payroll(1500, 2026, "private_non_oil")
        self.assertEqual(c["income_tax"], 39.0)      # (1500-200)*3%
        self.assertEqual(c["ss_emp"], 136.0)         # 200*3% + 1300*10%
        self.assertEqual(c["ss_erp"], 239.0)         # 200*22% + 1300*15%
        self.assertEqual(c["its_emp"], 30.0)         # 1500*2%
        self.assertEqual(c["ui_emp"], 7.5)           # 1500*0.5%
        self.assertEqual(c["net"], 1287.5)

    def test_2026_private_9000(self):
        c = azrules.calc_payroll(9000, 2026, "private_non_oil")
        self.assertEqual(c["ss_emp"], 886.0)
        self.assertEqual(c["its_emp"], 82.5)
        self.assertEqual(c["income_tax"], 737.0)

    def test_2025_private_8000_exempt(self):
        c = azrules.calc_payroll(8000, 2025, "private_non_oil")
        self.assertEqual(c["income_tax"], 0.0)

    def test_2025_private_8100(self):
        c = azrules.calc_payroll(8100, 2025, "private_non_oil")
        self.assertEqual(c["income_tax"], 14.0)

    def test_2026_state_4000(self):
        c = azrules.calc_payroll(4000, 2026, "state_oil")
        self.assertEqual(c["income_tax"], 725.0)     # 2500*14% + 1500*25%
        self.assertEqual(c["ss_emp"], 120.0)         # 4000*3%

    def test_secondary_job_no_exemption(self):
        a = azrules.calc_payroll(1500, 2026, "private_non_oil", work_type="main")
        b = azrules.calc_payroll(1500, 2026, "private_non_oil", work_type="secondary")
        self.assertEqual(a["income_tax"], 39.0)
        self.assertEqual(b["income_tax"], 45.0)      # 1500*3%

    def test_vat_split(self):
        self.assertAlmostEqual(azrules.vat_from_gross(1180, 0.18), 180.0)
        self.assertAlmostEqual(azrules.vat_from_net(1000, 0.18), 180.0)
        self.assertAlmostEqual(azrules.gross_from_net(1000, 0.18), 1180.0)

    def test_profit_tax(self):
        self.assertEqual(azrules.profit_tax(10000, 0.20), 2000.0)
        self.assertEqual(azrules.profit_tax(-5000, 0.20), 0.0)


class TestImporter(unittest.TestCase):
    def setUp(self):
        self.conn, self.path = new_db()

    def tearDown(self):
        self.conn.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def test_detect_delimiter_semicolon(self):
        txt = "Kod;Ad;VÖEN\n1;ABC MMC;123\n"
        d = importer.detect_format(txt)
        self.assertEqual(d["delimiter"], ";")
        self.assertEqual(d["encoding"], "utf-8")

    def test_detect_cp1251(self):
        # Köhnə 1C faylları kiril (cp1251) kodlaşdırmasında olur
        raw = "Код;Название\n1;Поставщик ООО\n".encode("cp1251")
        d = importer.detect_format_bytes(raw)
        self.assertEqual(d["encoding"], "cp1251")
        info = importer.read_table(raw=raw)
        self.assertEqual(info["rows"][0][info["header"][1]], "Поставщик ООО")

    def test_map_counterparties(self):
        txt = "Kod;Ad;VÖEN\n1;ABC MMC;1234567891\n2;DEF LLC;9876543219\n"
        res = importer.import_counterparties(self.conn, txt)
        self.assertEqual(res["inserted"], 2)
        n = self.conn.execute("SELECT COUNT(*) c FROM counterparties").fetchone()["c"]
        self.assertEqual(n, 2)

    def test_map_opening_balances(self):
        txt = "Hesab;Borclu;Kreditorlu\n51;100000;0\n85;0;100000\n"
        res = importer.import_opening_balances(self.conn, txt, org_id=1)
        self.assertEqual(res["inserted"], 2)
        self.assertTrue(core.check_balance(self.conn, 1, None)["balanced"])

    def test_map_items(self):
        txt = "Kod;Ad;Vahid;Qiymet;Maya\n1;Monitor;ed;150;100\n"
        res = importer.import_items(self.conn, txt)
        self.assertEqual(res["inserted"], 1)
        it = self.conn.execute("SELECT * FROM items").fetchone()
        self.assertEqual(it["price_minor"], 15000)
        self.assertEqual(it["cost_minor"], 10000)


class TestUnpost(BaseTest):
    def test_unpost_restores_balance(self):
        d = self.make("sale", "2026-03-01", {
            "vat_included": False, "wh_id": 1,
            "lines": [{"item_id": 1, "qty": 2, "price": 150.0, "vat_rate": 0.18}]}, party=2)
        self.post(d)
        self.assertEqual(len(self.lines(d)), 3)
        D.unpost_document(self.conn, d)
        self.assertEqual(len(self.lines(d)), 0)
        doc = D.get_document(self.conn, d)
        self.assertEqual(doc["status"], "draft")
        self.assertTrue(core.check_balance(self.conn, 1, None)["balanced"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestAllReports(BaseTest):
    """Bütün hesabatlar nümunə bazasında xətasız işləməlidir."""

    @classmethod
    def setUpClass(cls):
        from muhasibpro import demo
        cls.path = tempfile.mktemp(suffix=".db")
        cls.conn = db.connect(cls.path)
        demo.seed(cls.conn)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        try:
            os.unlink(cls.path)
        except OSError:
            pass

    def setUp(self):
        pass

    def tearDown(self):
        pass

    def test_every_report_runs(self):
        params = {
            "trial_balance": {}, "general_ledger": {}, "balance_sheet": {},
            "income_statement": {}, "vat_report": {}, "payroll_report": {},
            "cash_report": {}, "debtors_creditors": {}, "stock_report": {},
            "fixed_assets": {}, "balance_check": {},
            "account_analysis": {"account": "62", "dim": "party"},
            "counterparty_report": {"party": 6},
        }
        self.assertEqual(set(params), {r["id"] for r in reports.REPORTS},
                         "Yeni hesabat test edilməyib")
        for rid, extra in params.items():
            kw = dict(date_from="2026-01-01", date_to="2026-07-31", org_id=1)
            kw.update(extra)
            try:
                rep = reports.run(self.conn, rid, **kw)
            except Exception as exc:      # noqa: BLE001
                self.fail("Hesabat '%s' xəta verdi: %s" % (rid, exc))
            self.assertIsInstance(rep, dict)
            self.assertTrue(rep.get("title"), "%s: başlıq yoxdur" % rid)

    def test_balance_sheet_equals_check_balance(self):
        bs = reports.balance_sheet(self.conn, 1, "2026-07-31")
        chk = core.check_balance(self.conn, 1, "2026-07-31")
        self.assertTrue(bs["balanced"], "Forma balanslaşmır: %s" % bs)
        self.assertAlmostEqual(bs["asset_total"], chk["asset"] / 100.0, places=2)
        self.assertAlmostEqual(bs["liab_total"], chk["liab_equity"] / 100.0, places=2)

    def test_trial_balance_debit_equals_credit(self):
        tb = core.trial_balance(self.conn, 1, "2026-01-01", "2026-07-31")
        self.assertEqual(sum(r["dt_in"] for r in tb), sum(r["ct_in"] for r in tb))
        self.assertEqual(sum(r["dt_turn"] for r in tb), sum(r["ct_turn"] for r in tb))
        self.assertEqual(sum(r["dt_out"] for r in tb), sum(r["ct_out"] for r in tb))

    def test_no_negative_stock(self):
        rep = reports.stock_report(self.conn, 1, "2026-07-31")
        for r in rep["rows"]:
            self.assertGreaterEqual(r["qty"], 0, "Mənfi anbar qalığı: %s" % r["name"])

    def test_excel_export_all_reports(self):
        from muhasibpro import export
        for r in reports.REPORTS:
            kw = dict(date_from="2026-01-01", date_to="2026-07-31", org_id=1)
            if r["id"] == "account_analysis":
                kw.update(account="62", dim="party")
            if r["id"] == "counterparty_report":
                kw.update(party=6)
            data = export.export_report_bytes(self.conn, r["id"], **kw)
            self.assertGreater(len(data), 500, "%s: Excel boşdur" % r["id"])
            self.assertTrue(data[:2] == b"PK", "%s: ZIP deyil" % r["id"])
            import io
            import zipfile
            z = zipfile.ZipFile(io.BytesIO(data))
            self.assertIn("xl/workbook.xml", z.namelist())
