# -*- coding: utf-8 -*-
"""1C:Jet SQLite Verilənlər Bazası Təbəqəsi.
KonfigürasyonaGöreRapor.txt konfiqurasiyasına tam uyğunlaşdırılmışdır.
"""

import json
import os
import sqlite3
from contextlib import contextmanager

SCHEMA_VERSION = 2

DDL = """
-- ====================================================================
-- SORAQÇALAR (CATALOGS)
-- ====================================================================

CREATE TABLE IF NOT EXISTS cat_companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    legal_name TEXT,
    tin TEXT,
    presentation_currency_id INTEGER,
    is_individual INTEGER DEFAULT 0,
    registration_number TEXT,
    registration_country TEXT,
    registration_date TEXT,
    mersis_number TEXT,
    tax_office TEXT,
    address TEXT,
    phone TEXT,
    email TEXT,
    is_deleted INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cat_currencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    description_full TEXT,
    rate REAL DEFAULT 1.0,
    repetition INTEGER DEFAULT 1,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_price_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    address TEXT,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_vat_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    rate REAL NOT NULL DEFAULT 0.0,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_tax_exemption_reasons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    description_full TEXT,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_vat_withholding_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    rate REAL DEFAULT 0.0,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_vat_withholding_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    rate_numerator REAL DEFAULT 0.0,
    rate_denominator REAL DEFAULT 100.0,
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_bank_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT NOT NULL,
    account_number TEXT,
    iban TEXT,
    bank TEXT,
    swift TEXT,
    currency_id INTEGER,
    company_id INTEGER,
    is_deleted INTEGER DEFAULT 0,
    FOREIGN KEY (currency_id) REFERENCES cat_currencies(id)
);

CREATE TABLE IF NOT EXISTS cat_cash_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT NOT NULL,
    currency_id INTEGER,
    company_id INTEGER,
    is_deleted INTEGER DEFAULT 0,
    FOREIGN KEY (currency_id) REFERENCES cat_currencies(id)
);

CREATE TABLE IF NOT EXISTS cat_counterparties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    customer INTEGER DEFAULT 1,
    supplier INTEGER DEFAULT 0,
    legal_name TEXT,
    tin TEXT,
    price_type_id INTEGER,
    is_individual INTEGER DEFAULT 0,
    tax_office TEXT,
    edocument_scenario TEXT DEFAULT 'TEMELFATURA',
    address TEXT,
    phone TEXT,
    email TEXT,
    is_deleted INTEGER DEFAULT 0,
    FOREIGN KEY (price_type_id) REFERENCES cat_price_types(id)
);

CREATE TABLE IF NOT EXISTS cat_products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    detailed_description TEXT,
    product_type TEXT DEFAULT 'Inventory',  -- 'Inventory' və ya 'Service'
    unit_id INTEGER,
    vat_rate_id INTEGER,
    vat_withholding_code_id INTEGER,
    vat_withholding_rate_id INTEGER,
    is_deleted INTEGER DEFAULT 0,
    FOREIGN KEY (unit_id) REFERENCES cat_units(id),
    FOREIGN KEY (vat_rate_id) REFERENCES cat_vat_rates(id)
);

CREATE TABLE IF NOT EXISTS cat_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    full_name TEXT,
    email TEXT,
    role TEXT DEFAULT 'SystemAdministrator',
    is_deleted INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cat_access_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    is_deleted INTEGER DEFAULT 0
);

-- ====================================================================
-- MƏLUMAT REGİSTRLƏRİ (INFORMATION REGISTERS)
-- ====================================================================

CREATE TABLE IF NOT EXISTS inforeg_prices (
    price_type_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    price REAL NOT NULL DEFAULT 0.0,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (price_type_id, product_id),
    FOREIGN KEY (price_type_id) REFERENCES cat_price_types(id),
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);

CREATE TABLE IF NOT EXISTS inforeg_exchange_rates (
    currency_id INTEGER NOT NULL,
    rate REAL NOT NULL DEFAULT 1.0,
    repetition INTEGER NOT NULL DEFAULT 1,
    rate_date TEXT NOT NULL,
    PRIMARY KEY (currency_id, rate_date),
    FOREIGN KEY (currency_id) REFERENCES cat_currencies(id)
);

CREATE TABLE IF NOT EXISTS inforeg_taxpayer_list (
    tin TEXT NOT NULL,
    edocument_type TEXT NOT NULL,
    identifier TEXT NOT NULL,
    description TEXT,
    PRIMARY KEY (tin, edocument_type)
);

-- ====================================================================
-- TOPLAMA REGİSTRLƏRİ (ACCUMULATION REGISTERS - 7 ƏDƏD)
-- ====================================================================

-- 1. CashBalance (Kassa və Bank Qalıqları - Balance)
CREATE TABLE IF NOT EXISTS accumreg_cash_balance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    record_type INTEGER NOT NULL, -- +1 = Receipt (Giriş), -1 = Expense (Çıxış)
    bank_cash_account_id INTEGER NOT NULL,
    cash_type TEXT NOT NULL,       -- 'Cash' və ya 'NonCash'
    amount_cur REAL NOT NULL DEFAULT 0.0
);
CREATE INDEX IF NOT EXISTS idx_accumreg_cash_bal ON accumreg_cash_balance(bank_cash_account_id, cash_type, period);
CREATE INDEX IF NOT EXISTS idx_accumreg_cash_rec ON accumreg_cash_balance(recorder_type, recorder_id);

-- 2. CustomerBalance (Müştəri Borcları və Avansları - Balance)
CREATE TABLE IF NOT EXISTS accumreg_customer_balance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    record_type INTEGER NOT NULL, -- +1 = Receipt, -1 = Expense
    liability_type TEXT NOT NULL,  -- 'Liability' (Borc) və ya 'Advance' (Avans)
    counterparty_id INTEGER NOT NULL,
    document_id INTEGER,
    document_presentation TEXT,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (counterparty_id) REFERENCES cat_counterparties(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_cust_bal ON accumreg_customer_balance(counterparty_id, liability_type, period);
CREATE INDEX IF NOT EXISTS idx_accumreg_cust_rec ON accumreg_customer_balance(recorder_type, recorder_id);

-- 3. SupplierBalance (Təchizatçı Borcları və Avansları - Balance)
CREATE TABLE IF NOT EXISTS accumreg_supplier_balance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    record_type INTEGER NOT NULL, -- +1 = Receipt, -1 = Expense
    liability_type TEXT NOT NULL,  -- 'Liability' və ya 'Advance'
    counterparty_id INTEGER NOT NULL,
    document_id INTEGER,
    document_presentation TEXT,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (counterparty_id) REFERENCES cat_counterparties(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_supp_bal ON accumreg_supplier_balance(counterparty_id, liability_type, period);
CREATE INDEX IF NOT EXISTS idx_accumreg_supp_rec ON accumreg_supplier_balance(recorder_type, recorder_id);

-- 4. InventoryInWarehouses (Anbar Qalıqları - Miqdar - Balance)
CREATE TABLE IF NOT EXISTS accumreg_inventory_in_warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    record_type INTEGER NOT NULL, -- +1 = Receipt, -1 = Expense
    product_id INTEGER NOT NULL,
    warehouse_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (product_id) REFERENCES cat_products(id),
    FOREIGN KEY (warehouse_id) REFERENCES cat_warehouses(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_inv_wh ON accumreg_inventory_in_warehouses(warehouse_id, product_id, period);
CREATE INDEX IF NOT EXISTS idx_accumreg_inv_rec ON accumreg_inventory_in_warehouses(recorder_type, recorder_id);

-- 5. InventoryCost (Anbar Maya Dəyəri - Miqdar və Məbləğ - Balance)
CREATE TABLE IF NOT EXISTS accumreg_inventory_cost (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    record_type INTEGER NOT NULL, -- +1 = Receipt, -1 = Expense
    product_id INTEGER NOT NULL,
    warehouse_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (product_id) REFERENCES cat_products(id),
    FOREIGN KEY (warehouse_id) REFERENCES cat_warehouses(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_cost_wh ON accumreg_inventory_cost(warehouse_id, product_id, period);
CREATE INDEX IF NOT EXISTS idx_accumreg_cost_rec ON accumreg_inventory_cost(recorder_type, recorder_id);

-- 6. Sales (Satışlar - Turnovers)
CREATE TABLE IF NOT EXISTS accumreg_sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    counterparty_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    sales_document_id INTEGER NOT NULL,
    sales_document_presentation TEXT,
    quantity REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    vat_amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (counterparty_id) REFERENCES cat_counterparties(id),
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_sales_per ON accumreg_sales(period, counterparty_id, product_id);
CREATE INDEX IF NOT EXISTS idx_accumreg_sales_rec ON accumreg_sales(recorder_type, recorder_id);

-- 7. Purchases (Alışlar - Turnovers)
CREATE TABLE IF NOT EXISTS accumreg_purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorder_type TEXT NOT NULL,
    recorder_id INTEGER NOT NULL,
    recorder_number TEXT,
    period TEXT NOT NULL,
    line_number INTEGER DEFAULT 1,
    counterparty_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    purchase_document_id INTEGER NOT NULL,
    purchase_document_presentation TEXT,
    quantity REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    vat_amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (counterparty_id) REFERENCES cat_counterparties(id),
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);
CREATE INDEX IF NOT EXISTS idx_accumreg_purch_per ON accumreg_purchases(period, counterparty_id, product_id);
CREATE INDEX IF NOT EXISTS idx_accumreg_purch_rec ON accumreg_purchases(recorder_type, recorder_id);

-- ====================================================================
-- SƏNƏDLƏR (DOCUMENTS)
-- ====================================================================

-- 1. SalesInvoice (Satış qaiməsi)
CREATE TABLE IF NOT EXISTS doc_sales_invoice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    customer_id INTEGER NOT NULL,
    warehouse_id INTEGER NOT NULL,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    price_type_id INTEGER,
    comment TEXT,
    author_id INTEGER,
    total REAL DEFAULT 0.0,
    bank_account_id INTEGER,
    exempt_from_vat INTEGER DEFAULT 0,
    vat_withholding INTEGER DEFAULT 0,
    use_tax_exemption_reason INTEGER DEFAULT 0,
    is_einvoice INTEGER DEFAULT 0,
    edocument_scenario TEXT DEFAULT 'TEMELFATURA',
    identifier TEXT,
    edocument_delivery_type TEXT DEFAULT 'ELEKTRONIK',
    edocument_number TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_sales_invoice_inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 1.0,
    price REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    vat_rate_id INTEGER,
    vat_amount REAL DEFAULT 0.0,
    total REAL NOT NULL DEFAULT 0.0,
    vat_withholding_rate_id INTEGER,
    vat_withholding_amount REAL DEFAULT 0.0,
    vat_withholding_code_id INTEGER,
    tax_exemption_reason_id INTEGER,
    vat_total REAL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_sales_invoice(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);
CREATE TABLE IF NOT EXISTS doc_sales_invoice_advance_clearing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    advance_doc_id INTEGER,
    advance_doc_type TEXT,
    amount REAL NOT NULL DEFAULT 0.0,
    amount_cur REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_sales_invoice(id) ON DELETE CASCADE
);

-- 2. SupplierInvoice (Alış qaiməsi)
CREATE TABLE IF NOT EXISTS doc_supplier_invoice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    supplier_id INTEGER NOT NULL,
    warehouse_id INTEGER NOT NULL,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    comment TEXT,
    author_id INTEGER,
    total REAL DEFAULT 0.0,
    exempt_from_vat INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_supplier_invoice_inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 1.0,
    price REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    vat_rate_id INTEGER,
    vat_amount REAL DEFAULT 0.0,
    total REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_supplier_invoice(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);
CREATE TABLE IF NOT EXISTS doc_supplier_invoice_advance_clearing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    advance_doc_id INTEGER,
    advance_doc_type TEXT,
    amount REAL NOT NULL DEFAULT 0.0,
    amount_cur REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_supplier_invoice(id) ON DELETE CASCADE
);

-- 3. CashReceipt (Kassa mədaxil orderi)
CREATE TABLE IF NOT EXISTS doc_cash_receipt (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    operation TEXT DEFAULT 'Customer', -- 'Customer' və ya 'Other'
    cash_account_id INTEGER NOT NULL,
    counterparty_id INTEGER,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    payment_amount REAL NOT NULL DEFAULT 0.0,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_cash_receipt_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    invoice_doc_id INTEGER,
    invoice_doc_type TEXT DEFAULT 'SalesInvoice',
    payment_amount REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_cash_receipt(id) ON DELETE CASCADE
);

-- 4. CashVoucher (Kassa məxaric orderi)
CREATE TABLE IF NOT EXISTS doc_cash_voucher (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    operation TEXT DEFAULT 'Supplier', -- 'Supplier' və ya 'Other'
    cash_account_id INTEGER NOT NULL,
    counterparty_id INTEGER,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    payment_amount REAL NOT NULL DEFAULT 0.0,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_cash_voucher_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    invoice_doc_id INTEGER,
    invoice_doc_type TEXT DEFAULT 'SupplierInvoice',
    payment_amount REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_cash_voucher(id) ON DELETE CASCADE
);

-- 5. BankReceipt (Bank mədaxili)
CREATE TABLE IF NOT EXISTS doc_bank_receipt (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    operation TEXT DEFAULT 'Customer', -- 'Customer' və ya 'Other'
    bank_account_id INTEGER NOT NULL,
    counterparty_id INTEGER,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    payment_amount REAL NOT NULL DEFAULT 0.0,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_bank_receipt_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    invoice_doc_id INTEGER,
    invoice_doc_type TEXT DEFAULT 'SalesInvoice',
    payment_amount REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_bank_receipt(id) ON DELETE CASCADE
);

-- 6. BankPayment (Bank məxarici)
CREATE TABLE IF NOT EXISTS doc_bank_payment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    operation TEXT DEFAULT 'Supplier', -- 'Supplier' və ya 'Other'
    bank_account_id INTEGER NOT NULL,
    counterparty_id INTEGER,
    currency_id INTEGER DEFAULT 1,
    exchange_rate REAL DEFAULT 1.0,
    multiplier INTEGER DEFAULT 1,
    paid INTEGER DEFAULT 1,
    payment_date TEXT,
    payment_amount REAL NOT NULL DEFAULT 0.0,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_bank_payment_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    invoice_doc_id INTEGER,
    invoice_doc_type TEXT DEFAULT 'SupplierInvoice',
    payment_amount REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_bank_payment(id) ON DELETE CASCADE
);

-- 7. InventoryIncrease (Malların mədaxili / Artıq sayım)
CREATE TABLE IF NOT EXISTS doc_inventory_increase (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    warehouse_id INTEGER NOT NULL,
    comment TEXT,
    author_id INTEGER,
    total REAL DEFAULT 0.0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_inventory_increase_inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 1.0,
    price REAL NOT NULL DEFAULT 0.0,
    amount REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_inventory_increase(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);

-- 8. InventoryTransfer (Malların yerdəyişməsi / Depolararası)
CREATE TABLE IF NOT EXISTS doc_inventory_transfer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    warehouse_id INTEGER NOT NULL,          -- Göndərən anbar
    warehouse_receiver_id INTEGER NOT NULL, -- Qəbul edən anbar
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_inventory_transfer_inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 1.0,
    FOREIGN KEY (doc_id) REFERENCES doc_inventory_transfer(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);

-- 9. InventoryWriteOff (Malların silinməsi / Əskik sayım)
CREATE TABLE IF NOT EXISTS doc_inventory_write_off (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    warehouse_id INTEGER NOT NULL,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_inventory_write_off_inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity REAL NOT NULL DEFAULT 1.0,
    FOREIGN KEY (doc_id) REFERENCES doc_inventory_write_off(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);

-- 10. PricesSetupAuxiliary (Qiymətlərin təyini)
CREATE TABLE IF NOT EXISTS doc_prices_setup (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    date TEXT NOT NULL,
    posted INTEGER DEFAULT 0,
    price_type_id INTEGER NOT NULL,
    comment TEXT,
    author_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doc_prices_setup_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    line_number INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    current_price REAL DEFAULT 0.0,
    new_price REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (doc_id) REFERENCES doc_prices_setup(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES cat_products(id)
);

-- Sistem parametrləri
CREATE TABLE IF NOT EXISTS sys_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def get_connection(db_path=":memory:"):
    """SQLite əlaqəsi yaradır və konfiqurasiya edir."""
    if db_path != ":memory:":
        dirname = os.path.dirname(os.path.abspath(db_path))
        if dirname:
            os.makedirs(dirname, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(conn):
    """Sxemi işə salır."""
    conn.executescript(DDL)
    conn.commit()


@contextmanager
def transaction(conn):
    """Tranzaksiya kontekst meneceri."""
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def row_to_dict(row):
    """sqlite3.Row obyektini standart lüğətə çevirir."""
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def rows_to_dicts(rows):
    """sqlite3.Row siyahısını standart lüğət siyahısına çevirir."""
    return [row_to_dict(r) for r in rows]
