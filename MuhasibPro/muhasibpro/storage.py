# -*- coding: utf-8 -*-
"""AGA — Çoxşirkətli verilənlər bazası idarəetməsi.

Hər şirkət ayrıca SQLite faylında saxlanılır (məlumatlar qarışmır).
Struktur:
    <data_dir>/companies.json          — şirkətlərin siyahısı
    <data_dir>/company_<id>.db         — hər şirkətin öz bazası
"""

import json
import os
from datetime import datetime

from . import db
from . import accounting
from . import demo


class CompanyStore:
    def __init__(self, data_dir):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.config_path = os.path.join(data_dir, "companies.json")
        self.companies = []
        self.conns = {}
        self._load()

    # --- konfiqurasiya ---
    def _load(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self.companies = json.load(f)
            except Exception:
                self.companies = []
        else:
            self.companies = []

    def _save(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.companies, f, ensure_ascii=False, indent=2)

    # --- API ---
    def list(self):
        return self.companies

    def get(self, company_id):
        try:
            cid = int(company_id)
        except (TypeError, ValueError):
            return None
        for c in self.companies:
            if c.get("id") == cid:
                return c
        return None

    def create(self, name):
        name = (name or "").strip()
        if not name:
            raise ValueError("Şirkət adı boş ola bilməz")
        if any(c.get("name", "").strip().lower() == name.lower() for c in self.companies):
            raise ValueError("Bu adda şirkət artıq mövcuddur")

        cid = max([c.get("id", 0) for c in self.companies], default=0) + 1
        db_file = f"company_{cid}.db"
        path = os.path.join(self.data_dir, db_file)

        conn = db.get_connection(path)
        try:
            db.init_db(conn)
            accounting.ensure_chart(conn)
            demo.seed_setup_data(conn)
        finally:
            conn.close()

        comp = {
            "id": cid,
            "name": name,
            "db": db_file,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.companies.append(comp)
        self._save()
        return comp

    def get_conn(self, company_id):
        """Şirkətin verilənlər bazası əlaqəsini qaytarır (açıq saxlanılır)."""
        try:
            cid = int(company_id)
        except (TypeError, ValueError):
            return None
        if cid in self.conns:
            return self.conns[cid]
        comp = self.get(cid)
        if not comp:
            return None
        path = os.path.join(self.data_dir, comp["db"])
        conn = db.get_connection(path)
        db.init_db(conn)
        accounting.ensure_chart(conn)
        self.conns[cid] = conn
        return conn
