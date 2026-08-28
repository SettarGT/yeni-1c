# -*- coding: utf-8 -*-
"""AGA — İkili yazılış (double-entry) mühasibat modulu.

Azərbaycan Respublikası Milli Hesablar Planı (chart.py) əsasında:
  * Hesablar planının avtomatik yaradılması
  * Sənədlər təsdiqlənəndə avtomatik yevmiyyə (müxabirələşmə) yazılışı
  * Baş kitab, dönmə balansı, balans və mənfəət/zərər hesabatları

Bütün qeydlər "acc_journal" cədvəlində saxlanılır. Hər sənədin öz
registrlərə yazdığı hərəkətlərə uyğun olaraq müxabirələşmə aparılır.
"""

from . import chart


# ====================================================================
# HESABLAR PLANI
# ====================================================================

def ensure_chart(conn):
    """Hesablar planını acc_accounts cədvəlinə yükləyir (idempotent)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS acc_accounts (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,      -- A / P / AP / X
            kind TEXT NOT NULL,      -- balance / pnl / offbalance
            section TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS acc_journal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT NOT NULL,
            account_code TEXT NOT NULL,
            debit REAL NOT NULL DEFAULT 0.0,
            credit REAL NOT NULL DEFAULT 0.0,
            description TEXT,
            recorder_type TEXT,
            recorder_id INTEGER,
            recorder_number TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_acc_journal_account ON acc_journal(account_code, entry_date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_acc_journal_rec ON acc_journal(recorder_type, recorder_id)")

    for (code, name, typ, kind, section) in chart.CHART:
        conn.execute(
            "INSERT OR IGNORE INTO acc_accounts (code, name, type, kind, section) VALUES (?, ?, ?, ?, ?)",
            (code, name, typ, kind, section),
        )
    conn.commit()


# ====================================================================
# DEFAUld müxabirələşmə hesabları (AR Milli Hesablar Planı)
# ====================================================================

ACCOUNTS = {
    "customer": "62",        # Alıcılar və sifarişçilərlə hesablaşmalar
    "supplier": "60",        # Malsatan və podratçılarla hesablaşmalar
    "cash": "50.1",          # Kassa — milli valyuta
    "bank": "51",            # Hesablaşma hesabı
    "sales": "46.1",         # Satış gəliri (ƏDV-yə cəlb edilən)
    "vat_output": "68.1",    # ƏDV (büdcəyə ödəniləcək)
    "goods": "41.1",         # Anbarda olan mallar
    "service_expense": "26", # Ümumtəsərrüfat xərcləri
    "vat_input_goods": "19.1",
    "vat_input_services": "19.2",
    "other": "80",           # Mənfəət və zərər
    "misc": "76",            # Müxtəlif debitor/kreditorlar
}


def _acct(name):
    return ACCOUNTS.get(name, "80")


# ====================================================================
# YEVMIYYƏ YAZILIŞI (JOURNAL)
# ====================================================================

def clear_document_accounting(conn, recorder_type, recorder_id):
    """Sənədə aid yevmiyyə qeydlərini təmizləyir."""
    conn.execute(
        "DELETE FROM acc_journal WHERE recorder_type = ? AND recorder_id = ?",
        (recorder_type, recorder_id),
    )


def add_journal(conn, entry_date, account_code, debit, credit, description,
                recorder_type=None, recorder_id=None, recorder_number=None):
    """Yevmiyyəyə bir sətir yazır."""
    conn.execute(
        """
        INSERT INTO acc_journal (
            entry_date, account_code, debit, credit, description,
            recorder_type, recorder_id, recorder_number
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (entry_date, account_code, round(float(debit), 2), round(float(credit), 2),
         description, recorder_type, recorder_id, recorder_number),
    )


def _entry(conn, date, lines, recorder_type, recorder_id, recorder_number, description):
    """Balanslaşdırılmış yevmiyyə qeydi yazır. lines = [(account, debit, credit), ...]"""
    for account, debit, credit in lines:
        add_journal(conn, date, account, debit, credit, description,
                    recorder_type, recorder_id, recorder_number)


# ====================================================================
# SƏNƏDLƏRİN AVTOMATİK MÜXABİRƏLƏŞMƏSİ
# ====================================================================

def post_document_accounting(conn, doc_type, doc_id):
    """Təsdiqlənmiş sənəd üçün avtomatik yevmiyyə qeydləri yaradır."""
    ensure_chart(conn)
    clear_document_accounting(conn, doc_type, doc_id)

    handlers = {
        "SalesInvoice": _post_sales_invoice,
        "SupplierInvoice": _post_supplier_invoice,
        "CashReceipt": _post_cash_receipt,
        "CashVoucher": _post_cash_voucher,
        "BankReceipt": _post_bank_receipt,
        "BankPayment": _post_bank_payment,
        "InventoryIncrease": _post_inventory_increase,
        "InventoryWriteOff": _post_inventory_write_off,
    }
    fn = handlers.get(doc_type)
    if fn:
        fn(conn, doc_id)


def _post_sales_invoice(conn, doc_id):
    """Satış qaiməsi: Dr 62 / Cr 46.1 (gəlir) / Cr 68.1 (ƏDV) + maya dəyəri."""
    doc = conn.execute("SELECT * FROM doc_sales_invoice WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return

    total = float(doc["total"] or 0.0)
    # Satış registrindən xalis gəlir və ƏDV
    srow = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS net, COALESCE(SUM(vat_amount),0) AS vat "
        "FROM accumreg_sales WHERE recorder_type='SalesInvoice' AND recorder_id=?",
        (doc_id,),
    ).fetchone()
    net = float(srow["net"]) if srow else 0.0
    vat = float(srow["vat"]) if srow else 0.0
    # Maya dəyəri (COGS) — anbar maya dəyəri registrindəki çıxışlar
    crow = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS cogs FROM accumreg_inventory_cost "
        "WHERE recorder_type='SalesInvoice' AND recorder_id=? AND record_type=-1",
        (doc_id,),
    ).fetchone()
    cogs = float(crow["cogs"]) if crow else 0.0

    desc = f"Satış qaiməsi {doc['number']} ({doc['date']})"
    _entry(conn, doc["date"], [
        (_acct("customer"), total, 0),
        (_acct("sales"), 0, net),
        (_acct("vat_output"), 0, vat),
    ], "SalesInvoice", doc_id, doc["number"], desc)

    if cogs:
        _entry(conn, doc["date"], [
            (_acct("sales"), cogs, 0),
            (_acct("goods"), 0, cogs),
        ], "SalesInvoice", doc_id, doc["number"], desc + " — maya dəyəri")


def _post_supplier_invoice(conn, doc_id):
    """Alış qaiməsi: Dr 41.1 (mallar) / Dr 26 (xidmət) / Dr 19.x (ƏDV) / Cr 60."""
    doc = conn.execute("SELECT * FROM doc_supplier_invoice WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return

    lines = conn.execute(
        "SELECT l.*, p.product_type FROM doc_supplier_invoice_inventory l "
        "LEFT JOIN cat_products p ON l.product_id = p.id WHERE l.doc_id = ?",
        (doc_id,),
    ).fetchall()

    total = float(doc["total"] or 0.0)
    goods_net = 0.0
    service_net = 0.0
    vat_goods = 0.0
    vat_services = 0.0
    for line in lines:
        amt = float(line["amount"] or 0.0)
        vat = float(line["vat_amount"] or 0.0)
        if (line["product_type"] or "Inventory") == "Service":
            service_net += amt
            vat_services += vat
        else:
            goods_net += amt
            vat_goods += vat

    desc = f"Alış qaiməsi {doc['number']} ({doc['date']})"
    lines_out = []
    if goods_net:
        lines_out.append((_acct("goods"), goods_net, 0))
    if service_net:
        lines_out.append((_acct("service_expense"), service_net, 0))
    if vat_goods:
        lines_out.append((_acct("vat_input_goods"), vat_goods, 0))
    if vat_services:
        lines_out.append((_acct("vat_input_services"), vat_services, 0))
    lines_out.append((_acct("supplier"), 0, total))
    _entry(conn, doc["date"], lines_out, "SupplierInvoice", doc_id, doc["number"], desc)


def _post_cash_receipt(conn, doc_id):
    """Kassa mədaxili: Dr 50.1 / Cr 62 (müştəri) və ya Cr 76."""
    doc = conn.execute("SELECT * FROM doc_cash_receipt WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    amount = float(doc["payment_amount"] or 0.0)
    credit_acct = _acct("customer") if doc["operation"] == "Customer" and doc["counterparty_id"] else _acct("misc")
    _entry(conn, doc["date"], [
        (_acct("cash"), amount, 0),
        (credit_acct, 0, amount),
    ], "CashReceipt", doc_id, doc["number"], f"Kassa mədaxil {doc['number']}")


def _post_cash_voucher(conn, doc_id):
    """Kassa məxarici: Dr 60 (təchizatçı) / Cr 50.1."""
    doc = conn.execute("SELECT * FROM doc_cash_voucher WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    amount = float(doc["payment_amount"] or 0.0)
    debit_acct = _acct("supplier") if doc["operation"] == "Supplier" and doc["counterparty_id"] else _acct("misc")
    _entry(conn, doc["date"], [
        (debit_acct, amount, 0),
        (_acct("cash"), 0, amount),
    ], "CashVoucher", doc_id, doc["number"], f"Kassa məxaric {doc['number']}")


def _post_bank_receipt(conn, doc_id):
    """Bank mədaxili: Dr 51 / Cr 62 və ya Cr 76."""
    doc = conn.execute("SELECT * FROM doc_bank_receipt WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    amount = float(doc["payment_amount"] or 0.0)
    credit_acct = _acct("customer") if doc["operation"] == "Customer" and doc["counterparty_id"] else _acct("misc")
    _entry(conn, doc["date"], [
        (_acct("bank"), amount, 0),
        (credit_acct, 0, amount),
    ], "BankReceipt", doc_id, doc["number"], f"Bank mədaxil {doc['number']}")


def _post_bank_payment(conn, doc_id):
    """Bank məxarici: Dr 60 / Cr 51."""
    doc = conn.execute("SELECT * FROM doc_bank_payment WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    amount = float(doc["payment_amount"] or 0.0)
    debit_acct = _acct("supplier") if doc["operation"] == "Supplier" and doc["counterparty_id"] else _acct("misc")
    _entry(conn, doc["date"], [
        (debit_acct, amount, 0),
        (_acct("bank"), 0, amount),
    ], "BankPayment", doc_id, doc["number"], f"Bank məxaric {doc['number']}")


def _post_inventory_increase(conn, doc_id):
    """Anbar mədaxili (sayım artığı): Dr 41.1 / Cr 80."""
    doc = conn.execute("SELECT * FROM doc_inventory_increase WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    amount = float(doc["total"] or 0.0)
    _entry(conn, doc["date"], [
        (_acct("goods"), amount, 0),
        (_acct("other"), 0, amount),
    ], "InventoryIncrease", doc_id, doc["number"], f"Anbar mədaxili {doc['number']}")


def _post_inventory_write_off(conn, doc_id):
    """Anbar silinməsi (sayım əskiyi): Dr 80 / Cr 41.1."""
    doc = conn.execute("SELECT * FROM doc_inventory_write_off WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        return
    crow = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS cost FROM accumreg_inventory_cost "
        "WHERE recorder_type='InventoryWriteOff' AND recorder_id=? AND record_type=-1",
        (doc_id,),
    ).fetchone()
    amount = float(crow["cost"]) if crow else 0.0
    if amount:
        _entry(conn, doc["date"], [
            (_acct("other"), amount, 0),
            (_acct("goods"), 0, amount),
        ], "InventoryWriteOff", doc_id, doc["number"], f"Anbar silinməsi {doc['number']}")


# ====================================================================
# HESABATLAR (BAŞ KİTAB, DÖNMƏ BALANSI, BALANS, MƏNFƏƏT/ZƏRƏR)
# ====================================================================

def _balance_sql(date_from=None, date_to=None):
    """Dövr üzrə hesab qalıqları/dövriyyələri üçün WHERE + parametrlər."""
    where = []
    params = []
    if date_from:
        where.append("entry_date >= ?")
        params.append(date_from)
    if date_to:
        where.append("entry_date <= ?")
        params.append(date_to)
    return (" WHERE " + " AND ".join(where) if where else ""), params


def get_accounts(conn, include_offbalance=False):
    rows = conn.execute("SELECT code, name, type, kind, section FROM acc_accounts ORDER BY code").fetchall()
    out = []
    for r in rows:
        if r["kind"] == "offbalance" and not include_offbalance:
            continue
        out.append(dict(r))
    return out


def get_trial_balance(conn, date_from=None, date_to=None):
    """Dönmə balansı (trial balance) — hər hesab üzrə açılış, dövriyyə, son qalıq."""
    ensure_chart(conn)
    items = []
    for acc in get_accounts(conn):
        code = acc["code"]
        # Açılış qalığı (date_from-dan əvvəl)
        if date_from:
            op = conn.execute(
                "SELECT COALESCE(SUM(debit),0) d, COALESCE(SUM(credit),0) c "
                "FROM acc_journal WHERE account_code=? AND entry_date < ?",
                (code, date_from),
            ).fetchone()
        else:
            op = conn.execute(
                "SELECT 0 d, 0 c"
            ).fetchone()
        opening_debit = float(op["d"]) if op else 0.0
        opening_credit = float(op["c"]) if op else 0.0

        where, params = _balance_sql(date_from, date_to)
        tr = conn.execute(
            f"SELECT COALESCE(SUM(debit),0) d, COALESCE(SUM(credit),0) c "
            f"FROM acc_journal WHERE account_code=? {where}",
            (code, *params),
        ).fetchone()
        turn_debit = float(tr["d"]) if tr else 0.0
        turn_credit = float(tr["c"]) if tr else 0.0

        closing_net = (opening_debit - opening_credit) + (turn_debit - turn_credit)
        closing_debit = max(closing_net, 0.0)
        closing_credit = max(-closing_net, 0.0)

        items.append({
            "code": code,
            "name": acc["name"],
            "type": acc["type"],
            "section": acc["section"],
            "opening_debit": round(opening_debit, 2),
            "opening_credit": round(opening_credit, 2),
            "turnover_debit": round(turn_debit, 2),
            "turnover_credit": round(turn_credit, 2),
            "closing_debit": round(closing_debit, 2),
            "closing_credit": round(closing_credit, 2),
        })

    totals = {
        "opening_debit": round(sum(i["opening_debit"] for i in items), 2),
        "opening_credit": round(sum(i["opening_credit"] for i in items), 2),
        "turnover_debit": round(sum(i["turnover_debit"] for i in items), 2),
        "turnover_credit": round(sum(i["turnover_credit"] for i in items), 2),
        "closing_debit": round(sum(i["closing_debit"] for i in items), 2),
        "closing_credit": round(sum(i["closing_credit"] for i in items), 2),
    }
    return {"items": items, "totals": totals}


def get_general_ledger(conn, account_code, date_from=None, date_to=None):
    """Baş kitab — bir hesab üzrə bütün yevmiyyə qeydləri + cari qalıq."""
    ensure_chart(conn)
    where, params = _balance_sql(date_from, date_to)
    rows = conn.execute(
        f"SELECT * FROM acc_journal WHERE account_code=? {where} ORDER BY entry_date, id",
        (account_code, *params),
    ).fetchall()

    running = 0.0
    items = []
    for r in rows:
        running += float(r["debit"]) - float(r["credit"])
        items.append({
            "date": r["entry_date"],
            "description": r["description"],
            "recorder_type": r["recorder_type"],
            "recorder_number": r["recorder_number"],
            "debit": round(float(r["debit"]), 2),
            "credit": round(float(r["credit"]), 2),
            "balance": round(running, 2),
        })

    acc = conn.execute("SELECT * FROM acc_accounts WHERE code = ?", (account_code,)).fetchone()
    return {
        "account": dict(acc) if acc else {"code": account_code, "name": ""},
        "items": items,
        "closing_balance": round(running, 2),
    }


def get_balance_sheet(conn, date_to=None):
    """Balans hesabatı — aktivlər, öhdəliklər və kapital."""
    ensure_chart(conn)
    where, params = _balance_sql(None, date_to)

    def net(code):
        """Hesab üzrə net qalıq (debit - credit) — dəqiq uyğunluqla."""
        row = conn.execute(
            f"SELECT COALESCE(SUM(debit - credit),0) n FROM acc_journal "
            f"WHERE account_code = ? {where}",
            (code, *params),
        ).fetchone()
        return float(row["n"]) if row else 0.0

    assets = []
    liabilities = []
    equity = []
    for acc in get_accounts(conn):
        if acc["kind"] != "balance":
            continue
        n = net(acc["code"])
        if acc["type"] == "A":
            if abs(n) > 0.004:
                assets.append((acc["code"], acc["name"], round(n, 2)))
        elif acc["type"] == "P":
            # Öhdəlik kimi kredit qalığı müsbət göstərilir
            if abs(n) > 0.004:
                liabilities.append((acc["code"], acc["name"], round(-n, 2)))
        elif acc["type"] == "AP":
            if n > 0.004:
                assets.append((acc["code"], acc["name"], round(n, 2)))
            elif n < -0.004:
                liabilities.append((acc["code"], acc["name"], round(-n, 2)))

    # Kapital hesabları (85, 86, 87, 88) ayrıca göstərilir
    for code in ("85", "86", "87", "88"):
        n = net(code)
        if abs(n) > 0.004:
            equity.append((code, _account_name(conn, code), round(-n, 2)))

    # Mənfəət/zərər (pnl hesabların cəmi) kapitala əlavə
    row = conn.execute(
        f"SELECT COALESCE(SUM(j.debit - j.credit),0) n "
        f"FROM acc_journal j JOIN acc_accounts a ON j.account_code = a.code "
        f"WHERE a.kind = 'pnl' {where}",
        params,
    ).fetchone()
    pnl_net = float(row["n"]) if row else 0.0

    total_assets = round(sum(v for _, _, v in assets), 2)
    total_liabilities = round(sum(v for _, _, v in liabilities), 2)
    equity.append(("—", "Hesabat dövrünün mənfəəti (zərəri)", round(-pnl_net, 2)))
    total_equity = round(sum(v for _, _, v in equity), 2)

    return {
        "date": date_to or "",
        "assets": [{"code": c, "name": n, "amount": v} for c, n, v in assets],
        "liabilities": [{"code": c, "name": n, "amount": v} for c, n, v in liabilities],
        "equity": [{"code": c, "name": n, "amount": v} for c, n, v in equity],
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "total_equity": total_equity,
    }


def _account_name(conn, code):
    row = conn.execute("SELECT name FROM acc_accounts WHERE code = ?", (code,)).fetchone()
    return row["name"] if row else code


REVENUE_ACCOUNTS = ("46.1", "46.2", "46.3", "47.1", "47.2", "47.3", "48.1", "48.2", "48.3")
EXPENSE_ACCOUNTS = ("20", "21", "23", "25", "26", "28", "29", "30", "31", "43", "44", "84")


def get_income_statement(conn, date_from=None, date_to=None):
    """Mənfəət və zərər hesabatı (P&L)."""
    ensure_chart(conn)
    where, params = _balance_sql(date_from, date_to)

    def credit_sum(codes):
        placeholders = ",".join("?" for _ in codes)
        row = conn.execute(
            f"SELECT COALESCE(SUM(credit),0) c, COALESCE(SUM(debit),0) d "
            f"FROM acc_journal WHERE account_code IN ({placeholders}) {where}",
            (*codes, *params),
        ).fetchone()
        return (float(row["c"]), float(row["d"])) if row else (0.0, 0.0)

    def debit_net(codes):
        placeholders = ",".join("?" for _ in codes)
        row = conn.execute(
            f"SELECT COALESCE(SUM(debit - credit),0) n "
            f"FROM acc_journal WHERE account_code IN ({placeholders}) {where}",
            (*codes, *params),
        ).fetchone()
        return float(row["n"]) if row else 0.0

    rev_c, rev_d = credit_sum(REVENUE_ACCOUNTS)
    revenue = rev_c            # satış gəliri (yalnız kredit dövriyyəsi)
    cogs = rev_d               # satılan malın maya dəyəri (46.x debet dövriyyəsi)
    gross_profit = revenue - cogs
    expenses = debit_net(EXPENSE_ACCOUNTS)
    other_c, other_d = credit_sum(("80",))
    other_net = other_c - other_d
    profit_before_tax = gross_profit - expenses + other_net
    tax = profit_before_tax * 0.20 if profit_before_tax > 0 else 0.0
    net_profit = profit_before_tax - tax

    return {
        "revenue": round(revenue, 2),
        "cogs": round(cogs, 2),
        "gross_profit": round(gross_profit, 2),
        "expenses": round(expenses, 2),
        "other_net": round(other_net, 2),
        "profit_before_tax": round(profit_before_tax, 2),
        "tax": round(tax, 2),
        "net_profit": round(net_profit, 2),
    }


def get_journal(conn, date_from=None, date_to=None, limit=200):
    """Bütün yevmiyyə qeydləri (sənəd qrupu üzrə)."""
    ensure_chart(conn)
    where, params = _balance_sql(date_from, date_to)
    rows = conn.execute(
        f"SELECT * FROM acc_journal {where} ORDER BY entry_date DESC, id DESC LIMIT ?",
        (*params, int(limit)),
    ).fetchall()
    return [dict(r) for r in rows]


def save_manual_journal(conn, payload):
    """Sərbəst (əl ilə) yevmiyyə qeydi yazır."""
    ensure_chart(conn)
    date = payload.get("date") or __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    description = payload.get("description") or "Əl ilə yevmiyyə"
    lines = payload.get("lines") or []
    if not lines:
        raise ValueError("Yevmiyyə sətirləri boşdur")

    total_debit = sum(float(l.get("debit", 0)) for l in lines)
    total_credit = sum(float(l.get("credit", 0)) for l in lines)
    if abs(total_debit - total_credit) > 0.005:
        raise ValueError("Debet və kredit məbləğləri bərabər olmalıdır (balanslaşma xətası)")

    import uuid
    rid = "manual"
    for l in lines:
        code = l.get("account")
        if not code:
            continue
        add_journal(conn, date, code, float(l.get("debit", 0)), float(l.get("credit", 0)),
                    description, "Manual", None, None)
    conn.commit()
    return True
