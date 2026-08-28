# -*- coding: utf-8 -*-
"""AGA Nümunə Məlumatlar Generatoru (Demo Data Generator).
KonfigürasyonaGöreRapor.txt konfiqurasiyasına uyğun zəngin nümunə şirkət və sənədlər.
"""

from . import db
from . import catalogs
from . import documents
from . import core


def seed_setup_data(conn):
    """Yeni (təmiz) şirkət üçün yalnız REFERANS soraqçaları yazır.

    Bunlar istifadəçinin öz məlumatı deyil, sistemin işləməsi üçün lazım olan
    standart soraqçalardır: valyutalar, ölçü vahidləri, ƏDV dərəcələri,
    qiymət növləri. Şirkət, anbar, məhsul, kontragent — hamısı təmiz qalır.
    """
    with db.transaction(conn):
        # Əgər artıq yüklənibsə, təkrar yükləmə (idempotent)
        existing = conn.execute("SELECT COUNT(*) c FROM cat_currencies").fetchone()["c"]
        if existing > 0:
            return

        # Valyutalar
        for code, desc, full, rate in (
            ("AZN", "AZN", "Azərbaycan Manatı", 1.0),
            ("USD", "USD", "ABŞ Dolları", 1.7000),
            ("EUR", "EUR", "Avro", 1.8500),
            ("TRY", "TRY", "Türk Lirəsi", 0.0450),
        ):
            catalogs.save_catalog_item(conn, "Currencies", {
                "code": code, "description": desc, "description_full": full,
                "rate": rate, "repetition": 1,
            })

        # Ölçü vahidləri
        for code, desc in (
            ("000000001", "ədəd"),
            ("000000002", "kq"),
            ("000000003", "qutu"),
            ("000000004", "metr"),
        ):
            catalogs.save_catalog_item(conn, "Units", {"code": code, "description": desc})

        # ƏDV dərəcələri
        for code, desc, rate in (
            ("18", "ƏDV 18%", 18.0),
            ("00", "ƏDV 0%", 0.0),
            ("EX", "ƏDV-siz", 0.0),
        ):
            catalogs.save_catalog_item(conn, "VATRates", {"code": code, "description": desc, "rate": rate})

        # Qiymət növləri
        catalogs.save_catalog_item(conn, "PriceTypes", {"code": "RET", "description": "Pərakəndə"})
        catalogs.save_catalog_item(conn, "PriceTypes", {"code": "WHO", "description": "Topdan"})


def seed_demo_data(conn):
    """Nümunə şirkət, soraqçalar və təsdiqlənmiş sənədlər toplusunu bazaya yazır."""
    with db.transaction(conn):
        # Əvvəlcə referans soraqçaları yüklə (idempotent)
        seed_setup_data(conn)
        # Əgər artıq məlumat varsa, təkrar yükləmə
        existing = conn.execute("SELECT COUNT(*) c FROM cat_companies").fetchone()["c"]
        if existing > 0:
            return

        def get_id(table, code):
            row = conn.execute(f"SELECT id FROM {table} WHERE code = ?", (code,)).fetchone()
            return row["id"] if row else None

        # 1. Şirkət (Company)
        comp = catalogs.save_catalog_item(conn, "Companies", {
            "code": "000000001",
            "description": "Azəri Ticarət MMC",
            "legal_name": "Azəri Ticarət Məhdud Məsuliyyətli Cəmiyyəti",
            "tin": "1302456781",
            "address": "Bakı şəhəri, Nizami küçəsi 45",
            "phone": "+994 12 498 00 11",
            "email": "info@azeritrade.az",
            "tax_office": "Bakı Şəhəri Kiçik Sahibkarlıqla İş Baş İdarəsi",
        })

        # 2. Valyutalar (Currencies) — kodla götür
        c_azn = {"id": get_id("cat_currencies", "AZN")}
        c_usd = {"id": get_id("cat_currencies", "USD")}
        c_eur = {"id": get_id("cat_currencies", "EUR")}
        c_try = {"id": get_id("cat_currencies", "TRY")}

        # 3. Ölçü Vahidləri (Units)
        u_pcs = {"id": get_id("cat_units", "000000001")}
        u_kg = {"id": get_id("cat_units", "000000002")}
        u_box = {"id": get_id("cat_units", "000000003")}
        u_m = {"id": get_id("cat_units", "000000004")}

        # 4. ƏDV Dərəcələri (VAT Rates)
        vr_18 = {"id": get_id("cat_vat_rates", "18")}
        vr_0 = {"id": get_id("cat_vat_rates", "00")}
        vr_none = {"id": get_id("cat_vat_rates", "EX")}

        # 5. Qiymət Növləri (Price Types)
        pt_retail = {"id": get_id("cat_price_types", "RET")}
        pt_wholesale = {"id": get_id("cat_price_types", "WHO")}

        # 6. Anbarlar (Warehouses)
        wh_main = catalogs.save_catalog_item(conn, "Warehouses", {"code": "WH-01", "description": "Mərkəzi Anbar", "address": "Bakı ş., Dərnəgül şosesi 14"})
        wh_branch = catalogs.save_catalog_item(conn, "Warehouses", {"code": "WH-02", "description": "Nizami Filialı Anbarı", "address": "Bakı ş., Nizami k. 45"})

        # 7. Kassa və Bank Hesabları
        cash_main = catalogs.save_catalog_item(conn, "CashAccounts", {"description": "Mərkəzi Kassa AZN", "currency_id": c_azn["id"], "company_id": comp["id"]})
        bank_kapital = catalogs.save_catalog_item(conn, "BankAccounts", {
            "description": "Kapital Bank AZN Hesabı",
            "account_number": "22801000000000123456",
            "iban": "AZ21NABZ01350100000000123456",
            "bank": "Kapital Bank ASC",
            "swift": "NABZAZ2X",
            "currency_id": c_azn["id"],
            "company_id": comp["id"],
        })
        bank_abb = catalogs.save_catalog_item(conn, "BankAccounts", {
            "description": "ABB Bank AZN Hesabı",
            "account_number": "38019440023456789012",
            "iban": "AZ45IBAZ38019440023456789012",
            "bank": "Azərbaycan Beynəlxalq Bankı",
            "swift": "IBAZAZ2X",
            "currency_id": c_azn["id"],
            "company_id": comp["id"],
        })

        # 8. Məhsullar (Products)
        p_laptop = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000001", "description": "Noutbuk ASUS VivoBook 15",
            "detailed_description": "Intel Core i5, 16GB RAM, 512GB SSD",
            "product_type": "Inventory", "unit_id": u_pcs["id"], "vat_rate_id": vr_18["id"],
        })
        p_monitor = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000002", "description": "Monitor Dell UltraSharp 27",
            "detailed_description": "4K IPS, USB-C, 60Hz",
            "product_type": "Inventory", "unit_id": u_pcs["id"], "vat_rate_id": vr_18["id"],
        })
        p_printer = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000003", "description": "Lazer Printer HP LaserJet Pro M404",
            "detailed_description": "Monoxrom şəbəkə printeri",
            "product_type": "Inventory", "unit_id": u_pcs["id"], "vat_rate_id": vr_18["id"],
        })
        p_keyboard = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000004", "description": "Simsiz Dəst Logitech MK270 (Klaviatura + Siçan)",
            "detailed_description": "Wireless 2.4GHz dəst",
            "product_type": "Inventory", "unit_id": u_pcs["id"], "vat_rate_id": vr_18["id"],
        })
        p_paper = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000005", "description": "Ofis Kağızı Double A A4 80g (5x500 vərəq)",
            "detailed_description": "A4 ağ ofis kağızı qutu",
            "product_type": "Inventory", "unit_id": u_box["id"], "vat_rate_id": vr_18["id"],
        })
        p_service = catalogs.save_catalog_item(conn, "Products", {
            "code": "000000006", "description": "Şəbəkə və İT Quraşdırma Xidməti",
            "detailed_description": "Ofis İT infrastrukturunun qurulması",
            "product_type": "Service", "unit_id": u_pcs["id"], "vat_rate_id": vr_18["id"],
        })

        # Qiymətlər (Prices InfoReg)
        core.set_product_price(conn, pt_retail["id"], p_laptop["id"], 1450.00)
        core.set_product_price(conn, pt_wholesale["id"], p_laptop["id"], 1250.00)

        core.set_product_price(conn, pt_retail["id"], p_monitor["id"], 650.00)
        core.set_product_price(conn, pt_wholesale["id"], p_monitor["id"], 550.00)

        core.set_product_price(conn, pt_retail["id"], p_printer["id"], 480.00)
        core.set_product_price(conn, pt_wholesale["id"], p_printer["id"], 410.00)

        core.set_product_price(conn, pt_retail["id"], p_keyboard["id"], 55.00)
        core.set_product_price(conn, pt_wholesale["id"], p_keyboard["id"], 45.00)

        core.set_product_price(conn, pt_retail["id"], p_paper["id"], 38.00)
        core.set_product_price(conn, pt_wholesale["id"], p_paper["id"], 32.00)

        core.set_product_price(conn, pt_retail["id"], p_service["id"], 300.00)
        core.set_product_price(conn, pt_wholesale["id"], p_service["id"], 250.00)

        # 9. Kontragentlər (Counterparties)
        s_global = catalogs.save_catalog_item(conn, "Counterparties", {
            "code": "000000001", "description": "Global Tech Import MMC",
            "legal_name": "Global Tech Import MMC", "customer": 0, "supplier": 1,
            "tin": "1400293811", "phone": "+994 12 555 11 22", "address": "Bakı ş., Nərimanov r.",
        })
        s_delta = catalogs.save_catalog_item(conn, "Counterparties", {
            "code": "000000002", "description": "Delta Distribüsiya MMC",
            "legal_name": "Delta Distribüsiya MMC", "customer": 0, "supplier": 1,
            "tin": "2001928471", "phone": "+994 12 444 33 22", "address": "Bakı ş., Xətai r.",
        })

        c_khazar = catalogs.save_catalog_item(conn, "Counterparties", {
            "code": "000000003", "description": "Xəzər İnşaat QSC",
            "legal_name": "Xəzər İnşaat Qapalı Səhmdar Cəmiyyəti", "customer": 1, "supplier": 0,
            "tin": "1700482911", "price_type_id": pt_wholesale["id"], "phone": "+994 12 404 10 20", "address": "Bakı ş., Yasamal r.",
        })
        c_baku_biz = catalogs.save_catalog_item(conn, "Counterparties", {
            "code": "000000004", "description": "Bakı Biznes Mərkəzi MMC",
            "legal_name": "Bakı Biznes Mərkəzi MMC", "customer": 1, "supplier": 0,
            "tin": "1500392811", "price_type_id": pt_retail["id"], "phone": "+994 12 510 20 30", "address": "Bakı ş., Səbail r.",
        })
        c_qafqaz = catalogs.save_catalog_item(conn, "Counterparties", {
            "code": "000000005", "description": "Qafqaz Ticarət Evi",
            "legal_name": "Qafqaz Ticarət Evi", "customer": 1, "supplier": 0,
            "tin": "1800293841", "price_type_id": pt_retail["id"], "phone": "+994 12 490 80 70", "address": "Bakı ş., Nizami r.",
        })

        # 10. Sənədlər (Documents) və Avtomatik Təsdiq (Auto-posting)

        # Sənəd 1: Alış Qaiməsi 1 (Global Tech Import -> Mərkəzi Anbar)
        doc_pi1 = documents.save_document(conn, "SupplierInvoice", {
            "number": "PI-00000001",
            "date": "2026-08-01 10:00:00",
            "supplier_id": s_global["id"],
            "warehouse_id": wh_main["id"],
            "comment": "İlkin kompüter avadanlıqlarının alışı",
            "Inventory": [
                {"product_id": p_laptop["id"], "quantity": 10, "price": 1000.00, "vat_rate_id": vr_18["id"], "vat_amount": 1800.00, "amount": 10000.00, "total": 11800.00},
                {"product_id": p_monitor["id"], "quantity": 15, "price": 450.00, "vat_rate_id": vr_18["id"], "vat_amount": 1215.00, "amount": 6750.00, "total": 7965.00},
                {"product_id": p_keyboard["id"], "quantity": 25, "price": 30.00, "vat_rate_id": vr_18["id"], "vat_amount": 135.00, "amount": 750.00, "total": 885.00},
            ],
        }, auto_post=True)

        # Sənəd 2: Alış Qaiməsi 2 (Delta Distribüsiya -> Mərkəzi Anbar)
        doc_pi2 = documents.save_document(conn, "SupplierInvoice", {
            "number": "PI-00000002",
            "date": "2026-08-03 11:30:00",
            "supplier_id": s_delta["id"],
            "warehouse_id": wh_main["id"],
            "comment": "Printer və dəftərxana ləvazimatları alışı",
            "Inventory": [
                {"product_id": p_printer["id"], "quantity": 8, "price": 350.00, "vat_rate_id": vr_18["id"], "vat_amount": 504.00, "amount": 2800.00, "total": 3304.00},
                {"product_id": p_paper["id"], "quantity": 50, "price": 25.00, "vat_rate_id": vr_18["id"], "vat_amount": 225.00, "amount": 1250.00, "total": 1475.00},
            ],
        }, auto_post=True)

        # Sənəd 3: Bank Məxarici (Təchizatçı Global Tech-ə qismən ödəniş)
        documents.save_document(conn, "BankPayment", {
            "number": "BP-00000001",
            "date": "2026-08-05 14:00:00",
            "operation": "Supplier",
            "bank_account_id": bank_kapital["id"],
            "counterparty_id": s_global["id"],
            "payment_amount": 10000.00,
            "comment": "Alış qaiməsi PI-00000001 üzrə qismən ödəniş",
            "PaymentDetails": [
                {"invoice_doc_id": doc_pi1["id"], "invoice_doc_type": "SupplierInvoice", "payment_amount": 10000.00, "amount": 10000.00},
            ],
        }, auto_post=True)

        # Sənəd 4: Malların Yerdəyişməsi (Mərkəzi Anbar -> Nizami Filialı)
        documents.save_document(conn, "InventoryTransfer", {
            "number": "IT-00000001",
            "date": "2026-08-07 09:15:00",
            "warehouse_id": wh_main["id"],
            "warehouse_receiver_id": wh_branch["id"],
            "comment": "Nizami filialına malların transferi",
            "Inventory": [
                {"product_id": p_laptop["id"], "quantity": 3},
                {"product_id": p_monitor["id"], "quantity": 4},
                {"product_id": p_paper["id"], "quantity": 10},
            ],
        }, auto_post=True)

        # Sənəd 5: Satış Qaiməsi 1 (Xəzər İnşaat QSC-yə satış)
        doc_si1 = documents.save_document(conn, "SalesInvoice", {
            "number": "SI-00000001",
            "date": "2026-08-10 11:00:00",
            "customer_id": c_khazar["id"],
            "warehouse_id": wh_main["id"],
            "price_type_id": pt_wholesale["id"],
            "comment": "Ofis avadanlıqlarının topdan satışı",
            "Inventory": [
                {"product_id": p_laptop["id"], "quantity": 4, "price": 1250.00, "vat_rate_id": vr_18["id"], "vat_amount": 900.00, "amount": 5000.00, "total": 5900.00},
                {"product_id": p_monitor["id"], "quantity": 5, "price": 550.00, "vat_rate_id": vr_18["id"], "vat_amount": 495.00, "amount": 2750.00, "total": 3245.00},
                {"product_id": p_service["id"], "quantity": 1, "price": 250.00, "vat_rate_id": vr_18["id"], "vat_amount": 45.00, "amount": 250.00, "total": 295.00},
            ],
        }, auto_post=True)

        # Sənəd 6: Satış Qaiməsi 2 (Bakı Biznes Mərkəzi MMC-yə pərakəndə satış)
        doc_si2 = documents.save_document(conn, "SalesInvoice", {
            "number": "SI-00000002",
            "date": "2026-08-15 15:30:00",
            "customer_id": c_baku_biz["id"],
            "warehouse_id": wh_main["id"],
            "price_type_id": pt_retail["id"],
            "comment": "Ofis printer və kağız satışı",
            "Inventory": [
                {"product_id": p_printer["id"], "quantity": 3, "price": 480.00, "vat_rate_id": vr_18["id"], "vat_amount": 259.20, "amount": 1440.00, "total": 1699.20},
                {"product_id": p_paper["id"], "quantity": 20, "price": 38.00, "vat_rate_id": vr_18["id"], "vat_amount": 136.80, "amount": 760.00, "total": 896.80},
                {"product_id": p_keyboard["id"], "quantity": 5, "price": 55.00, "vat_rate_id": vr_18["id"], "vat_amount": 49.50, "amount": 275.00, "total": 324.50},
            ],
        }, auto_post=True)

        # Sənəd 7: Bank Mədaxili (Xəzər İnşaatdan ödəniş)
        documents.save_document(conn, "BankReceipt", {
            "number": "BR-00000001",
            "date": "2026-08-18 10:20:00",
            "operation": "Customer",
            "bank_account_id": bank_kapital["id"],
            "counterparty_id": c_khazar["id"],
            "payment_amount": 5000.00,
            "comment": "Qaimə SI-00000001 üzrə qismən bank ödənişi",
            "PaymentDetails": [
                {"invoice_doc_id": doc_si1["id"], "invoice_doc_type": "SalesInvoice", "payment_amount": 5000.00, "amount": 5000.00},
            ],
        }, auto_post=True)

        # Sənəd 8: Kassa Mədaxil Orderi (Bakı Biznes Mərkəzindən nağd ödəniş)
        documents.save_document(conn, "CashReceipt", {
            "number": "CR-00000001",
            "date": "2026-08-20 16:45:00",
            "operation": "Customer",
            "cash_account_id": cash_main["id"],
            "counterparty_id": c_baku_biz["id"],
            "payment_amount": 2920.50,
            "comment": "Qaimə SI-00000002 tam nağd ödəniş",
            "PaymentDetails": [
                {"invoice_doc_id": doc_si2["id"], "invoice_doc_type": "SalesInvoice", "payment_amount": 2920.50, "amount": 2920.50},
            ],
        }, auto_post=True)
