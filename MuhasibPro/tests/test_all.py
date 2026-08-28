# -*- coding: utf-8 -*-
"""1C:Jet Test Dəsti: Registrlər, Sənədlər, Maya Dəyəri və Hesabatlar."""

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import unittest
from muhasibpro import db, core, catalogs, documents, reports, demo, export, importer, print_forms


class Test1CJetEngine(unittest.TestCase):
    def setUp(self):
        self.conn = db.get_connection(":memory:")
        db.init_db(self.conn)
        demo.seed_demo_data(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_catalogs_seeded(self):
        """Soraqçaların düzgün yükləndiyini yoxlayır."""
        prods = catalogs.list_catalog(self.conn, "Products")
        self.assertGreaterEqual(len(prods), 5)

        cps = catalogs.list_catalog(self.conn, "Counterparties")
        self.assertGreaterEqual(len(cps), 5)

        whs = catalogs.list_catalog(self.conn, "Warehouses")
        self.assertEqual(len(whs), 2)

    def test_supplier_invoice_posting(self):
        """Alış qaiməsinin 4 registrə (Purchases, SupplierBalance, Inventory, Cost) düzgün yazılışını yoxlayır."""
        wh = catalogs.list_catalog(self.conn, "Warehouses")[0]
        supp = [c for c in catalogs.list_catalog(self.conn, "Counterparties") if c["supplier"]][0]
        prod = catalogs.list_catalog(self.conn, "Products")[0]

        doc = documents.save_document(self.conn, "SupplierInvoice", {
            "supplier_id": supp["id"],
            "warehouse_id": wh["id"],
            "Inventory": [
                {"product_id": prod["id"], "quantity": 10, "price": 100.0, "amount": 1000.0, "vat_rate_id": 1, "vat_amount": 180.0, "total": 1180.0}
            ]
        }, auto_post=True)

        self.assertEqual(doc["posted"], 1)
        self.assertEqual(doc["total"], 1180.0)

        # 1. Purchases turnover
        p_row = self.conn.execute("SELECT * FROM accumreg_purchases WHERE purchase_document_id = ?", (doc["id"],)).fetchone()
        self.assertIsNotNone(p_row)
        self.assertEqual(p_row["quantity"], 10.0)
        self.assertEqual(p_row["amount"], 1000.0)
        self.assertEqual(p_row["vat_amount"], 180.0)

        # 2. SupplierBalance (+1180)
        sb_row = self.conn.execute("SELECT * FROM accumreg_supplier_balance WHERE document_id = ?", (doc["id"],)).fetchone()
        self.assertIsNotNone(sb_row)
        self.assertEqual(sb_row["record_type"], 1)
        self.assertEqual(sb_row["amount"], 1180.0)

        # 3. InventoryInWarehouses (+10)
        iw_row = self.conn.execute("SELECT * FROM accumreg_inventory_in_warehouses WHERE recorder_id = ? AND recorder_type = 'SupplierInvoice'", (doc["id"],)).fetchone()
        self.assertIsNotNone(iw_row)
        self.assertEqual(iw_row["record_type"], 1)
        self.assertEqual(iw_row["quantity"], 10.0)

        # 4. InventoryCost (+1000)
        ic_row = self.conn.execute("SELECT * FROM accumreg_inventory_cost WHERE recorder_id = ? AND recorder_type = 'SupplierInvoice'", (doc["id"],)).fetchone()
        self.assertIsNotNone(ic_row)
        self.assertEqual(ic_row["record_type"], 1)
        self.assertEqual(ic_row["amount"], 1000.0)

    def test_sales_invoice_posting_and_cogs(self):
        """Satış qaiməsinin maya dəyərini (COGS) düzgün hesablayıb silməsini yoxlayır."""
        wh = catalogs.list_catalog(self.conn, "Warehouses")[0]
        cust = [c for c in catalogs.list_catalog(self.conn, "Counterparties") if c["customer"]][0]
        prod = catalogs.list_catalog(self.conn, "Products")[0]

        # Mövcud maya dəyəri
        bal_before = core.get_inventory_balance(self.conn, prod["id"], wh["id"])
        self.assertGreater(bal_before["quantity"], 0)
        unit_cost = bal_before["unit_cost"]

        # Satış sənədi
        doc = documents.save_document(self.conn, "SalesInvoice", {
            "customer_id": cust["id"],
            "warehouse_id": wh["id"],
            "Inventory": [
                {"product_id": prod["id"], "quantity": 2, "price": 1500.0, "amount": 3000.0, "vat_rate_id": 1, "vat_amount": 540.0, "total": 3540.0}
            ]
        }, auto_post=True)

        self.assertEqual(doc["posted"], 1)

        # COGS InventoryCost-da mənfi olmalıdır (-2 miqdar, -2 * unit_cost məbləğ)
        ic_row = self.conn.execute(
            "SELECT * FROM accumreg_inventory_cost WHERE recorder_id = ? AND recorder_type = 'SalesInvoice' AND record_type = -1",
            (doc["id"],)
        ).fetchone()
        self.assertIsNotNone(ic_row)
        self.assertEqual(ic_row["quantity"], 2.0)
        self.assertEqual(ic_row["amount"], round(2 * unit_cost, 2))

        # Sales turnover yoxlanışı
        s_row = self.conn.execute("SELECT * FROM accumreg_sales WHERE sales_document_id = ?", (doc["id"],)).fetchone()
        self.assertIsNotNone(s_row)
        self.assertEqual(s_row["amount"], 3000.0)
        self.assertEqual(s_row["vat_amount"], 540.0)

    def test_unpost_document(self):
        """Sənədin təsdiqinin ləğvi zamanı bütün hərəkətlərin silinməsini yoxlayır."""
        doc = documents.list_documents(self.conn, "SalesInvoice")[0]
        doc_id = doc["id"]

        # Təsdiqi ləğv et
        core.unpost_document(self.conn, "SalesInvoice", doc_id)

        # Registrlərdə heç bir qeyd qalmamalıdır
        recs = core.get_document_records(self.conn, "SalesInvoice", doc_id)
        self.assertEqual(len(recs), 0)

        # Bazada posted = 0 olmalıdır
        updated_doc = documents.get_document(self.conn, "SalesInvoice", doc_id)
        self.assertEqual(updated_doc["posted"], 0)

    def test_cash_and_bank_receipt(self):
        """Kassa və Bank daxilolmalarının CashBalance və CustomerBalance-ı düzgün dəyişməsini yoxlayır."""
        cash_acc = catalogs.list_catalog(self.conn, "CashAccounts")[0]
        cust = [c for c in catalogs.list_catalog(self.conn, "Counterparties") if c["customer"]][0]

        doc = documents.save_document(self.conn, "CashReceipt", {
            "operation": "Customer",
            "cash_account_id": cash_acc["id"],
            "counterparty_id": cust["id"],
            "payment_amount": 500.0,
            "comment": "Nağd ödəniş"
        }, auto_post=True)

        cb_row = self.conn.execute("SELECT * FROM accumreg_cash_balance WHERE recorder_id = ? AND recorder_type = 'CashReceipt'", (doc["id"],)).fetchone()
        self.assertIsNotNone(cb_row)
        self.assertEqual(cb_row["record_type"], 1)
        self.assertEqual(cb_row["amount_cur"], 500.0)
        self.assertEqual(cb_row["cash_type"], "Cash")

    def test_inventory_transfer(self):
        """Depolararası transfer: Göndərən anbar azalır, qəbul edən anbar artır."""
        whs = catalogs.list_catalog(self.conn, "Warehouses")
        wh_from, wh_to = whs[0]["id"], whs[1]["id"]
        prod = catalogs.list_catalog(self.conn, "Products")[0]

        bal_from_before = core.get_inventory_balance(self.conn, prod["id"], wh_from)
        bal_to_before = core.get_inventory_balance(self.conn, prod["id"], wh_to)

        doc = documents.save_document(self.conn, "InventoryTransfer", {
            "warehouse_id": wh_from,
            "warehouse_receiver_id": wh_to,
            "Inventory": [{"product_id": prod["id"], "quantity": 1.0}]
        }, auto_post=True)
        self.assertEqual(doc["posted"], 1)

        bal_from_after = core.get_inventory_balance(self.conn, prod["id"], wh_from)
        bal_to_after = core.get_inventory_balance(self.conn, prod["id"], wh_to)

        self.assertEqual(bal_from_after["quantity"], bal_from_before["quantity"] - 1.0)
        self.assertEqual(bal_to_after["quantity"], bal_to_before["quantity"] + 1.0)

    def test_inventory_increase_and_writeoff(self):
        """Sayım artığı (mədaxil) və sayım əskiyi (silinmə)."""
        wh = catalogs.list_catalog(self.conn, "Warehouses")[0]["id"]
        prod = catalogs.list_catalog(self.conn, "Products")[0]["id"]

        bal_start = core.get_inventory_balance(self.conn, prod, wh)

        # Mədaxil
        doc_inc = documents.save_document(self.conn, "InventoryIncrease", {
            "warehouse_id": wh,
            "Inventory": [{"product_id": prod, "quantity": 5.0, "price": 100.0, "amount": 500.0}]
        }, auto_post=True)
        bal_after_inc = core.get_inventory_balance(self.conn, prod, wh)
        self.assertEqual(bal_after_inc["quantity"], bal_start["quantity"] + 5.0)

        # Silinmə
        doc_wo = documents.save_document(self.conn, "InventoryWriteOff", {
            "warehouse_id": wh,
            "Inventory": [{"product_id": prod, "quantity": 2.0}]
        }, auto_post=True)
        bal_after_wo = core.get_inventory_balance(self.conn, prod, wh)
        self.assertEqual(bal_after_wo["quantity"], bal_after_inc["quantity"] - 2.0)

    def test_prices_setup(self):
        """PricesSetupAuxiliary sənədinin inforeg_prices-i yeniləməsini yoxlayır."""
        prod = catalogs.list_catalog(self.conn, "Products")[0]["id"]
        pt = catalogs.list_catalog(self.conn, "PriceTypes")[0]["id"]

        doc = documents.save_document(self.conn, "PricesSetupAuxiliary", {
            "price_type_id": pt,
            "ProductPrices": [{"product_id": prod, "current_price": 100.0, "new_price": 275.50}]
        }, auto_post=True)

        price = core.get_product_price(self.conn, pt, prod)
        self.assertEqual(price, 275.50)

    def test_csv_import(self):
        """CSV-dən məhsul və müştəri idxalı."""
        csv_products = "kod;ad;qiymət\nPR-999;Super Kompüter;2500.00\nPR-888;Super Siçan;25.00"
        res_prod = importer.import_products_csv(self.conn, csv_products)
        self.assertEqual(res_prod["imported"], 2)

        csv_cp = "kod;ad;vöen;telefon\nCP-999;Yeni Müştəri MMC;9999999999;+994501234567"
        res_cp = importer.import_counterparties_csv(self.conn, csv_cp, default_role="Customer")
        self.assertEqual(res_cp["imported"], 1)

    def test_print_forms(self):
        """Bütün sənəd çap formalarının HTML qaytarmasını yoxlayır."""
        doc_si = documents.list_documents(self.conn, "SalesInvoice")[0]["id"]
        html_si = print_forms.get_print_html(self.conn, "SalesInvoice", doc_si)
        self.assertIn("SATIS QAİMƏSİ", html_si)

        doc_cr = documents.list_documents(self.conn, "CashReceipt")[0]["id"]
        html_cr = print_forms.get_print_html(self.conn, "CashReceipt", doc_cr)
        self.assertIn("KASSA MƏDAXİL", html_cr)

    def test_all_reports(self):
        """KonfigürasyonaGöreRapor.txt üzrə 12 hesabatın xətasız hesablandığını yoxlayır."""
        dash = reports.get_dashboard_data(self.conn)
        self.assertIn("metrics", dash)
        self.assertGreater(dash["metrics"]["month_sales"], 0)

        sales_rep = reports.get_sales_report(self.conn)
        self.assertGreater(len(sales_rep["items"]), 0)

        purch_rep = reports.get_purchases_report(self.conn)
        self.assertGreater(len(purch_rep["items"]), 0)

        profit_rep = reports.get_profit_on_sales_report(self.conn)
        self.assertGreater(len(profit_rep["items"]), 0)

        cust_bal = reports.get_customer_balance_report(self.conn)
        self.assertIn("items", cust_bal)

        supp_bal = reports.get_supplier_balance_report(self.conn)
        self.assertIn("items", supp_bal)

        stock_rep = reports.get_stock_statement_report(self.conn)
        self.assertIn("items", stock_rep)

        avail_stock = reports.get_available_stock_report(self.conn)
        self.assertIn("items", avail_stock)

        cash_rep = reports.get_cash_statement_report(self.conn)
        self.assertIn("items", cash_rep)

        price_list = reports.get_price_list_report(self.conn)
        self.assertIn("items", price_list)

        univ_rep = reports.get_universal_report(self.conn, "accumreg_sales")
        self.assertGreater(univ_rep["count"], 0)

    def test_excel_export(self):
        """Excel .xlsx ixracının düzgün binary məlumat yaratmasını yoxlayır."""
        xlsx_bytes = export.export_report_to_xlsx(self.conn, "Sales")
        self.assertTrue(len(xlsx_bytes) > 500)
        self.assertTrue(xlsx_bytes.startswith(b"PK"))  # ZIP format


if __name__ == "__main__":
    unittest.main()
