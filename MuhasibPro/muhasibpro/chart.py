# -*- coding: utf-8 -*-
"""Azərbaycan Respublikası Maliyyə Nazirliyinin təsdiq etdiyi
MÜHASİBAT UÇOTUNUN HESABLAR PLANI (Milli Hesablar Planı).

type: 'A' - aktiv (debit qalığı), 'P' - passiv (kredit qalığı),
      'AP' - aktiv-passiv, 'X' - balansarxası
kind: 'balance' - balans hesabı, 'pnl' - maliyyə nəticələri hesabı,
      'offbalance' - balansarxası
"""

# (kod, ad, tip, növ, bölmə)
CHART = [
    # ---------------- Qeyri-maddi və maddi uzunmüddətli aktivlər ----------------
    ("01", "Əsas vəsaitlər", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.1", "Binalar", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.2", "Qurğular (tikililər)", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.3", "Ötürücü qurğular", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.4", "Maşınlar və avadanlıqlar", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.5", "Nəqliyyat vasitələri", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.6", "Alət və cihazlar", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.7", "İstehsalat və təsərrüfat inventarı", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("01.9", "Digər əsas vəsaitlər", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("02", "Əsas vəsaitlərin köhnəlməsi (amortizasiyası)", "P", "balance", "1. Uzunmüddətli aktivlər"),
    ("03", "Uzunmüddətli icarəyə götürülmüş əsas vəsaitlər", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("04", "Qeyri-maddi aktivlər", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("05", "Qeyri-maddi aktivlərin köhnəlməsi (amortizasiyası)", "P", "balance", "1. Uzunmüddətli aktivlər"),
    ("06", "Uzunmüddətli maliyyə qoyuluşları", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("07", "Quraşdırılası avadanlıqlar", "A", "balance", "1. Uzunmüddətli aktivlər"),
    ("08", "Kapital qoyuluşları", "A", "balance", "1. Uzunmüddətli aktivlər"),

    # ---------------- İstehsalat ehtiyatları ----------------
    ("10", "Materiallar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.1", "Xammal və materiallar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.2", "Alınmış yarımfabrikatlar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.3", "Yanacaq", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.4", "Ehtiyat hissələri", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.5", "Tikinti materialları", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.6", "Kəndir-tara və digər materiallar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("10.9", "Digər materiallar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("11", "Böyüdülməkdə və kökəldilməkdə olan heyvanlar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("12", "Azqiymətli və tezköhnələn əşyalar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("13", "Azqiymətli və tezköhnələn əşyaların köhnəlməsi", "P", "balance", "2. İstehsalat ehtiyatları"),
    ("14", "Maddi sərvətlərin yenidən qiymətləndirilməsi", "P", "balance", "2. İstehsalat ehtiyatları"),
    ("15", "Materialların tədarükü və əldə edilməsi", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("16", "Materialların dəyərində kənarlaşmalar", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("19", "Alınmış sərvətlər üzrə əlavə dəyər vergisi", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("19.1", "Mallar üzrə əlavə dəyər vergisi", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("19.2", "İş və xidmətlər üzrə əlavə dəyər vergisi", "A", "balance", "2. İstehsalat ehtiyatları"),
    ("19.3", "Əsas vəsaitlər üzrə əlavə dəyər vergisi", "A", "balance", "2. İstehsalat ehtiyatları"),

    # ---------------- İstehsalat xərcləri ----------------
    ("20", "Əsas istehsalat", "A", "balance", "3. İstehsalat xərcləri"),
    ("21", "Öz istehsalının yarımfabrikatları", "A", "balance", "3. İstehsalat xercləri"),
    ("23", "Köməkçi istehsalat", "A", "balance", "3. İstehsalat xərcləri"),
    ("25", "Ümumistehsalat xərcləri", "A", "balance", "3. İstehsalat xərcləri"),
    ("26", "Ümumtəsərrüfat xərcləri", "A", "balance", "3. İstehsalat xərcləri"),
    ("28", "İstehsalatda zay", "A", "balance", "3. İstehsalat xərcləri"),
    ("29", "Xidmətedici istehsalat və təsərrüfatlar", "A", "balance", "3. İstehsalat xərcləri"),
    ("30", "Qeyri-kapital işlər", "A", "balance", "3. İstehsalat xərcləri"),
    ("31", "Gələcək dövrlərin xərcləri", "A", "balance", "3. İstehsalat xərcləri"),
    ("36", "Bitməmiş işlər üzrə yerinə yetirilmiş mərhələlər", "A", "balance", "3. İstehsalat xərcləri"),
    ("37", "Məhsul (iş, xidmət) buraxılışı", "A", "balance", "3. İstehsalat xərcləri"),

    # ---------------- Hazır məhsul, mallar və satış ----------------
    ("40", "Hazır məhsul", "A", "balance", "4. Hazır məhsul və mallar"),
    ("41", "Mallar", "A", "balance", "4. Hazır məhsul və mallar"),
    ("41.1", "Anbarda olan mallar", "A", "balance", "4. Hazır məhsul və mallar"),
    ("41.2", "Ticarət obyektlərində olan mallar", "A", "balance", "4. Hazır məhsul və mallar"),
    ("42", "Ticarət əlavəsi", "P", "balance", "4. Hazır məhsul və mallar"),
    ("43", "Kommersiya xərcləri", "A", "balance", "4. Hazır məhsul və mallar"),
    ("44", "Tədavül xərcləri", "A", "balance", "4. Hazır məhsul və mallar"),
    ("45", "Yüklənmiş mallar", "A", "balance", "4. Hazır məhsul və mallar"),
    ("46", "Məhsul (iş, xidmət) satışı", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("46.1", "Məhsul (iş, xidmət) satışı - ƏDV-yə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("46.2", "Məhsul (iş, xidmət) satışı - ƏDV-yə cəlb edilməyən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("46.3", "Məhsul (iş, xidmət) satışı - ƏDV-yə 0% dərəcə ilə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("47", "Əsas vəsaitlərin satışı və sair xaricolmaları", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("47.1", "Əsas vəsaitlərin satışı - ƏDV-yə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("47.2", "Əsas vəsaitlərin satışı - ƏDV-yə cəlb edilməyən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("47.3", "Əsas vəsaitlərin satışı - ƏDV-yə 0% dərəcə ilə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("48", "Sair aktivlərin satışı", "P", "pnl", "5. Satış və maliyyə nəticəleri"),
    ("48.1", "Sair aktivlərin satışı - ƏDV-yə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("48.2", "Sair aktivlərin satışı - ƏDV-yə cəlb edilməyən", "P", "pnl", "5. Satış və maliyyə nəticələri"),
    ("48.3", "Sair aktivlərin satışı - ƏDV-yə 0% dərəcə ilə cəlb edilən", "P", "pnl", "5. Satış və maliyyə nəticələri"),

    # ---------------- Pul vəsaitləri ----------------
    ("50", "Kassa", "A", "balance", "6. Pul vəsaitləri"),
    ("50.1", "Kassa - milli valyuta (AZN)", "A", "balance", "6. Pul vəsaitləri"),
    ("50.2", "Kassa - xarici valyuta", "A", "balance", "6. Pul vəsaitləri"),
    ("51", "Hesablaşma hesabı", "A", "balance", "6. Pul vəsaitləri"),
    ("52", "Valyuta hesabı", "A", "balance", "6. Pul vəsaitləri"),
    ("55", "Banklarda olan xüsusi hesablar", "A", "balance", "6. Pul vəsaitləri"),
    ("56", "Pul sənədləri", "A", "balance", "6. Pul vəsaitləri"),
    ("57", "Yolda olan köçürmələr", "A", "balance", "6. Pul vəsaitləri"),
    ("58", "Qısamüddətli maliyyə qoyuluşları", "A", "balance", "6. Pul vəsaitləri"),

    # ---------------- Hesablaşma hesabları ----------------
    ("60", "Malsatan və podratçılarla hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("61", "Verilmiş avanslar üzrə hesablaşmalar", "A", "balance", "7. Hesablaşma hesabları"),
    ("62", "Alıcılar və sifarişçilərlə hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("63", "İddialar üzrə hesablaşmalar", "A", "balance", "7. Hesablaşma hesabları"),
    ("64", "Alınmış avanslar üzrə hesablaşmalar", "P", "balance", "7. Hesablaşma hesabları"),
    ("65", "Əmlak və şəxsi sığorta üzrə hesablaşmalar", "A", "balance", "7. Hesablaşma hesabları"),
    ("67", "Büdcədənkənar ödənişlər üzrə hesablaşmalar", "P", "balance", "7. Hesablaşma hesabları"),
    ("67.1", "İşsizlikdən sığorta haqqı", "P", "balance", "7. Hesablaşma hesabları"),
    ("67.2", "İcbari tibbi sığorta haqqı", "P", "balance", "7. Hesablaşma hesabları"),
    ("68", "Büdcə ilə hesablaşmalar", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.1", "Əlavə dəyər vergisi", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.2", "Mənfəətdən vergi", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.3", "Gəlir vergisi", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.4", "Cərimə sanksiyası", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.5", "Əmlak vergisi", "P", "balance", "7. Hesablaşma hesabları"),
    ("68.6", "Sair vergilər və ödənişlər", "P", "balance", "7. Hesablaşma hesabları"),
    ("69", "Sosial sığorta və təminat üzrə hesablaşmalar", "P", "balance", "7. Hesablaşma hesabları"),
    ("70", "Əməyin ödənişi üzrə işçi heyəti ilə hesablaşmalar", "P", "balance", "7. Hesablaşma hesabları"),
    ("71", "Təhtəlhesab şəxslərlə hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("73", "Sair əməliyyatlar üzrə işçi heyəti ilə hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("75", "Təsisçilərlə hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("76", "Müxtəlif debitor və kreditorlarla hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("76.1", "Valyutanın konvertasiyası", "AP", "balance", "7. Hesablaşma hesabları"),
    ("78", "Törəmə (asılı) müəssisələrlə hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),
    ("79", "Təsərrüfatdaxili hesablaşmalar", "AP", "balance", "7. Hesablaşma hesabları"),

    # ---------------- Kapital və maliyyə nəticələri ----------------
    ("80", "Mənfəət və zərər", "AP", "pnl", "8. Kapital və maliyyə nəticələri"),
    ("81", "Mənfəətin istifadəsi", "A", "balance", "8. Kapital və maliyyə nəticələri"),
    ("82", "Qiymətləndiriləcək ehtiyatlar", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("83", "Gələcək dövrlərin gəlirləri", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("84", "Sərvətlərin əskikgəlməsi və xarabolmasından itkilər", "A", "balance", "8. Kapital və maliyyə nəticələri"),
    ("85", "Nizamnamə kapitalı", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("86", "Ehtiyat kapitalı", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("87", "Əlavə kapital", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("88", "Bölüşdürülməmiş mənfəət (ödənilməmiş zərər)", "AP", "balance", "8. Kapital və maliyyə nəticələri"),
    ("88.1", "Hesabat ilinin bölüşdürülməmiş mənfəəti (ödənilməmiş zərəri)", "AP", "balance", "8. Kapital və maliyyə nəticələri"),
    ("88.2", "Keçmiş illərin bölüşdürülməmiş mənfəəti (ödənilməmiş zərəri)", "AP", "balance", "8. Kapital və maliyyə nəticələri"),
    ("89", "Qarşıdakı xərclər və ödənişlər üçün ehtiyatlar", "P", "balance", "8. Kapital və maliyyə nəticələri"),
    ("90", "Qısamüddətli bank kreditləri", "P", "balance", "9. Borclar və kreditlər"),
    ("92", "Uzunmüddətli bank kreditləri", "P", "balance", "9. Borclar və kreditlər"),
    ("93", "İşçilər üçün bank kreditləri", "P", "balance", "9. Borclar və kreditlər"),
    ("94", "Qısamüddətli borclar", "P", "balance", "9. Borclar və kreditlər"),
    ("95", "Uzunmüddətli borclar", "P", "balance", "9. Borclar və kreditlər"),
    ("96", "Məqsədli maliyyələşmələr və daxilolmalar", "P", "balance", "9. Borclar və kreditlər"),
    ("97", "İcarə öhdəlikləri", "P", "balance", "9. Borclar və kreditlər"),

    # ---------------- Balansarxası hesablar ----------------
    ("001", "İcarəyə götürülmüş əsas vəsaitlər (balansarxası)", "X", "offbalance", "10. Balansarxası hesablar"),
    ("002", "Məsuliyyətli mühafizəyə qəbul edilmiş mallar (balansarxası)", "X", "offbalance", "10. Balansarxası hesablar"),
]


def account_sections():
    out = []
    for row in CHART:
        if row[4] not in out:
            out.append(row[4])
    return out


# ---- Defolt sistem parametrləri ----
DEFAULT_SETTINGS = {
    # ƏDV
    "vat_rate": "0.18",
    "vat_input_account": "19.2",
    "vat_output_account": "68.1",
    # Mənfəət vergisi
    "profit_tax_rate": "0.20",
    "profit_tax_account": "68.2",
    "profit_result_account": "80",
    "retained_earnings_account": "88.1",
    # Əmək haqqı
    "salary_account": "70",
    "income_tax_account": "68.3",
    "social_ins_account": "69",
    "unemployment_ins_account": "67.1",
    "medical_ins_account": "67.2",
    "salary_expense_account": "26",
    "payroll_profile": "private_non_oil",
    # Pul
    "cash_account": "50.1",
    "bank_account": "51",
    # Alış / satış
    "purchase_goods_account": "41.1",
    "purchase_materials_account": "10.1",
    "purchase_service_account": "26",
    "sales_account": "46.1",
    "cost_account": "41.1",
    "supplier_account": "60",
    "customer_account": "62",
    # Əsas vəsaitlər
    "fa_account": "01.4",
    "fa_capex_account": "08",
    "fa_depr_account": "02",
    "fa_depr_expense_account": "26",
    # Ümumi
    "default_org": "1",
    "base_currency": "AZN",
    "fiscal_year_start": "01-01",
    "rounding": "0.01",
    "company_name": "",
}
