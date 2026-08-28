# -*- coding: utf-8 -*-
"""AGA HTTP Server və REST API.
KonfigürasyonaGöreRapor.txt konfiqurasiyasına uyğun tam veb server.
"""

import http.server
import json
import mimetypes
import os
import socketserver
import urllib.parse
import webbrowser

from . import db
from . import catalogs
from . import documents
from . import reports
from . import print_forms
from . import export
from . import importer
from . import demo
from . import core
from . import accounting
from . import storage

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")

# --- Giriş (login) məlumatları ---
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "0103100929settar"


class JetRequestHandler(http.server.BaseHTTPRequestHandler):
    """AGA REST API və Statik Fayllar İşləyicisi."""

    def log_message(self, format, *args):
        # Yalnız xətaları və ya xüsusi sorğuları konsola yaz
        pass

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, html_text, status=200):
        body = html_text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def _company_conn(self, q_params):
        """Sorğudakı `company` parametrinə görə şirkət bazasını qaytarır."""
        cid = q_params.get("company")
        if not cid:
            return None
        return self.server.store.get_conn(cid)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        q_params = {k: v[0] for k, v in query.items()}

        # Statik fayllar
        if path == "/" or path == "/index.html":
            self.serve_file(os.path.join(WEB_DIR, "index.html"), "text/html; charset=utf-8")
            return
        elif path.startswith("/styles.css") or path.startswith("/web/styles.css"):
            self.serve_file(os.path.join(WEB_DIR, "styles.css"), "text/css; charset=utf-8")
            return
        elif path.startswith("/app.js") or path.startswith("/web/app.js"):
            self.serve_file(os.path.join(WEB_DIR, "app.js"), "application/javascript; charset=utf-8")
            return
        elif path.startswith("/logo.png") or path.startswith("/web/logo.png"):
            self.serve_file(os.path.join(WEB_DIR, "logo.png"), "image/png")
            return

        # Şirkət tələb etməyən endpointlər
        if path == "/api/info":
            self.send_json({"success": True, "data": {
                "app": "AGA",
                "version": "2.0.0",
                "data_dir": self.server.store.data_dir,
            }})
            return
        if path == "/api/companies":
            self.send_json({"success": True, "companies": self.server.store.list()})
            return

        conn = self._company_conn(q_params)
        if conn is None:
            self.send_json({"success": False, "error": "Şirkət seçilməyib"}, 401)
            return

        # -------------------------------------------------------------
        # REST API
        # -------------------------------------------------------------
        try:
            if path == "/api/dashboard":
                data = reports.get_dashboard_data(conn)
                self.send_json({"success": True, "data": data})
                return

            elif path == "/api/metadata":
                meta = self.get_metadata()
                self.send_json({"success": True, "data": meta})
                return

            elif path.startswith("/api/catalogs/"):
                parts = path.strip("/").split("/")
                cat_name = parts[2]
                if len(parts) == 3:
                    items = catalogs.list_catalog(conn, cat_name, q_params)
                    self.send_json({"success": True, "items": items})
                elif len(parts) == 4:
                    item_id = int(parts[3])
                    item = catalogs.get_catalog_item(conn, cat_name, item_id)
                    if item:
                        self.send_json({"success": True, "item": item})
                    else:
                        self.send_json({"success": False, "error": "Element tapılmadı"}, 404)
                return

            elif path.startswith("/api/documents/"):
                parts = path.strip("/").split("/")
                doc_type = parts[2]
                if len(parts) == 3:
                    docs = documents.list_documents(conn, doc_type, q_params)
                    self.send_json({"success": True, "documents": docs})
                elif len(parts) == 4:
                    doc_id = int(parts[3])
                    doc = documents.get_document(conn, doc_type, doc_id)
                    if doc:
                        self.send_json({"success": True, "document": doc})
                    else:
                        self.send_json({"success": False, "error": "Sənəd tapılmadı"}, 404)
                elif len(parts) == 5 and parts[4] == "records":
                    doc_id = int(parts[3])
                    rec = core.get_document_records(conn, doc_type, doc_id)
                    self.send_json({"success": True, "records": rec})
                elif len(parts) == 5 and parts[4] == "print":
                    doc_id = int(parts[3])
                    html = print_forms.get_print_html(conn, doc_type, doc_id)
                    self.send_html(html)
                return

            elif path.startswith("/api/reports/"):
                parts = path.strip("/").split("/")
                rep_name = parts[2]
                if len(parts) == 4 and parts[3] == "export":
                    fmt = q_params.get("format", "xlsx")
                    if fmt == "xlsx":
                        content = export.export_report_to_xlsx(conn, rep_name, q_params)
                        self.send_response(200)
                        self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                        self.send_header("Content-Disposition", f"attachment; filename={rep_name}.xlsx")
                        self.send_header("Content-Length", str(len(content)))
                        self.end_headers()
                        self.wfile.write(content)
                    else:
                        csv_text = export.export_report_to_csv(conn, rep_name, q_params)
                        body = csv_text.encode("utf-8-sig")
                        self.send_response(200)
                        self.send_header("Content-Type", "text/csv; charset=utf-8")
                        self.send_header("Content-Disposition", f"attachment; filename={rep_name}.csv")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    return
                else:
                    rep_func_map = {
                        "Sales": reports.get_sales_report,
                        "Purchases": reports.get_purchases_report,
                        "ProfitOnSales": reports.get_profit_on_sales_report,
                        "CustomerBalance": reports.get_customer_balance_report,
                        "SupplierBalance": reports.get_supplier_balance_report,
                        "StockStatement": reports.get_stock_statement_report,
                        "AvailableStock": reports.get_available_stock_report,
                        "CashStatement": reports.get_cash_statement_report,
                        "PriceList": reports.get_price_list_report,
                    }
                    fn = rep_func_map.get(rep_name)
                    if fn:
                        res = fn(conn, q_params)
                        self.send_json({"success": True, "report": res})
                    else:
                        self.send_json({"success": False, "error": f"Naməlum hesabat: {rep_name}"}, 404)
                return

            elif path == "/api/prices/get":
                pt_id = int(q_params.get("price_type_id", 1))
                pr_id = int(q_params.get("product_id", 0))
                prc = core.get_product_price(conn, pt_id, pr_id)
                self.send_json({"success": True, "price": prc})
                return

            elif path.startswith("/api/accounting/"):
                self._handle_accounting_get(path, q_params)
                return

        except Exception as ex:
            self.send_json({"success": False, "error": str(ex)}, 500)
            return

        self.send_json({"success": False, "error": "Endpoint tapılmadı"}, 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        q_params = {k: v[0] for k, v in query.items()}
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length > 0 else b"{}"

        try:
            payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except Exception:
            payload = {}

        # Şirkət tələb etməyən endpointlər
        if path == "/api/login":
            username = (payload.get("username") or "").strip()
            password = payload.get("password") or ""
            if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
                self.send_json({"success": True, "token": "ok", "username": username})
            else:
                self.send_json({"success": False, "error": "İstifadəçi adı və ya şifrə yanlışdır"}, 401)
            return

        if path == "/api/companies":
            name = payload.get("name", "")
            try:
                comp = self.server.store.create(name)
                self.send_json({"success": True, "company": comp})
            except Exception as ex:
                self.send_json({"success": False, "error": str(ex)}, 400)
            return

        conn = self._company_conn(q_params)
        if conn is None:
            self.send_json({"success": False, "error": "Şirkət seçilməyib"}, 401)
            return

        try:
            if path == "/api/demo/seed":
                demo.seed_demo_data(conn)
                self.send_json({"success": True, "message": "Nümunə məlumatlar uğurla yükləndi!"})
                return

            elif path.startswith("/api/catalogs/"):
                parts = path.strip("/").split("/")
                cat_name = parts[2]
                item = catalogs.save_catalog_item(conn, cat_name, payload)
                self.send_json({"success": True, "item": item})
                return

            elif path.startswith("/api/documents/"):
                parts = path.strip("/").split("/")
                doc_type = parts[2]
                if len(parts) == 3:
                    auto_post = bool(payload.pop("auto_post", False))
                    saved_doc = documents.save_document(conn, doc_type, payload, auto_post=auto_post)
                    self.send_json({"success": True, "document": saved_doc})
                    return
                elif len(parts) == 5 and parts[4] == "post":
                    doc_id = int(parts[3])
                    core.post_document(conn, doc_type, doc_id)
                    doc = documents.get_document(conn, doc_type, doc_id)
                    self.send_json({"success": True, "document": doc, "message": "Sənəd təsdiqləndi!"})
                    return
                elif len(parts) == 5 and parts[4] == "unpost":
                    doc_id = int(parts[3])
                    core.unpost_document(conn, doc_type, doc_id)
                    doc = documents.get_document(conn, doc_type, doc_id)
                    self.send_json({"success": True, "document": doc, "message": "Təsdiq ləğv edildi!"})
                    return

            elif path.startswith("/api/import/"):
                parts = path.strip("/").split("/")
                imp_type = parts[2]
                csv_text = payload.get("text", "")
                if imp_type == "products":
                    res = importer.import_products_csv(conn, csv_text)
                    self.send_json({"success": True, "result": res})
                elif imp_type == "counterparties":
                    role = payload.get("role", "Customer")
                    res = importer.import_counterparties_csv(conn, csv_text, default_role=role)
                    self.send_json({"success": True, "result": res})
                return

            elif path == "/api/reports/universal":
                tbl = payload.get("table", "accumreg_sales")
                filt = payload.get("filters", {})
                res = reports.get_universal_report(conn, tbl, filt)
                self.send_json({"success": True, "report": res})
                return

            elif path == "/api/accounting/journal":
                accounting.save_manual_journal(conn, payload)
                self.send_json({"success": True, "message": "Yevmiyyə qeydi saxlanıldı"})
                return

        except Exception as ex:
            self.send_json({"success": False, "error": str(ex)}, 500)
            return

        self.send_json({"success": False, "error": "Endpoint tapılmadı"}, 404)

    def _handle_accounting_get(self, path, q_params):
        """Mühasibat hesabatları üçün GET sorğuları."""
        conn = self._company_conn(q_params)
        if conn is None:
            self.send_json({"success": False, "error": "Şirkət seçilməyib"}, 401)
            return
        date_from = q_params.get("date_from", "")
        date_to = q_params.get("date_to", "")

        if path == "/api/accounting/chart":
            self.send_json({"success": True, "accounts": accounting.get_accounts(conn)})
        elif path == "/api/accounting/trial-balance":
            self.send_json({"success": True, "report": accounting.get_trial_balance(conn, date_from, date_to)})
        elif path == "/api/accounting/ledger":
            acc = q_params.get("account", "")
            self.send_json({"success": True, "report": accounting.get_general_ledger(conn, acc, date_from, date_to)})
        elif path == "/api/accounting/balance-sheet":
            self.send_json({"success": True, "report": accounting.get_balance_sheet(conn, date_to)})
        elif path == "/api/accounting/income-statement":
            self.send_json({"success": True, "report": accounting.get_income_statement(conn, date_from, date_to)})
        elif path == "/api/accounting/journal":
            self.send_json({"success": True, "items": accounting.get_journal(conn, date_from, date_to)})
        else:
            self.send_json({"success": False, "error": "Endpoint tapılmadı"}, 404)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        q_params = {k: v[0] for k, v in query.items()}
        conn = self._company_conn(q_params)
        if conn is None:
            self.send_json({"success": False, "error": "Şirkət seçilməyib"}, 401)
            return

        try:
            if path.startswith("/api/catalogs/"):
                parts = path.strip("/").split("/")
                cat_name = parts[2]
                item_id = int(parts[3])
                catalogs.delete_catalog_item(conn, cat_name, item_id)
                self.send_json({"success": True, "message": "Element silindi"})
                return

            elif path.startswith("/api/documents/"):
                parts = path.strip("/").split("/")
                doc_type = parts[2]
                doc_id = int(parts[3])
                documents.delete_document(conn, doc_type, doc_id)
                self.send_json({"success": True, "message": "Sənəd silindi"})
                return
        except Exception as ex:
            self.send_json({"success": False, "error": str(ex)}, 500)
            return

        self.send_json({"success": False, "error": "Endpoint tapılmadı"}, 404)

    def serve_file(self, filepath, content_type):
        if not os.path.exists(filepath):
            self.send_response(404)
            self.end_headers()
            return
        with open(filepath, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def get_metadata(self):
        """KonfigürasyonaGöreRapor.txt metadatasının JSON icmalı."""
        return {
            "configuration": {
                "name": "JetTr",
                "synonym": "AGA (Türkçe / Azərbaycanca)",
                "vendor": "1Ci (1C International)",
                "version": "1.0.3.1",
            },
            "subsystems": [
                {
                    "name": "Dashboard",
                    "title": "İcmal (Dashboard)",
                    "icon": "📊",
                },
                {
                    "name": "Sales",
                    "title": "Satış (Sales)",
                    "icon": "💼",
                    "documents": ["SalesInvoice"],
                    "catalogs": ["Counterparties", "Products", "Units", "PriceTypes"],
                    "reports": ["Sales", "ProfitOnSales", "CustomerBalance", "PriceList"],
                },
                {
                    "name": "Purchases",
                    "title": "Alış (Purchases)",
                    "icon": "🛒",
                    "documents": ["SupplierInvoice"],
                    "catalogs": ["Counterparties", "Products", "Units"],
                    "reports": ["Purchases", "SupplierBalance", "PriceList"],
                },
                {
                    "name": "Warehouses",
                    "title": "Anbar (Warehouses)",
                    "icon": "📦",
                    "documents": ["InventoryIncrease", "InventoryTransfer", "InventoryWriteOff"],
                    "catalogs": ["Warehouses", "Products", "Units"],
                    "reports": ["StockStatement", "AvailableStock"],
                },
                {
                    "name": "CashManagement",
                    "title": "Kassa və Bank (Cash Management)",
                    "icon": "💵",
                    "documents": ["CashReceipt", "CashVoucher", "BankReceipt", "BankPayment"],
                    "catalogs": ["CashAccounts", "BankAccounts", "Currencies"],
                    "reports": ["CashStatement"],
                },
                {
                    "name": "Company",
                    "title": "Şirkət (Company)",
                    "icon": "🏢",
                    "catalogs": ["Companies", "Currencies", "VATRates", "TaxExemptionReasons", "VATWithholdingCodes", "VATWithholdingRates"],
                },
                {
                    "name": "Reports",
                    "title": "Hesabatlar (Reports)",
                    "icon": "📈",
                    "reports": ["Sales", "Purchases", "ProfitOnSales", "CustomerBalance", "SupplierBalance", "StockStatement", "AvailableStock", "CashStatement", "PriceList", "UniversalReport"],
                },
                {
                    "name": "Administration",
                    "title": "İnzibatçılıq (Administration)",
                    "icon": "⚙️",
                    "documents": ["PricesSetupAuxiliary"],
                    "catalogs": ["Users"],
                },
            ],
            "accumulation_registers": [
                {"name": "CashBalance", "type": "Balance", "synonym": "Kassa və Bank Qalıqları"},
                {"name": "CustomerBalance", "type": "Balance", "synonym": "Müştəri Borcları"},
                {"name": "SupplierBalance", "type": "Balance", "synonym": "Təchizatçı Borcları"},
                {"name": "InventoryInWarehouses", "type": "Balance", "synonym": "Anbar Qalıqları (Miqdar)"},
                {"name": "InventoryCost", "type": "Balance", "synonym": "Anbar Maya Dəyəri"},
                {"name": "Sales", "type": "Turnovers", "synonym": "Satış Dövriyyəsi"},
                {"name": "Purchases", "type": "Turnovers", "synonym": "Alış Dövriyyəsi"},
            ],
        }


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def serve(db_path, port=8765, host="0.0.0.0", open_browser=False):
    """Serveri işə salır.

    db_path artıq birbaşa baza faylı deyil, verilənlər QOVLUĞUDUR.
    Hər şirkət bu qovluqda ayrıca .db faylında saxlanılır.
    """
    # data qovluğu kimi istifadə olunur
    data_dir = db_path
    if data_dir.endswith(".db"):
        data_dir = os.path.dirname(data_dir) or data_dir
    os.makedirs(data_dir, exist_ok=True)

    store = storage.CompanyStore(data_dir)

    server = ReusableTCPServer((host, port), JetRequestHandler)
    server.store = store
    server.db_conn = None  # hər sorğuda şirkət bazası açılır

    url = f"http://{'127.0.0.1' if host == '0.0.0.0' else host}:{port}/"
    print(f"[*] AGA Veb Server işə düşdü: {url}")
    print(f"[*] Verilənlər qovluğu: {data_dir}")

    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Server dayandırıldı.")
    finally:
        server.server_close()
