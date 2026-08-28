import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# -*- coding: utf-8 -*-
"""1C:Jet REST API İnteqrasiya Testləri."""

import json
import threading
import unittest
import urllib.request
from muhasibpro import db, demo, server


class Test1CJetAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = db.get_connection(":memory:")
        db.init_db(cls.conn)
        demo.seed_demo_data(cls.conn)

        # HTTP Server test rejimində arxa fonda
        cls.httpd = server.ReusableTCPServer(("127.0.0.1", 0), server.JetRequestHandler)
        cls.httpd.db_conn = cls.conn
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

    def test_dashboard_api(self):
        status, body, _ = self._get("/api/dashboard")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["success"])
        self.assertIn("metrics", data["data"])

    def test_metadata_api(self):
        status, body, _ = self._get("/api/metadata")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(data["data"]["configuration"]["name"], "JetTr")

    def test_catalogs_api(self):
        status, body, _ = self._get("/api/catalogs/Products")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(len(data["items"]) > 0)

    def test_documents_and_posting_api(self):
        status, body, _ = self._get("/api/documents/SalesInvoice")
        self.assertEqual(status, 200)
        docs = json.loads(body.decode("utf-8"))["documents"]
        self.assertTrue(len(docs) > 0)

        first_id = docs[0]["id"]
        # Hərəkətlər (Records)
        r_status, r_body, _ = self._get(f"/api/documents/SalesInvoice/{first_id}/records")
        self.assertEqual(r_status, 200)
        recs = json.loads(r_body.decode("utf-8"))["records"]
        self.assertIn("Sales", recs)

        # Çap forması
        p_status, p_body, _ = self._get(f"/api/documents/SalesInvoice/{first_id}/print")
        self.assertEqual(p_status, 200)
        self.assertIn(b"SATIS", p_body)

    def test_reports_and_export_api(self):
        status, body, _ = self._get("/api/reports/Sales")
        self.assertEqual(status, 200)
        rep = json.loads(body.decode("utf-8"))["report"]
        self.assertIn("items", rep)

        # Excel export
        e_status, e_body, headers = self._get("/api/reports/Sales/export?format=xlsx")
        self.assertEqual(e_status, 200)
        self.assertTrue(e_body.startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()
