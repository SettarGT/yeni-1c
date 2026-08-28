# -*- coding: utf-8 -*-
"""Hesabatlar: dövriyyə-saldo, balans, mənfəət/zərər, ƏDV, əmək haqqı və s."""

from . import azrules, core, db

REPORTS = [
    {"id": "trial_balance", "name": "Dövriyyə-saldo ведомostu", "section": "Uçot",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "account_analysis", "name": "Hesab üzrə analiz", "section": "Uçot",
     "params": [{"id": "account", "label": "Hesab", "type": "account"},
                {"id": "dim", "label": "Analitika", "type": "dim"},
                {"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "general_ledger", "name": "Böyük kitab (bütün keçidlər)", "section": "Uçot",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "balance_sheet", "name": "Balans hesabatı (Forma 1)", "section": "Hesabat",
     "params": [{"id": "date_to", "label": "Tarix", "type": "date"}]},
    {"id": "income_statement", "name": "Mənfəət və zərər (Forma 2)", "section": "Hesabat",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "vat_report", "name": "ƏDV hesabatı", "section": "Vergi",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "payroll_report", "name": "Əmək haqqı hesablaması (vedomost)", "section": "Kadrlar",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "cash_report", "name": "Kassa və bank hərəkəti", "section": "Pul",
     "params": [{"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "counterparty_report", "name": "Kontragent üzrə akt", "section": "Hesablaşmalar",
     "params": [{"id": "party", "label": "Kontragent", "type": "party"},
                {"id": "date_from", "label": "Dövrün əvvəli", "type": "date"},
                {"id": "date_to", "label": "Dövrün sonu", "type": "date"}]},
    {"id": "debtors_creditors", "name": "Debitor və kreditor borcları", "section": "Hesablaşmalar",
     "params": [{"id": "date_to", "label": "Tarix", "type": "date"}]},
    {"id": "stock_report", "name": "Anbar qalıqları", "section": "Anbar",
     "params": [{"id": "date_to", "label": "Tarix", "type": "date"}]},
    {"id": "fixed_assets", "name": "Əsas vəsaitlər və amortizasiya", "section": "Əsas vəsaitlər",
     "params": []},
    {"id": "balance_check", "name": "Balans yoxlanışı (Aktiv = Passiv)", "section": "Uçot",
     "params": [{"id": "date_to", "label": "Tarix", "type": "date"}]},
]


def _m(minor):
    return db.to_major(minor)


def _row(label, value, bold=False, indent=0, code=""):
    return {"label": label, "value": value, "bold": bold, "indent": indent, "code": code}


# ====================================================================
#  1. Dövriyyə-saldo
# ====================================================================

def trial_balance(conn, org_id=None, date_from=None, date_to=None, **kw):
    rows = core.trial_balance(conn, org_id, date_from, date_to,
                              include_offbalance=False)
    out = []
    tot = {"dt_in": 0, "ct_in": 0, "dt_turn": 0, "ct_turn": 0, "dt_out": 0, "ct_out": 0}
    for r in rows:
        if "." in r["code"]:
            continue          # yalnız sintetik hesablar
        for k in tot:
            tot[k] += r[k]
        out.append({
            "code": r["code"], "name": r["name"], "type": r["type"],
            "dt_in": _m(r["dt_in"]), "ct_in": _m(r["ct_in"]),
            "dt_turn": _m(r["dt_turn"]), "ct_turn": _m(r["ct_turn"]),
            "dt_out": _m(r["dt_out"]), "ct_out": _m(r["ct_out"]),
        })
    totals = {k: _m(v) for k, v in tot.items()}
    return {"title": "Dövriyyə-saldo %s - %s" % (date_from or "əvvəl", date_to or "bu gün"),
            "columns": [
                {"key": "code", "label": "Hesab", "type": "text", "width": 70},
                {"key": "name", "label": "Adı", "type": "text"},
                {"key": "dt_in", "label": "DT qalığı", "type": "money"},
                {"key": "ct_in", "label": "KT qalığı", "type": "money"},
                {"key": "dt_turn", "label": "DT dövriyyə", "type": "money"},
                {"key": "ct_turn", "label": "KT dövriyyə", "type": "money"},
                {"key": "dt_out", "label": "DT qalığı", "type": "money"},
                {"key": "ct_out", "label": "KT qalığı", "type": "money"},
            ],
            "grouped_header": [["Hesab", "", "", "", "Dövrün əvvəlinə", "",
                                "Dövrün dövriyyəsi", "", "Dövrün sonuna", ""]],
            "rows": out,
            "totals": totals,
            "balanced": abs(totals["dt_in"] - totals["ct_in"]) < 0.005
                        and abs(totals["dt_turn"] - totals["ct_turn"]) < 0.005
                        and abs(totals["dt_out"] - totals["ct_out"]) < 0.005}


# ====================================================================
#  2. Hesab üzrə analiz
# ====================================================================

def account_analysis(conn, org_id=None, account=None, dim="party",
                     date_from=None, date_to=None, **kw):
    account = account or "51"
    res = core.account_statement(conn, account, org_id, date_from, date_to, dim)
    acc = core.get_account(conn, account) or {"type": "A", "name": account}
    rows = []
    for e in res["entries"]:
        rows.append({
            "date": e["doc_date"],
            "doc": "%s №%s" % (e["doc_type"], e["number"]),
            "dt": e["dt"], "ct": e["ct"],
            "dt_amount": _m(e["amount"]) if (e["dt"] or "").startswith(account) else 0.0,
            "ct_amount": _m(e["amount"]) if (e["ct"] or "").startswith(account) else 0.0,
            "note": e.get("note", ""),
        })
    groups = []
    for k, v in sorted(res["groups"].items(), key=lambda x: str(x[0])):
        groups.append({"key": core.dim_name(conn, dim, k),
                       "dt": _m(v["dt"]), "ct": _m(v["ct"]),
                       "saldo": _m(v["dt"] - v["ct"])})
    return {"title": "Hesab üzrə analiz: %s" % core.account_title(conn, account),
            "account": account, "account_type": acc["type"],
            "rows": rows, "groups": groups,
            "dim": dim, "dim_label": core.DIM_LABELS.get(dim, dim)}


# ====================================================================
#  3. Böyük kitab
# ====================================================================

def general_ledger(conn, org_id=None, date_from=None, date_to=None, limit=5000, **kw):
    rows = []
    for e in core.general_ledger(conn, org_id, date_from, date_to, limit):
        dt_sub = []
        ct_sub = []
        for dim in ("party", "item", "emp", "bank", "cash", "wh", "fa"):
            if e.get("dt_" + dim):
                dt_sub.append(core.dim_name(conn, dim, e["dt_" + dim]))
            if e.get("ct_" + dim):
                ct_sub.append(core.dim_name(conn, dim, e["ct_" + dim]))
        rows.append({
            "date": e["doc_date"],
            "doc": "%s №%s" % (e["doc_type"], e["number"]),
            "dt": e["dt"], "dt_name": core.get_account(conn, e["dt"])["name"]
                   if core.get_account(conn, e["dt"]) else "",
            "dt_sub": ", ".join(dt_sub),
            "ct": e["ct"], "ct_name": core.get_account(conn, e["ct"])["name"]
                   if core.get_account(conn, e["ct"]) else "",
            "ct_sub": ", ".join(ct_sub),
            "amount": _m(e["amount"]),
            "note": e.get("note", ""),
        })
    return {"title": "Böyük kitab", "rows": rows,
            "total": _m(sum(r["amount"] for r in rows))}


# ====================================================================
#  4. Balans hesabatı (Forma 1)
# ====================================================================

_BALANCE_FORM = {
    "assets": [
        ("QEYRİ-MADDİ AKTİVLƏR", None, True),
        ("Qeyri-maddi aktivlər", ["04"], False),
        ("Qeyri-maddi aktivlərin amortizasiyası", ["05"], False),
        ("Cəmi qeyri-maddi aktivlər", ["04", "05"], True),
        ("ƏSAS VƏSAİTLƏR", None, True),
        ("Əsas vəsaitlər", ["01", "03"], False),
        ("Əsas vəsaitlərin amortizasiyası", ["02"], False),
        ("Cəmi əsas vəsaitlər", ["01", "03", "02"], True),
        ("Uzunmüddətli maliyyə qoyuluşları", ["06"], False),
        ("Kapital qoyuluşları və quraşdırılası avadanlıqlar", ["07", "08"], False),
        ("UZUNMÜDDƏTLİ AKTİVLƏR CƏMİ", ["01", "03", "04", "06", "07", "08", "02", "05"], True),
        ("EHTİYATLAR", None, True),
        ("Materiallar", ["10", "11", "12", "15", "16"], False),
        ("Azqiymətli əşyaların amortizasiyası", ["13"], False),
        ("Hazır məhsul", ["40"], False),
        ("Mallar", ["41", "45"], False),
        ("Ticarət əlavəsi", ["42"], False),
        ("Bitməmiş istehsalat", ["20", "21", "23", "25", "28", "29", "30", "36", "37"], False),
        ("Gələcək dövrlərin xərcləri", ["31"], False),
        ("Cəmi ehtiyatlar", ["10", "11", "12", "15", "16", "20", "21", "23", "25", "31",
                             "28", "29", "30", "36", "37", "40", "41", "45", "13", "42"], True),
        ("QISAMÜDDƏTLİ DEBİTOR BORCLAR", None, True),
        ("Alıcılar və sifarişçilərdən", ["62", "63"], False),
        ("Verilmiş avanslar", ["60", "61"], False),
        ("Təhtəlhesab şəxslərdən", ["71"], False),
        ("Digər debitor borclar", ["73", "76", "78", "79"], False),
        ("Alınmalı ƏDV", ["19"], False),
        ("Cəmi debitor borclar",
         ["19", "60", "61", "62", "63", "71", "73", "76", "78", "79"], True),
        ("PUL VƏSAİTLƏRİ", None, True),
        ("Kassa", ["50"], False),
        ("Bank hesabları", ["51", "52", "55", "56", "57"], False),
        ("Qısamüddətli maliyyə qoyuluşları", ["58"], False),
        ("Cəmi pul vəsaitləri", ["50", "51", "52", "55", "56", "57", "58"], True),
        ("QISAMÜDDƏTLİ AKTİVLƏR CƏMİ", ["10", "11", "12", "15", "16", "19", "20", "21",
                                         "23", "25", "31", "36", "37", "40", "41", "45",
                                         "50", "51", "52", "55", "56", "57", "58", "60",
                                         "61", "62", "63", "71", "73", "76", "78", "79",
                                         "13", "42"], True),
        ("AKTİV CƏMİ", None, True),
    ],
    "liabilities": [
        ("XÜSUSİ KAPİTAL", None, True),
        ("Nizamnamə kapitalı", ["85"], False),
        ("Əlavə kapital", ["87"], False),
        ("Ehtiyat kapitalı", ["86"], False),
        ("Bölüşdürülməmiş mənfəət (ödənilməmiş zərər)", ["88"], False),
        ("Yenidənqiymətləndirmə ehtiyatı", ["14"], False),
        ("Mənfəətin istifadəsi", ["81"], False),
        ("Hesabat dövrünün maliyyə nəticəsi", ["@RESULT"], False),
        ("Cəmi xüsusi kapital", ["@RESULT", "14", "85", "86", "87", "88", "81"], True),
        ("UZUNMÜDDƏTLİ ÖHDƏLİKLƏR", None, True),
        ("Uzunmüddətli bank kreditləri", ["92"], False),
        ("Uzunmüddətli borclar", ["95"], False),
        ("İcarə öhdəlikləri", ["97"], False),
        ("Məqsədli maliyyələşmələr", ["96"], False),
        ("Gələcək dövrlərin gəlirləri", ["83"], False),
        ("Cəmi uzunmüddətli öhdəliklər", ["83", "92", "95", "96", "97"], True),
        ("QISAMÜDDƏTLİ ÖHDƏLİKLƏR", None, True),
        ("Malsatan və podratçılara", ["60"], False),
        ("Alınmış avanslar", ["64"], False),
        ("Büdcə ilə hesablaşmalar", ["68"], False),
        ("Sosial sığorta üzrə", ["69"], False),
        ("Büdcədənkənar ödənişlər üzrə", ["67"], False),
        ("İşçilərlə hesablaşmalar", ["70"], False),
        ("Qısamüddətli bank kreditləri", ["90", "93"], False),
        ("Qısamüddətli borclar", ["94"], False),
        ("Digər kreditor borclar", ["62", "71", "73", "76", "78", "79"], False),
        ("Ehtiyatlar", ["82", "89"], False),
        ("Cəmi qısamüddətli öhdəliklər",
         ["60", "62", "64", "67", "68", "69", "70", "71", "73", "76", "78", "79",
          "82", "89", "90", "93", "94"], True),
        ("PASSİV CƏMİ", None, True),
    ],
}


def _net_by_prefix(saldos, codes, period_result=0, side=None, acc_types=None):
    """codes: '26' -> həmin hesabın (və alt hesablarının) xalis qalığı;
    '-26' -> tərs işarə ilə; '@RESULT' -> dövrün maliyyə nəticəsi.

    Aktiv-passiv (AP) hesablar qalığın işarəsinə görə bölünür: debit qalığı
    aktivə, kredit qalığı passivə düşür (1C-də olduğu kimi).
    """
    acc_types = acc_types or {}
    total = 0
    for c in codes:
        if c == "@RESULT":
            total += period_result
            continue
        neg = c.startswith("-")
        code = c[1:] if neg else c
        s = 0
        for k, v in saldos.items():
            if not (k == code or k.startswith(code + ".")):
                continue
            net = v["dt_out"] - v["ct_out"]
            if core._in_group(k, core.SPLIT_ACCOUNTS):
                s += max(net, 0) if side == "Aktiv" else min(net, 0)
            else:
                s += net
        if neg:
            s = -s
        total += s
    return total


def balance_sheet(conn, org_id=None, date_to=None, **kw):
    saldos = core.saldo_on_date(conn, org_id, date_to)
    chk = core.check_balance(conn, org_id, date_to)
    period_result = chk["period_result"]
    acc_types = {a["code"]: a["type"] for a in core.all_accounts(conn)}
    rows = []
    totals = {}
    for side, items in (("Aktiv", _BALANCE_FORM["assets"]),
                        ("Passiv", _BALANCE_FORM["liabilities"])):
        rows.append({"label": "=== %s ===" % side.upper(), "value": None,
                     "bold": True, "section": True})
        leaf_sum = 0
        for label, codes, bold in items:
            if label in ("AKTİV CƏMİ", "PASSİV CƏMİ"):
                totals[side] = leaf_sum
                rows.append({"label": label, "value": _m(leaf_sum), "bold": True,
                             "code": ""})
                continue
            if codes is None:
                rows.append({"label": label, "value": None, "bold": True})
                continue
            val = _net_by_prefix(saldos, codes, period_result, side, acc_types)
            if side == "Passiv":
                val = -val          # passiv tərəfdə kredit qalığı müsbət göstərilir
            if not bold:
                leaf_sum += val      # yalnız detallı sətirlər cəmə daxildir
            rows.append({"label": label, "value": _m(val), "bold": bold,
                         "code": ", ".join(codes)})
    asset_total = totals.get("Aktiv", 0)
    liab_total = totals.get("Passiv", 0)
    # Bölmə cəmləri: hesabatı oxuyan tərəf (UI / Excel) adla müraciət edə bilsin
    sec = {r["label"]: r["value"] for r in rows
           if r.get("bold") and r.get("value") is not None}
    sec.update({"AKTİVLƏR CƏMİ": _m(asset_total), "PASSİV CƏMİ": _m(liab_total),
                "Dövrün maliyyə nəticəsi": _m(period_result)})
    return {"title": "Balans hesabatı %s tarixinə" % (date_to or "bu gün"),
            "rows": rows, "totals": sec,
            "asset_total": _m(asset_total), "liab_total": _m(liab_total),
            "period_result": _m(period_result),
            "balanced": abs(asset_total - liab_total) < 1}


# ====================================================================
#  5. Mənfəət və zərər (Forma 2)
# ====================================================================

def _expense_net(conn, code, org_id, date_from, date_to):
    """Xərc hesabının dövr üzrə xalis məbləği.

    Dövr bağlanışı zamanı xərc hesabının kreditinə eyni məbləğ yazıldığı üçün
    adi 'DT - KT' sıfır verir. Bağlanış keçidləri (tag='close') nəzərə alınmır.
    """
    sub = core.account_turnovers(conn, code, org_id, date_from, date_to)
    where, args = core._where(org_id, date_from, date_to, "l.tag='close'")
    r = conn.execute(
        "SELECT SUM(l.amount) AS s FROM doc_lines l JOIN documents d ON d.id=l.document_id "
        "WHERE %s AND l.ct LIKE ?" % where, args + [code + "%"]).fetchone()
    closed = int((r["s"] if r else 0) or 0)
    return sub["dt"] - (sub["ct"] - closed)


def income_statement(conn, org_id=None, date_from=None, date_to=None, **kw):
    t = core.turnovers(conn, org_id, date_from, date_to)
    tags = core.tag_totals(conn, org_id, date_from, date_to)

    revenue_gross = tags.get("revenue", 0)
    vat_out = tags.get("vat_out", 0)
    revenue = revenue_gross - vat_out
    cogs = tags.get("cogs", 0)
    gross_profit = revenue - cogs

    admin = _expense_net(conn, "26", org_id, date_from, date_to)
    commercial = _expense_net(conn, "43", org_id, date_from, date_to)
    distribution = _expense_net(conn, "44", org_id, date_from, date_to)
    losses = _expense_net(conn, "84", org_id, date_from, date_to)
    opex = admin + commercial + distribution + losses
    operating_profit = gross_profit - opex

    t68 = t.get("68.2", {"dt": 0, "ct": 0})
    profit_tax = t68["ct"] - t68["dt"]
    t48 = t.get("48", {"dt": 0, "ct": 0})
    other = t48["ct"] - t48["dt"]
    net_profit = operating_profit - profit_tax + other

    rows = [
        _row("Satışdan gəlirlər (ƏDV-siz)", _m(revenue)),
        _row("Satılan malların (işlərin, xidmətlərin) maya dəyəri", -_m(cogs), indent=1),
        _row("Ümumi mənfəət (zərər)", _m(gross_profit), bold=True),
        _row("Ümumtəsərrüfat xərcləri (26)", -_m(admin), indent=1),
        _row("Kommersiya xərcləri (43)", -_m(commercial), indent=1),
        _row("Tədavül xərcləri (44)", -_m(distribution), indent=1),
        _row("İtkilər və əskikgəlmə (84)", -_m(losses), indent=1),
        _row("Əməliyyat mənfəəti (zərəri)", _m(operating_profit), bold=True),
        _row("Sair gəlirlər/xərclər (48)", _m(other), indent=1),
        _row("Mənfəət vergisi (68.2)", -_m(profit_tax), indent=1),
        _row("XALİS MƏNFƏƏT (ZƏRƏR)", _m(net_profit), bold=True),
    ]
    totals = {"Satışdan gəlirlər (ƏDV-siz)": _m(revenue),
              "Satılan malların (işlərin, xidmətlərin) maya dəyəri": _m(cogs),
              "Ümumi mənfəət": _m(gross_profit),
              "Xərclər cəmi": _m(opex),
              "Əməliyyat mənfəəti": _m(operating_profit),
              "Mənfəət vergisi": _m(profit_tax),
              "Gəlir cəmi": _m(revenue),
              "Maya dəyəri": _m(cogs),
              "Vergidən sonrakı xalis mənfəət": _m(net_profit)}
    return {"title": "Mənfəət və zərər haqqında hesabat: %s - %s" % (date_from, date_to),
            "rows": rows, "totals": totals, "period_result": _m(net_profit),
            "extra": [
                {"label": "Satışın həcmi (ƏDV daxil)", "value": _m(revenue_gross)},
                {"label": "Hesablanmış ƏDV", "value": _m(vat_out)},
                {"label": "Rentabillik (mənfəətlilik)",
                 "value": ("%0.2f%%" % (net_profit / revenue * 100)) if revenue else "0.00%"},
            ]}


# ====================================================================
#  6. ƏDV hesabatı
# ====================================================================

def vat_report(conn, org_id=None, date_from=None, date_to=None, **kw):
    S = db.get_settings(conn)
    out_acc = S["vat_output_account"]
    tags = core.tag_totals(conn, org_id, date_from, date_to)
    out_t = core.account_turnovers(conn, out_acc, org_id, date_from, date_to)
    in_t = core.account_turnovers(conn, "19", org_id, date_from, date_to)

    vat_out = out_t["ct"]                    # satış üzrə hesablanmış ƏDV
    vat_in = in_t["dt"]                      # alınmış (giriş) ƏDV
    offset = tags.get("vat_offset", 0)       # məxaricə çıxarılmış ƏDV
    paid = out_t["dt"] - offset              # büdcəyə köçürülmüş ƏDV
    payable = vat_out - offset

    saldos = core.saldo_on_date(conn, org_id, date_to)
    s19 = saldos.get("19", {"dt_out": 0, "ct_out": 0})
    s68 = saldos.get(out_acc, {"dt_out": 0, "ct_out": 0})

    rows = [
        _row("1. Satışdan gəlirlər (vergi tutulan baza, ƏDV-siz)",
             _m(tags.get("revenue", 0) - tags.get("vat_out", 0))),
        _row("2. Satış üzrə hesablanmış ƏDV (68.1 KT dövriyyəsi)", _m(vat_out), bold=True),
        _row("3. Alışlar üzrə baza (mallar, materiallar, xidmətlər)",
             _m(tags.get("stock", 0) + tags.get("expense", 0))),
        _row("4. Alınmış ƏDV (19-cu hesab DT dövriyyəsi)", _m(vat_in), bold=True),
        _row("5. Məxaricə çıxarılmış (əvəzləşdirilmiş) ƏDV", _m(offset)),
        _row("6. Büdcəyə ödənilməli ƏDV (sətir 2 - sətir 5)", _m(payable), bold=True),
        _row("7. Dövr ərzində büdcəyə köçürülmüş ƏDV", _m(paid)),
        _row("8. 19-cu hesabın qalığı - növbəti dövrə keçirilmiş ƏDV",
             _m(s19["dt_out"] - s19["ct_out"])),
        _row("9. 68.1 hesabının qalığı - ödənilməli ƏDV",
             _m(s68["ct_out"] - s68["dt_out"])),
    ]
    return {"title": "ƏDV hesabatı: %s - %s" % (date_from, date_to),
            "rows": rows, "payable": _m(payable), "paid": _m(paid),
            "offset": _m(offset), "rate": float(S.get("vat_rate", 0.18))}


# ====================================================================
#  7. Əmək haqqı vedomostu
# ====================================================================

def payroll_report(conn, org_id=None, date_from=None, date_to=None, **kw):
    rows = conn.execute(
        "SELECT * FROM documents WHERE doc_type='payroll' AND status='posted' "
        "AND doc_date>=? AND doc_date<=? ORDER BY doc_date",
        (date_from or "0000-01-01", date_to or "9999-12-31")).fetchall()
    out = []
    totals = {"gross": 0.0, "income_tax": 0.0, "ss_emp": 0.0, "ss_erp": 0.0,
              "its_emp": 0.0, "its_erp": 0.0, "ui_emp": 0.0, "ui_erp": 0.0,
              "net": 0.0, "cost": 0.0}
    for d in rows:
        doc = __import__("json").loads(d["data"] or "{}")
        for r in doc.get("rows", []):
            c = r.get("calc") or {}
            if not c:
                continue
            emp = conn.execute("SELECT name, position, code FROM employees WHERE id=?",
                               (r.get("emp_id"),)).fetchone()
            row = {
                "period": doc.get("period", d["doc_date"][:7]),
                "emp_code": emp["code"] if emp else "",
                "emp": emp["name"] if emp else "?",
                "position": emp["position"] if emp else "",
            }
            for k in ("gross", "income_tax", "ss_emp", "ss_erp", "its_emp",
                      "its_erp", "ui_emp", "ui_erp", "net", "cost"):
                row[k] = float(c.get(k, 0))
                totals[k] += row[k]
            out.append(row)
    totals = {k: round(v, 2) for k, v in totals.items()}
    return {"title": "Əmək haqqı vedomostu: %s - %s" % (date_from, date_to),
            "rows": out, "totals": totals}


# ====================================================================
#  8. Kassa və bank hərəkəti
# ====================================================================

def cash_report(conn, org_id=None, date_from=None, date_to=None, **kw):
    where_dt = "d.status='posted'"
    args = []
    if org_id:
        where_dt += " AND COALESCE(l.dt_org,l.ct_org,d.org_id)=?"
        args.append(org_id)
    if date_from:
        where_dt += " AND d.doc_date>=?"
        args.append(date_from)
    if date_to:
        where_dt += " AND d.doc_date<=?"
        args.append(date_to)
    rows = conn.execute(
        """SELECT d.doc_date, d.doc_type, d.number, l.dt, l.ct, l.amount, l.note,
                  l.dt_bank, l.ct_bank, l.dt_cash, l.ct_cash
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s AND (l.dt LIKE '5%%' OR l.ct LIKE '5%%')
         ORDER BY d.doc_date, d.id, l.line_no""" % where_dt, args).fetchall()
    out = []
    for r in rows:
        dt, ct = r["dt"], r["ct"]
        acc = dt if dt.startswith("5") else ct
        incoming = dt.startswith("5")
        bank = r["dt_bank"] or r["ct_bank"]
        cash = r["dt_cash"] or r["ct_cash"]
        src = core.dim_name(conn, "bank", bank) if bank else (
            core.dim_name(conn, "cash", cash) if cash else acc)
        out.append({
            "date": r["doc_date"],
            "doc": "%s №%s" % (r["doc_type"], r["number"]),
            "source": src,
            "account": acc,
            "counter": ct if incoming else dt,
            "in": _m(r["amount"]) if incoming else 0.0,
            "out": 0.0 if incoming else _m(r["amount"]),
            "note": r["note"] or "",
        })
    tin = round(sum(x["in"] for x in out), 2)
    tout = round(sum(x["out"] for x in out), 2)
    return {"title": "Kassa və bank hərəkəti", "rows": out,
            "totals": {"in": tin, "out": tout, "net": round(tin - tout, 2)}}


# ====================================================================
#  9. Kontragent üzrə akt
# ====================================================================

def counterparty_report(conn, org_id=None, party=None, date_from=None, date_to=None, **kw):
    if not party:
        return {"title": "Kontragent seçilməyib", "rows": [], "totals": {},
                "counterparty": {"name": "", "tin": ""}}
    try:
        party = int(party)
    except (TypeError, ValueError):
        return {"title": "Kontragent seçilməyib", "rows": [], "totals": {},
                "counterparty": {"name": "", "tin": ""}}
    where, args = core._where(org_id, date_from, date_to)
    rows = conn.execute(
        """SELECT d.doc_date, d.doc_type, d.number, l.dt, l.ct, l.amount, l.note,
                  l.dt_party, l.ct_party
             FROM doc_lines l JOIN documents d ON d.id=l.document_id
            WHERE %s AND (l.dt_party=? OR l.ct_party=?)
         ORDER BY d.doc_date, d.id""" % where, args + [party, party]).fetchall()
    out = []
    saldo = 0
    for r in rows:
        if r["dt_party"] == party:
            debit, credit = _m(r["amount"]), 0.0
        else:
            debit, credit = 0.0, _m(r["amount"])
        saldo += debit - credit
        out.append({"date": r["doc_date"], "doc": "%s №%s" % (r["doc_type"], r["number"]),
                    "dt": r["dt"], "ct": r["ct"], "debit": debit, "credit": credit,
                    "saldo": round(saldo, 2), "note": r["note"] or ""})
    p = conn.execute("SELECT name, tin, contract FROM counterparties WHERE id=?",
                     (party,)).fetchone()
    return {"title": "Qarşılıqlı hesablaşmalar aktı: %s" % (p["name"] if p else party),
            "counterparty": {"name": p["name"] if p else "", "tin": p["tin"] if p else ""},
            "rows": out,
            "totals": {"debit": round(sum(x["debit"] for x in out), 2),
                       "credit": round(sum(x["credit"] for x in out), 2),
                       "saldo": round(saldo, 2)}}


# ====================================================================
#  10. Debitor / kreditor borcları
# ====================================================================

_DEBT_ACCOUNTS = [("60", "Malsatan və podratçılara borc", "P"),
                  ("61", "Verilmiş avanslar", "A"),
                  ("62", "Alıcılardan alacaq", "A"),
                  ("63", "İddialar üzrə", "A"),
                  ("64", "Alınmış avanslar", "P"),
                  ("67", "Büdcədənkənar ödənişlər", "P"),
                  ("68", "Büdcəyə borc", "P"),
                  ("69", "Sosial sığorta üzrə borc", "P"),
                  ("70", "İşçilərə borc", "P"),
                  ("71", "Təhtəlhesab şəxslər", "AP"),
                  ("76", "Müxtəlif debitor/kreditorlar", "AP")]


def debtors_creditors(conn, org_id=None, date_to=None, **kw):
    saldos = core.saldo_on_date(conn, org_id, date_to)
    rows = []
    debtors = creditors = 0
    for code, label, typ in _DEBT_ACCOUNTS:
        net = 0
        for k, v in saldos.items():
            if k == code or k.startswith(code + "."):
                net += v["dt_out"] - v["ct_out"]
        if typ == "A":
            d, c = max(net, 0), max(-net, 0)
        elif typ == "P":
            d, c = max(net, 0), max(-net, 0)
        else:
            d, c = max(net, 0), max(-net, 0)
        if d == 0 and c == 0:
            continue
        debtors += d
        creditors += c
        rows.append({"code": code, "label": label, "debtor": _m(d), "creditor": _m(c)})
    return {"title": "Debitor və kreditor borcları %s tarixinə" % (date_to or "bu gün"),
            "rows": rows,
            "totals": {"debtor": _m(debtors), "creditor": _m(creditors),
                       "net": _m(debtors - creditors)}}


# ====================================================================
#  11. Anbar qalıqları
# ====================================================================

def stock_report(conn, org_id=None, date_to=None, **kw):
    items = conn.execute("SELECT * FROM items WHERE active=1 ORDER BY code").fetchall()
    out = []
    total_val = 0
    for it in items:
        if it["kind"] not in ("goods", "material", "product"):
            continue
        where, args = core._where(org_id, None, date_to)
        r = conn.execute(
            """SELECT SUM(CASE WHEN l.dt_item=? AND (l.dt LIKE '41%%' OR l.dt LIKE '40%%'
                                OR l.dt LIKE '10%%') THEN l.amount ELSE 0 END) AS din,
                      SUM(CASE WHEN l.ct_item=? AND (l.ct LIKE '41%%' OR l.ct LIKE '40%%'
                                OR l.ct LIKE '10%%') THEN l.amount ELSE 0 END) AS dout
                 FROM doc_lines l JOIN documents d ON d.id=l.document_id
                WHERE %s""" % where, (it["id"], it["id"]) + tuple(args)).fetchone()
        cost = int(it["cost_minor"] or 0)
        qty_in = int(r["din"] or 0) / cost if cost else 0
        qty_out = int(r["dout"] or 0) / cost if cost else 0
        qty = qty_in - qty_out
        if abs(qty) < 0.0001 and not r["din"] and not r["dout"]:
            continue
        val = qty * cost / 100.0
        total_val += val
        out.append({"code": it["code"], "name": it["name"], "unit": it["unit"],
                    "in": round(qty_in, 3), "out": round(qty_out, 3),
                    "qty": round(qty, 3), "cost": _m(cost), "value": round(val, 2)})
    return {"title": "Anbar qalıqları %s tarixinə" % (date_to or "bu gün"),
            "rows": out, "total_value": round(total_val, 2)}


# ====================================================================
#  12. Əsas vəsaitlər
# ====================================================================

def fixed_assets(conn, org_id=None, **kw):
    rows = conn.execute("SELECT * FROM fixed_assets ORDER BY code").fetchall()
    out = []
    tot_cost = tot_accum = tot_month = 0
    for f in rows:
        out.append({
            "code": f["code"], "name": f["name"], "inv_no": f["inv_no"],
            "group": f["group_code"], "start": f["start_date"],
            "months": f["useful_months"], "status": f["status"],
            "cost": _m(f["cost_minor"]),
            "accumulated": _m(f["accumulated_minor"]),
            "residual": _m(int(f["cost_minor"]) - int(f["accumulated_minor"])),
            "monthly": _m(f["monthly_minor"]),
        })
        tot_cost += int(f["cost_minor"])
        tot_accum += int(f["accumulated_minor"])
        tot_month += int(f["monthly_minor"]) if f["status"] == "active" else 0
    return {"title": "Əsas vəsaitlər", "rows": out,
            "totals": {"cost": _m(tot_cost), "accumulated": _m(tot_accum),
                       "residual": _m(tot_cost - tot_accum), "monthly": _m(tot_month)}}


# ====================================================================
#  13. Balans yoxlanışı
# ====================================================================

def balance_check(conn, org_id=None, date_to=None, **kw):
    res = core.check_balance(conn, org_id, date_to)
    tb = core.trial_balance(conn, org_id, None, date_to)
    dt = sum(r["dt_out"] for r in tb)
    ct = sum(r["ct_out"] for r in tb)
    rows = [
        _row("Aktivlərin cəmi", _m(res["asset"])),
        _row("Öhdəliklər + Xüsusi kapital", _m(res["liab_equity"])),
        _row("Fərq", _m(res["diff"]), bold=True),
        _row("Dövriyyə-saldo üzrə DT qalıqları cəmi", _m(dt)),
        _row("Dövriyyə-saldo üzrə KT qalıqları cəmi", _m(ct)),
    ]
    return {"title": "Balans yoxlanışı", "rows": rows,
            "balanced": res["balanced"] and abs(dt - ct) < 1,
            "message": ("Balans doğrudur: Aktiv = Passiv + Kapital"
                        if res["balanced"] else
                        "XƏTA: balans pozulub, fərq = %s" % db.fmt(res["diff"]))}


# ====================================================================
REGISTRY = {
    "trial_balance": trial_balance,
    "account_analysis": account_analysis,
    "general_ledger": general_ledger,
    "balance_sheet": balance_sheet,
    "income_statement": income_statement,
    "vat_report": vat_report,
    "payroll_report": payroll_report,
    "cash_report": cash_report,
    "counterparty_report": counterparty_report,
    "debtors_creditors": debtors_creditors,
    "stock_report": stock_report,
    "fixed_assets": fixed_assets,
    "balance_check": balance_check,
}


def run(conn, report_id, org_id=None, **params):
    fn = REGISTRY.get(report_id)
    if not fn:
        raise KeyError("Naməlum hesabat: %s" % report_id)
    return fn(conn, org_id=org_id, **params)
