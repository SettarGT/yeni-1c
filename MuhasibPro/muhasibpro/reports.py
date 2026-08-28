# -*- coding: utf-8 -*-
"""1C:Jet Hesabatlar Mühərriki (Reports Engine).
KonfigürasyonaGöreRapor.txt hesabat strukturlarına tam uyğundur:
1. Dashboard (Rəhbər Paneli)
2. Sales (Satış Hesabatı)
3. Purchases (Alış Hesabatı)
4. ProfitOnSales (Satışdan Mənfəət)
5. CustomerBalance (Müştəri Borcları)
6. SupplierBalance (Təchizatçı Borcları)
7. StockStatement (Anbar Qalıqları və Hərəkəti)
8. AvailableStock (Mövcud Qalıqlar)
9. CashStatement (Kassa və Bank Hesabatı)
10. PriceList (Qiymət Siyahısı)
11. DocumentRegisterRecords (Sənədin Hərəkətləri)
12. UniversalReport (Universal Hesabat)
"""

from datetime import datetime
from . import db
from . import core


def get_dashboard_data(conn):
    """Rəhbər Paneli (Dashboard) üçün icmal göstəricilərini toplayır."""
    today = datetime.now().strftime("%Y-%m-%d")
    first_of_month = datetime.now().strftime("%Y-%m-01")

    # 1. Satış dövriyyəsi
    r_month = conn.execute(
        "SELECT COALESCE(SUM(amount), 0.0) AS net, COALESCE(SUM(vat_amount), 0.0) AS vat FROM accumreg_sales WHERE period >= ?",
        (first_of_month,),
    ).fetchone()
    month_sales = float(r_month["net"]) + float(r_month["vat"])

    r_today = conn.execute(
        "SELECT COALESCE(SUM(amount), 0.0) AS net, COALESCE(SUM(vat_amount), 0.0) AS vat FROM accumreg_sales WHERE period LIKE ?",
        (f"{today}%",),
    ).fetchone()
    today_sales = float(r_today["net"]) + float(r_today["vat"])

    # 2. Ümumi Mənfəət (Satış məbləği - Maya dəyəri)
    profit_rep = get_profit_on_sales_report(conn, filters={"date_from": first_of_month})
    month_profit = profit_rep.get("totals", {}).get("gross_profit", 0.0)

    # 3. Kassa və Bank Qalıqları
    r_cash = conn.execute(
        "SELECT COALESCE(SUM(record_type * amount_cur), 0.0) AS bal FROM accumreg_cash_balance WHERE cash_type = 'Cash'"
    ).fetchone()
    cash_bal = float(r_cash["bal"]) if r_cash else 0.0

    r_bank = conn.execute(
        "SELECT COALESCE(SUM(record_type * amount_cur), 0.0) AS bal FROM accumreg_cash_balance WHERE cash_type = 'NonCash'"
    ).fetchone()
    bank_bal = float(r_bank["bal"]) if r_bank else 0.0

    # 4. Debitor və Kreditor Borcları
    r_cust = conn.execute(
        "SELECT COALESCE(SUM(record_type * amount), 0.0) AS bal FROM accumreg_customer_balance"
    ).fetchone()
    customer_debt = float(r_cust["bal"]) if r_cust else 0.0

    r_supp = conn.execute(
        "SELECT COALESCE(SUM(record_type * amount), 0.0) AS bal FROM accumreg_supplier_balance"
    ).fetchone()
    supplier_debt = float(r_supp["bal"]) if r_supp else 0.0

    # 5. Anbar Qalıq Dəyəri
    r_inv = conn.execute(
        "SELECT COALESCE(SUM(record_type * amount), 0.0) AS val, COALESCE(SUM(record_type * quantity), 0.0) AS qty FROM accumreg_inventory_cost"
    ).fetchone()
    inventory_val = float(r_inv["val"]) if r_inv else 0.0

    # 6. Ən çox satılan məhsullar
    top_products_rows = conn.execute(
        """
        SELECT p.description AS product_name, SUM(s.quantity) AS total_qty, SUM(s.amount) AS total_amt
        FROM accumreg_sales s
        JOIN cat_products p ON s.product_id = p.id
        GROUP BY s.product_id
        ORDER BY total_amt DESC
        LIMIT 5
        """
    ).fetchall()
    top_products = db.rows_to_dicts(top_products_rows)

    # 7. Son sənədlər
    recent_docs = []
    doc_tables = [
        ("SalesInvoice", "doc_sales_invoice", "Satış qaiməsi"),
        ("SupplierInvoice", "doc_supplier_invoice", "Alış qaiməsi"),
        ("CashReceipt", "doc_cash_receipt", "Kassa mədaxil"),
        ("CashVoucher", "doc_cash_voucher", "Kassa məxaric"),
        ("BankReceipt", "doc_bank_receipt", "Bank mədaxil"),
        ("BankPayment", "doc_bank_payment", "Bank məxaric"),
        ("InventoryTransfer", "doc_inventory_transfer", "Yerdəyişmə"),
    ]
    for doc_type, tbl, title in doc_tables:
        amt_col = "total" if "total" in [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()] else "payment_amount"
        if amt_col not in [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]:
            amt_col = "0.0 AS total"
        else:
            amt_col = f"{amt_col} AS total"

        rows = conn.execute(
            f"SELECT id, '{doc_type}' AS doc_type, '{title}' AS doc_title, number, date, posted, {amt_col} FROM {tbl} ORDER BY date DESC, id DESC LIMIT 4"
        ).fetchall()
        recent_docs.extend(db.rows_to_dicts(rows))

    recent_docs.sort(key=lambda x: x["date"], reverse=True)
    recent_docs = recent_docs[:8]

    # 8. Qalıq xəbərdarlığı (az qalan mallar)
    low_stock_rows = conn.execute(
        """
        SELECT p.code, p.description AS product_name, w.description AS warehouse_name,
               SUM(r.record_type * r.quantity) AS current_qty
        FROM accumreg_inventory_in_warehouses r
        JOIN cat_products p ON r.product_id = p.id
        JOIN cat_warehouses w ON r.warehouse_id = w.id
        GROUP BY r.product_id, r.warehouse_id
        HAVING current_qty <= 5
        ORDER BY current_qty ASC
        LIMIT 6
        """
    ).fetchall()
    low_stock = db.rows_to_dicts(low_stock_rows)

    return {
        "metrics": {
            "today_sales": round(today_sales, 2),
            "month_sales": round(month_sales, 2),
            "month_profit": round(month_profit, 2),
            "cash_balance": round(cash_bal, 2),
            "bank_balance": round(bank_bal, 2),
            "total_liquid_funds": round(cash_bal + bank_bal, 2),
            "customer_debt": round(customer_debt, 2),
            "supplier_debt": round(supplier_debt, 2),
            "inventory_value": round(inventory_val, 2),
        },
        "top_products": top_products,
        "recent_docs": recent_docs,
        "low_stock": low_stock,
    }


def get_sales_report(conn, filters=None):
    """Satış Hesabatı (Sales report)."""
    where_parts = []
    params = []
    if filters:
        if filters.get("date_from"):
            where_parts.append("s.period >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            where_parts.append("s.period <= ?")
            params.append(filters["date_to"])
        if filters.get("counterparty_id"):
            where_parts.append("s.counterparty_id = ?")
            params.append(filters["counterparty_id"])
        if filters.get("product_id"):
            where_parts.append("s.product_id = ?")
            params.append(filters["product_id"])

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    sql = f"""
        SELECT s.period, s.recorder_number, s.sales_document_presentation,
               c.description AS customer_name, c.tin AS customer_tin,
               p.code AS product_code, p.description AS product_name, u.description AS unit_name,
               s.quantity, s.amount, s.vat_amount, (s.amount + s.vat_amount) AS total_amount
        FROM accumreg_sales s
        LEFT JOIN cat_counterparties c ON s.counterparty_id = c.id
        LEFT JOIN cat_products p ON s.product_id = p.id
        LEFT JOIN cat_units u ON p.unit_id = u.id
        {where_sql}
        ORDER BY s.period DESC, s.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    items = db.rows_to_dicts(rows)

    tot_qty = sum(i["quantity"] for i in items)
    tot_amt = sum(i["amount"] for i in items)
    tot_vat = sum(i["vat_amount"] for i in items)
    tot_total = sum(i["total_amount"] for i in items)

    return {
        "title": "Satış Hesabatı (Sales)",
        "items": items,
        "totals": {
            "quantity": round(tot_qty, 3),
            "amount": round(tot_amt, 2),
            "vat_amount": round(tot_vat, 2),
            "total_amount": round(tot_total, 2),
        },
    }


def get_purchases_report(conn, filters=None):
    """Alış Hesabatı (Purchases report)."""
    where_parts = []
    params = []
    if filters:
        if filters.get("date_from"):
            where_parts.append("p.period >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            where_parts.append("p.period <= ?")
            params.append(filters["date_to"])
        if filters.get("counterparty_id"):
            where_parts.append("p.counterparty_id = ?")
            params.append(filters["counterparty_id"])
        if filters.get("product_id"):
            where_parts.append("p.product_id = ?")
            params.append(filters["product_id"])

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    sql = f"""
        SELECT p.period, p.recorder_number, p.purchase_document_presentation,
               c.description AS supplier_name, c.tin AS supplier_tin,
               pr.code AS product_code, pr.description AS product_name, u.description AS unit_name,
               p.quantity, p.amount, p.vat_amount, (p.amount + p.vat_amount) AS total_amount
        FROM accumreg_purchases p
        LEFT JOIN cat_counterparties c ON p.counterparty_id = c.id
        LEFT JOIN cat_products pr ON p.product_id = pr.id
        LEFT JOIN cat_units u ON pr.unit_id = u.id
        {where_sql}
        ORDER BY p.period DESC, p.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    items = db.rows_to_dicts(rows)

    tot_qty = sum(i["quantity"] for i in items)
    tot_amt = sum(i["amount"] for i in items)
    tot_vat = sum(i["vat_amount"] for i in items)
    tot_total = sum(i["total_amount"] for i in items)

    return {
        "title": "Alış Hesabatı (Purchases)",
        "items": items,
        "totals": {
            "quantity": round(tot_qty, 3),
            "amount": round(tot_amt, 2),
            "vat_amount": round(tot_vat, 2),
            "total_amount": round(tot_total, 2),
        },
    }


def get_profit_on_sales_report(conn, filters=None):
    """Satışdan Mənfəət Hesabatı (Profit on sales): Satış gəliri vs Maya Dəyəri (COGS)."""
    where_parts = []
    params = []
    if filters:
        if filters.get("date_from"):
            where_parts.append("s.period >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            where_parts.append("s.period <= ?")
            params.append(filters["date_to"])
        if filters.get("counterparty_id"):
            where_parts.append("s.counterparty_id = ?")
            params.append(filters["counterparty_id"])
        if filters.get("product_id"):
            where_parts.append("s.product_id = ?")
            params.append(filters["product_id"])

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    # COGS accumreg_inventory_cost registrinin recorder_type='SalesInvoice' və record_type=-1 olan qeydlərindən çıxarılır
    sql = f"""
        SELECT s.period, s.recorder_number,
               c.description AS customer_name,
               p.code AS product_code, p.description AS product_name,
               s.quantity,
               s.amount AS sales_revenue,
               COALESCE(ABS(ic.amount), 0.0) AS cogs_amount
        FROM accumreg_sales s
        LEFT JOIN cat_counterparties c ON s.counterparty_id = c.id
        LEFT JOIN cat_products p ON s.product_id = p.id
        LEFT JOIN accumreg_inventory_cost ic ON ic.recorder_type = 'SalesInvoice'
             AND ic.recorder_id = s.sales_document_id
             AND ic.product_id = s.product_id
             AND ic.record_type = -1
        {where_sql}
        ORDER BY s.period DESC, s.id DESC
    """
    rows = conn.execute(sql, params).fetchall()
    items = []
    tot_revenue = 0.0
    tot_cogs = 0.0

    for r in rows:
        rev = float(r["sales_revenue"])
        cogs = float(r["cogs_amount"])
        profit = rev - cogs
        margin = (profit / rev * 100.0) if rev > 0 else 0.0

        tot_revenue += rev
        tot_cogs += cogs

        items.append({
            "period": r["period"],
            "recorder_number": r["recorder_number"],
            "customer_name": r["customer_name"],
            "product_code": r["product_code"],
            "product_name": r["product_name"],
            "quantity": float(r["quantity"]),
            "sales_revenue": round(rev, 2),
            "cogs_amount": round(cogs, 2),
            "gross_profit": round(profit, 2),
            "profit_margin": round(margin, 2),
        })

    tot_profit = tot_revenue - tot_cogs
    tot_margin = (tot_profit / tot_revenue * 100.0) if tot_revenue > 0 else 0.0

    return {
        "title": "Satışdan Mənfəət Hesabatı (Profit on sales)",
        "items": items,
        "totals": {
            "sales_revenue": round(tot_revenue, 2),
            "cogs_amount": round(tot_cogs, 2),
            "gross_profit": round(tot_profit, 2),
            "profit_margin": round(tot_margin, 2),
        },
    }


def get_customer_balance_report(conn, filters=None):
    """Müştəri Borcları Hesabatı (Customer balance)."""
    date_from = (filters or {}).get("date_from")
    date_to = (filters or {}).get("date_to")
    cust_id = (filters or {}).get("counterparty_id")

    where_cust = "WHERE c.customer = 1 AND c.is_deleted = 0"
    params = []
    if cust_id:
        where_cust += " AND c.id = ?"
        params.append(cust_id)

    customers = conn.execute(f"SELECT id, code, description, tin FROM cat_counterparties c {where_cust} ORDER BY description").fetchall()
    items = []
    total_opening = 0.0
    total_debit = 0.0
    total_credit = 0.0
    total_closing = 0.0

    for cust in customers:
        cid = cust["id"]

        # İlkin qalıq (< date_from)
        opening = 0.0
        if date_from:
            r_op = conn.execute(
                "SELECT COALESCE(SUM(record_type * amount), 0.0) AS bal FROM accumreg_customer_balance WHERE counterparty_id = ? AND period < ?",
                (cid, date_from),
            ).fetchone()
            opening = float(r_op["bal"]) if r_op else 0.0

        # Dövr üzrə dövriyyə
        p_where = ["counterparty_id = ?"]
        p_params = [cid]
        if date_from:
            p_where.append("period >= ?")
            p_params.append(date_from)
        if date_to:
            p_where.append("period <= ?")
            p_params.append(date_to)

        pw_sql = " AND ".join(p_where)
        r_turnover = conn.execute(
            f"""
            SELECT 
                COALESCE(SUM(CASE WHEN record_type = 1 THEN amount ELSE 0.0 END), 0.0) AS debit,
                COALESCE(SUM(CASE WHEN record_type = -1 THEN amount ELSE 0.0 END), 0.0) AS credit
            FROM accumreg_customer_balance
            WHERE {pw_sql}
            """,
            p_params,
        ).fetchone()

        debit = float(r_turnover["debit"]) if r_turnover else 0.0
        credit = float(r_turnover["credit"]) if r_turnover else 0.0

        if not date_from:
            # Əgər date_from verilməyibsə, birbaşa yekun qalıq
            closing = debit - credit
        else:
            closing = opening + debit - credit

        # Yalnız hərəkəti və ya qalığı olanları göstər
        if opening != 0.0 or debit != 0.0 or credit != 0.0 or closing != 0.0:
            items.append({
                "customer_id": cid,
                "customer_code": cust["code"],
                "customer_name": cust["description"],
                "customer_tin": cust["tin"],
                "opening_balance": round(opening, 2),
                "sales_amount": round(debit, 2),
                "paid_amount": round(credit, 2),
                "closing_balance": round(closing, 2),
            })
            total_opening += opening
            total_debit += debit
            total_credit += credit
            total_closing += closing

    return {
        "title": "Müştəri Borcları Hesabatı (Customer balance)",
        "items": items,
        "totals": {
            "opening_balance": round(total_opening, 2),
            "sales_amount": round(total_debit, 2),
            "paid_amount": round(total_credit, 2),
            "closing_balance": round(total_closing, 2),
        },
    }


def get_supplier_balance_report(conn, filters=None):
    """Təchizatçı Borcları Hesabatı (Supplier balance)."""
    date_from = (filters or {}).get("date_from")
    date_to = (filters or {}).get("date_to")
    supp_id = (filters or {}).get("counterparty_id")

    where_supp = "WHERE c.supplier = 1 AND c.is_deleted = 0"
    params = []
    if supp_id:
        where_supp += " AND c.id = ?"
        params.append(supp_id)

    suppliers = conn.execute(f"SELECT id, code, description, tin FROM cat_counterparties c {where_supp} ORDER BY description").fetchall()
    items = []
    total_opening = 0.0
    total_purchases = 0.0
    total_payments = 0.0
    total_closing = 0.0

    for supp in suppliers:
        sid = supp["id"]

        opening = 0.0
        if date_from:
            r_op = conn.execute(
                "SELECT COALESCE(SUM(record_type * amount), 0.0) AS bal FROM accumreg_supplier_balance WHERE counterparty_id = ? AND period < ?",
                (sid, date_from),
            ).fetchone()
            opening = float(r_op["bal"]) if r_op else 0.0

        p_where = ["counterparty_id = ?"]
        p_params = [sid]
        if date_from:
            p_where.append("period >= ?")
            p_params.append(date_from)
        if date_to:
            p_where.append("period <= ?")
            p_params.append(date_to)

        pw_sql = " AND ".join(p_where)
        r_turnover = conn.execute(
            f"""
            SELECT 
                COALESCE(SUM(CASE WHEN record_type = 1 THEN amount ELSE 0.0 END), 0.0) AS credit,
                COALESCE(SUM(CASE WHEN record_type = -1 THEN amount ELSE 0.0 END), 0.0) AS debit
            FROM accumreg_supplier_balance
            WHERE {pw_sql}
            """,
            p_params,
        ).fetchone()

        purchases = float(r_turnover["credit"]) if r_turnover else 0.0
        payments = float(r_turnover["debit"]) if r_turnover else 0.0

        if not date_from:
            closing = purchases - payments
        else:
            closing = opening + purchases - payments

        if opening != 0.0 or purchases != 0.0 or payments != 0.0 or closing != 0.0:
            items.append({
                "supplier_id": sid,
                "supplier_code": supp["code"],
                "supplier_name": supp["description"],
                "supplier_tin": supp["tin"],
                "opening_balance": round(opening, 2),
                "purchases_amount": round(purchases, 2),
                "paid_amount": round(payments, 2),
                "closing_balance": round(closing, 2),
            })
            total_opening += opening
            total_purchases += purchases
            total_payments += payments
            total_closing += closing

    return {
        "title": "Təchizatçı Borcları Hesabatı (Supplier balance)",
        "items": items,
        "totals": {
            "opening_balance": round(total_opening, 2),
            "purchases_amount": round(total_purchases, 2),
            "paid_amount": round(total_payments, 2),
            "closing_balance": round(total_closing, 2),
        },
    }


def get_stock_statement_report(conn, filters=None):
    """Anbar Qalıqları və Dövriyyəsi Hesabatı (Stock statement)."""
    date_from = (filters or {}).get("date_from")
    date_to = (filters or {}).get("date_to")
    wh_id = (filters or {}).get("warehouse_id")
    p_id = (filters or {}).get("product_id")

    where_parts = []
    params = []
    if wh_id:
        where_parts.append("w.id = ?")
        params.append(wh_id)
    if p_id:
        where_parts.append("p.id = ?")
        params.append(p_id)

    wh_filter = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    # Bütün aktiv məhsul və anbar cütlükləri
    pairs_sql = f"""
        SELECT DISTINCT r.warehouse_id, r.product_id, w.description AS warehouse_name,
               p.code AS product_code, p.description AS product_name, u.description AS unit_name
        FROM accumreg_inventory_cost r
        JOIN cat_warehouses w ON r.warehouse_id = w.id
        JOIN cat_products p ON r.product_id = p.id
        LEFT JOIN cat_units u ON p.unit_id = u.id
        {wh_filter}
        ORDER BY w.description, p.description
    """
    pairs = conn.execute(pairs_sql, params).fetchall()
    items = []

    totals = {
        "open_qty": 0.0, "open_amt": 0.0,
        "in_qty": 0.0, "in_amt": 0.0,
        "out_qty": 0.0, "out_amt": 0.0,
        "close_qty": 0.0, "close_amt": 0.0,
    }

    for pr in pairs:
        wid = pr["warehouse_id"]
        pid = pr["product_id"]

        # 1. Opening
        open_qty, open_amt = 0.0, 0.0
        if date_from:
            r_op = conn.execute(
                """
                SELECT COALESCE(SUM(record_type * quantity), 0.0) AS q,
                       COALESCE(SUM(record_type * amount), 0.0) AS a
                FROM accumreg_inventory_cost
                WHERE warehouse_id = ? AND product_id = ? AND period < ?
                """,
                (wid, pid, date_from),
            ).fetchone()
            open_qty = float(r_op["q"]) if r_op else 0.0
            open_amt = float(r_op["a"]) if r_op else 0.0

        # 2. Inflow / Outflow in period
        conds = ["warehouse_id = ?", "product_id = ?"]
        cparams = [wid, pid]
        if date_from:
            conds.append("period >= ?")
            cparams.append(date_from)
        if date_to:
            conds.append("period <= ?")
            cparams.append(date_to)

        cond_sql = " AND ".join(conds)
        r_turn = conn.execute(
            f"""
            SELECT 
                COALESCE(SUM(CASE WHEN record_type = 1 THEN quantity ELSE 0.0 END), 0.0) AS in_q,
                COALESCE(SUM(CASE WHEN record_type = 1 THEN amount ELSE 0.0 END), 0.0) AS in_a,
                COALESCE(SUM(CASE WHEN record_type = -1 THEN quantity ELSE 0.0 END), 0.0) AS out_q,
                COALESCE(SUM(CASE WHEN record_type = -1 THEN amount ELSE 0.0 END), 0.0) AS out_a
            FROM accumreg_inventory_cost
            WHERE {cond_sql}
            """,
            cparams,
        ).fetchone()

        in_qty = float(r_turn["in_q"]) if r_turn else 0.0
        in_amt = float(r_turn["in_a"]) if r_turn else 0.0
        out_qty = float(r_turn["out_q"]) if r_turn else 0.0
        out_amt = float(r_turn["out_a"]) if r_turn else 0.0

        close_qty = open_qty + in_qty - out_qty
        close_amt = open_amt + in_amt - out_amt

        if open_qty != 0.0 or in_qty != 0.0 or out_qty != 0.0 or close_qty != 0.0:
            items.append({
                "warehouse_name": pr["warehouse_name"],
                "product_code": pr["product_code"],
                "product_name": pr["product_name"],
                "unit_name": pr["unit_name"],
                "open_qty": round(open_qty, 3),
                "open_amt": round(open_amt, 2),
                "in_qty": round(in_qty, 3),
                "in_amt": round(in_amt, 2),
                "out_qty": round(out_qty, 3),
                "out_amt": round(out_amt, 2),
                "close_qty": round(close_qty, 3),
                "close_amt": round(close_amt, 2),
            })
            totals["open_qty"] += open_qty
            totals["open_amt"] += open_amt
            totals["in_qty"] += in_qty
            totals["in_amt"] += in_amt
            totals["out_qty"] += out_qty
            totals["out_amt"] += out_amt
            totals["close_qty"] += close_qty
            totals["close_amt"] += close_amt

    return {
        "title": "Anbar Qalıqları və Hərəkəti (Stock statement)",
        "items": items,
        "totals": {k: round(v, 2 if "amt" in k else 3) for k, v in totals.items()},
    }


def get_available_stock_report(conn, filters=None):
    """Mövcud Qalıqlar Hesabatı (Available stock)."""
    where_parts = []
    params = []
    if filters:
        if filters.get("warehouse_id"):
            where_parts.append("r.warehouse_id = ?")
            params.append(filters["warehouse_id"])
        if filters.get("product_id"):
            where_parts.append("r.product_id = ?")
            params.append(filters["product_id"])

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    sql = f"""
        SELECT w.description AS warehouse_name, p.code AS product_code,
               p.description AS product_name, u.description AS unit_name,
               SUM(r.record_type * r.quantity) AS available_quantity,
               SUM(r.record_type * r.amount) AS total_cost
        FROM accumreg_inventory_cost r
        JOIN cat_warehouses w ON r.warehouse_id = w.id
        JOIN cat_products p ON r.product_id = p.id
        LEFT JOIN cat_units u ON p.unit_id = u.id
        {where_sql}
        GROUP BY r.warehouse_id, r.product_id
        HAVING available_quantity != 0.0 OR total_cost != 0.0
        ORDER BY w.description, p.description
    """
    rows = conn.execute(sql, params).fetchall()
    items = []
    tot_qty = 0.0
    tot_cost = 0.0

    for r in rows:
        qty = float(r["available_quantity"])
        cost = float(r["total_cost"])
        unit_cost = (cost / qty) if qty > 0 else 0.0
        tot_qty += qty
        tot_cost += cost

        items.append({
            "warehouse_name": r["warehouse_name"],
            "product_code": r["product_code"],
            "product_name": r["product_name"],
            "unit_name": r["unit_name"],
            "available_quantity": round(qty, 3),
            "unit_cost": round(unit_cost, 2),
            "total_cost": round(cost, 2),
        })

    return {
        "title": "Mövcud Qalıqlar (Available stock)",
        "items": items,
        "totals": {
            "available_quantity": round(tot_qty, 3),
            "total_cost": round(tot_cost, 2),
        },
    }


def get_cash_statement_report(conn, filters=None):
    """Kassa və Bank Hesabatı (Cash statement)."""
    date_from = (filters or {}).get("date_from")
    date_to = (filters or {}).get("date_to")
    cash_type = (filters or {}).get("cash_type")

    where_parts = []
    params = []
    if cash_type:
        where_parts.append("cash_type = ?")
        params.append(cash_type)

    where_sql = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""

    # Unikal kassa/bank hesabları
    accs = conn.execute(
        f"SELECT DISTINCT bank_cash_account_id, cash_type FROM accumreg_cash_balance {where_sql}"
    ).fetchall()

    items = []
    totals = {"open": 0.0, "receipt": 0.0, "expense": 0.0, "close": 0.0}

    for ac in accs:
        acc_id = ac["bank_cash_account_id"]
        c_type = ac["cash_type"]

        if c_type == "Cash":
            r_acc = conn.execute("SELECT description FROM cat_cash_accounts WHERE id = ?", (acc_id,)).fetchone()
            acc_name = r_acc["description"] if r_acc else f"Kassa #{acc_id}"
        else:
            r_acc = conn.execute("SELECT description FROM cat_bank_accounts WHERE id = ?", (acc_id,)).fetchone()
            acc_name = r_acc["description"] if r_acc else f"Bank #{acc_id}"

        # 1. Opening
        open_bal = 0.0
        if date_from:
            r_op = conn.execute(
                """
                SELECT COALESCE(SUM(record_type * amount_cur), 0.0) AS bal
                FROM accumreg_cash_balance
                WHERE bank_cash_account_id = ? AND cash_type = ? AND period < ?
                """,
                (acc_id, c_type, date_from),
            ).fetchone()
            open_bal = float(r_op["bal"]) if r_op else 0.0

        # 2. Period turnovers
        conds = ["bank_cash_account_id = ?", "cash_type = ?"]
        cparams = [acc_id, c_type]
        if date_from:
            conds.append("period >= ?")
            cparams.append(date_from)
        if date_to:
            conds.append("period <= ?")
            cparams.append(date_to)

        cond_sql = " AND ".join(conds)
        r_turn = conn.execute(
            f"""
            SELECT 
                COALESCE(SUM(CASE WHEN record_type = 1 THEN amount_cur ELSE 0.0 END), 0.0) AS rcpt,
                COALESCE(SUM(CASE WHEN record_type = -1 THEN amount_cur ELSE 0.0 END), 0.0) AS exp
            FROM accumreg_cash_balance
            WHERE {cond_sql}
            """,
            cparams,
        ).fetchone()

        rcpt = float(r_turn["rcpt"]) if r_turn else 0.0
        exp = float(r_turn["exp"]) if r_turn else 0.0
        close_bal = open_bal + rcpt - exp

        items.append({
            "account_name": acc_name,
            "cash_type": "Kassa (Nağd)" if c_type == "Cash" else "Bank (Nağdsız)",
            "opening_balance": round(open_bal, 2),
            "receipt_amount": round(rcpt, 2),
            "expense_amount": round(exp, 2),
            "closing_balance": round(close_bal, 2),
        })
        totals["open"] += open_bal
        totals["receipt"] += rcpt
        totals["expense"] += exp
        totals["close"] += close_bal

    return {
        "title": "Kassa və Bank Hesabatı (Cash statement)",
        "items": items,
        "totals": {
            "opening_balance": round(totals["open"], 2),
            "receipt_amount": round(totals["receipt"], 2),
            "expense_amount": round(totals["expense"], 2),
            "closing_balance": round(totals["close"], 2),
        },
    }


def get_price_list_report(conn, filters=None):
    """Qiymət Siyahısı Hesabatı (Price list)."""
    pt_id = (filters or {}).get("price_type_id")
    where_parts = ["p.is_deleted = 0"]
    params = []
    if pt_id:
        where_parts.append("pr.price_type_id = ?")
        params.append(pt_id)

    where_sql = "WHERE " + " AND ".join(where_parts)

    sql = f"""
        SELECT pt.description AS price_type_name, p.code AS product_code,
               p.description AS product_name, u.description AS unit_name,
               vr.description AS vat_rate_name, COALESCE(pr.price, 0.0) AS price
        FROM cat_products p
        LEFT JOIN inforeg_prices pr ON pr.product_id = p.id
        LEFT JOIN cat_price_types pt ON pr.price_type_id = pt.id
        LEFT JOIN cat_units u ON p.unit_id = u.id
        LEFT JOIN cat_vat_rates vr ON p.vat_rate_id = vr.id
        {where_sql}
        ORDER BY pt.description, p.description
    """
    rows = conn.execute(sql, params).fetchall()
    return {
        "title": "Qiymət Siyahısı (Price list)",
        "items": db.rows_to_dicts(rows),
    }


def get_universal_report(conn, table_name, filters=None, order_by=None):
    """Universal Hesabat (Universal report): İstənilən cədvəli dinamik filtrləyir."""
    allowed_tables = [
        "cat_companies", "cat_counterparties", "cat_products", "cat_warehouses",
        "cat_price_types", "cat_currencies", "cat_bank_accounts", "cat_cash_accounts",
        "accumreg_cash_balance", "accumreg_customer_balance", "accumreg_supplier_balance",
        "accumreg_inventory_in_warehouses", "accumreg_inventory_cost", "accumreg_sales",
        "accumreg_purchases", "doc_sales_invoice", "doc_supplier_invoice", "doc_cash_receipt",
        "doc_cash_voucher", "doc_bank_receipt", "doc_bank_payment",
    ]
    if table_name not in allowed_tables:
        raise ValueError(f"İcazə verilməyən cədvəl: {table_name}")

    where_sql = ""
    params = []
    if filters:
        clauses = []
        for k, v in filters.items():
            if v is not None:
                clauses.append(f"{k} = ?")
                params.append(v)
        if clauses:
            where_sql = "WHERE " + " AND ".join(clauses)

    order_sql = f"ORDER BY {order_by}" if order_by else "ORDER BY id DESC"
    sql = f"SELECT * FROM {table_name} {where_sql} {order_sql} LIMIT 200"
    rows = conn.execute(sql, params).fetchall()
    return {
        "title": f"Universal Hesabat: {table_name}",
        "table": table_name,
        "count": len(rows),
        "items": db.rows_to_dicts(rows),
    }
