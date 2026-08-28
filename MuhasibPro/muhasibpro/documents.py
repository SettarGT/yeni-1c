# -*- coding: utf-8 -*-
"""1C:Jet Sənədlər Meneceri (Documents Management).
KonfigürasyonaGöreRapor.txt sənəd strukturlarını idarə edir.
"""

from datetime import datetime
from . import db
from . import core


DOC_CONFIGS = {
    "SalesInvoice": {
        "table": "doc_sales_invoice",
        "prefix": "SI",
        "synonym": "Satış qaiməsi (Sales invoice)",
        "ts": {
            "Inventory": "doc_sales_invoice_inventory",
            "AdvanceClearing": "doc_sales_invoice_advance_clearing",
        },
    },
    "SupplierInvoice": {
        "table": "doc_supplier_invoice",
        "prefix": "PI",
        "synonym": "Alış qaiməsi (Supplier invoice)",
        "ts": {
            "Inventory": "doc_supplier_invoice_inventory",
            "AdvanceClearing": "doc_supplier_invoice_advance_clearing",
        },
    },
    "CashReceipt": {
        "table": "doc_cash_receipt",
        "prefix": "CR",
        "synonym": "Kassa mədaxil orderi (Cash receipt)",
        "ts": {
            "PaymentDetails": "doc_cash_receipt_details",
        },
    },
    "CashVoucher": {
        "table": "doc_cash_voucher",
        "prefix": "CV",
        "synonym": "Kassa məxaric orderi (Cash voucher)",
        "ts": {
            "PaymentDetails": "doc_cash_voucher_details",
        },
    },
    "BankReceipt": {
        "table": "doc_bank_receipt",
        "prefix": "BR",
        "synonym": "Bank mədaxili (Bank receipt)",
        "ts": {
            "PaymentDetails": "doc_bank_receipt_details",
        },
    },
    "BankPayment": {
        "table": "doc_bank_payment",
        "prefix": "BP",
        "synonym": "Bank məxarici (Bank payment)",
        "ts": {
            "PaymentDetails": "doc_bank_payment_details",
        },
    },
    "InventoryIncrease": {
        "table": "doc_inventory_increase",
        "prefix": "II",
        "synonym": "Malların mədaxili (Inventory increase)",
        "ts": {
            "Inventory": "doc_inventory_increase_inventory",
        },
    },
    "InventoryTransfer": {
        "table": "doc_inventory_transfer",
        "prefix": "IT",
        "synonym": "Malların yerdəyişməsi (Inventory transfer)",
        "ts": {
            "Inventory": "doc_inventory_transfer_inventory",
        },
    },
    "InventoryWriteOff": {
        "table": "doc_inventory_write_off",
        "prefix": "IW",
        "synonym": "Malların silinməsi (Inventory write-off)",
        "ts": {
            "Inventory": "doc_inventory_write_off_inventory",
        },
    },
    "PricesSetupAuxiliary": {
        "table": "doc_prices_setup",
        "prefix": "PS",
        "synonym": "Qiymətlərin təyini (Prices setup)",
        "ts": {
            "ProductPrices": "doc_prices_setup_prices",
        },
    },
}


def list_documents(conn, doc_type, filters=None):
    """Sənədlərin siyahısını və əsas məlumatlarını qaytarır."""
    cfg = DOC_CONFIGS.get(doc_type)
    if not cfg:
        raise ValueError(f"Naməlum sənəd növü: {doc_type}")

    table = cfg["table"]
    where_parts = []
    params = []

    if filters:
        if filters.get("date_from"):
            where_parts.append("date >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            where_parts.append("date <= ?")
            params.append(filters["date_to"])
        if "posted" in filters and filters["posted"] is not None:
            where_parts.append("posted = ?")
            params.append(1 if filters["posted"] else 0)
        if filters.get("search"):
            where_parts.append("(number LIKE ? OR comment LIKE ?)")
            s = f"%{filters['search']}%"
            params.extend([s, s])

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    # Extra joins for presentation names
    extra_join = ""
    extra_cols = ""
    if doc_type == "SalesInvoice":
        extra_join = """
            LEFT JOIN cat_counterparties cp ON d.customer_id = cp.id
            LEFT JOIN cat_warehouses wh ON d.warehouse_id = wh.id
        """
        extra_cols = ", cp.description AS customer_name, wh.description AS warehouse_name"
    elif doc_type == "SupplierInvoice":
        extra_join = """
            LEFT JOIN cat_counterparties cp ON d.supplier_id = cp.id
            LEFT JOIN cat_warehouses wh ON d.warehouse_id = wh.id
        """
        extra_cols = ", cp.description AS supplier_name, wh.description AS warehouse_name"
    elif doc_type in ("CashReceipt", "CashVoucher"):
        extra_join = """
            LEFT JOIN cat_cash_accounts ca ON d.cash_account_id = ca.id
            LEFT JOIN cat_counterparties cp ON d.counterparty_id = cp.id
        """
        extra_cols = ", ca.description AS cash_account_name, cp.description AS counterparty_name"
    elif doc_type in ("BankReceipt", "BankPayment"):
        extra_join = """
            LEFT JOIN cat_bank_accounts ba ON d.bank_account_id = ba.id
            LEFT JOIN cat_counterparties cp ON d.counterparty_id = cp.id
        """
        extra_cols = ", ba.description AS bank_account_name, cp.description AS counterparty_name"
    elif doc_type in ("InventoryIncrease", "InventoryWriteOff"):
        extra_join = "LEFT JOIN cat_warehouses wh ON d.warehouse_id = wh.id"
        extra_cols = ", wh.description AS warehouse_name"
    elif doc_type == "InventoryTransfer":
        extra_join = """
            LEFT JOIN cat_warehouses wh ON d.warehouse_id = wh.id
            LEFT JOIN cat_warehouses whr ON d.warehouse_receiver_id = whr.id
        """
        extra_cols = ", wh.description AS warehouse_name, whr.description AS warehouse_receiver_name"
    elif doc_type == "PricesSetupAuxiliary":
        extra_join = "LEFT JOIN cat_price_types pt ON d.price_type_id = pt.id"
        extra_cols = ", pt.description AS price_type_name"

    sql = f"""
        SELECT d.* {extra_cols}
        FROM {table} d
        {extra_join}
        {where_sql}
        ORDER BY d.date DESC, d.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    return db.rows_to_dicts(rows)


def get_document(conn, doc_type, doc_id):
    """Sənədi və onun bütün cədvəl hissələrini qaytarır."""
    cfg = DOC_CONFIGS.get(doc_type)
    if not cfg:
        raise ValueError(f"Naməlum sənəd növü: {doc_type}")

    table = cfg["table"]
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (doc_id,)).fetchone()
    if not row:
        return None

    data = db.row_to_dict(row)
    data["doc_type"] = doc_type

    # Cədvəl hissələrini yüklə
    data["tabular_sections"] = {}
    for ts_name, ts_table in cfg["ts"].items():
        # Joins for items
        if "inventory" in ts_table or "prices" in ts_table:
            ts_sql = f"""
                SELECT ts.*, p.description AS product_name, p.code AS product_code, u.description AS unit_name
                FROM {ts_table} ts
                LEFT JOIN cat_products p ON ts.product_id = p.id
                LEFT JOIN cat_units u ON p.unit_id = u.id
                WHERE ts.doc_id = ?
                ORDER BY ts.line_number
            """
        else:
            ts_sql = f"SELECT * FROM {ts_table} WHERE doc_id = ? ORDER BY line_number"

        ts_rows = conn.execute(ts_sql, (doc_id,)).fetchall()
        data["tabular_sections"][ts_name] = db.rows_to_dicts(ts_rows)

    return data


def save_document(conn, doc_type, data, auto_post=False):
    """Sənədi bazada saxlayır (yaradır və ya yeniləyir)."""
    cfg = DOC_CONFIGS.get(doc_type)
    if not cfg:
        raise ValueError(f"Naməlum sənəd növü: {doc_type}")

    table = cfg["table"]
    doc_id = data.get("id")

    with db.transaction(conn):
        date_val = data.get("date") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Nömrə generasiyası
        number = data.get("number")
        if not number:
            number = core.generate_doc_number(conn, table, cfg["prefix"])

        # Sənəd növünə görə rekvizitlər
        if doc_type == "SalesInvoice":
            total = _calc_doc_total(data.get("Inventory", []))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_sales_invoice SET
                        number = ?, date = ?, customer_id = ?, warehouse_id = ?,
                        currency_id = ?, exchange_rate = ?, multiplier = ?, price_type_id = ?,
                        comment = ?, author_id = ?, total = ?, bank_account_id = ?,
                        exempt_from_vat = ?, vat_withholding = ?, use_tax_exemption_reason = ?,
                        is_einvoice = ?, edocument_scenario = ?, identifier = ?,
                        edocument_delivery_type = ?, edocument_number = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("customer_id"), data.get("warehouse_id"),
                     data.get("currency_id", 1), data.get("exchange_rate", 1.0),
                     data.get("multiplier", 1), data.get("price_type_id"),
                     data.get("comment"), data.get("author_id"), total,
                     data.get("bank_account_id"), data.get("exempt_from_vat", 0),
                     data.get("vat_withholding", 0), data.get("use_tax_exemption_reason", 0),
                     data.get("is_einvoice", 0), data.get("edocument_scenario", "TEMELFATURA"),
                     data.get("identifier"), data.get("edocument_delivery_type", "ELEKTRONIK"),
                     data.get("edocument_number"), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_sales_invoice (
                        number, date, customer_id, warehouse_id, currency_id,
                        exchange_rate, multiplier, price_type_id, comment, author_id,
                        total, bank_account_id, exempt_from_vat, vat_withholding,
                        use_tax_exemption_reason, is_einvoice, edocument_scenario,
                        identifier, edocument_delivery_type, edocument_number, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("customer_id"), data.get("warehouse_id"),
                     data.get("currency_id", 1), data.get("exchange_rate", 1.0),
                     data.get("multiplier", 1), data.get("price_type_id"),
                     data.get("comment"), data.get("author_id"), total,
                     data.get("bank_account_id"), data.get("exempt_from_vat", 0),
                     data.get("vat_withholding", 0), data.get("use_tax_exemption_reason", 0),
                     data.get("is_einvoice", 0), data.get("edocument_scenario", "TEMELFATURA"),
                     data.get("identifier"), data.get("edocument_delivery_type", "ELEKTRONIK"),
                     data.get("edocument_number")),
                )
                doc_id = cur.lastrowid

            # Cədvəl hissəsi: Inventory
            conn.execute("DELETE FROM doc_sales_invoice_inventory WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("Inventory", []), start=1):
                q = float(item.get("quantity", 1.0))
                p = float(item.get("price", 0.0))
                amt = float(item.get("amount", round(q * p, 2)))
                vat_amt = float(item.get("vat_amount", 0.0))
                tot = float(item.get("total", round(amt + vat_amt, 2)))
                conn.execute(
                    """
                    INSERT INTO doc_sales_invoice_inventory (
                        doc_id, line_number, product_id, quantity, price, amount,
                        vat_rate_id, vat_amount, total, vat_withholding_rate_id,
                        vat_withholding_amount, vat_withholding_code_id, tax_exemption_reason_id, vat_total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, item.get("product_id"), q, p, amt,
                     item.get("vat_rate_id"), vat_amt, tot,
                     item.get("vat_withholding_rate_id"), item.get("vat_withholding_amount", 0.0),
                     item.get("vat_withholding_code_id"), item.get("tax_exemption_reason_id"), tot),
                )

            # Cədvəl hissəsi: AdvanceClearing
            conn.execute("DELETE FROM doc_sales_invoice_advance_clearing WHERE doc_id = ?", (doc_id,))
            for idx, adv in enumerate(data.get("AdvanceClearing", []), start=1):
                conn.execute(
                    """
                    INSERT INTO doc_sales_invoice_advance_clearing (
                        doc_id, line_number, advance_doc_id, advance_doc_type, amount, amount_cur
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, adv.get("advance_doc_id"), adv.get("advance_doc_type"),
                     float(adv.get("amount", 0.0)), float(adv.get("amount_cur", 0.0))),
                )

        elif doc_type == "SupplierInvoice":
            total = _calc_doc_total(data.get("Inventory", []))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_supplier_invoice SET
                        number = ?, date = ?, supplier_id = ?, warehouse_id = ?,
                        currency_id = ?, exchange_rate = ?, multiplier = ?,
                        comment = ?, author_id = ?, total = ?, exempt_from_vat = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("supplier_id"), data.get("warehouse_id"),
                     data.get("currency_id", 1), data.get("exchange_rate", 1.0),
                     data.get("multiplier", 1), data.get("comment"), data.get("author_id"),
                     total, data.get("exempt_from_vat", 0), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_supplier_invoice (
                        number, date, supplier_id, warehouse_id, currency_id,
                        exchange_rate, multiplier, comment, author_id, total,
                        exempt_from_vat, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("supplier_id"), data.get("warehouse_id"),
                     data.get("currency_id", 1), data.get("exchange_rate", 1.0),
                     data.get("multiplier", 1), data.get("comment"), data.get("author_id"),
                     total, data.get("exempt_from_vat", 0)),
                )
                doc_id = cur.lastrowid

            # Cədvəl hissəsi: Inventory
            conn.execute("DELETE FROM doc_supplier_invoice_inventory WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("Inventory", []), start=1):
                q = float(item.get("quantity", 1.0))
                p = float(item.get("price", 0.0))
                amt = float(item.get("amount", round(q * p, 2)))
                vat_amt = float(item.get("vat_amount", 0.0))
                tot = float(item.get("total", round(amt + vat_amt, 2)))
                conn.execute(
                    """
                    INSERT INTO doc_supplier_invoice_inventory (
                        doc_id, line_number, product_id, quantity, price, amount,
                        vat_rate_id, vat_amount, total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, item.get("product_id"), q, p, amt,
                     item.get("vat_rate_id"), vat_amt, tot),
                )

        elif doc_type == "CashReceipt":
            amt = float(data.get("payment_amount", 0.0))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_cash_receipt SET
                        number = ?, date = ?, operation = ?, cash_account_id = ?,
                        counterparty_id = ?, currency_id = ?, exchange_rate = ?,
                        multiplier = ?, payment_amount = ?, comment = ?, author_id = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("operation", "Customer"), data.get("cash_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_cash_receipt (
                        number, date, operation, cash_account_id, counterparty_id,
                        currency_id, exchange_rate, multiplier, payment_amount,
                        comment, author_id, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("operation", "Customer"), data.get("cash_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_cash_receipt_details WHERE doc_id = ?", (doc_id,))
            for idx, det in enumerate(data.get("PaymentDetails", []), start=1):
                p_amt = float(det.get("payment_amount", amt))
                conn.execute(
                    """
                    INSERT INTO doc_cash_receipt_details (
                        doc_id, line_number, invoice_doc_id, invoice_doc_type, payment_amount, amount
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, det.get("invoice_doc_id"), det.get("invoice_doc_type", "SalesInvoice"),
                     p_amt, float(det.get("amount", p_amt))),
                )

        elif doc_type == "CashVoucher":
            amt = float(data.get("payment_amount", 0.0))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_cash_voucher SET
                        number = ?, date = ?, operation = ?, cash_account_id = ?,
                        counterparty_id = ?, currency_id = ?, exchange_rate = ?,
                        multiplier = ?, payment_amount = ?, comment = ?, author_id = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("operation", "Supplier"), data.get("cash_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_cash_voucher (
                        number, date, operation, cash_account_id, counterparty_id,
                        currency_id, exchange_rate, multiplier, payment_amount,
                        comment, author_id, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("operation", "Supplier"), data.get("cash_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_cash_voucher_details WHERE doc_id = ?", (doc_id,))
            for idx, det in enumerate(data.get("PaymentDetails", []), start=1):
                p_amt = float(det.get("payment_amount", amt))
                conn.execute(
                    """
                    INSERT INTO doc_cash_voucher_details (
                        doc_id, line_number, invoice_doc_id, invoice_doc_type, payment_amount, amount
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, det.get("invoice_doc_id"), det.get("invoice_doc_type", "SupplierInvoice"),
                     p_amt, float(det.get("amount", p_amt))),
                )

        elif doc_type == "BankReceipt":
            amt = float(data.get("payment_amount", 0.0))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_bank_receipt SET
                        number = ?, date = ?, operation = ?, bank_account_id = ?,
                        counterparty_id = ?, currency_id = ?, exchange_rate = ?,
                        multiplier = ?, payment_amount = ?, comment = ?, author_id = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("operation", "Customer"), data.get("bank_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_bank_receipt (
                        number, date, operation, bank_account_id, counterparty_id,
                        currency_id, exchange_rate, multiplier, payment_amount,
                        comment, author_id, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("operation", "Customer"), data.get("bank_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     amt, data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_bank_receipt_details WHERE doc_id = ?", (doc_id,))
            for idx, det in enumerate(data.get("PaymentDetails", []), start=1):
                p_amt = float(det.get("payment_amount", amt))
                conn.execute(
                    """
                    INSERT INTO doc_bank_receipt_details (
                        doc_id, line_number, invoice_doc_id, invoice_doc_type, payment_amount, amount
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, det.get("invoice_doc_id"), det.get("invoice_doc_type", "SalesInvoice"),
                     p_amt, float(det.get("amount", p_amt))),
                )

        elif doc_type == "BankPayment":
            amt = float(data.get("payment_amount", 0.0))
            if doc_id:
                conn.execute(
                    """
                    UPDATE doc_bank_payment SET
                        number = ?, date = ?, operation = ?, bank_account_id = ?,
                        counterparty_id = ?, currency_id = ?, exchange_rate = ?,
                        multiplier = ?, paid = ?, payment_date = ?, payment_amount = ?,
                        comment = ?, author_id = ?
                    WHERE id = ?
                    """,
                    (number, date_val, data.get("operation", "Supplier"), data.get("bank_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     data.get("paid", 1), data.get("payment_date", date_val), amt,
                     data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO doc_bank_payment (
                        number, date, operation, bank_account_id, counterparty_id,
                        currency_id, exchange_rate, multiplier, paid, payment_date,
                        payment_amount, comment, author_id, posted
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (number, date_val, data.get("operation", "Supplier"), data.get("bank_account_id"),
                     data.get("counterparty_id"), data.get("currency_id", 1),
                     data.get("exchange_rate", 1.0), data.get("multiplier", 1),
                     data.get("paid", 1), data.get("payment_date", date_val), amt,
                     data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_bank_payment_details WHERE doc_id = ?", (doc_id,))
            for idx, det in enumerate(data.get("PaymentDetails", []), start=1):
                p_amt = float(det.get("payment_amount", amt))
                conn.execute(
                    """
                    INSERT INTO doc_bank_payment_details (
                        doc_id, line_number, invoice_doc_id, invoice_doc_type, payment_amount, amount
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (doc_id, idx, det.get("invoice_doc_id"), det.get("invoice_doc_type", "SupplierInvoice"),
                     p_amt, float(det.get("amount", p_amt))),
                )

        elif doc_type == "InventoryIncrease":
            tot = sum(float(i.get("amount", float(i.get("quantity", 1)) * float(i.get("price", 0)))) for i in data.get("Inventory", []))
            if doc_id:
                conn.execute(
                    "UPDATE doc_inventory_increase SET number=?, date=?, warehouse_id=?, comment=?, author_id=?, total=? WHERE id=?",
                    (number, date_val, data.get("warehouse_id"), data.get("comment"), data.get("author_id"), tot, doc_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO doc_inventory_increase (number, date, warehouse_id, comment, author_id, total, posted) VALUES (?, ?, ?, ?, ?, ?, 0)",
                    (number, date_val, data.get("warehouse_id"), data.get("comment"), data.get("author_id"), tot),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_inventory_increase_inventory WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("Inventory", []), start=1):
                q = float(item.get("quantity", 1.0))
                p = float(item.get("price", 0.0))
                conn.execute(
                    "INSERT INTO doc_inventory_increase_inventory (doc_id, line_number, product_id, quantity, price, amount) VALUES (?, ?, ?, ?, ?, ?)",
                    (doc_id, idx, item.get("product_id"), q, p, float(item.get("amount", q * p))),
                )

        elif doc_type == "InventoryTransfer":
            if doc_id:
                conn.execute(
                    "UPDATE doc_inventory_transfer SET number=?, date=?, warehouse_id=?, warehouse_receiver_id=?, comment=?, author_id=? WHERE id=?",
                    (number, date_val, data.get("warehouse_id"), data.get("warehouse_receiver_id"), data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO doc_inventory_transfer (number, date, warehouse_id, warehouse_receiver_id, comment, author_id, posted) VALUES (?, ?, ?, ?, ?, ?, 0)",
                    (number, date_val, data.get("warehouse_id"), data.get("warehouse_receiver_id"), data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_inventory_transfer_inventory WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("Inventory", []), start=1):
                conn.execute(
                    "INSERT INTO doc_inventory_transfer_inventory (doc_id, line_number, product_id, quantity) VALUES (?, ?, ?, ?)",
                    (doc_id, idx, item.get("product_id"), float(item.get("quantity", 1.0))),
                )

        elif doc_type == "InventoryWriteOff":
            if doc_id:
                conn.execute(
                    "UPDATE doc_inventory_write_off SET number=?, date=?, warehouse_id=?, comment=?, author_id=? WHERE id=?",
                    (number, date_val, data.get("warehouse_id"), data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO doc_inventory_write_off (number, date, warehouse_id, comment, author_id, posted) VALUES (?, ?, ?, ?, ?, 0)",
                    (number, date_val, data.get("warehouse_id"), data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_inventory_write_off_inventory WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("Inventory", []), start=1):
                conn.execute(
                    "INSERT INTO doc_inventory_write_off_inventory (doc_id, line_number, product_id, quantity) VALUES (?, ?, ?, ?)",
                    (doc_id, idx, item.get("product_id"), float(item.get("quantity", 1.0))),
                )

        elif doc_type == "PricesSetupAuxiliary":
            if doc_id:
                conn.execute(
                    "UPDATE doc_prices_setup SET number=?, date=?, price_type_id=?, comment=?, author_id=? WHERE id=?",
                    (number, date_val, data.get("price_type_id"), data.get("comment"), data.get("author_id"), doc_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO doc_prices_setup (number, date, price_type_id, comment, author_id, posted) VALUES (?, ?, ?, ?, ?, 0)",
                    (number, date_val, data.get("price_type_id"), data.get("comment"), data.get("author_id")),
                )
                doc_id = cur.lastrowid

            conn.execute("DELETE FROM doc_prices_setup_prices WHERE doc_id = ?", (doc_id,))
            for idx, item in enumerate(data.get("ProductPrices", []), start=1):
                conn.execute(
                    "INSERT INTO doc_prices_setup_prices (doc_id, line_number, product_id, current_price, new_price) VALUES (?, ?, ?, ?, ?)",
                    (doc_id, idx, item.get("product_id"), float(item.get("current_price", 0.0)), float(item.get("new_price", 0.0))),
                )

    if auto_post:
        core.post_document(conn, doc_type, doc_id)

    return get_document(conn, doc_type, doc_id)


def delete_document(conn, doc_type, doc_id):
    """Sənədi və onun qeydlərini silir."""
    cfg = DOC_CONFIGS.get(doc_type)
    if not cfg:
        raise ValueError(f"Naməlum sənəd növü: {doc_type}")

    table = cfg["table"]
    with db.transaction(conn):
        core.clear_register_records(conn, doc_type, doc_id)
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (doc_id,))

    return True


def _calc_doc_total(lines):
    """Cədvəl hissəsinin ümumi məbləğini hesablayır."""
    tot = 0.0
    for line in lines:
        q = float(line.get("quantity", 0.0))
        p = float(line.get("price", 0.0))
        amt = float(line.get("amount", q * p))
        vat = float(line.get("vat_amount", 0.0))
        tot += (amt + vat)
    return round(tot, 2)
