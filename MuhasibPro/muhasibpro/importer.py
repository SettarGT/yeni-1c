# -*- coding: utf-8 -*-
"""Məlumat idxalı: .txt / .csv / .xlsx fayllarının tanınması və bazaya yazılması.

Avtomatik: kodlaşdırma (utf-8 / cp1251 / cp856), ayırıcı (; , TAB |),
başlıq sətri və sütun adlarının tanınması.
"""

import csv
import io
import re
import zipfile

from . import db

# ---------------- Kodlaşdırma və ayırıcı ----------------

ENCODINGS = ("utf-8-sig", "utf-8", "cp1251", "cp1254", "cp866", "iso-8859-9", "latin-1")


def detect_format_bytes(raw: bytes) -> dict:
    encoding = "utf-8"
    text = None
    for enc in ENCODINGS:
        try:
            text = raw.decode(enc)
            encoding = enc
            break
        except (UnicodeDecodeError, LookupError):
            continue
    if text is None:
        text = raw.decode("latin-1", errors="replace")
        encoding = "latin-1"
    info = detect_format(text)
    info["encoding"] = encoding
    return info


def detect_format(text: str) -> dict:
    lines = [l for l in text.splitlines() if l.strip()][:50]
    if not lines:
        return {"delimiter": ";", "rows": 0, "encoding": "utf-8", "sample": []}
    best, best_score = ";", -1
    for d in (";", "\t", ",", "|"):
        counts = [l.count(d) for l in lines[:10]]
        if not counts or max(counts) == 0:
            continue
        avg = sum(counts) / len(counts)
        variance = max(counts) - min(counts)
        score = avg * 10 - variance
        if score > best_score:
            best, best_score = d, score
    reader = csv.reader(io.StringIO(text), delimiter=best)
    rows = [r for r in reader if any(c.strip() for c in r)]
    return {"delimiter": best, "rows": len(rows), "encoding": "utf-8",
            "header": rows[0] if rows else [], "sample": rows[:6],
            "columns": len(rows[0]) if rows else 0}


def read_table(path: str = None, text: str = None, raw: bytes = None) -> dict:
    """Faylı oxuyub {'header':[...], 'rows':[{col:val}]} qaytarır."""
    if text is None and raw is None and path:
        with open(path, "rb") as f:
            raw = f.read()
    if (path and path.lower().endswith((".xlsx", ".xlsm"))) or \
       (raw is not None and raw[:2] == b"PK"):
        return read_xlsx_table(raw if raw is not None else path)
    delim = ";"
    if text is None:
        if raw is None:
            return {"header": [], "rows": []}
        info = detect_format_bytes(raw)
        text = raw.decode(info["encoding"], errors="replace")
        delim = info["delimiter"]
    else:
        delim = detect_format(text)["delimiter"]
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    data = [r for r in reader if any(c.strip() for c in r)]
    if not data:
        return {"header": [], "rows": []}
    header = [h.strip() for h in data[0]]
    rows = []
    for r in data[1:]:
        rows.append({header[i] if i < len(header) else "col%d" % i:
                     (r[i].strip() if i < len(r) else "")
                     for i in range(max(len(header), len(r)))})
    return {"header": header, "rows": rows, "delimiter": delim}


# ---------------- XLSX oxuma (saf python) ----------------

def read_xlsx_table(path, sheet_index: int = 0) -> dict:
    """Excel (.xlsx) faylını oxuyur.

    `path` fayl adı, `bytes` və ya fayl-bənzər obyek ola bilər.
    """
    import io
    import xml.etree.ElementTree as ET
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    if isinstance(path, (bytes, bytearray)):
        path = io.BytesIO(bytes(path))
    shared = []
    with zipfile.ZipFile(path) as z:
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall(ns + "si"):
                shared.append("".join(t.text or "" for t in si.iter(ns + "t")))
        names = sorted(n for n in z.namelist()
                       if n.startswith("xl/worksheets/sheet"))
        if not names:
            return {"header": [], "rows": []}
        root = ET.fromstring(z.read(names[min(sheet_index, len(names) - 1)]))
    table = []
    for row in root.iter(ns + "row"):
        cells = {}
        for c in row.findall(ns + "c"):
            ref = c.get("r") or ""
            col = re.sub(r"\d+", "", ref)
            t = c.get("t")
            v = c.find(ns + "v")
            isel = c.find(ns + "is")
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr" and isel is not None:
                val = "".join(x.text or "" for x in isel.iter(ns + "t"))
            elif v is not None:
                val = v.text or ""
            else:
                val = ""
            cells[col] = val
        if cells:
            maxc = max(_col_index(k) for k in cells)
            table.append([cells.get(_col_name(i), "") for i in range(maxc + 1)])
    if not table:
        return {"header": [], "rows": []}
    header = [h.strip() for h in table[0]]
    rows = []
    for r in table[1:]:
        rows.append({header[i] if i < len(header) else "col%d" % i:
                     (str(r[i]).strip() if i < len(r) else "")
                     for i in range(max(len(header), len(r)))})
    return {"header": header, "rows": rows, "delimiter": "xlsx"}


def _col_index(name: str) -> int:
    n = 0
    for ch in name.upper():
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _col_name(idx: int) -> str:
    s = ""
    idx += 1
    while idx:
        idx, r = divmod(idx - 1, 26)
        s = chr(65 + r) + s
    return s


# ---------------- Sütun adlarının tanınması ----------------

_DIAC = {
    ord("ə"): "e", ord("Ə"): "E", ord("ı"): "i", ord("İ"): "I",
    ord("ğ"): "g", ord("Ğ"): "G", ord("ü"): "u", ord("Ü"): "U",
    ord("ö"): "o", ord("Ö"): "O", ord("ç"): "c", ord("Ç"): "C",
    ord("ş"): "s", ord("Ş"): "S", ord("â"): "a", ord("î"): "i",
    ord("û"): "u", ord("ʼ"): "", ord("’"): "", ord("'"): "",
}


def norm(s: str) -> str:
    s = (s or "").translate(_DIAC).lower().strip()
    s = re.sub(r"[^a-z0-9]", "", s)
    return s


ALIASES = {
    "code": ["kod", "code", "nomre", "no", "nomr", "sira", "invertar", "invno"],
    "name": ["ad", "name", "adi", "kontragent", "muessise", "teskilat", "organizasiya",
             "nomenklatura", "mal", "ishchi", "isci", "fis", "fio", "adsoyad", "soyadad"],
    "tin": ["voen", "tin", "inn", "vergi", "vergino"],
    "kind": ["nov", "tip", "kind", "kateqoriya", "qrup"],
    "address": ["unvan", "address", "adress"],
    "phone": ["telefon", "phone", "tel"],
    "bank": ["bank", "bankadi"],
    "iban": ["iban", "hesab", "hesabno", "account"],
    "unit": ["vahid", "unit", "olvahidi"],
    "price": ["qiymet", "price", "satis", "satish", "satisq"],
    "cost": ["maya", "mayadey", "cost", "alis", "alisq", "mayadeyeri"],
    "position": ["vezife", "position", "post", "vezifeadi"],
    "department": ["sobe", "department", "bolme", "struktur"],
    "salary": ["maas", "salary", "emekhaqqi", "emekhaqqisi", "tarif", "vezifemaasi"],
    "hire_date": ["qebul", "isegbul", "hired", "qebultarixi", "ishchetarixi"],
    "account": ["hesab", "schet", "hesabno", "account", "hesabinkodu"],
    "dt": ["debit", "borc", "borclu", "dt", "debet", "borcbalansi"],
    "ct": ["kredit", "kreditorlu", "kt", "kreditbalansi"],
    "amount": ["mebleg", "meblegi", "amount", "sum", "summa", "deyer"],
    "date": ["tarix", "date", "senadtarixi"],
    "number": ["nomre", "number", "senadno"],
    "qty": ["miqdar", "qty", "say", "kolicestvo"],
    "vat": ["edv", "vat", "edvmeblegi"],
    "note": ["qeyd", "izah", "mezmun", "note", "comment", "teyinat"],
    "work_type": ["isnovu", "worktype", "ishyeri", "esasikim"],
    "fin": ["fin", "finkod", "fin kod"],
}


def map_columns(header, wanted):
    """header -> {istenen_ad: faktiki_sutun}"""
    normed = {norm(h): h for h in header}
    out = {}
    for key in wanted:
        for alias in ALIASES.get(key, [key]):
            a = norm(alias)
            if a in normed:
                out[key] = normed[a]
                break
    return out


def _num(v):
    if v in (None, ""):
        return 0.0
    s = str(v).replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


# ---------------- İdxal funksiyaları ----------------

def import_counterparties(conn, text=None, path=None, raw=None):
    tbl = read_table(path=path, text=text, raw=raw)
    m = map_columns(tbl["header"], ["code", "name", "tin", "kind", "address",
                                    "phone", "bank", "iban"])
    if "name" not in m:
        return {"error": "'Ad' sütunu tapılmadı. Başlıq: %s" % tbl["header"]}
    ins = upd = 0
    for r in tbl["rows"]:
        name = r.get(m["name"], "").strip()
        if not name:
            continue
        code = r.get(m.get("code", ""), "").strip() or db.next_code(conn, "counterparties")
        kind = (r.get(m.get("kind", ""), "") or "both").strip().lower()
        if kind not in ("supplier", "customer", "both"):
            kind = "both"
        ex = conn.execute("SELECT id FROM counterparties WHERE code=?", (code,)).fetchone()
        if ex:
            conn.execute(
                "UPDATE counterparties SET name=?, tin=?, kind=?, address=?, phone=?, "
                "bank_name=?, iban=? WHERE id=?",
                (name, r.get(m.get("tin", ""), ""), kind, r.get(m.get("address", ""), ""),
                 r.get(m.get("phone", ""), ""), r.get(m.get("bank", ""), ""),
                 r.get(m.get("iban", ""), ""), ex["id"]))
            upd += 1
        else:
            conn.execute(
                "INSERT INTO counterparties(code,name,tin,kind,address,phone,bank_name,iban) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (code, name, r.get(m.get("tin", ""), ""), kind,
                 r.get(m.get("address", ""), ""), r.get(m.get("phone", ""), ""),
                 r.get(m.get("bank", ""), ""), r.get(m.get("iban", ""), "")))
            ins += 1
    conn.commit()
    return {"inserted": ins, "updated": upd, "total": len(tbl["rows"]),
            "mapped": m}


def import_items(conn, text=None, path=None, raw=None):
    tbl = read_table(path=path, text=text, raw=raw)
    m = map_columns(tbl["header"], ["code", "name", "unit", "price", "cost", "kind"])
    if "name" not in m:
        return {"error": "'Ad' sütunu tapılmadı. Başlıq: %s" % tbl["header"]}
    ins = upd = 0
    for r in tbl["rows"]:
        name = r.get(m["name"], "").strip()
        if not name:
            continue
        code = r.get(m.get("code", ""), "").strip() or db.next_code(conn, "items")
        kind = (r.get(m.get("kind", ""), "") or "goods").strip().lower()
        if kind not in ("goods", "material", "service", "product", "fixed_asset"):
            kind = "goods"
        price = db.to_minor(_num(r.get(m.get("price", ""), 0)))
        cost = db.to_minor(_num(r.get(m.get("cost", ""), 0)))
        ex = conn.execute("SELECT id FROM items WHERE code=?", (code,)).fetchone()
        if ex:
            conn.execute("UPDATE items SET name=?, unit=?, price_minor=?, cost_minor=?, "
                         "kind=? WHERE id=?",
                         (name, r.get(m.get("unit", ""), "əd") or "əd", price, cost,
                          kind, ex["id"]))
            upd += 1
        else:
            conn.execute("INSERT INTO items(code,name,unit,kind,price_minor,cost_minor) "
                         "VALUES(?,?,?,?,?,?)",
                         (code, name, r.get(m.get("unit", ""), "əd") or "əd",
                          kind, price, cost))
            ins += 1
    conn.commit()
    return {"inserted": ins, "updated": upd, "total": len(tbl["rows"]), "mapped": m}


def import_employees(conn, text=None, path=None, raw=None):
    tbl = read_table(path=path, text=text, raw=raw)
    m = map_columns(tbl["header"], ["code", "name", "fin", "position", "department",
                                    "salary", "hire_date", "work_type"])
    if "name" not in m:
        return {"error": "'Ad' sütunu tapılmadı. Başlıq: %s" % tbl["header"]}
    ins = upd = 0
    for r in tbl["rows"]:
        name = r.get(m["name"], "").strip()
        if not name:
            continue
        code = r.get(m.get("code", ""), "").strip() or db.next_code(conn, "employees")
        salary = db.to_minor(_num(r.get(m.get("salary", ""), 0)))
        wt = (r.get(m.get("work_type", ""), "") or "main").strip().lower()
        if wt not in ("main", "secondary"):
            wt = "main"
        ex = conn.execute("SELECT id FROM employees WHERE code=?", (code,)).fetchone()
        if ex:
            conn.execute("UPDATE employees SET name=?, fin=?, position=?, department=?, "
                         "salary_minor=?, hire_date=?, work_type=? WHERE id=?",
                         (name, r.get(m.get("fin", ""), ""), r.get(m.get("position", ""), ""),
                          r.get(m.get("department", ""), ""), salary,
                          r.get(m.get("hire_date", ""), ""), wt, ex["id"]))
            upd += 1
        else:
            conn.execute("INSERT INTO employees(code,name,fin,position,department,"
                         "salary_minor,hire_date,work_type) VALUES(?,?,?,?,?,?,?,?)",
                         (code, name, r.get(m.get("fin", ""), ""),
                          r.get(m.get("position", ""), ""), r.get(m.get("department", ""), ""),
                          salary, r.get(m.get("hire_date", ""), ""), wt))
            ins += 1
    conn.commit()
    return {"inserted": ins, "updated": upd, "total": len(tbl["rows"]), "mapped": m}


def import_opening_balances(conn, text=None, path=None, raw=None, org_id=1,
                            replace=False):
    tbl = read_table(path=path, text=text, raw=raw)
    m = map_columns(tbl["header"], ["account", "name", "dt", "ct", "amount", "note"])
    if "account" not in m:
        return {"error": "'Hesab' sütunu tapılmadı. Başlıq: %s" % tbl["header"]}
    if replace:
        conn.execute("DELETE FROM opening_balances WHERE COALESCE(org_id,?)=?",
                     (org_id, org_id))
    ins = skipped = 0
    for r in tbl["rows"]:
        acc = r.get(m["account"], "").strip()
        if not acc:
            continue
        if not conn.execute("SELECT 1 FROM accounts WHERE code=?", (acc,)).fetchone():
            skipped += 1
            continue
        dt = db.to_minor(_num(r.get(m.get("dt", ""), 0)))
        ct = db.to_minor(_num(r.get(m.get("ct", ""), 0)))
        if not dt and not ct and "amount" in m:
            # yalnız bir sütun varsa - hesabın tipinə görə yaz
            amt = db.to_minor(_num(r.get(m["amount"], 0)))
            a = conn.execute("SELECT type FROM accounts WHERE code=?", (acc,)).fetchone()
            if a and a["type"] == "P":
                ct = amt
            else:
                dt = amt
        if dt == 0 and ct == 0:
            skipped += 1
            continue
        conn.execute("INSERT INTO opening_balances(org_id,account,dt,ct,note) "
                     "VALUES(?,?,?,?,?)",
                     (org_id, acc, dt, ct, r.get(m.get("note", ""), "")))
        ins += 1
    conn.commit()
    return {"inserted": ins, "skipped": skipped, "total": len(tbl["rows"]), "mapped": m}


def import_documents(conn, text=None, path=None, raw=None, doc_type="manual",
                     org_id=1):
    """Sadə əməliyyat siyahısının idxalı:
    Tarix;DT;KT;Məbləğ;Qeyd  -> 'manual' sənədləri kimi."""
    tbl = read_table(path=path, text=text, raw=raw)
    m = map_columns(tbl["header"], ["date", "dt", "ct", "amount", "note", "number"])
    missing = [k for k in ("date", "dt", "ct", "amount") if k not in m]
    if missing:
        return {"error": "Çatışmayan sütunlar: %s. Başlıq: %s" % (missing, tbl["header"])}
    from . import documents as D
    created = 0
    errors = []
    for i, r in enumerate(tbl["rows"]):
        try:
            date = (r.get(m["date"], "") or "").strip()[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
                date = _parse_date(date)
            num = r.get(m.get("number", ""), "").strip() or \
                db.next_number(conn, doc_type, date)
            data = {"lines": [{"dt": r.get(m["dt"], "").strip(),
                               "ct": r.get(m["ct"], "").strip(),
                               "amount": _num(r.get(m["amount"], 0)),
                               "note": r.get(m.get("note", ""), "")}]}
            did = D.save_document(conn, doc_type, num, date, org_id, None,
                                  "İdxal edilmiş əməliyyat", data)
            D.post_document(conn, did)
            created += 1
        except Exception as exc:      # noqa: BLE001 - sətir-sətir davam edirik
            errors.append("Sətir %d: %s" % (i + 2, exc))
    conn.commit()
    return {"created": created, "total": len(tbl["rows"]), "errors": errors[:20],
            "mapped": m}


def _parse_date(s):
    s = (s or "").strip()
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%y"):
        try:
            from datetime import datetime
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s


IMPORT_TARGETS = {
    "counterparties": {"name": "Kontragentlər (müştəri/təchizatçı)",
                       "columns": "Kod; Ad; VÖEN; Növ; Ünvan; Telefon; Bank; IBAN"},
    "items": {"name": "Nomenklatura (mallar, materiallar, xidmətlər)",
              "columns": "Kod; Ad; Vahid; Qiymət; Maya dəyəri; Növ"},
    "employees": {"name": "İşçilər",
                  "columns": "Kod; Ad; FİN; Vəzifə; Şöbə; Maaş; Qəbul tarixi"},
    "opening_balances": {"name": "Başlanğıc qalıqlar (dövriyyə-saldo)",
                         "columns": "Hesab; Borclu (DT); Kreditorlu (KT); Qeyd"},
    "documents": {"name": "Əməliyyatlar (keçidlər)",
                  "columns": "Tarix; DT; KT; Məbləğ; Qeyd"},
}


def run_import(conn, target, text=None, path=None, raw=None, **kw):
    fn = {"counterparties": import_counterparties, "items": import_items,
          "employees": import_employees, "opening_balances": import_opening_balances,
          "documents": import_documents}.get(target)
    if not fn:
        return {"error": "Naməlum idxal növü: %s" % target}
    return fn(conn, text=text, path=path, raw=raw, **kw)
