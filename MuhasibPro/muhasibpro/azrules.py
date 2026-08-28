# -*- coding: utf-8 -*-
"""Azərbaycan Respublikası Vergi Məcəlləsinə əsasən əmək haqqı və vergi
hesablama mexanizmi (2025-2028-ci illər üzrə dərəcə cədvəlləri).

Bütün dərəcələr proqramın "Tənzimləmələr -> Vergi parametrləri" bölməsindən
dəyişdirilə bilər; burada verilənlər defolt (qanunvericiliyə uyğun) dəyərlərdir.

Mənbə: AR Vergi Məcəlləsi m.101, 102, 216-cı maddələr və
"Sosial sığorta haqqında" / "Tibbi sığorta haqqında" qanunlar.
"""

from decimal import Decimal, ROUND_HALF_UP


def q(value, digits="0.01"):
    return Decimal(str(value)).quantize(Decimal(digits), rounding=ROUND_HALF_UP)


def progressive(amount, brackets):
    """Mütərəqqi şkala üzrə hesablayır.
    brackets = [(yuxarı_hədd və ya None, dərəcə), ...] artan ardıcıllıqla.
    """
    amount = Decimal(str(amount))
    if amount <= 0:
        return Decimal("0.00")
    total = Decimal("0")
    lower = Decimal("0")
    for upper, rate in brackets:
        if upper is None:
            base = amount - lower
        else:
            upper = Decimal(str(upper))
            if amount <= lower:
                break
            base = min(amount, upper) - lower
        if base > 0:
            total += base * Decimal(str(rate))
        if upper is None:
            break
        lower = upper
    return q(total)


# =====================  PROFİLLƏR  =====================
# Hər il üçün: income_tax / ss_emp / ss_erp / its (hər iki tərəf) / ui (hər iki tərəf)

_PRIVATE = {
    "name": "Qeyri-dövlət, neft-qaz olmayan sektor",
    "years": {
        2025: {
            # 2025-ci ildə qeyri-dövlət/neft-qaz olmayan sektorda 8000 AZN-dək gəlir
            # tamamilə vergidən azad idi, 200 AZN-lik güzəşt tətbiq olunmurdu.
            "income_tax": {"exempt": 0, "brackets": [(8000, 0.0), (None, 0.14)]},
            "ss_emp": {"brackets": [(200, 0.03), (None, 0.10)]},
            "ss_erp": {"brackets": [(None, 0.22)]},
            "its": {"brackets": [(8000, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
        2026: {
            "income_tax": {"exempt": 200, "brackets": [(2500, 0.03), (8000, 0.10), (None, 0.14)]},
            "ss_emp": {"brackets": [(200, 0.03), (None, 0.10)]},
            "ss_erp": {"brackets": [(200, 0.22), (None, 0.15)]},
            "its": {"brackets": [(2500, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
        2027: {
            "income_tax": {"exempt": 200, "brackets": [(2500, 0.05), (8000, 0.10), (None, 0.14)]},
            "ss_emp": {"brackets": [(200, 0.03), (None, 0.10)]},
            "ss_erp": {"brackets": [(200, 0.22), (None, 0.15)]},
            "its": {"brackets": [(2500, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
        2028: {
            "income_tax": {"exempt": 200, "brackets": [(2500, 0.07), (8000, 0.10), (None, 0.14)]},
            "ss_emp": {"brackets": [(200, 0.03), (None, 0.10)]},
            "ss_erp": {"brackets": [(200, 0.22), (None, 0.15)]},
            "its": {"brackets": [(2500, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
    },
}

_STATE = {
    "name": "Dövlət sektoru / neft-qaz sahəsi",
    "years": {
        2025: {
            "income_tax": {"exempt": 0, "brackets": [(2500, 0.14), (None, 0.25)]},
            "ss_emp": {"brackets": [(None, 0.03)]},
            "ss_erp": {"brackets": [(None, 0.22)]},
            "its": {"brackets": [(8000, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
        2026: {
            "income_tax": {"exempt": 0, "brackets": [(2500, 0.14), (None, 0.25)]},
            "ss_emp": {"brackets": [(None, 0.03)]},
            "ss_erp": {"brackets": [(None, 0.22)]},
            "its": {"brackets": [(2500, 0.02), (None, 0.005)]},
            "ui": {"brackets": [(None, 0.005)]},
        },
    },
}

PROFILES = {"private_non_oil": _PRIVATE, "state_oil": _STATE}


def year_config(profile="private_non_oil", year=2026):
    prof = PROFILES.get(profile) or _PRIVATE
    years = prof["years"]
    if year in years:
        return years[year]
    # Ən yaxın (ən son) ili götür
    keys = sorted(years.keys())
    if year < keys[0]:
        return years[keys[0]]
    return years[keys[-1]]


def calc_payroll(gross, year=2026, profile="private_non_oil",
                 work_type="main", bonus=0.0, sick=0.0, advance=0.0,
                 custom_deduction=0.0):
    """Bir işçi üzrə aylıq əmək haqqı hesablaması.

    gross    - tarif/vəzifə maaşı (AZN)
    bonus    - mükafat və digər əlavələr (vergiyə cəlb olunur)
    sick     - xəstəlik vərəqəsi üzrə ödəniş (vergiyə cəlb olunur)
    advance  - tutulmalı avans
    Nəticə: dict, bütün dəyərlər AZN (float, 2 onluq).
    """
    cfg = year_config(profile, int(year))
    gross_d = q(Decimal(str(gross)) + Decimal(str(bonus)) + Decimal(str(sick)))
    if gross_d < 0:
        gross_d = Decimal("0.00")

    # --- Gəlir vergisi (işçinin hesabına) ---
    it_cfg = cfg["income_tax"]
    exempt = Decimal(str(it_cfg.get("exempt", 0)))
    if work_type != "main":
        exempt = Decimal("0")           # güzəşt yalnız əsas iş yerində
    taxable = gross_d - exempt
    if taxable < 0:
        taxable = Decimal("0.00")
    income_tax = progressive(taxable, it_cfg["brackets"])

    # --- Sosial sığorta ---
    ss_emp = progressive(gross_d, cfg["ss_emp"]["brackets"])
    ss_erp = progressive(gross_d, cfg["ss_erp"]["brackets"])

    # --- İcbari tibbi sığorta (hər iki tərəf eyni dərəcə ilə) ---
    its_emp = progressive(gross_d, cfg["its"]["brackets"])
    its_erp = its_emp

    # --- İşsizlikdən sığorta ---
    ui_emp = progressive(gross_d, cfg["ui"]["brackets"])
    ui_erp = ui_emp

    total_deduct_emp = income_tax + ss_emp + its_emp + ui_emp
    net = gross_d - total_deduct_emp - q(advance) - q(custom_deduction)
    total_erp = ss_erp + its_erp + ui_erp
    fund = gross_d + total_erp     # əmək haqqı fondu + işəgötürən ayırmaları

    f = lambda d: float(d)  # noqa: E731
    return {
        "gross": f(gross_d),
        "taxable": f(taxable),
        "income_tax": f(income_tax),
        "ss_emp": f(ss_emp),
        "ss_erp": f(ss_erp),
        "its_emp": f(its_emp),
        "its_erp": f(its_erp),
        "ui_emp": f(ui_emp),
        "ui_erp": f(ui_erp),
        "total_emp": f(total_deduct_emp),
        "total_erp": f(total_erp),
        "advance": f(q(advance)),
        "other_deduction": f(q(custom_deduction)),
        "net": f(net),
        "cost": f(fund),
    }


# =====================  ƏDV / digər vergilər  =====================

def vat_from_gross(gross, rate=0.18):
    """ƏDV daxil qiymətdən ƏDV məbləğini ayırır."""
    g = Decimal(str(gross))
    r = Decimal(str(rate))
    return float(q(g - g / (Decimal("1") + r)))


def vat_from_net(net, rate=0.18):
    n = Decimal(str(net))
    return float(q(n * Decimal(str(rate))))


def gross_from_net(net, rate=0.18):
    n = Decimal(str(net))
    return float(q(n * (Decimal("1") + Decimal(str(rate)))))


def profit_tax(profit, rate=0.20):
    p = Decimal(str(profit))
    if p <= 0:
        return 0.0
    return float(q(p * Decimal(str(rate))))


def simplified_tax(revenue, rate=0.02):
    return float(q(Decimal(str(revenue)) * Decimal(str(rate))))


def rate_table_html(profile="private_non_oil", year=2026):
    """Parametrlər bölməsi üçün oxunaqlı mətn."""
    cfg = year_config(profile, int(year))
    lines = []
    it = cfg["income_tax"]
    lines.append("Gəlir vergisi: " + ", ".join(
        ("%sədək %.2f%%" % (u, r * 100) if u else "%.2f%%" % (r * 100))
        for u, r in it["brackets"]) + " (aylıq güzəşt: %s AZN)" % it.get("exempt", 0))
    for key, label in (("ss_emp", "Sosial sığorta (işçi)"), ("ss_erp", "Sosial sığorta (işəgötürən)"),
                       ("its", "İcbari tibbi sığorta (hər tərəf)"), ("ui", "İşsizlikdən sığorta (hər tərəf)")):
        lines.append(label + ": " + ", ".join(
            ("%sədək %.2f%%" % (u, r * 100) if u else "%.2f%%" % (r * 100))
            for u, r in cfg[key]["brackets"]))
    return lines
