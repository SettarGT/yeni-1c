# -*- coding: utf-8 -*-
"""Verilənlər bazası qatı (SQLite). Bütün məbləğlər QƏPİK ilə (integer) saxlanılır -
bu, mühasibat dəqiqliyini təmin edir (float xətası olmur)."""

import json
import os
import sqlite3
import threading
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from . import chart

CENT = 100
_local = threading.local()

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS accounts(
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    parent_code TEXT,
    type TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'balance',
    section TEXT,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS organizations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    full_name TEXT DEFAULT '',
    tin TEXT DEFAULT '',
    address TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    email TEXT DEFAULT '',
    director TEXT DEFAULT '',
    accountant TEXT DEFAULT '',
    bank_name TEXT DEFAULT '',
    iban TEXT DEFAULT '',
    vat_payer INTEGER NOT NULL DEFAULT 1,
    tax_regime TEXT NOT NULL DEFAULT 'vat',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS counterparties(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    tin TEXT DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'both',
    address TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    email TEXT DEFAULT '',
    contact TEXT DEFAULT '',
    bank_name TEXT DEFAULT '',
    iban TEXT DEFAULT '',
    contract TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS employees(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    fin TEXT DEFAULT '',
    tin TEXT DEFAULT '',
    position TEXT DEFAULT '',
    department TEXT DEFAULT '',
    hire_date TEXT DEFAULT '',
    fire_date TEXT DEFAULT '',
    salary_minor INTEGER NOT NULL DEFAULT 0,
    work_type TEXT NOT NULL DEFAULT 'main',
    sector TEXT NOT NULL DEFAULT 'private_non_oil',
    deduction_minor INTEGER NOT NULL DEFAULT 0,
    bank_card TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'əd',
    kind TEXT NOT NULL DEFAULT 'goods',
    price_minor INTEGER NOT NULL DEFAULT 0,
    cost_minor INTEGER NOT NULL DEFAULT 0,
    vat_rate REAL NOT NULL DEFAULT 0.18,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS warehouses(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    address TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS bank_accounts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    iban TEXT DEFAULT '',
    bank_name TEXT DEFAULT '',
    currency TEXT NOT NULL DEFAULT 'AZN',
    account_code TEXT NOT NULL DEFAULT '51',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS cash_desks(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    account_code TEXT NOT NULL DEFAULT '50.1',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS fixed_assets(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    inv_no TEXT DEFAULT '',
    group_code TEXT DEFAULT '01.4',
    depr_account TEXT DEFAULT '02',
    expense_account TEXT DEFAULT '26',
    cost_minor INTEGER NOT NULL DEFAULT 0,
    useful_months INTEGER NOT NULL DEFAULT 60,
    depr_method TEXT NOT NULL DEFAULT 'linear',
    start_date TEXT DEFAULT '',
    monthly_minor INTEGER NOT NULL DEFAULT 0,
    accumulated_minor INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS documents(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_type TEXT NOT NULL,
    number TEXT NOT NULL,
    doc_date TEXT NOT NULL,
    org_id INTEGER,
    party_id INTEGER,
    comment TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft',
    total_minor INTEGER NOT NULL DEFAULT 0,
    data TEXT DEFAULT '{}',
    created_at TEXT, updated_at TEXT, posted_at TEXT
);

CREATE TABLE IF NOT EXISTS doc_lines(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    line_no INTEGER NOT NULL DEFAULT 0,
    dt TEXT NOT NULL,
    ct TEXT NOT NULL,
    amount INTEGER NOT NULL,
    dt_party INTEGER, ct_party INTEGER,
    dt_item INTEGER, ct_item INTEGER,
    dt_emp INTEGER, ct_emp INTEGER,
    dt_bank INTEGER, ct_bank INTEGER,
    dt_cash INTEGER, ct_cash INTEGER,
    dt_wh INTEGER, ct_wh INTEGER,
    dt_fa INTEGER, ct_fa INTEGER,
    dt_org INTEGER, ct_org INTEGER,
    tag TEXT DEFAULT '',
    note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS opening_balances(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER,
    account TEXT NOT NULL,
    dt INTEGER NOT NULL DEFAULT 0,
    ct INTEGER NOT NULL DEFAULT 0,
    party INTEGER, item INTEGER, emp INTEGER,
    bank INTEGER, cash INTEGER, wh INTEGER, fa INTEGER,
    note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS seq(
    doc_type TEXT NOT NULL,
    year INTEGER NOT NULL,
    next_no INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(doc_type, year)
);

CREATE INDEX IF NOT EXISTS ix_lines_tag ON doc_lines(tag);
CREATE INDEX IF NOT EXISTS ix_lines_dt ON doc_lines(dt);
CREATE INDEX IF NOT EXISTS ix_lines_ct ON doc_lines(ct);
CREATE INDEX IF NOT EXISTS ix_lines_doc ON doc_lines(document_id);
CREATE INDEX IF NOT EXISTS ix_docs_type ON documents(doc_type, doc_date);
CREATE INDEX IF NOT EXISTS ix_docs_status ON documents(status);
"""


# ----------------------- Pul köməkçiləri -----------------------

def to_minor(value) -> int:
    """Məbləği qəpiyə çevirir (ROUND_HALF_UP)."""
    if value is None or value == "":
        return 0
    if isinstance(value, int) and not isinstance(value, bool):
        return value * CENT
    d = Decimal(str(value).replace(",", ".").replace(" ", ""))
    return int((d * CENT).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def to_major(minor: int) -> float:
    return round((minor or 0) / CENT, 2)


def fmt(minor: int) -> str:
    """1 234 567.89 formatında məbləğ."""
    neg = (minor or 0) < 0
    v = abs(minor or 0)
    s = "{:,}.{:02d}".format(v // CENT, v % CENT).replace(",", " ")
    return ("-" if neg else "") + s


def round2(value) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ----------------------- Bağlantı -----------------------

def connect(path: str) -> sqlite3.Connection:
    new = not os.path.exists(path)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if new:
        init_db(conn)
    else:
        _ensure_schema(conn)
    return conn


def _ensure_schema(conn):
    conn.executescript(SCHEMA)
    conn.commit()


def init_db(conn):
    conn.executescript(SCHEMA)
    # Hesablar planı
    for code, name, typ, kind, section in chart.CHART:
        parent = code.rsplit(".", 1)[0] if "." in code else None
        conn.execute(
            "INSERT OR IGNORE INTO accounts(code,name,parent_code,type,kind,section) VALUES(?,?,?,?,?,?)",
            (code, name, parent, typ, kind, section),
        )
    # Parametrlər
    for k, v in chart.DEFAULT_SETTINGS.items():
        conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, str(v)))
    # Defolt təşkilat / anbar / kassa / bank hesabı
    conn.execute(
        "INSERT OR IGNORE INTO organizations(code,name,full_name,vat_payer,tax_regime) "
        "VALUES('1','Əsas müəssisə','Əsas müəssisə',1,'vat')"
    )
    conn.execute("INSERT OR IGNORE INTO warehouses(code,name) VALUES('1','Əsas anbar')")
    conn.execute("INSERT OR IGNORE INTO cash_desks(code,name,account_code) VALUES('1','Əsas kassa','50.1')")
    conn.execute(
        "INSERT OR IGNORE INTO bank_accounts(code,name,currency,account_code) "
        "VALUES('1','Əsas bank hesabı','AZN','51')"
    )
    conn.execute("INSERT OR IGNORE INTO meta(key,value) VALUES('schema_version','1')")
    conn.commit()


# ----------------------- Parametrlər -----------------------

def get_settings(conn) -> dict:
    rows = conn.execute("SELECT key,value FROM settings").fetchall()
    out = dict(chart.DEFAULT_SETTINGS)
    for r in rows:
        out[r["key"]] = r["value"]
    return out


def set_setting(conn, key, value):
    conn.execute(
        "INSERT INTO settings(key,value) VALUES(?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )
    conn.commit()


def setting(conn, key, default=None):
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else chart.DEFAULT_SETTINGS.get(key, default)


def setting_f(conn, key, default=0.0) -> float:
    try:
        return float(setting(conn, key, default))
    except (TypeError, ValueError):
        return float(default)


# ----------------------- Nömrələmə -----------------------

def next_number(conn, doc_type: str, date_str: str) -> str:
    year = (date_str or datetime.now().strftime("%Y-%m-%d"))[:4]
    try:
        year = int(year)
    except ValueError:
        year = datetime.now().year
    row = conn.execute(
        "SELECT next_no FROM seq WHERE doc_type=? AND year=?", (doc_type, year)
    ).fetchone()
    n = (row["next_no"] if row else 0) + 1
    conn.execute(
        "INSERT INTO seq(doc_type,year,next_no) VALUES(?,?,?) "
        "ON CONFLICT(doc_type,year) DO UPDATE SET next_no=excluded.next_no",
        (doc_type, year, n),
    )
    conn.commit()
    return str(n)


# ----------------------- Kod generasiyası -----------------------

def next_code(conn, table: str, prefix: str = "") -> str:
    """Cədvəl üzrə növbəti kod (məs. prefix='EV' -> EV1, EV2, ...)."""
    import re as _re
    mx = 0
    for r in conn.execute("SELECT code FROM %s" % table).fetchall():
        digits = _re.sub(r"\D", "", r["code"] or "")
        if digits:
            try:
                mx = max(mx, int(digits))
            except ValueError:
                pass
    return "%s%d" % (prefix, mx + 1)


def row_to_dict(row):
    return {k: row[k] for k in row.keys()} if row is not None else None


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
