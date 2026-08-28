# -*- coding: utf-8 -*-
"""1C:Jet Məlumat İdxalı: CSV / TXT fayllarından məhsul və kontragentlərin yüklənməsi."""

import csv
import io
from . import db
from . import catalogs

ENCODINGS = ("utf-8-sig", "utf-8", "cp1251", "cp1254", "cp866", "iso-8859-9", "latin-1")


def detect_and_decode(raw_bytes):
    for enc in ENCODINGS:
        try:
            return raw_bytes.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw_bytes.decode("latin-1", errors="replace")


def import_products_csv(conn, text):
    """Məhsul siyahısını (CSV/TXT) cat_products cədvəlinə idxal edir."""
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return {"imported": 0, "errors": ["Fayl boşdur"]}

    # Delimiter detect
    first_line = lines[0]
    delim = ";" if ";" in first_line else ("\t" if "\t" in first_line else ",")
    reader = csv.reader(lines, delimiter=delim)
    headers = [h.strip().lower() for h in next(reader, [])]

    # Tapılan sütunlar
    code_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("kod", "code"))), -1)
    name_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("ad", "name", "təsvir", "mehsul", "məhsul"))), -1)
    price_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("qiymət", "qiymet", "price"))), -1)

    if name_idx == -1:
        # Əgər başlıq yoxdursa və ya tapılmadısa, 0-cı sütunu kod, 1-cini ad götürək
        name_idx = 1 if len(headers) > 1 else 0
        code_idx = 0 if len(headers) > 1 else -1

    imported = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        if not row or not any(row):
            continue
        try:
            name = row[name_idx].strip() if name_idx < len(row) else ""
            if not name:
                continue
            code = row[code_idx].strip() if (code_idx != -1 and code_idx < len(row)) else ""

            # Save to products
            item = catalogs.save_catalog_item(conn, "Products", {
                "code": code,
                "description": name,
                "product_type": "Inventory",
            })

            if price_idx != -1 and price_idx < len(row):
                try:
                    p_val = float(row[price_idx].replace(",", ".").strip())
                    # Default retail price type = 1
                    from . import core
                    core.set_product_price(conn, 1, item["id"], p_val)
                except ValueError:
                    pass

            imported += 1
        except Exception as e:
            errors.append(f"Sətir {row_num}: {str(e)}")

    return {"imported": imported, "errors": errors}


def import_counterparties_csv(conn, text, default_role="Customer"):
    """Kontragentləri (Müştəri / Təchizatçı) cat_counterparties cədvəlinə idxal edir."""
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return {"imported": 0, "errors": ["Fayl boşdur"]}

    first_line = lines[0]
    delim = ";" if ";" in first_line else ("\t" if "\t" in first_line else ",")
    reader = csv.reader(lines, delimiter=delim)
    headers = [h.strip().lower() for h in next(reader, [])]

    code_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("kod", "code"))), -1)
    name_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("ad", "name", "şirkət", "müştəri", "kontragent"))), -1)
    tin_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("vöen", "voen", "tin"))), -1)
    phone_idx = next((i for i, h in enumerate(headers) if any(k in h for k in ("telefon", "tel", "phone"))), -1)

    if name_idx == -1:
        name_idx = 1 if len(headers) > 1 else 0
        code_idx = 0 if len(headers) > 1 else -1

    imported = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        if not row or not any(row):
            continue
        try:
            name = row[name_idx].strip() if name_idx < len(row) else ""
            if not name:
                continue
            code = row[code_idx].strip() if (code_idx != -1 and code_idx < len(row)) else ""
            tin = row[tin_idx].strip() if (tin_idx != -1 and tin_idx < len(row)) else ""
            phone = row[phone_idx].strip() if (phone_idx != -1 and phone_idx < len(row)) else ""

            is_cust = 1 if default_role == "Customer" else 0
            is_supp = 1 if default_role == "Supplier" else 0

            catalogs.save_catalog_item(conn, "Counterparties", {
                "code": code,
                "description": name,
                "legal_name": name,
                "tin": tin,
                "phone": phone,
                "customer": is_cust,
                "supplier": is_supp,
            })
            imported += 1
        except Exception as e:
            errors.append(f"Sətir {row_num}: {str(e)}")

    return {"imported": imported, "errors": errors}
