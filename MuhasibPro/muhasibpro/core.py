# -*- coding: utf-8 -*-
"""1C:Jet Əsas Mühərrik (Accumulation Registers & Document Posting Engine).
KonfigürasyonaGöreRapor.txt konfiqurasiyasına əsaslanır.
"""

from datetime import datetime
from . import db
from . import accounting


class PostingError(Exception):
    """Sənədin təsdiqi zamanı yaranan xəta."""
    pass


# ====================================================================
# TOPLAMA REGİSTRLƏRİ YAZILIŞ FUNKSİYALARI
# ====================================================================

def clear_register_records(conn, recorder_type, recorder_id):
    """Sənədə aid bütün qeydləri registrlərdən təmizləyir."""
    registers = [
        "accumreg_cash_balance",
        "accumreg_customer_balance",
        "accumreg_supplier_balance",
        "accumreg_inventory_in_warehouses",
        "accumreg_inventory_cost",
        "accumreg_sales",
        "accumreg_purchases",
    ]
    for reg in registers:
        conn.execute(
            f"DELETE FROM {reg} WHERE recorder_type = ? AND recorder_id = ?",
            (recorder_type, recorder_id),
        )
    # Mühasibat yevmiyyə qeydlərini də təmizlə
    try:
        accounting.clear_document_accounting(conn, recorder_type, recorder_id)
    except Exception:
        pass


def write_cash_balance(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                       record_type, bank_cash_account_id, cash_type, amount_cur):
    """CashBalance registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_cash_balance (
            recorder_type, recorder_id, recorder_number, period, line_number,
            record_type, bank_cash_account_id, cash_type, amount_cur
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         record_type, bank_cash_account_id, cash_type, round(float(amount_cur), 2)),
    )


def write_customer_balance(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                           record_type, liability_type, counterparty_id, document_id,
                           document_presentation, amount):
    """CustomerBalance registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_customer_balance (
            recorder_type, recorder_id, recorder_number, period, line_number,
            record_type, liability_type, counterparty_id, document_id,
            document_presentation, amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         record_type, liability_type, counterparty_id, document_id,
         document_presentation, round(float(amount), 2)),
    )


def write_supplier_balance(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                           record_type, liability_type, counterparty_id, document_id,
                           document_presentation, amount):
    """SupplierBalance registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_supplier_balance (
            recorder_type, recorder_id, recorder_number, period, line_number,
            record_type, liability_type, counterparty_id, document_id,
            document_presentation, amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         record_type, liability_type, counterparty_id, document_id,
         document_presentation, round(float(amount), 2)),
    )


def write_inventory_in_warehouses(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                                  record_type, product_id, warehouse_id, quantity):
    """InventoryInWarehouses registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_inventory_in_warehouses (
            recorder_type, recorder_id, recorder_number, period, line_number,
            record_type, product_id, warehouse_id, quantity
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         record_type, product_id, warehouse_id, round(float(quantity), 3)),
    )


def write_inventory_cost(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                         record_type, product_id, warehouse_id, quantity, amount):
    """InventoryCost registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_inventory_cost (
            recorder_type, recorder_id, recorder_number, period, line_number,
            record_type, product_id, warehouse_id, quantity, amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         record_type, product_id, warehouse_id, round(float(quantity), 3), round(float(amount), 2)),
    )


def write_sales(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                counterparty_id, product_id, sales_document_id, sales_document_presentation,
                quantity, amount, vat_amount):
    """Sales (Dövriyyə) registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_sales (
            recorder_type, recorder_id, recorder_number, period, line_number,
            counterparty_id, product_id, sales_document_id, sales_document_presentation,
            quantity, amount, vat_amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         counterparty_id, product_id, sales_document_id, sales_document_presentation,
         round(float(quantity), 3), round(float(amount), 2), round(float(vat_amount), 2)),
    )


def write_purchases(conn, recorder_type, recorder_id, recorder_number, period, line_number,
                    counterparty_id, product_id, purchase_document_id, purchase_document_presentation,
                    quantity, amount, vat_amount):
    """Purchases (Dövriyyə) registrinə yazılış."""
    conn.execute(
        """
        INSERT INTO accumreg_purchases (
            recorder_type, recorder_id, recorder_number, period, line_number,
            counterparty_id, product_id, purchase_document_id, purchase_document_presentation,
            quantity, amount, vat_amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (recorder_type, recorder_id, recorder_number, period, line_number,
         counterparty_id, product_id, purchase_document_id, purchase_document_presentation,
         round(float(quantity), 3), round(float(amount), 2), round(float(vat_amount), 2)),
    )


# ====================================================================
# MAYA DƏYƏRİ VƏ ANBAR QALIQLARI HESABLANMASI
# ====================================================================

def get_inventory_balance(conn, product_id, warehouse_id, as_of_date=None):
    """Məhsulun verilmiş anbarda qalıq miqdarını və orta maya dəyərini qaytarır."""
    params = [product_id, warehouse_id]
    where_clause = "product_id = ? AND warehouse_id = ?"
    if as_of_date:
        where_clause += " AND period <= ?"
        params.append(as_of_date)

    query = f"""
        SELECT 
            COALESCE(SUM(record_type * quantity), 0.0) AS total_qty,
            COALESCE(SUM(record_type * amount), 0.0) AS total_amount
        FROM accumreg_inventory_cost
        WHERE {where_clause}
    """
    row = conn.execute(query, params).fetchone()
    qty = float(row["total_qty"]) if row else 0.0
    amount = float(row["total_amount"]) if row else 0.0
    unit_cost = (amount / qty) if qty > 0 else 0.0
    return {"quantity": qty, "amount": amount, "unit_cost": unit_cost}


def get_product_price(conn, price_type_id, product_id):
    """Prices məlumat registrindən məhsul qiymətini qaytarır."""
    row = conn.execute(
        "SELECT price FROM inforeg_prices WHERE price_type_id = ? AND product_id = ?",
        (price_type_id, product_id),
    ).fetchone()
    return float(row["price"]) if row else 0.0


def set_product_price(conn, price_type_id, product_id, price):
    """Prices məlumat registrində məhsul qiymətini yeniləyir."""
    conn.execute(
        """
        INSERT INTO inforeg_prices (price_type_id, product_id, price, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(price_type_id, product_id) DO UPDATE SET
            price = excluded.price,
            updated_at = CURRENT_TIMESTAMP
        """,
        (price_type_id, product_id, float(price)),
    )


# ====================================================================
# AVTOMATİK NÖMRƏLƏNMƏ (1C AUTONUMBERING)
# ====================================================================

def generate_doc_number(conn, table_name, prefix):
    """1C formatında avtonömrə yaradır (məs. SI-00000001)."""
    row = conn.execute(
        f"SELECT number FROM {table_name} WHERE number LIKE ? ORDER BY id DESC LIMIT 1",
        (f"{prefix}-%",),
    ).fetchone()
    if row and row["number"]:
        try:
            num_part = row["number"].split("-")[-1]
            next_num = int(num_part) + 1
        except ValueError:
            next_num = 1
    else:
        next_num = 1
    return f"{prefix}-{next_num:08d}"


# ====================================================================
# SƏNƏDLƏRİN TƏSDİQ (POSTING) MÜHƏRRİKİ
# ====================================================================

def post_document(conn, doc_type, doc_id):
    """Sənədi təsdiq edir (1C: Провести).
    KonfigürasyonaGöreRapor.txt qaydalarına əsasən registrlərə yazılış aparır.
    """
    with db.transaction(conn):
        clear_register_records(conn, doc_type, doc_id)

        if doc_type == "SalesInvoice":
            _post_sales_invoice(conn, doc_id)
        elif doc_type == "SupplierInvoice":
            _post_supplier_invoice(conn, doc_id)
        elif doc_type == "CashReceipt":
            _post_cash_receipt(conn, doc_id)
        elif doc_type == "CashVoucher":
            _post_cash_voucher(conn, doc_id)
        elif doc_type == "BankReceipt":
            _post_bank_receipt(conn, doc_id)
        elif doc_type == "BankPayment":
            _post_bank_payment(conn, doc_id)
        elif doc_type == "InventoryIncrease":
            _post_inventory_increase(conn, doc_id)
        elif doc_type == "InventoryTransfer":
            _post_inventory_transfer(conn, doc_id)
        elif doc_type == "InventoryWriteOff":
            _post_inventory_write_off(conn, doc_id)
        elif doc_type == "PricesSetupAuxiliary":
            _post_prices_setup(conn, doc_id)
        else:
            raise PostingError(f"Bilinməyən sənəd növü: {doc_type}")

        # Avtomatik mühasibat yevmiyyəsi (ikili yazılış)
        accounting.post_document_accounting(conn, doc_type, doc_id)

    return True


def unpost_document(conn, doc_type, doc_id):
    """Sənədin təsdiqini ləğv edir (1C: Отменить проведение)."""
    table_map = {
        "SalesInvoice": "doc_sales_invoice",
        "SupplierInvoice": "doc_supplier_invoice",
        "CashReceipt": "doc_cash_receipt",
        "CashVoucher": "doc_cash_voucher",
        "BankReceipt": "doc_bank_receipt",
        "BankPayment": "doc_bank_payment",
        "InventoryIncrease": "doc_inventory_increase",
        "InventoryTransfer": "doc_inventory_transfer",
        "InventoryWriteOff": "doc_inventory_write_off",
        "PricesSetupAuxiliary": "doc_prices_setup",
    }
    table = table_map.get(doc_type)
    if not table:
        raise PostingError(f"Bilinməyən sənəd növü: {doc_type}")

    with db.transaction(conn):
        clear_register_records(conn, doc_type, doc_id)
        conn.execute(f"UPDATE {table} SET posted = 0 WHERE id = ?", (doc_id,))

    return True


# --- Document-specific posting implementations ---

def _post_supplier_invoice(conn, doc_id):
    """SupplierInvoice sənədinin təsdiqi:
    1. Purchases (Turnover)
    2. SupplierBalance (Credit: Liability)
    3. InventoryInWarehouses (Receipt: Quantity)
    4. InventoryCost (Receipt: Quantity, Cost Amount)
    """
    doc = conn.execute("SELECT * FROM doc_supplier_invoice WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Alış qaiməsi tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_supplier_invoice_inventory WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    total_amount = 0.0
    for idx, line in enumerate(lines, start=1):
        prod = conn.execute("SELECT * FROM cat_products WHERE id = ?", (line["product_id"],)).fetchone()
        prod_type = prod["product_type"] if prod else "Inventory"
        qty = float(line["quantity"])
        amt = float(line["amount"])
        vat = float(line["vat_amount"])
        total_amount += (amt + vat)

        # Purchases registrinə yazılış
        write_purchases(
            conn,
            recorder_type="SupplierInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            counterparty_id=doc["supplier_id"],
            product_id=line["product_id"],
            purchase_document_id=doc_id,
            purchase_document_presentation=f"Alış qaiməsi {doc['number']} ({doc['date']})",
            quantity=qty,
            amount=amt,
            vat_amount=vat,
        )

        # Əgər məhsul tiplidirsə (Xidmət deyilsə) - anbara daxil olur
        if prod_type == "Inventory":
            write_inventory_in_warehouses(
                conn,
                recorder_type="SupplierInvoice",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=idx,
                record_type=1,  # Receipt
                product_id=line["product_id"],
                warehouse_id=doc["warehouse_id"],
                quantity=qty,
            )
            write_inventory_cost(
                conn,
                recorder_type="SupplierInvoice",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=idx,
                record_type=1,  # Receipt
                product_id=line["product_id"],
                warehouse_id=doc["warehouse_id"],
                quantity=qty,
                amount=amt,  # Əsas maya dəyəri (ƏDV xaric)
            )

    # Avans bağlanması varsa
    adv_rows = conn.execute(
        "SELECT * FROM doc_supplier_invoice_advance_clearing WHERE doc_id = ?",
        (doc_id,),
    ).fetchall()
    cleared_adv_total = 0.0
    for adv in adv_rows:
        adv_amt = float(adv["amount"])
        cleared_adv_total += adv_amt
        write_supplier_balance(
            conn,
            recorder_type="SupplierInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=1,
            record_type=-1,  # Avans azalması
            liability_type="Advance",
            counterparty_id=doc["supplier_id"],
            document_id=adv["advance_doc_id"],
            document_presentation=f"Ödəniş #{adv['advance_doc_id']}",
            amount=adv_amt,
        )

    # Təchizatçıya olan borcun qeydə alınması
    rem_liability = total_amount - cleared_adv_total
    if rem_liability > 0:
        write_supplier_balance(
            conn,
            recorder_type="SupplierInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=1,
            record_type=1,  # Receipt (+Borc)
            liability_type="Liability",
            counterparty_id=doc["supplier_id"],
            document_id=doc_id,
            document_presentation=f"Alış qaiməsi {doc['number']} ({doc['date']})",
            amount=rem_liability,
        )

    conn.execute(
        "UPDATE doc_supplier_invoice SET posted = 1, total = ? WHERE id = ?",
        (round(total_amount, 2), doc_id),
    )


def _post_sales_invoice(conn, doc_id):
    """SalesInvoice sənədinin təsdiqi:
    1. Sales (Turnover)
    2. CustomerBalance (Debit: Liability)
    3. InventoryInWarehouses (Expense: Quantity)
    4. InventoryCost (Expense: Quantity, COGS Amount)
    """
    doc = conn.execute("SELECT * FROM doc_sales_invoice WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Satış qaiməsi tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_sales_invoice_inventory WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    total_amount = 0.0
    for idx, line in enumerate(lines, start=1):
        prod = conn.execute("SELECT * FROM cat_products WHERE id = ?", (line["product_id"],)).fetchone()
        prod_type = prod["product_type"] if prod else "Inventory"
        qty = float(line["quantity"])
        amt = float(line["amount"])
        vat = float(line["vat_amount"])
        total_amount += (amt + vat)

        # Sales registrinə yazılış
        write_sales(
            conn,
            recorder_type="SalesInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            counterparty_id=doc["customer_id"],
            product_id=line["product_id"],
            sales_document_id=doc_id,
            sales_document_presentation=f"Satış qaiməsi {doc['number']} ({doc['date']})",
            quantity=qty,
            amount=amt,
            vat_amount=vat,
        )

        # Əgər məhsuldursa, anbar silinməsi və maya dəyəri (COGS) hesablanması
        if prod_type == "Inventory":
            bal = get_inventory_balance(conn, line["product_id"], doc["warehouse_id"], as_of_date=doc["date"])
            unit_cost = bal["unit_cost"]
            cogs_amount = round(qty * unit_cost, 2)

            write_inventory_in_warehouses(
                conn,
                recorder_type="SalesInvoice",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=idx,
                record_type=-1,  # Expense (Çıxış)
                product_id=line["product_id"],
                warehouse_id=doc["warehouse_id"],
                quantity=qty,
            )
            write_inventory_cost(
                conn,
                recorder_type="SalesInvoice",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=idx,
                record_type=-1,  # Expense (Maya dəyəri çıxışı)
                product_id=line["product_id"],
                warehouse_id=doc["warehouse_id"],
                quantity=qty,
                amount=cogs_amount,
            )

    # Avans bağlanması varsa
    adv_rows = conn.execute(
        "SELECT * FROM doc_sales_invoice_advance_clearing WHERE doc_id = ?",
        (doc_id,),
    ).fetchall()
    cleared_adv_total = 0.0
    for adv in adv_rows:
        adv_amt = float(adv["amount"])
        cleared_adv_total += adv_amt
        write_customer_balance(
            conn,
            recorder_type="SalesInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=1,
            record_type=-1,  # Avans azalması
            liability_type="Advance",
            counterparty_id=doc["customer_id"],
            document_id=adv["advance_doc_id"],
            document_presentation=f"Ödəniş #{adv['advance_doc_id']}",
            amount=adv_amt,
        )

    # Müştəri borcunun qeydə alınması
    rem_liability = total_amount - cleared_adv_total
    if rem_liability > 0:
        write_customer_balance(
            conn,
            recorder_type="SalesInvoice",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=1,
            record_type=1,  # Receipt (+Borc)
            liability_type="Liability",
            counterparty_id=doc["customer_id"],
            document_id=doc_id,
            document_presentation=f"Satış qaiməsi {doc['number']} ({doc['date']})",
            amount=rem_liability,
        )

    conn.execute(
        "UPDATE doc_sales_invoice SET posted = 1, total = ? WHERE id = ?",
        (round(total_amount, 2), doc_id),
    )


def _post_cash_receipt(conn, doc_id):
    """CashReceipt təsdiqi:
    1. CashBalance (Receipt: Cash)
    2. CustomerBalance (Expense: Liability və ya Receipt: Advance)
    """
    doc = conn.execute("SELECT * FROM doc_cash_receipt WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Kassa mədaxil orderi tapılmadı: ID {doc_id}")

    amount = float(doc["payment_amount"])
    write_cash_balance(
        conn,
        recorder_type="CashReceipt",
        recorder_id=doc_id,
        recorder_number=doc["number"],
        period=doc["date"],
        line_number=1,
        record_type=1,  # Receipt (+Kassa)
        bank_cash_account_id=doc["cash_account_id"],
        cash_type="Cash",
        amount_cur=amount,
    )

    if doc["operation"] == "Customer" and doc["counterparty_id"]:
        details = conn.execute(
            "SELECT * FROM doc_cash_receipt_details WHERE doc_id = ?",
            (doc_id,),
        ).fetchall()
        if details:
            for idx, det in enumerate(details, start=1):
                write_customer_balance(
                    conn,
                    recorder_type="CashReceipt",
                    recorder_id=doc_id,
                    recorder_number=doc["number"],
                    period=doc["date"],
                    line_number=idx,
                    record_type=-1,  # Borcun ödənilməsi
                    liability_type="Liability",
                    counterparty_id=doc["counterparty_id"],
                    document_id=det["invoice_doc_id"],
                    document_presentation=f"Satış qaiməsi #{det['invoice_doc_id']}",
                    amount=float(det["amount"]),
                )
        else:
            # Əgər qaimə göstərilməyibsə, borc azalması və ya avans kimi
            write_customer_balance(
                conn,
                recorder_type="CashReceipt",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=1,
                record_type=-1,
                liability_type="Liability",
                counterparty_id=doc["counterparty_id"],
                document_id=doc_id,
                document_presentation=f"Kassa mədaxil {doc['number']}",
                amount=amount,
            )

    conn.execute("UPDATE doc_cash_receipt SET posted = 1 WHERE id = ?", (doc_id,))


def _post_cash_voucher(conn, doc_id):
    """CashVoucher təsdiqi:
    1. CashBalance (Expense: Cash)
    2. SupplierBalance (Expense: Liability və ya Receipt: Advance)
    """
    doc = conn.execute("SELECT * FROM doc_cash_voucher WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Kassa məxaric orderi tapılmadı: ID {doc_id}")

    amount = float(doc["payment_amount"])
    write_cash_balance(
        conn,
        recorder_type="CashVoucher",
        recorder_id=doc_id,
        recorder_number=doc["number"],
        period=doc["date"],
        line_number=1,
        record_type=-1,  # Expense (-Kassa)
        bank_cash_account_id=doc["cash_account_id"],
        cash_type="Cash",
        amount_cur=amount,
    )

    if doc["operation"] == "Supplier" and doc["counterparty_id"]:
        details = conn.execute(
            "SELECT * FROM doc_cash_voucher_details WHERE doc_id = ?",
            (doc_id,),
        ).fetchall()
        if details:
            for idx, det in enumerate(details, start=1):
                write_supplier_balance(
                    conn,
                    recorder_type="CashVoucher",
                    recorder_id=doc_id,
                    recorder_number=doc["number"],
                    period=doc["date"],
                    line_number=idx,
                    record_type=-1,  # Borcun ödənilməsi
                    liability_type="Liability",
                    counterparty_id=doc["counterparty_id"],
                    document_id=det["invoice_doc_id"],
                    document_presentation=f"Alış qaiməsi #{det['invoice_doc_id']}",
                    amount=float(det["amount"]),
                )
        else:
            write_supplier_balance(
                conn,
                recorder_type="CashVoucher",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=1,
                record_type=-1,
                liability_type="Liability",
                counterparty_id=doc["counterparty_id"],
                document_id=doc_id,
                document_presentation=f"Kassa məxaric {doc['number']}",
                amount=amount,
            )

    conn.execute("UPDATE doc_cash_voucher SET posted = 1 WHERE id = ?", (doc_id,))


def _post_bank_receipt(conn, doc_id):
    """BankReceipt təsdiqi:
    1. CashBalance (Receipt: NonCash)
    2. CustomerBalance (Expense: Liability)
    """
    doc = conn.execute("SELECT * FROM doc_bank_receipt WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Bank mədaxili tapılmadı: ID {doc_id}")

    amount = float(doc["payment_amount"])
    write_cash_balance(
        conn,
        recorder_type="BankReceipt",
        recorder_id=doc_id,
        recorder_number=doc["number"],
        period=doc["date"],
        line_number=1,
        record_type=1,  # Receipt (+Bank)
        bank_cash_account_id=doc["bank_account_id"],
        cash_type="NonCash",
        amount_cur=amount,
    )

    if doc["operation"] == "Customer" and doc["counterparty_id"]:
        details = conn.execute(
            "SELECT * FROM doc_bank_receipt_details WHERE doc_id = ?",
            (doc_id,),
        ).fetchall()
        if details:
            for idx, det in enumerate(details, start=1):
                write_customer_balance(
                    conn,
                    recorder_type="BankReceipt",
                    recorder_id=doc_id,
                    recorder_number=doc["number"],
                    period=doc["date"],
                    line_number=idx,
                    record_type=-1,
                    liability_type="Liability",
                    counterparty_id=doc["counterparty_id"],
                    document_id=det["invoice_doc_id"],
                    document_presentation=f"Satış qaiməsi #{det['invoice_doc_id']}",
                    amount=float(det["amount"]),
                )
        else:
            write_customer_balance(
                conn,
                recorder_type="BankReceipt",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=1,
                record_type=-1,
                liability_type="Liability",
                counterparty_id=doc["counterparty_id"],
                document_id=doc_id,
                document_presentation=f"Bank mədaxil {doc['number']}",
                amount=amount,
            )

    conn.execute("UPDATE doc_bank_receipt SET posted = 1 WHERE id = ?", (doc_id,))


def _post_bank_payment(conn, doc_id):
    """BankPayment təsdiqi:
    1. CashBalance (Expense: NonCash)
    2. SupplierBalance (Expense: Liability)
    """
    doc = conn.execute("SELECT * FROM doc_bank_payment WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Bank məxarici tapılmadı: ID {doc_id}")

    amount = float(doc["payment_amount"])
    write_cash_balance(
        conn,
        recorder_type="BankPayment",
        recorder_id=doc_id,
        recorder_number=doc["number"],
        period=doc["date"],
        line_number=1,
        record_type=-1,  # Expense (-Bank)
        bank_cash_account_id=doc["bank_account_id"],
        cash_type="NonCash",
        amount_cur=amount,
    )

    if doc["operation"] == "Supplier" and doc["counterparty_id"]:
        details = conn.execute(
            "SELECT * FROM doc_bank_payment_details WHERE doc_id = ?",
            (doc_id,),
        ).fetchall()
        if details:
            for idx, det in enumerate(details, start=1):
                write_supplier_balance(
                    conn,
                    recorder_type="BankPayment",
                    recorder_id=doc_id,
                    recorder_number=doc["number"],
                    period=doc["date"],
                    line_number=idx,
                    record_type=-1,
                    liability_type="Liability",
                    counterparty_id=doc["counterparty_id"],
                    document_id=det["invoice_doc_id"],
                    document_presentation=f"Alış qaiməsi #{det['invoice_doc_id']}",
                    amount=float(det["amount"]),
                )
        else:
            write_supplier_balance(
                conn,
                recorder_type="BankPayment",
                recorder_id=doc_id,
                recorder_number=doc["number"],
                period=doc["date"],
                line_number=1,
                record_type=-1,
                liability_type="Liability",
                counterparty_id=doc["counterparty_id"],
                document_id=doc_id,
                document_presentation=f"Bank məxaric {doc['number']}",
                amount=amount,
            )

    conn.execute("UPDATE doc_bank_payment SET posted = 1 WHERE id = ?", (doc_id,))


def _post_inventory_increase(conn, doc_id):
    """InventoryIncrease təsdiqi:
    1. InventoryInWarehouses (Receipt)
    2. InventoryCost (Receipt)
    """
    doc = conn.execute("SELECT * FROM doc_inventory_increase WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Malların mədaxili tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_inventory_increase_inventory WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    total_amount = 0.0
    for idx, line in enumerate(lines, start=1):
        qty = float(line["quantity"])
        amt = float(line["amount"])
        total_amount += amt

        write_inventory_in_warehouses(
            conn,
            recorder_type="InventoryIncrease",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
        )
        write_inventory_cost(
            conn,
            recorder_type="InventoryIncrease",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
            amount=amt,
        )

    conn.execute(
        "UPDATE doc_inventory_increase SET posted = 1, total = ? WHERE id = ?",
        (round(total_amount, 2), doc_id),
    )


def _post_inventory_transfer(conn, doc_id):
    """InventoryTransfer təsdiqi:
    1. InventoryInWarehouses (-Warehouse, +WarehouseReceiver)
    2. InventoryCost (-Warehouse, +WarehouseReceiver)
    """
    doc = conn.execute("SELECT * FROM doc_inventory_transfer WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Malların yerdəyişməsi tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_inventory_transfer_inventory WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    for idx, line in enumerate(lines, start=1):
        qty = float(line["quantity"])
        bal = get_inventory_balance(conn, line["product_id"], doc["warehouse_id"], as_of_date=doc["date"])
        unit_cost = bal["unit_cost"]
        cost_amt = round(qty * unit_cost, 2)

        # Göndərən anbar (- çıxış)
        write_inventory_in_warehouses(
            conn,
            recorder_type="InventoryTransfer",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=-1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
        )
        write_inventory_cost(
            conn,
            recorder_type="InventoryTransfer",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=-1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
            amount=cost_amt,
        )

        # Qəbul edən anbar (+ mədaxil)
        write_inventory_in_warehouses(
            conn,
            recorder_type="InventoryTransfer",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_receiver_id"],
            quantity=qty,
        )
        write_inventory_cost(
            conn,
            recorder_type="InventoryTransfer",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_receiver_id"],
            quantity=qty,
            amount=cost_amt,
        )

    conn.execute("UPDATE doc_inventory_transfer SET posted = 1 WHERE id = ?", (doc_id,))


def _post_inventory_write_off(conn, doc_id):
    """InventoryWriteOff təsdiqi:
    1. InventoryInWarehouses (- Expense)
    2. InventoryCost (- Expense)
    """
    doc = conn.execute("SELECT * FROM doc_inventory_write_off WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Malların silinməsi tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_inventory_write_off_inventory WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    for idx, line in enumerate(lines, start=1):
        qty = float(line["quantity"])
        bal = get_inventory_balance(conn, line["product_id"], doc["warehouse_id"], as_of_date=doc["date"])
        unit_cost = bal["unit_cost"]
        cost_amt = round(qty * unit_cost, 2)

        write_inventory_in_warehouses(
            conn,
            recorder_type="InventoryWriteOff",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=-1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
        )
        write_inventory_cost(
            conn,
            recorder_type="InventoryWriteOff",
            recorder_id=doc_id,
            recorder_number=doc["number"],
            period=doc["date"],
            line_number=idx,
            record_type=-1,
            product_id=line["product_id"],
            warehouse_id=doc["warehouse_id"],
            quantity=qty,
            amount=cost_amt,
        )

    conn.execute("UPDATE doc_inventory_write_off SET posted = 1 WHERE id = ?", (doc_id,))


def _post_prices_setup(conn, doc_id):
    """PricesSetupAuxiliary təsdiqi:
    Prices məlumat registrini yeniləyir.
    """
    doc = conn.execute("SELECT * FROM doc_prices_setup WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        raise PostingError(f"Qiymətlərin təyini tapılmadı: ID {doc_id}")

    lines = conn.execute(
        "SELECT * FROM doc_prices_setup_prices WHERE doc_id = ? ORDER BY line_number",
        (doc_id,),
    ).fetchall()

    for line in lines:
        set_product_price(conn, doc["price_type_id"], line["product_id"], line["new_price"])

    conn.execute("UPDATE doc_prices_setup SET posted = 1 WHERE id = ?", (doc_id,))


# ====================================================================
# SƏNƏDİN HƏRƏKƏTLƏRİ (1C: ДВИЖЕНИЯ ДОКУМЕНТА)
# ====================================================================

def get_document_records(conn, doc_type, doc_id):
    """Sənədin yaratdığı bütün registr qeydlərini qaytarır."""
    res = {}
    registers = {
        "CashBalance": ("accumreg_cash_balance", "SELECT r.*, c.description as account_name FROM accumreg_cash_balance r LEFT JOIN cat_cash_accounts c ON r.bank_cash_account_id = c.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "CustomerBalance": ("accumreg_customer_balance", "SELECT r.*, c.description as counterparty_name FROM accumreg_customer_balance r LEFT JOIN cat_counterparties c ON r.counterparty_id = c.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "SupplierBalance": ("accumreg_supplier_balance", "SELECT r.*, c.description as counterparty_name FROM accumreg_supplier_balance r LEFT JOIN cat_counterparties c ON r.counterparty_id = c.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "InventoryInWarehouses": ("accumreg_inventory_in_warehouses", "SELECT r.*, p.description as product_name, w.description as warehouse_name FROM accumreg_inventory_in_warehouses r LEFT JOIN cat_products p ON r.product_id = p.id LEFT JOIN cat_warehouses w ON r.warehouse_id = w.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "InventoryCost": ("accumreg_inventory_cost", "SELECT r.*, p.description as product_name, w.description as warehouse_name FROM accumreg_inventory_cost r LEFT JOIN cat_products p ON r.product_id = p.id LEFT JOIN cat_warehouses w ON r.warehouse_id = w.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "Sales": ("accumreg_sales", "SELECT r.*, c.description as counterparty_name, p.description as product_name FROM accumreg_sales r LEFT JOIN cat_counterparties c ON r.counterparty_id = c.id LEFT JOIN cat_products p ON r.product_id = p.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
        "Purchases": ("accumreg_purchases", "SELECT r.*, c.description as counterparty_name, p.description as product_name FROM accumreg_purchases r LEFT JOIN cat_counterparties c ON r.counterparty_id = c.id LEFT JOIN cat_products p ON r.product_id = p.id WHERE r.recorder_type = ? AND r.recorder_id = ?"),
    }

    for reg_name, (_, sql) in registers.items():
        rows = conn.execute(sql, (doc_type, doc_id)).fetchall()
        if rows:
            res[reg_name] = db.rows_to_dicts(rows)

    # Mühasibat yevmiyyə qeydləri
    try:
        jrows = conn.execute(
            "SELECT j.*, a.name AS account_name FROM acc_journal j "
            "LEFT JOIN acc_accounts a ON j.account_code = a.code "
            "WHERE j.recorder_type = ? AND j.recorder_id = ? ORDER BY j.id",
            (doc_type, doc_id),
        ).fetchall()
        if jrows:
            res["Journal (Yevmiyyə)"] = db.rows_to_dicts(jrows)
    except Exception:
        pass

    return res
