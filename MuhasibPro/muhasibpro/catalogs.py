# -*- coding: utf-8 -*-
"""1C:Jet Soraqçalar Meneceri (Catalogs Management).
KonfigürasyonaGöreRapor.txt soraqça strukturlarını idarə edir.
"""

from . import db

CATALOG_TABLES = {
    "Companies": "cat_companies",
    "Counterparties": "cat_counterparties",
    "Products": "cat_products",
    "Warehouses": "cat_warehouses",
    "PriceTypes": "cat_price_types",
    "Currencies": "cat_currencies",
    "BankAccounts": "cat_bank_accounts",
    "CashAccounts": "cat_cash_accounts",
    "Units": "cat_units",
    "VATRates": "cat_vat_rates",
    "TaxExemptionReasons": "cat_tax_exemption_reasons",
    "VATWithholdingCodes": "cat_vat_withholding_codes",
    "VATWithholdingRates": "cat_vat_withholding_rates",
    "Users": "cat_users",
}


def list_catalog(conn, cat_name, filters=None):
    """Soraqçanın bütün qeydlərini qaytarır."""
    table = CATALOG_TABLES.get(cat_name)
    if not table:
        raise ValueError(f"Naməlum soraqça növü: {cat_name}")

    where_clauses = ["t.is_deleted = 0"]
    params = []

    if filters:
        if filters.get("customer") is not None and cat_name == "Counterparties":
            where_clauses.append("t.customer = ?")
            params.append(1 if filters["customer"] else 0)
        if filters.get("supplier") is not None and cat_name == "Counterparties":
            where_clauses.append("t.supplier = ?")
            params.append(1 if filters["supplier"] else 0)
        if filters.get("search"):
            where_clauses.append("(t.description LIKE ? OR t.code LIKE ?)")
            s = f"%{filters['search']}%"
            params.extend([s, s])

    where_sql = "WHERE " + " AND ".join(where_clauses)

    extra_cols = ""
    extra_join = ""
    if cat_name == "Products":
        extra_cols = ", u.description AS unit_name, vr.description AS vat_rate_name, vr.rate AS vat_rate_value"
        extra_join = """
            LEFT JOIN cat_units u ON t.unit_id = u.id
            LEFT JOIN cat_vat_rates vr ON t.vat_rate_id = vr.id
        """
    elif cat_name == "BankAccounts":
        extra_cols = ", c.description AS currency_code"
        extra_join = "LEFT JOIN cat_currencies c ON t.currency_id = c.id"
    elif cat_name == "CashAccounts":
        extra_cols = ", c.description AS currency_code"
        extra_join = "LEFT JOIN cat_currencies c ON t.currency_id = c.id"
    elif cat_name == "Counterparties":
        extra_cols = ", pt.description AS price_type_name"
        extra_join = "LEFT JOIN cat_price_types pt ON t.price_type_id = pt.id"

    order_by = "t.description ASC"
    if "code" in [col[1] for col in conn.execute(f"PRAGMA table_info({table})").fetchall()]:
        order_by = "t.code ASC, t.description ASC"

    sql = f"SELECT t.* {extra_cols} FROM {table} t {extra_join} {where_sql} ORDER BY {order_by}"
    rows = conn.execute(sql, params).fetchall()
    return db.rows_to_dicts(rows)


def get_catalog_item(conn, cat_name, item_id):
    """Soraqça elementini ID ilə qaytarır."""
    table = CATALOG_TABLES.get(cat_name)
    if not table:
        raise ValueError(f"Naməlum soraqça növü: {cat_name}")

    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
    return db.row_to_dict(row)


def save_catalog_item(conn, cat_name, data):
    """Soraqça elementini yaradır və ya yeniləyir."""
    table = CATALOG_TABLES.get(cat_name)
    if not table:
        raise ValueError(f"Naməlum soraqça növü: {cat_name}")

    item_id = data.get("id")
    cols_info = conn.execute(f"PRAGMA table_info({table})").fetchall()
    valid_cols = [c[1] for c in cols_info if c[1] not in ("id", "created_at")]

    with db.transaction(conn):
        if item_id:
            # Update
            set_parts = []
            params = []
            for col in valid_cols:
                if col in data:
                    set_parts.append(f"{col} = ?")
                    params.append(data[col])
            if set_parts:
                params.append(item_id)
                conn.execute(f"UPDATE {table} SET {', '.join(set_parts)} WHERE id = ?", params)
        else:
            # Auto code generation if code exists and is empty
            if "code" in valid_cols and not data.get("code"):
                data["code"] = _generate_catalog_code(conn, table)

            insert_cols = []
            placeholders = []
            params = []
            for col in valid_cols:
                if col in data:
                    insert_cols.append(col)
                    placeholders.append("?")
                    params.append(data[col])

            sql = f"INSERT INTO {table} ({', '.join(insert_cols)}) VALUES ({', '.join(placeholders)})"
            cur = conn.execute(sql, params)
            item_id = cur.lastrowid

    return get_catalog_item(conn, cat_name, item_id)


def delete_catalog_item(conn, cat_name, item_id, permanent=False):
    """Soraqça elementini silir və ya silinmə nişanı qoyur."""
    table = CATALOG_TABLES.get(cat_name)
    if not table:
        raise ValueError(f"Naməlum soraqça növü: {cat_name}")

    with db.transaction(conn):
        if permanent:
            conn.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
        else:
            conn.execute(f"UPDATE {table} SET is_deleted = 1 WHERE id = ?", (item_id,))
    return True


def _generate_catalog_code(conn, table):
    """Avtomatik 9 rəqəmli soraqça kodu generasiyası (1C CodeLength = 9)."""
    row = conn.execute(f"SELECT code FROM {table} WHERE code GLOB '[0-9]*' ORDER BY id DESC LIMIT 1").fetchone()
    if row and row["code"]:
        try:
            nxt = int(row["code"]) + 1
        except ValueError:
            nxt = 1
    else:
        nxt = 1
    return f"{nxt:09d}"
