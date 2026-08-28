import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# -*- coding: utf-8 -*-
"""AGA REST API İnteqrasiya Testləri (çoxşirkətli rejimdə)."""

import json
import threading
import tempfile
import unittest
import urllib.request
from muhasibpro import db, demo, server, storage


class TestAGAAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="aga_test_")
        cls.store = storage.CompanyStore(cls.tmpdir)
        cls.company = cls.store.create("Test Şirkəti")
        cls.company_id = cls.company["id"]
        cls.conn = cls.store.get_conn(cls.company_id)
        demo.seed_demo_data(cls.conn)

        cls.httpd = server.ReusableTCPServer(("127.0.0.1", 0), server.JetRequestHandler)
        cls.httpd.store = cls.store
        cls.httpd.db_conn = None
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"

        cls.server_thread = threading.Thread(target=cls.httpd.serve_forever)
        cls.server_thread.daemon = True
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.conn.close()

    def _get(self, path):
        req = urllib.request.Request(f"{self.base_url}{path}")
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.read(), resp.headers

    def _post_json(self, path, data):
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.read()

    def test_login(self):
        status, body, _ = self._get("/api/companies")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(len(data["companies"]) >= 1)

        # düzgün giriş
        req = urllib.request.Request(
            f"{self.base_url}/api/login",
            data=json.dumps({"username": "admin", "password": "0103100929settar"}).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(json.loads(resp.read().decode("utf-8"))["success"], True)

    def test_dashboard_api(self):
        status, body, _ = self._get(f"/api/dashboard?company={self.company_id}")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["success"])
        self.assertIn("metrics", data["data"])

    def test_metadata_api(self):
        status, body, _ = self._get(f"/api/metadata?company={self.company_id}")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["data"]["configuration"]["name"], "JetTr")

    def test_catalogs_api(self):
        status, body, _ = self._get(f"/api/catalogs/Products?company={self.company_id}")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(len(data["items"]) > 0)

    def test_documents_and_posting_api(self):
        status, body, _ = self._get(f"/api/documents/SalesInvoice?company={self.company_id}")
        self.assertEqual(status, 200)
        docs = json.loads(body.decode("utf-8"))["documents"]
        self.assertTrue(len(docs) > 0)

        first_id = docs[0]["id"]
        r_status, r_body, _ = self._get(f"/api/documents/SalesInvoice/{first_id}/records?company={self.company_id}")
        self.assertEqual(r_status, 200)
        recs = json.loads(r_body.decode("utf-8"))["records"]
        self.assertIn("Sales", recs)

        p_status, p_body, _ = self._get(f"/api/documents/SalesInvoice/{first_id}/print?company={self.company_id}")
        self.assertEqual(p_status, 200)
        self.assertIn(b"SATIS", p_body)

    def test_reports_and_export_api(self):
        status, body, _ = self._get(f"/api/reports/Sales?company={self.company_id}")
        self.assertEqual(status, 200)
        rep = json.loads(body.decode("utf-8"))["report"]
        self.assertIn("items", rep)

        e_status, e_body, headers = self._get(f"/api/reports/Sales/export?format=xlsx&company={self.company_id}")
        self.assertEqual(e_status, 200)
        self.assertTrue(e_body.startswith(b"PK"))

    def test_accounting_api(self):
        status, body, _ = self._get(f"/api/accounting/balance-sheet?company={self.company_id}")
        self.assertEqual(status, 200)
        rep = json.loads(body.decode("utf-8"))["report"]
        self.assertIn("total_assets", rep)

    def test_company_isolation(self):
        # İkinci şirkət yarat və onun boş olduğunu yoxla
        comp2 = self.store.create("İkinci Şirkət")
        status, body, _ = self._get(f"/api/catalogs/Products?company={comp2['id']}")
        self.assertEqual(status, 200)
        items = json.loads(body.decode("utf-8"))["items"]
        self.assertEqual(len(items), 0)  # təmiz, qarışmır


if __name__ == "__main__":
    unittest.main()
