# -*- coding: utf-8 -*-
"""Nümunə məlumat bazası - proqramı ilk açılışda dolu və işlək görmək üçün.

Bütün əməliyyatlar 2026-cı il üzrə real Azərbaycan qaydalarına uyğun yaradılır:
alış/satış fakturaları, bank və kassa ödənişləri, aylıq əmək haqqı, vergilər,
amortizasiya və dövrün bağlanması.
"""

import random
from datetime import date, timedelta

from . import azrules, core, db, documents as D

SUPPLIERS = [
    ("TexnoTop MMC", "1405293811", "Bakı, Nəsimi r., Ə.Rəcəbli 12", "texnotop@mail.az"),
    ("Bakı Ofis Təchizatı", "1702445612", "Bakı, Yasamal r., Şərifzadə 88", "info@bot.az"),
    ("Caspian Logistics ASC", "2001339977", "Bakı, Qaradağ r., Sənaye qəs.", "log@caspian.az"),
]

CUSTOMERS = [
    ("Azər Enerji Təmir MMC", "1905667733", "Bakı, Nizami r., Q.Qarayev 45", "azer@energy.az"),
    ("Gəncə Market Şəbəkəsi", "2301887644", "Gəncə, Nizami küç. 3", "ganja@market.az"),
    ("Sumqayıt Tikinti ASC", "2609112233", "Sumqayıt, 18-ci məhəllə", "st@tikinti.az"),
    ("Muhasib Xidmət MMC", "3001223344", "Bakı, Səbail r., İstiqlaliyyət 8", "mh@xidmet.az"),
]

ITEMS = [
    ("Monitor Dell 24\"", "əd", "goods", 320.00, 245.00),
    ("Noutbuk HP ProBook", "əd", "goods", 1850.00, 1520.00),
    ("Lazer printer", "əd", "goods", 480.00, 380.00),
    ("UPS 1500VA", "əd", "goods", 265.00, 205.00),
    ("Ofis kreslosu", "əd", "goods", 210.00, 158.00),
    ("Kabel UTP (100m)", "rulon", "material", 95.00, 68.00),
    ("Kompüter quraşdırılması", "xidmət", "service", 60.00, 0.0),
    ("Mühasibatlıq müşavirə", "saat", "service", 80.00, 0.0),
]

EMPLOYEES = [
    ("Əliyeva Nigar", "Mühasib", "Mühasibatlıq", 1600.00, "main"),
    ("Məmmədov Rəşad", "Direktor", "Rəhbərlik", 3500.00, "main"),
    ("Həsənov Tural", "Satış meneceri", "Satış", 1200.00, "main"),
    ("Quliyeva Aynur", "Kassir", "Maliyyə", 850.00, "main"),
]


def _iso(d):
    return d.isoformat()


def seed(conn):
    random.seed(2026)
    if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] > 0:
        return {"skipped": True, "reason": "Bazada artıq sənədlər var."}

    # ---- Təşkilat ----
    conn.execute("UPDATE organizations SET name=?, full_name=?, tin=?, address=?, "
                 "phone=?, director=?, accountant=?, bank_name=?, iban=? WHERE id=1",
                 ("Xəzər Ticarət MMC", "«Xəzər Ticarət» Məhdud Məsuliyyətli Cəmiyyəti",
                  "1400123456", "Bakı ş., Nəsimi r., M.Xiyabani 24",
                  "+994 12 555 33 22", "Məmmədov Rəşad", "Əliyeva Nigar",
                  "Kapital Bank ASC", "AZ85NABZ01360100001234567890"))
    conn.commit()

    # ---- İstinad məlumatları ----
    for name, tin, addr, mail in SUPPLIERS:
        conn.execute("INSERT INTO counterparties(code,name,tin,kind,address,email) "
                     "VALUES(?,?,?,?,?,?)",
                     (db.next_code(conn, "counterparties"), name, tin, "supplier",
                      addr, mail))
    for name, tin, addr, mail in CUSTOMERS:
        conn.execute("INSERT INTO counterparties(code,name,tin,kind,address,email) "
                     "VALUES(?,?,?,?,?,?)",
                     (db.next_code(conn, "counterparties"), name, tin, "customer",
                      addr, mail))
    for name, unit, kind, price, cost in ITEMS:
        conn.execute("INSERT INTO items(code,name,unit,kind,price_minor,cost_minor,vat_rate) "
                     "VALUES(?,?,?,?,?,?,0.18)",
                     (db.next_code(conn, "items"), name, unit, kind,
                      db.to_minor(price), db.to_minor(cost)))
    for name, pos, dep, salary, wt in EMPLOYEES:
        conn.execute("INSERT INTO employees(code,name,position,department,salary_minor,"
                     "work_type,sector,hire_date) VALUES(?,?,?,?,?,?,'private_non_oil',"
                     "'2024-03-01')",
                     (db.next_code(conn, "employees"), name, pos, dep,
                      db.to_minor(salary), wt))
    conn.commit()

    suppliers = [db.row_to_dict(r) for r in
                 conn.execute("SELECT * FROM counterparties WHERE kind='supplier'").fetchall()]
    customers = [db.row_to_dict(r) for r in
                 conn.execute("SELECT * FROM counterparties WHERE kind='customer'").fetchall()]
    items = [db.row_to_dict(r) for r in conn.execute("SELECT * FROM items").fetchall()]
    employees = [db.row_to_dict(r) for r in conn.execute("SELECT * FROM employees").fetchall()]
    goods = [i for i in items if i["kind"] in ("goods", "material")]
    services = [i for i in items if i["kind"] == "service"]

    # ---- Başlanğıc qalıqlar (01.01.2026) ----
    conn.execute("DELETE FROM opening_balances")
    for acc, dt, ct in [("51", 150000.00, 0), ("50.1", 2500.00, 0),
                        ("85", 0, 80000.00)]:
        conn.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                     "VALUES(1,?,?,?,'Başlanğıc qalıq 01.01.2026')",
                     (acc, db.to_minor(dt), db.to_minor(ct)))
    # Anbar qalığı nomenklatura üzrə (analitika ilə)
    start_stock = {1: 20, 2: 8, 3: 12, 4: 15, 5: 10, 6: 10}
    stock_value = 0.0
    for it in items:
        if it["id"] not in start_stock or it["kind"] == "service":
            continue
        qty = start_stock[it["id"]]
        val = qty * db.to_major(it["cost_minor"])
        stock_value += val
        conn.execute("INSERT INTO opening_balances(org_id,account,dt,ct,item,wh,note) "
                     "VALUES(1,'41.1',?,?,?,1,'Başlanğıc anbar qalığı')",
                     (db.to_minor(val), 0, it["id"]))
    conn.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                 "VALUES(1,'88.2',0,?,'Başlanğıc qalıq 01.01.2026')",
                 (db.to_minor(2500.00 + 150000.00 + stock_value - 80000.00),))
    conn.commit()

    def make(dt, doc_type, data, party=None, post=True):
        num = db.next_number(conn, doc_type, dt)
        did = D.save_document(conn, doc_type, num, dt, 1, party,
                              data.pop("_comment", ""), data)
        if post:
            D.post_document(conn, did)
        return did

    # ---- Əsas vəsaitlər ----
    make("2026-01-08", "fa_receipt", {
        "name": "Yük avtomobili (anbar)", "inv_no": "EV-0001", "group_code": "01.5",
        "cost": 24000.00, "vat": 0, "useful_months": 60, "start_date": "2026-01-01",
        "_comment": "Anbar üçün avtomobil"}, party=suppliers[2]["id"])
    make("2026-01-08", "fa_receipt", {
        "name": "Server otağı avadanlığı", "inv_no": "EV-0002", "group_code": "01.4",
        "cost": 9600.00, "vat": 0, "useful_months": 48, "start_date": "2026-01-01",
        "_comment": "İT avadanlığı"}, party=suppliers[0]["id"])

    months = [("2026-01", 28), ("2026-02", 26), ("2026-03", 30), ("2026-04", 29),
              ("2026-05", 30), ("2026-06", 27), ("2026-07", 31)]

    for period, last_day in months:
        year, mon = period.split("-")
        first = "%s-%s-01" % (year, mon)
        last = "%s-%s-%02d" % (year, mon, last_day)

        def day(lo=1, hi=None):
            return "%s-%s-%02d" % (year, mon, random.randint(lo, hi or last_day))

        # ---------------- 1. Satışlar (əvvəl planlaşdırılır) ----------------
        sold = {}
        month_sales = 0.0
        for _ in range(random.randint(11, 16)):
            cust = random.choice(customers)
            lines = []
            for _ in range(random.randint(1, 3)):
                if random.random() < 0.30:
                    it = random.choice(services)
                    qty = random.randint(5, 25)
                else:
                    it = random.choice(goods)
                    qty = random.randint(2, 7)
                    sold[it["id"]] = sold.get(it["id"], 0) + qty
                lines.append({"item_id": it["id"], "qty": qty,
                              "price": db.to_major(it["price_minor"]),
                              "vat_rate": 0.18})
            did = make(day(10), "sale", {"vat_included": False, "wh_id": 1,
                                         "lines": lines,
                                         "_comment": "%s - satış" % cust["name"]},
                       party=cust["id"])
            month_sales += db.to_major(D.get_document(conn, did)["total_minor"])

        # ---------------- 2. Alışlar (satılan həcmi örtür) ----------------
        unpaid = []
        by_id = {i["id"]: i for i in items}
        for item_id, qty in sorted(sold.items()):
            need = int(qty * random.uniform(1.00, 1.30)) + random.randint(0, 2)
            it = by_id[item_id]
            while need > 0:
                take = min(need, random.randint(8, 18))
                need -= take
                sup = random.choice(suppliers)
                doc = {"vat_included": False, "wh_id": 1,
                       "lines": [{"item_id": item_id, "qty": take,
                                  "price": db.to_major(it["cost_minor"]),
                                  "vat_rate": 0.18}],
                       "_comment": "%s - alış" % sup["name"]}
                did = make(day(1, 9), "purchase", doc, party=sup["id"])
                total = db.to_major(D.get_document(conn, did)["total_minor"])
                if random.random() < 0.85:
                    make(day(1, 12), "payment_out", {
                        "amount": total, "kind": "supplier", "bank_id": 1,
                        "purpose": "Alış üzrə ödəniş", "_comment": sup["name"]},
                        party=sup["id"])
                else:
                    unpaid.append((sup, total))
        for sup, total in unpaid:
            make(last, "payment_out", {
                "amount": total, "kind": "supplier", "bank_id": 1,
                "purpose": "Alış üzrə ödəniş (möhlet)", "_comment": sup["name"]},
                party=sup["id"])

        # ---------------- 3. Alıcılardan daxilolmalar (~93%) ----------------
        remaining = round(month_sales * random.uniform(0.93, 0.98), 2)
        n_pay = random.randint(3, 6)
        for i in range(n_pay):
            left = n_pay - i
            amt = round(remaining / left, 2) if left > 1 else round(remaining, 2)
            remaining = round(remaining - amt, 2)
            if amt <= 0:
                continue
            cust = random.choice(customers)
            make(day(12), "payment_in", {"amount": amt, "kind": "customer",
                                         "bank_id": 1, "purpose": "Satış üzrə ödəniş",
                                         "_comment": cust["name"]}, party=cust["id"])

        # ---------------- 4. Kommunal və inzibati xərclər ----------------
        for label, amt in (("Elektrik enerjisi", round(random.uniform(180, 420), 2)),
                           ("İnternet və rabitə", round(random.uniform(60, 140), 2)),
                           ("Kanselyariya ləvazimatları", round(random.uniform(40, 120), 2)),
                           ("Ofisin icarə haqqı", 900.00)):
            make(day(), "manual", {"lines": [{"dt": "26", "ct": "51", "amount": amt,
                                              "note": label}], "_comment": label})

        # ---------------- 5. Əmək haqqı ----------------
        make(last, "payroll", {"period": period,
                               "rows": [{"emp_id": e["id"],
                                         "gross": db.to_major(e["salary_minor"])}
                                        for e in employees],
                               "_comment": "%s əmək haqqı" % period})
        prow = conn.execute(
            "SELECT data FROM documents WHERE doc_type='payroll' AND doc_date=? "
            "ORDER BY id DESC LIMIT 1", (last,)).fetchone()
        import json as _json
        pdata = _json.loads(prow["data"]) if prow else {}
        make(last, "payroll_payment", {
            "source": "bank", "bank_id": 1,
            "rows": [{"emp_id": r["emp_id"], "net": r["calc"]["net"]}
                     for r in pdata.get("rows", [])],
            "_comment": "%s əmək haqqının ödənilməsi" % period})

        # ---------------- 6. Amortizasiya ----------------
        make(last, "fa_depreciation", {"_comment": "%s amortizasiya" % period})

        # ---------------- 7. Vergilər (ayın 20-si) ----------------
        pay_day = "%s-%s-20" % (year, mon)
        for kind, acc in (("income_tax", "68.3"), ("social", "69"),
                          ("unemployment", "67.1"), ("medical", "67.2")):
            t = core.account_turnovers(conn, acc, 1, first, last)
            amt = db.to_major(t["ct"] - t["dt"])
            if amt > 0:
                make(pay_day, "tax_payment", {
                    "rows": [{"kind": kind, "amount": amt,
                              "note": "%s üzrə ödəniş" % acc}],
                    "bank_id": 1, "_comment": "%s %s" % (acc, period)})

        # ---------------- 8. ƏDV ----------------
        try:
            make(last, "vat_accrual", {"date_from": first,
                                       "_comment": "%s ƏDV bəyannaməsi" % period})
        except Exception:      # noqa: BLE001
            pass
        t = core.account_turnovers(conn, "68.1", 1, first, last)
        vat_pay = db.to_major(t["ct"] - t["dt"])
        if vat_pay > 0:
            make(pay_day, "tax_payment", {
                "rows": [{"kind": "vat", "amount": vat_pay,
                          "note": "%s ƏDV" % period}],
                "bank_id": 1, "_comment": "ƏDV %s" % period})

        # ---------------- 9. Dövrün bağlanması ----------------
        try:
            make(last, "period_close", {"date_from": first, "calc_profit_tax": True,
                                        "_comment": "%s dövrün bağlanması" % period})
        except Exception:      # noqa: BLE001
            pass

    conn.commit()
    return {"ok": True}
