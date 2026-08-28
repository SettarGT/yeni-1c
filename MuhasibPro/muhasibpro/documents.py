# -*- coding: utf-8 -*-
"""Sənəd növləri və onların mühasibat keçidləri (provodka) generatorları.

Hər sənəd növü üçün:
  DOC_TYPES[kod] = {'name':..., 'section':..., 'fields':[...]}
  HANDLERS[kod](conn, doc, data, S) -> keçidləri doc_lines cədvəlinə yazır
"""

from decimal import Decimal, ROUND_HALF_UP

from . import azrules, core, db

Q = lambda x: int((Decimal(str(x)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))  # noqa: E731
M = lambda minor: round((minor or 0) / 100.0, 2)  # noqa: E731


class DocError(Exception):
    pass


# ====================================================================
#  SƏNƏD NÖVLƏRİ
# ====================================================================
DOC_TYPES = {
    "sale": {"name": "Satış fakturası", "section": "Satış",
             "hint": "Mal / iş / xidmət satışı (ƏDV ilə)"},
    "purchase": {"name": "Alış fakturası", "section": "Alış",
                 "hint": "Mal, material, iş və xidmətlərin alınması"},
    "payment_out": {"name": "Ödəniş tapşırığı", "section": "Bank",
                    "hint": "Bank hesabından ödəniş"},
    "payment_in": {"name": "Bank çıxarışı (daxilolma)", "section": "Bank",
                   "hint": "Bank hesabına vəsaitin daxil olması"},
    "transfer": {"name": "Kassa - Bank köçürməsi", "section": "Bank",
                 "hint": "Kassa ilə bank hesabı arasında köçürmə"},
    "cash_in": {"name": "Kassa mədaxil orderi", "section": "Kassa",
                "hint": "Kassaya vəsaitin daxil olması"},
    "cash_out": {"name": "Kassa məxaric orderi", "section": "Kassa",
                 "hint": "Kassadan ödəniş"},
    "payroll": {"name": "Əmək haqqının hesablanması", "section": "Əmək haqqı",
                "hint": "Aylıq əmək haqqı, vergi və sığorta ayırmaları"},
    "payroll_payment": {"name": "Əmək haqqının ödənilməsi", "section": "Əmək haqqı",
                        "hint": "Netto məbləğin işçilərə ödənilməsi"},
    "tax_payment": {"name": "Vergi və sığorta ödənişi", "section": "Vergilər",
                    "hint": "Büdcəyə və büdcədənkənar fondlara ödəniş"},
    "vat_accrual": {"name": "ƏDV-nin hesablanması", "section": "Vergilər",
                    "hint": "Dövr üzrə ƏDV öhdəliyinin dəqiqləşdirilməsi"},
    "profit_tax": {"name": "Mənfəət vergisi", "section": "Vergilər",
                   "hint": "Mənfəət vergisinin hesablanması"},
    "fa_receipt": {"name": "Əsas vəsaitin daxil olması", "section": "Əsas vəsaitlər",
                   "hint": "ƏV-nin alınması və istismara verilməsi"},
    "fa_depreciation": {"name": "Amortizasiya hesablanması", "section": "Əsas vəsaitlər",
                        "hint": "Aylıq amortizasiya ayırmaları"},
    "fa_sale": {"name": "Əsas vəsaitin satışı", "section": "Əsas vəsaitlər",
                "hint": "ƏV-nin satışı və ya silinməsi"},
    "advance_report": {"name": "Təhtəlhesab hesabatı", "section": "Kassa",
                       "hint": "İşçiyə verilmiş avans üzrə hesabat"},
    "inventory_move": {"name": "Anbar hərəkəti", "section": "Anbar",
                       "hint": "Malın bir anbardan digərinə köçürülməsi / silinməsi"},
    "manual": {"name": "Mühasibat arayışı", "section": "Əməliyyatlar",
               "hint": "Sərbəst keçidlər (əllə yazılış)"},
    "period_close": {"name": "Dövrün bağlanması", "section": "Əməliyyatlar",
                     "hint": "Maliyyə nəticələrinin 80/88 hesablarına bağlanması"},
}

SECTIONS_ORDER = ["Satış", "Alış", "Bank", "Kassa", "Anbar", "Əmək haqqı",
                  "Vergilər", "Əsas vəsaitlər", "Əməliyyatlar"]


def doc_type_title(t):
    return DOC_TYPES.get(t, {}).get("name", t)


# ====================================================================
#  KÖMƏKÇİLƏR
# ====================================================================

def _vat_split(qty, price, rate, vat_included):
    """(netto, EDV, brutto) - hamısı qəpik."""
    qty = Decimal(str(qty or 0))
    price = Decimal(str(price or 0))
    rate = Decimal(str(rate or 0))
    if vat_included:
        gross = (qty * price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        net = (gross / (Decimal("1") + rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return net, gross - net, gross
    net = (qty * price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    vat = (net * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return net, vat, net + vat


def item_row(conn, item_id):
    if not item_id:
        return None
    r = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    return db.row_to_dict(r)


def party_row(conn, party_id):
    if not party_id:
        return None
    r = conn.execute("SELECT * FROM counterparties WHERE id=?", (party_id,)).fetchone()
    return db.row_to_dict(r)


def org_vat_payer(conn, org_id):
    r = conn.execute("SELECT vat_payer, tax_regime FROM organizations WHERE id=?",
                     (org_id,)).fetchone()
    if not r:
        return True
    return bool(r["vat_payer"])


# ====================================================================
#  HANDLER-LAR
# ====================================================================

def h_sale(conn, doc, data, S):
    org = doc.get("org_id")
    party = doc.get("party_id") or data.get("party_id")
    wh = data.get("wh_id")
    vat_included = bool(data.get("vat_included", True))
    is_vat_payer = org_vat_payer(conn, org)
    sales_acc = S.get("sales_account", "46.1")
    cost_acc = S.get("cost_account", "41.1")
    vat_acc = S.get("vat_output_account", "68.1")
    cust_acc = S.get("customer_account", "62")

    n = 0
    total = 0
    for line in data.get("lines", []):
        item = item_row(conn, line.get("item_id"))
        rate = float(line.get("vat_rate", S.get("vat_rate", 0.18)) or 0)
        if not is_vat_payer:
            rate = 0.0
        net, vat, gross = _vat_split(line.get("qty"), line.get("price"), rate, vat_included)
        if gross == 0:
            continue
        n += 1
        note = (item or {}).get("name", "")
        # Satış gəliri (brutto)
        core.add_line(conn, doc["id"], n * 10 + 1, cust_acc, sales_acc, gross,
                      dt_party=party, ct_org=org, note=note, tag="revenue")
        # ƏDV
        if vat:
            core.add_line(conn, doc["id"], n * 10 + 2, sales_acc, vat_acc, vat,
                          ct_org=org, note="ƏDV: " + note, tag="vat_out")
        # Maya dəyəri (yalnız mallar/materiallar üçün)
        if item and item.get("kind") in ("goods", "material", "product"):
            cost = int(item.get("cost_minor") or 0) * Decimal(str(line.get("qty") or 0))
            cost = int(cost.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            if cost:
                core.add_line(conn, doc["id"], n * 10 + 3, sales_acc, cost_acc, cost,
                              ct_item=item["id"], ct_wh=wh, ct_org=org,
                              note="Maya dəyəri: " + note, tag="cogs")
        total += gross
    if data.get("cash_received"):
        n += 1
        core.add_line(conn, doc["id"], n * 10 + 1, S.get("cash_account", "50.1"),
                      cust_acc, total, dt_cash=data.get("cash_id"), ct_party=party,
                      dt_org=org, note="Nağd ödəniş qəbul edilib", tag="settlement")
    return total


def h_purchase(conn, doc, data, S):
    org = doc.get("org_id")
    party = doc.get("party_id") or data.get("party_id")
    wh = data.get("wh_id")
    vat_included = bool(data.get("vat_included", True))
    is_vat_payer = org_vat_payer(conn, org)
    sup_acc = S.get("supplier_account", "60")
    vat_in_acc = S.get("vat_input_account", "19.2")
    def_goods = S.get("purchase_goods_account", "41.1")
    def_mat = S.get("purchase_materials_account", "10.1")
    def_srv = S.get("purchase_service_account", "26")

    n = 0
    total = 0
    for line in data.get("lines", []):
        item = item_row(conn, line.get("item_id"))
        rate = float(line.get("vat_rate", S.get("vat_rate", 0.18)) or 0)
        if not is_vat_payer:
            rate = 0.0
        net, vat, gross = _vat_split(line.get("qty"), line.get("price"), rate, vat_included)
        if gross == 0:
            continue
        kind = (item or {}).get("kind", "service")
        acc = line.get("expense_account") or {
            "goods": def_goods, "material": def_mat, "product": def_goods,
            "service": def_srv, "fixed_asset": S.get("fa_capex_account", "08"),
        }.get(kind, def_srv)
        n += 1
        name = (item or {}).get("name", line.get("note", ""))
        tag = "stock" if kind in ("goods", "material", "product") else "expense"
        core.add_line(conn, doc["id"], n * 10 + 1, acc, sup_acc, net,
                      dt_item=line.get("item_id"), dt_wh=wh, ct_party=party,
                      dt_org=org, note=name, tag=tag)
        if vat:
            core.add_line(conn, doc["id"], n * 10 + 2, vat_in_acc, sup_acc, vat,
                          ct_party=party, dt_org=org, note="ƏDV: " + name, tag="vat_in")
        total += gross
    if data.get("paid"):
        n += 1
        core.add_line(conn, doc["id"], n * 10 + 1, sup_acc, S.get("bank_account", "51"),
                      total, dt_party=party, ct_bank=data.get("bank_id"), ct_org=org,
                      note="Nağdsız ödəniş", tag="settlement")
    return total


def _payment_dt_account(kind, data, S):
    return {
        "supplier": S.get("supplier_account", "60"),
        "customer_refund": S.get("customer_account", "62"),
        "salary": S.get("salary_account", "70"),
        "advance": "71",
        "vat": "68.1",
        "profit_tax": "68.2",
        "income_tax": "68.3",
        "property_tax": "68.5",
        "other_tax": "68.6",
        "social": S.get("social_ins_account", "69"),
        "unemployment": S.get("unemployment_ins_account", "67.1"),
        "medical": S.get("medical_ins_account", "67.2"),
        "loan": "90",
        "dividend": "88.1",
        "other": data.get("account_dt") or "76",
    }.get(kind, data.get("account_dt") or "76")


def _payment_ct_account(kind, data, S):
    return {
        "customer": S.get("customer_account", "62"),
        "founder": "75",
        "loan": "90",
        "sale": "46.1",
        "other": data.get("account_ct") or "76",
    }.get(kind, data.get("account_ct") or "76")


def h_payment_out(conn, doc, data, S):
    amt = Q(data.get("amount"))
    if amt == 0:
        raise DocError("Ödəniş məbləği göstərilməyib.")
    kind = data.get("kind", "supplier")
    dt = data.get("account_dt") or _payment_dt_account(kind, data, S)
    bank = data.get("bank_id")
    bacc = S.get("bank_account", "51")
    if bank:
        r = conn.execute("SELECT account_code FROM bank_accounts WHERE id=?", (bank,)).fetchone()
        if r:
            bacc = r["account_code"]
    core.add_line(conn, doc["id"], 1, dt, bacc, amt,
                  dt_party=doc.get("party_id") or data.get("party_id"),
                  dt_emp=data.get("emp_id"), ct_bank=bank, ct_org=doc.get("org_id"),
                  note=data.get("purpose", ""))
    return amt


def h_payment_in(conn, doc, data, S):
    amt = Q(data.get("amount"))
    if amt == 0:
        raise DocError("Daxilolma məbləği göstərilməyib.")
    kind = data.get("kind", "customer")
    ct = data.get("account_ct") or _payment_ct_account(kind, data, S)
    bank = data.get("bank_id")
    bacc = S.get("bank_account", "51")
    if bank:
        r = conn.execute("SELECT account_code FROM bank_accounts WHERE id=?", (bank,)).fetchone()
        if r:
            bacc = r["account_code"]
    core.add_line(conn, doc["id"], 1, bacc, ct, amt,
                  ct_party=doc.get("party_id") or data.get("party_id"),
                  ct_emp=data.get("emp_id"), dt_bank=bank, dt_org=doc.get("org_id"),
                  note=data.get("purpose", ""))
    return amt


def h_transfer(conn, doc, data, S):
    amt = Q(data.get("amount"))
    if amt == 0:
        raise DocError("Məbləğ göstərilməyib.")
    direction = data.get("direction", "cash_to_bank")
    cash = data.get("cash_id")
    bank = data.get("bank_id")
    cash_acc = S.get("cash_account", "50.1")
    bank_acc = S.get("bank_account", "51")
    if cash:
        r = conn.execute("SELECT account_code FROM cash_desks WHERE id=?", (cash,)).fetchone()
        if r:
            cash_acc = r["account_code"]
    if bank:
        r = conn.execute("SELECT account_code FROM bank_accounts WHERE id=?", (bank,)).fetchone()
        if r:
            bank_acc = r["account_code"]
    dt, ct = (cash_acc, bank_acc) if direction == "bank_to_cash" else (bank_acc, cash_acc)
    core.add_line(conn, doc["id"], 1, dt, ct, amt,
                  dt_bank=bank, ct_bank=bank, dt_cash=cash, ct_cash=cash,
                  dt_org=doc.get("org_id"), ct_org=doc.get("org_id"),
                  note=data.get("purpose", "Köçürmə"))
    return amt


def h_cash_in(conn, doc, data, S):
    amt = Q(data.get("amount"))
    if amt == 0:
        raise DocError("Məbləğ göstərilməyib.")
    kind = data.get("kind", "customer")
    ct = data.get("account_ct") or _payment_ct_account(kind, data, S)
    cash = data.get("cash_id")
    cash_acc = S.get("cash_account", "50.1")
    if cash:
        r = conn.execute("SELECT account_code FROM cash_desks WHERE id=?", (cash,)).fetchone()
        if r:
            cash_acc = r["account_code"]
    core.add_line(conn, doc["id"], 1, cash_acc, ct, amt,
                  ct_party=doc.get("party_id") or data.get("party_id"),
                  dt_cash=cash, dt_org=doc.get("org_id"), note=data.get("purpose", ""))
    return amt


def h_cash_out(conn, doc, data, S):
    amt = Q(data.get("amount"))
    if amt == 0:
        raise DocError("Məbləğ göstərilməyib.")
    kind = data.get("kind", "salary")
    dt = data.get("account_dt") or _payment_dt_account(kind, data, S)
    cash = data.get("cash_id")
    cash_acc = S.get("cash_account", "50.1")
    if cash:
        r = conn.execute("SELECT account_code FROM cash_desks WHERE id=?", (cash,)).fetchone()
        if r:
            cash_acc = r["account_code"]
    core.add_line(conn, doc["id"], 1, dt, cash_acc, amt,
                  dt_party=doc.get("party_id") or data.get("party_id"),
                  dt_emp=data.get("emp_id"), ct_cash=cash, ct_org=doc.get("org_id"),
                  note=data.get("purpose", ""))
    return amt


def h_payroll(conn, doc, data, S):
    period = data.get("period") or doc["doc_date"][:7]
    year = int(period[:4])
    profile = data.get("profile") or S.get("payroll_profile", "private_non_oil")
    exp_acc = S.get("salary_expense_account", "26")
    sal_acc = S.get("salary_account", "70")
    it_acc = S.get("income_tax_account", "68.3")
    ss_acc = S.get("social_ins_account", "69")
    ui_acc = S.get("unemployment_ins_account", "67.1")
    mi_acc = S.get("medical_ins_account", "67.2")
    org = doc.get("org_id")

    rows = data.get("rows") or []
    if not rows:
        # aktiv işçilərin hamısını götür
        for e in conn.execute("SELECT * FROM employees WHERE active=1 ORDER BY code").fetchall():
            rows.append({"emp_id": e["id"], "gross": db.to_major(e["salary_minor"])})
        data["rows"] = rows

    total_gross = total_net = 0
    n = 0
    for r in rows:
        emp = conn.execute("SELECT * FROM employees WHERE id=?", (r.get("emp_id"),)).fetchone()
        if not emp:
            continue
        gross = float(r.get("gross") or 0)
        if not gross:
            gross = db.to_major(emp["salary_minor"])
        calc = azrules.calc_payroll(
            gross, year=year, profile=emp["sector"] or profile,
            work_type=emp["work_type"] or "main",
            bonus=r.get("bonus") or 0, sick=r.get("sick") or 0,
            advance=r.get("advance") or 0,
            custom_deduction=r.get("deduction") or db.to_major(emp["deduction_minor"]),
        )
        r["calc"] = calc
        g = Q(calc["gross"])
        if g == 0:
            continue
        n += 1
        base = n * 20
        # Əmək haqqının hesablanması
        core.add_line(conn, doc["id"], base + 1, r.get("expense_account") or exp_acc,
                      sal_acc, g, ct_emp=emp["id"], ct_org=org,
                      note="Əmək haqqı: " + emp["name"], tag="payroll")
        # İşçinin tutulmaları
        for key, acc in (("income_tax", it_acc), ("ss_emp", ss_acc),
                         ("ui_emp", ui_acc), ("its_emp", mi_acc)):
            v = Q(calc[key])
            if v:
                core.add_line(conn, doc["id"], base + {"income_tax": 2, "ss_emp": 3,
                                                       "ui_emp": 4, "its_emp": 5}[key],
                              sal_acc, acc, v, dt_emp=emp["id"], dt_org=org,
                              note="Tutulma: " + emp["name"], tag="withholding")
        # İşəgötürən ayırmaları
        for key, acc, ln in (("ss_erp", ss_acc, 6), ("ui_erp", ui_acc, 7), ("its_erp", mi_acc, 8)):
            v = Q(calc[key])
            if v:
                core.add_line(conn, doc["id"], base + ln,
                              r.get("expense_account") or exp_acc, acc, v,
                              dt_org=org, note="Ayırma: " + emp["name"],
                              tag="contribution")
        total_gross += g
        total_net += Q(calc["net"])
    if not n:
        raise DocError("Hesablama üçün işçi tapılmadı. Əvvəlcə işçiləri əlavə edin.")
    data["total_net"] = db.to_major(total_net)
    data["total_gross"] = db.to_major(total_gross)
    return total_gross


def h_payroll_payment(conn, doc, data, S):
    rows = data.get("rows") or []
    src = data.get("source", "bank")     # bank | cash
    acc_src = S.get("bank_account", "51") if src == "bank" else S.get("cash_account", "50.1")
    if src == "bank" and data.get("bank_id"):
        r = conn.execute("SELECT account_code FROM bank_accounts WHERE id=?",
                         (data["bank_id"],)).fetchone()
        if r:
            acc_src = r["account_code"]
    if src == "cash" and data.get("cash_id"):
        r = conn.execute("SELECT account_code FROM cash_desks WHERE id=?",
                         (data["cash_id"],)).fetchone()
        if r:
            acc_src = r["account_code"]
    sal_acc = S.get("salary_account", "70")
    total = 0
    n = 0
    for r in rows:
        amt = Q(r.get("net"))
        if not amt:
            continue
        n += 1
        core.add_line(conn, doc["id"], n, sal_acc, acc_src, amt,
                      dt_emp=r.get("emp_id"),
                      ct_bank=data.get("bank_id") if src == "bank" else None,
                      ct_cash=data.get("cash_id") if src == "cash" else None,
                      ct_org=doc.get("org_id"),
                      note="Əmək haqqının ödənilməsi")
        total += amt
    if not total:
        raise DocError("Ödəniləcək məbləğ yoxdur.")
    return total


_TAX_ACCOUNTS = {
    "vat": "68.1", "profit_tax": "68.2", "income_tax": "68.3",
    "penalty": "68.4", "property_tax": "68.5", "other_tax": "68.6",
    "social": "69", "unemployment": "67.1", "medical": "67.2",
}


def h_tax_payment(conn, doc, data, S):
    rows = data.get("rows") or []
    if not rows:
        kind = data.get("kind", "vat")
        amt = Q(data.get("amount"))
        rows = [{"kind": kind, "amount": data.get("amount")}]
    bank = data.get("bank_id")
    acc_src = S.get("bank_account", "51")
    if bank:
        r = conn.execute("SELECT account_code FROM bank_accounts WHERE id=?", (bank,)).fetchone()
        if r:
            acc_src = r["account_code"]
    total = 0
    n = 0
    for r in rows:
        amt = Q(r.get("amount"))
        if not amt:
            continue
        acc = r.get("account") or _TAX_ACCOUNTS.get(r.get("kind", "other_tax"), "68.6")
        n += 1
        core.add_line(conn, doc["id"], n, acc, acc_src, amt,
                      ct_bank=bank, ct_org=doc.get("org_id"),
                      note=r.get("note") or ("Vergi ödənişi: " + acc))
        total += amt
    if not total:
        raise DocError("Ödəniş məbləği göstərilməyib.")
    return total


def h_vat_accrual(conn, doc, data, S):
    """Dövrün sonu ƏDV hesablanması.

    Azərbaycan təcrübəsinə uyğun olaraq ayın sonunda alınmış ƏDV (19-cu hesab)
    büdcəyə ödənilməli ƏDV (68.1) ilə əvəzləşdirilir:
        DT 68.1  KT 19.x   - tutulmuş (alış) ƏDV-nin məxaricə çıxarılması
    Nəticədə 68.1 hesabında yalnız büdcəyə ödənilməli xalis məbləğ qalır.

    Alınmış ƏDV satış ƏDV-sindən çoxdursa, artıq hissə 19-cu hesabda
    növbəti dövrə keçir (qalıq kimi qalır).
    """
    org = doc.get("org_id")
    date_from = data.get("date_from") or doc["doc_date"][:4] + "-01-01"
    date_to = doc["doc_date"]
    out_acc = S.get("vat_output_account", "68.1")

    out_t = core.account_turnovers(conn, out_acc, org, date_from, date_to)
    vat_out = out_t["ct"] - out_t["dt"]

    # 19-cu hesabın (və alt hesablarının) dövrün sonuna olan qalığı
    saldo = core.saldo_on_date(conn, org, date_to)
    available = []
    for code in sorted(saldo.keys()):
        if (code == "19" or code.startswith("19.")):
            net = saldo[code]["dt_out"] - saldo[code]["ct_out"]
            if net > 0:
                available.append((code, net))
    vat_in = sum(v for _, v in available)

    offset = min(max(vat_out, 0), vat_in)
    data["date_from"] = date_from
    data["date_to"] = date_to
    data["vat_output"] = db.to_major(vat_out)
    data["vat_input"] = db.to_major(vat_in)
    data["vat_offset"] = db.to_major(offset)
    data["vat_payable"] = db.to_major(vat_out - offset)
    data["vat_carryforward"] = db.to_major(vat_in - offset)
    data["vat_rate"] = float(S.get("vat_rate", 0.18))

    n = 0
    remaining = offset
    for code, net in available:
        if remaining <= 0:
            break
        amt = min(remaining, net)
        remaining -= amt
        n += 1
        core.add_line(conn, doc["id"], n, out_acc, code, amt,
                      dt_org=org, ct_org=org,
                      note="Alınmış ƏDV-nin məxaricə çıxarılması (%s)" % code,
                      tag="vat_offset")
    if n == 0:
        raise DocError("Bu dövr üzrə əvəzləşdiriləcək alınmış ƏDV yoxdur.")
    return offset


# Keçid yaratmayan (yalnız qeydiyyat/hesablama) sənəd növləri
NO_POSTING_TYPES = set()


def h_profit_tax(conn, doc, data, S):
    date_from = data.get("date_from") or doc["doc_date"][:4] + "-01-01"
    date_to = doc["doc_date"]
    rate = float(data.get("rate") if data.get("rate") not in (None, "")
                 else S.get("profit_tax_rate", 0.20))
    res_acc = S.get("profit_result_account", "80")
    t = core.turnovers(conn, doc.get("org_id"), date_from, date_to)
    r80 = t.get(res_acc, {"dt": 0, "ct": 0})
    profit = r80["ct"] - r80["dt"]
    tax = azrules.profit_tax(db.to_major(profit), rate)
    data["profit"] = db.to_major(profit)
    data["rate"] = rate
    data["tax"] = tax
    amt = Q(tax)
    if amt <= 0:
        raise DocError("Dövr üzrə mənfəət yoxdur, mənfəət vergisi hesablanmır.")
    core.add_line(conn, doc["id"], 1, res_acc, S.get("profit_tax_account", "68.2"),
                  amt, dt_org=doc.get("org_id"), ct_org=doc.get("org_id"),
                  note="Mənfəət vergisi %s%%" % (rate * 100), tag="profit_tax")
    return amt


def h_fa_receipt(conn, doc, data, S):
    org = doc.get("org_id")
    party = doc.get("party_id") or data.get("party_id")
    cost = Q(data.get("cost"))
    vat = Q(data.get("vat")) if data.get("vat") not in (None, "") else 0
    if not vat and data.get("with_vat"):
        vat = azrules.vat_from_net(db.to_major(cost), S.get("vat_rate", 0.18))
        vat = Q(vat)
    if cost <= 0:
        raise DocError("Əsas vəsaitin dəyəri göstərilməyib.")
    capex = S.get("fa_capex_account", "08")
    group_code = data.get("group_code") or S.get("fa_account", "01.4")
    sup = S.get("supplier_account", "60")
    net = cost - vat
    core.add_line(conn, doc["id"], 1, capex, sup, net, ct_party=party, dt_org=org,
                  note=data.get("name", "Əsas vəsait"))
    if vat:
        core.add_line(conn, doc["id"], 2, "19.3", sup, vat, ct_party=party, dt_org=org,
                      note="ƏDV (əsas vəsait)")

    # ƏV kartını yarat / yenilə
    months = int(data.get("useful_months") or 60)
    monthly = int(Decimal(str(net)) / Decimal(str(months)))
    fa_id = data.get("fa_id")
    if fa_id:
        conn.execute(
            "UPDATE fixed_assets SET name=?, inv_no=?, group_code=?, cost_minor=?, "
            "useful_months=?, monthly_minor=?, start_date=?, depr_account=?, "
            "expense_account=? WHERE id=?",
            (data.get("name"), data.get("inv_no"), group_code, net, months, monthly,
             data.get("start_date") or doc["doc_date"], data.get("depr_account") or "02",
             data.get("expense_account") or S.get("fa_depr_expense_account", "26"), fa_id))
    else:
        code = db.next_code(conn, "fixed_assets", "EV")
        cur = conn.execute(
            "INSERT INTO fixed_assets(code,name,inv_no,group_code,depr_account,"
            "expense_account,cost_minor,useful_months,monthly_minor,start_date) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (code, data.get("name") or "Əsas vəsait", data.get("inv_no"), group_code,
             data.get("depr_account") or "02",
             data.get("expense_account") or S.get("fa_depr_expense_account", "26"),
             net, months, monthly, data.get("start_date") or doc["doc_date"]))
        fa_id = cur.lastrowid
        data["fa_id"] = fa_id
    core.add_line(conn, doc["id"], 3, group_code, capex, net,
                  dt_fa=fa_id, dt_org=org, note="İstismara verilib")
    return cost


def h_fa_depreciation(conn, doc, data, S):
    total = 0
    n = 0
    rows = conn.execute("SELECT * FROM fixed_assets WHERE status='active' AND active=1").fetchall()
    calc = []
    for fa in rows:
        monthly = int(fa["monthly_minor"] or 0)
        if monthly <= 0:
            continue
        remaining = int(fa["cost_minor"]) - int(fa["accumulated_minor"])
        amt = min(monthly, remaining)
        if amt <= 0:
            continue
        n += 1
        core.add_line(conn, doc["id"], n, fa["expense_account"] or "26",
                      fa["depr_account"] or "02", amt,
                      ct_fa=fa["id"], ct_org=doc.get("org_id"),
                      note="Amortizasiya: %s" % fa["name"], tag="depreciation")
        conn.execute("UPDATE fixed_assets SET accumulated_minor=accumulated_minor+? WHERE id=?",
                     (amt, fa["id"]))
        calc.append({"fa_id": fa["id"], "name": fa["name"], "amount": db.to_major(amt)})
        total += amt
    data["rows"] = calc
    if not total:
        raise DocError("Amortizasiya hesablanacaq aktiv əsas vəsait tapılmadı.")
    return total


def h_fa_sale(conn, doc, data, S):
    fa_id = data.get("fa_id")
    fa = conn.execute("SELECT * FROM fixed_assets WHERE id=?", (fa_id,)).fetchone()
    if not fa:
        raise DocError("Əsas vəsait tapılmadı.")
    price = Q(data.get("price"))
    rate = float(data.get("vat_rate", S.get("vat_rate", 0.18)) or 0)
    net = int(Decimal(str(price)) / Decimal(str(1 + rate))) if rate else price
    vat = price - net
    cost = int(fa["cost_minor"])
    accum = int(fa["accumulated_minor"])
    residual = cost - accum
    party = doc.get("party_id") or data.get("party_id")
    sale_acc = "47.1" if vat else "47.2"
    org = doc.get("org_id")
    core.add_line(conn, doc["id"], 1, S.get("customer_account", "62"), sale_acc, price,
                  dt_party=party, ct_org=org, note="ƏV satışı: " + fa["name"])
    if vat:
        core.add_line(conn, doc["id"], 2, sale_acc, S.get("vat_output_account", "68.1"),
                      vat, ct_org=org, note="ƏDV")
    if accum:
        core.add_line(conn, doc["id"], 3, fa["depr_account"] or "02", fa["group_code"],
                      accum, dt_fa=fa_id, ct_fa=fa_id, ct_org=org,
                      note="Yığılmış amortizasiya")
    core.add_line(conn, doc["id"], 4, sale_acc, fa["group_code"], cost,
                  ct_fa=fa_id, dt_org=org, note="İlkin dəyərin silinməsi")
    conn.execute("UPDATE fixed_assets SET status='sold' WHERE id=?", (fa_id,))
    return price


def h_advance_report(conn, doc, data, S):
    emp = data.get("emp_id")
    org = doc.get("org_id")
    total = 0
    n = 0
    for line in data.get("lines", []):
        amt = Q(line.get("amount"))
        if not amt:
            continue
        rate = float(line.get("vat_rate") or 0)
        net = int(Decimal(str(amt)) / Decimal(str(1 + rate))) if rate else amt
        vat = amt - net
        acc = line.get("account") or S.get("purchase_service_account", "26")
        n += 1
        core.add_line(conn, doc["id"], n * 2 + 1, acc, "71", net,
                      dt_emp=emp, dt_org=org, note=line.get("note", ""))
        if vat:
            core.add_line(conn, doc["id"], n * 2 + 2,
                          S.get("vat_input_account", "19.2"), "71", vat,
                          dt_emp=emp, dt_org=org, note="ƏDV")
        total += amt
    back = Q(data.get("returned"))
    if back:
        n += 1
        core.add_line(conn, doc["id"], n * 2 + 1, S.get("cash_account", "50.1"), "71",
                      back, dt_cash=data.get("cash_id"), dt_org=org,
                      note="Qalıq kassaya qaytarılıb")
    if not total:
        raise DocError("Hesabatda məbləğ yoxdur.")
    return total


def h_inventory_move(conn, doc, data, S):
    total = 0
    n = 0
    for line in data.get("lines", []):
        item = item_row(conn, line.get("item_id"))
        if not item:
            continue
        qty = Decimal(str(line.get("qty") or 0))
        cost = int((Decimal(str(item["cost_minor"] or 0)) * qty).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP))
        if not cost:
            continue
        n += 1
        kind = data.get("kind", "move")
        if kind == "move":
            core.add_line(conn, doc["id"], n, "41.1", "41.1", cost,
                          dt_wh=data.get("wh_to"), ct_wh=data.get("wh_from"),
                          dt_item=item["id"], ct_item=item["id"],
                          dt_org=doc.get("org_id"), ct_org=doc.get("org_id"),
                          note="Köçürmə: " + item["name"])
        else:
            acc = data.get("expense_account") or S.get("salary_expense_account", "26")
            core.add_line(conn, doc["id"], n, acc, "41.1", cost,
                          ct_wh=data.get("wh_from"), ct_item=item["id"],
                          dt_org=doc.get("org_id"), note="Silinmə: " + item["name"])
        total += cost
    if not total:
        raise DocError("Hərəkət üçün mal seçilməyib və ya maya dəyəri 0-dır.")
    return total


def h_manual(conn, doc, data, S):
    total = 0
    n = 0
    for line in data.get("lines", []):
        amt = Q(line.get("amount"))
        if not amt:
            continue
        dt = line.get("dt")
        ct = line.get("ct")
        if not dt or not ct:
            raise DocError("Keçiddə debit və kredit hesabı göstərilməlidir.")
        n += 1
        core.add_line(conn, doc["id"], n, dt, ct, amt,
                      dt_party=line.get("dt_party"), ct_party=line.get("ct_party"),
                      dt_item=line.get("dt_item"), ct_item=line.get("ct_item"),
                      dt_emp=line.get("dt_emp"), ct_emp=line.get("ct_emp"),
                      dt_org=doc.get("org_id"), ct_org=doc.get("org_id"),
                      note=line.get("note", ""))
        total += amt
    if not total:
        raise DocError("Sənəddə keçid yoxdur.")
    return total


def h_period_close(conn, doc, data, S):
    """Dövrün bağlanması: satış/xərc hesablarının 80-ci hesaba, oradan 88.1-ə
    köçürülməsi və mənfəət vergisinin hesablanması.

    Qeyd: sənəd hələ 'posted' olmadığı üçün dövriyyələr bazadan yox,
    mövcud dövriyyə + bu sənədin öz keçidləri üzərindən hesablanır.
    """
    org = doc.get("org_id")
    date_from = data.get("date_from") or doc["doc_date"][:4] + "-01-01"
    date_to = doc["doc_date"]
    res = S.get("profit_result_account", "80")
    ret = S.get("retained_earnings_account", "88.1")
    t = core.turnovers(conn, org, date_from, date_to)
    n = 0
    total = 0
    result80 = 0            # 80-ci hesabın xalis kredit qalığı (qəpik)

    # 1) Satış hesablarının (46.x, 47.x, 48.x) bağlanması
    for code in sorted(t.keys()):
        if not (code.startswith("46.") or code.startswith("47.") or code.startswith("48.")):
            continue
        v = t[code]
        net = v["ct"] - v["dt"]
        if net == 0:
            continue
        n += 1
        if net > 0:
            core.add_line(conn, doc["id"], n, code, res, net,
                          dt_org=org, ct_org=org,
                          note="%s hesabının bağlanması" % code, tag="close")
            result80 += net
        else:
            core.add_line(conn, doc["id"], n, res, code, -net,
                          dt_org=org, ct_org=org,
                          note="%s hesabının bağlanması" % code, tag="close")
            result80 -= -net
        total += abs(net)

    # 2) Dövr xərclərinin bağlanması (26, 43, 44, 84).
    #    Qeyd: 25 (Ümumistehsalat xərcləri) bitməmiş istehsalata (20) aid olduğu
    #    üçün burada bağlanmır.
    for code in ("26", "43", "44", "84"):
        sub = core.account_turnovers(conn, code, org, date_from, date_to)
        net = sub["dt"] - sub["ct"]
        if net <= 0:
            continue
        n += 1
        core.add_line(conn, doc["id"], n, res, code, net,
                      dt_org=org, ct_org=org,
                      note="%s xərclərinin bağlanması" % code, tag="close")
        result80 -= net
        total += net

    # 3) Mənfəət vergisi
    tax = 0
    if data.get("calc_profit_tax", True) and result80 > 0:
        rate = float(S.get("profit_tax_rate", 0.20))
        tax = Q(azrules.profit_tax(db.to_major(result80), rate))
        if tax > 0:
            n += 1
            core.add_line(conn, doc["id"], n, res, S.get("profit_tax_account", "68.2"),
                          tax, dt_org=org, ct_org=org,
                          note="Mənfəət vergisi (%s%%)" % (rate * 100), tag="profit_tax")
            result80 -= tax

    # 4) 80 -> 88.1 (xalis nəticə)
    if result80 > 0:
        n += 1
        core.add_line(conn, doc["id"], n, res, ret, result80,
                      dt_org=org, ct_org=org, note="Xalis mənfəət", tag="close")
    elif result80 < 0:
        n += 1
        core.add_line(conn, doc["id"], n, ret, res, -result80,
                      dt_org=org, ct_org=org, note="Xalis zərər", tag="close")

    data["profit_before_tax"] = db.to_major(result80 + tax)
    data["profit_tax"] = db.to_major(tax)
    data["net_result"] = db.to_major(result80)
    data["closed_amount"] = db.to_major(total)
    if n == 0:
        raise DocError("Bağlanacaq nəticə yoxdur.")
    return total


HANDLERS = {
    "sale": h_sale,
    "purchase": h_purchase,
    "payment_out": h_payment_out,
    "payment_in": h_payment_in,
    "transfer": h_transfer,
    "cash_in": h_cash_in,
    "cash_out": h_cash_out,
    "payroll": h_payroll,
    "payroll_payment": h_payroll_payment,
    "tax_payment": h_tax_payment,
    "vat_accrual": h_vat_accrual,
    "profit_tax": h_profit_tax,
    "fa_receipt": h_fa_receipt,
    "fa_depreciation": h_fa_depreciation,
    "fa_sale": h_fa_sale,
    "advance_report": h_advance_report,
    "inventory_move": h_inventory_move,
    "manual": h_manual,
    "period_close": h_period_close,
}


# ====================================================================
#  SƏNƏD ƏMƏLİYYATLARI
# ====================================================================

def get_document(conn, doc_id):
    r = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
    if not r:
        return None
    d = db.row_to_dict(r)
    try:
        import json
        d["data"] = json.loads(d.get("data") or "{}")
    except ValueError:
        d["data"] = {}
    return d


def save_document(conn, doc_type, number, doc_date, org_id, party_id,
                  comment, data, doc_id=None):
    import json
    payload = json.dumps(data or {}, ensure_ascii=False)
    now = __import__("datetime").datetime.now().isoformat(timespec="seconds")
    if doc_id:
        conn.execute(
            "UPDATE documents SET doc_type=?, number=?, doc_date=?, org_id=?, party_id=?, "
            "comment=?, data=?, updated_at=? WHERE id=?",
            (doc_type, number, doc_date, org_id, party_id, comment, payload, now, doc_id))
        return doc_id
    cur = conn.execute(
        "INSERT INTO documents(doc_type,number,doc_date,org_id,party_id,comment,data,"
        "status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,'draft',?,?)",
        (doc_type, number, doc_date, org_id, party_id, comment, payload, now, now))
    return cur.lastrowid


def delete_document(conn, doc_id):
    doc = get_document(conn, doc_id)
    if not doc:
        return
    if doc["status"] == "posted":
        unpost_document(conn, doc_id)
    conn.execute("DELETE FROM doc_lines WHERE document_id=?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    conn.commit()


def unpost_document(conn, doc_id):
    doc = get_document(conn, doc_id)
    if not doc:
        return
    if doc["doc_type"] == "fa_depreciation":
        for r in doc["data"].get("rows", []):
            conn.execute(
                "UPDATE fixed_assets SET accumulated_minor=MAX(0, accumulated_minor-?) "
                "WHERE id=?", (db.to_minor(r.get("amount")), r.get("fa_id")))
    core.clear_lines(conn, doc_id)
    conn.execute("UPDATE documents SET status='draft', posted_at=NULL, "
                 "total_minor=0 WHERE id=?", (doc_id,))
    conn.commit()


def post_document(conn, doc_id):
    """Sənədi keçirir: keçidləri yaradır və balanslaşdırmanı yoxlayır."""
    doc = get_document(conn, doc_id)
    if not doc:
        raise DocError("Sənəd tapılmadı.")
    if doc["status"] == "posted":
        raise DocError("Sənəd artıq keçirilib.")
    handler = HANDLERS.get(doc["doc_type"])
    if not handler:
        raise DocError("Naməlum sənəd növü: %s" % doc["doc_type"])

    S = db.get_settings(conn)
    core.clear_lines(conn, doc_id)
    total = handler(conn, doc, doc["data"], S)

    # handler data-nı dəyişə bilər -> yadda saxla
    import json
    conn.execute("UPDATE documents SET data=? WHERE id=?",
                 (json.dumps(doc["data"], ensure_ascii=False), doc_id))

    if doc["doc_type"] not in NO_POSTING_TYPES:
        core.validate_document(conn, doc)
    conn.execute("UPDATE documents SET status='posted', total_minor=?, posted_at=? WHERE id=?",
                 (int(total or 0),
                  __import__("datetime").datetime.now().isoformat(timespec="seconds"), doc_id))
    conn.commit()
    return doc_id
