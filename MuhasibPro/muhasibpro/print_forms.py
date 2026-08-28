# -*- coding: utf-8 -*-
"""1C:Jet Çap Formaları (Print Forms Engine).
1C formatında peşəkar sənəd və akt çap formaları.
"""

from . import db
from . import documents


def get_print_html(conn, doc_type, doc_id):
    """Sənədin 1C standart çap formasını (HTML) hazırlayır."""
    doc = documents.get_document(conn, doc_type, doc_id)
    if not doc:
        return "<h3>Sənəd tapılmadı!</h3>"

    company = conn.execute("SELECT * FROM cat_companies ORDER BY id LIMIT 1").fetchone()
    comp_name = company["description"] if company else "Bizim Şirkət MMC"
    comp_legal = company["legal_name"] if company else comp_name
    comp_tin = company["tin"] if company else "1234567890"
    comp_addr = company["address"] if company else "Bakı şəhəri"
    comp_phone = company["phone"] if company else ""

    if doc_type in ("SalesInvoice", "SupplierInvoice"):
        return _render_invoice_print(conn, doc_type, doc, comp_name, comp_legal, comp_tin, comp_addr, comp_phone)
    elif doc_type in ("CashReceipt", "CashVoucher"):
        return _render_cash_print(conn, doc_type, doc, comp_name, comp_tin)
    elif doc_type in ("BankReceipt", "BankPayment"):
        return _render_bank_print(conn, doc_type, doc, comp_name, comp_tin)
    elif doc_type in ("InventoryIncrease", "InventoryTransfer", "InventoryWriteOff"):
        return _render_inventory_print(conn, doc_type, doc, comp_name)
    else:
        return f"<h3>{doc_type} #{doc['number']} çap forması mövcud deyil</h3>"


def _render_invoice_print(conn, doc_type, doc, comp_name, comp_legal, comp_tin, comp_addr, comp_phone):
    is_sales = (doc_type == "SalesInvoice")
    title = "SATIS QAİMƏSİ / FATURA" if is_sales else "ALIS QAİMƏSİ / FATURA"
    partner_id = doc.get("customer_id") if is_sales else doc.get("supplier_id")
    partner = conn.execute("SELECT * FROM cat_counterparties WHERE id = ?", (partner_id,)).fetchone()
    partner_name = partner["description"] if partner else "—"
    partner_tin = partner["tin"] if partner else "—"
    partner_addr = partner["address"] if partner else "—"

    wh_id = doc.get("warehouse_id")
    wh = conn.execute("SELECT description FROM cat_warehouses WHERE id = ?", (wh_id,)).fetchone()
    wh_name = wh["description"] if wh else "—"

    items = doc.get("tabular_sections", {}).get("Inventory", [])
    rows_html = ""
    subtotal = 0.0
    total_vat = 0.0

    for idx, it in enumerate(items, start=1):
        amt = float(it.get("amount", 0.0))
        vat = float(it.get("vat_amount", 0.0))
        tot = float(it.get("total", amt + vat))
        subtotal += amt
        total_vat += vat
        rows_html += f"""
        <tr>
            <td style="text-align:center;">{idx}</td>
            <td>{it.get('product_code', '')}</td>
            <td><strong>{it.get('product_name', '')}</strong></td>
            <td style="text-align:center;">{it.get('unit_name', 'əd')}</td>
            <td style="text-align:right;">{float(it.get('quantity', 0)):.2f}</td>
            <td style="text-align:right;">{float(it.get('price', 0)):.2f}</td>
            <td style="text-align:right;">{amt:.2f}</td>
            <td style="text-align:right;">{vat:.2f}</td>
            <td style="text-align:right; font-weight:bold;">{tot:.2f}</td>
        </tr>
        """

    grand_total = subtotal + total_vat

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title} {doc['number']}</title>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 30px; font-size: 13px; color: #111; }}
            .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #333; padding-bottom: 12px; margin-bottom: 20px; }}
            .title {{ font-size: 20px; font-weight: bold; margin-bottom: 5px; color: #b25900; }}
            .parties {{ display: flex; justify-content: space-between; margin-bottom: 20px; gap: 20px; }}
            .box {{ flex: 1; border: 1px solid #ccc; padding: 12px; border-radius: 4px; background: #fafafa; }}
            .box h4 {{ margin: 0 0 8px 0; color: #444; border-bottom: 1px solid #ddd; padding-bottom: 4px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
            th, td {{ border: 1px solid #bbb; padding: 8px 10px; font-size: 12px; }}
            th {{ background: #f0f0f0; font-weight: 600; text-align: center; }}
            .totals {{ margin-top: 20px; width: 320px; margin-left: auto; }}
            .totals table td {{ padding: 6px 10px; }}
            .signatures {{ margin-top: 50px; display: flex; justify-content: space-between; }}
            .sign-box {{ width: 40%; border-top: 1px solid #555; text-align: center; padding-top: 8px; font-weight: bold; }}
            @media print {{ body {{ margin: 0; }} .no-print {{ display: none; }} }}
        </style>
    </head>
    <body>
        <div class="no-print" style="margin-bottom: 15px;">
            <button onclick="window.print()" style="padding: 8px 16px; background: #f0a500; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">🖨️ Çap et</button>
        </div>

        <div class="header">
            <div>
                <div class="title">{title} № {doc['number']}</div>
                <div>Tarix: <strong>{doc['date']}</strong> | Anbar: <strong>{wh_name}</strong></div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:16px; font-weight:bold;">1C:Jet</div>
                <div style="color:#666;">Status: {'Təsdiqlənib (Posted)' if doc.get('posted') else 'Qaralama (Draft)'}</div>
            </div>
        </div>

        <div class="parties">
            <div class="box">
                <h4>{'Satıcı (Tədarükçü)' if is_sales else 'Alıcı (Sifarişçi)'}:</h4>
                <div><strong>{comp_legal}</strong></div>
                <div>VÖEN: {comp_tin}</div>
                <div>Ünvan: {comp_addr}</div>
                <div>Əlaqə: {comp_phone}</div>
            </div>
            <div class="box">
                <h4>{'Alıcı (Müştəri)' if is_sales else 'Satıcı (Təchizatçı)'}:</h4>
                <div><strong>{partner_name}</strong></div>
                <div>VÖEN: {partner_tin}</div>
                <div>Ünvan: {partner_addr}</div>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th style="width:30px;">№</th>
                    <th style="width:80px;">Kod</th>
                    <th>Mallar və Xidmətlər</th>
                    <th style="width:50px;">Vahid</th>
                    <th style="width:60px;">Miqdar</th>
                    <th style="width:80px;">Qiymət</th>
                    <th style="width:90px;">Məbləğ</th>
                    <th style="width:80px;">ƏDV</th>
                    <th style="width:100px;">Yekun</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>

        <div class="totals">
            <table>
                <tr><td>ƏDV-siz məbləğ:</td><td style="text-align:right;">{subtotal:.2f} AZN</td></tr>
                <tr><td>ƏDV məbləği (18%):</td><td style="text-align:right;">{total_vat:.2f} AZN</td></tr>
                <tr style="font-weight:bold; font-size:14px; background:#fff3cd;">
                    <td>Yekun məbləğ:</td><td style="text-align:right;">{grand_total:.2f} AZN</td>
                </tr>
            </table>
        </div>

        <div style="margin-top:20px; font-style:italic;">
            Qeyd: {doc.get('comment') or '—'}
        </div>

        <div class="signatures">
            <div class="sign-box">Təhvil verdi (İmza / M.Y.)</div>
            <div class="sign-box">Təhvil aldı (İmza / M.Y.)</div>
        </div>
    </body>
    </html>
    """


def _render_cash_print(conn, doc_type, doc, comp_name, comp_tin):
    is_rcpt = (doc_type == "CashReceipt")
    title = "KASSA MƏDAXİL ORDERİ" if is_rcpt else "KASSA MƏXARİC ORDERİ"
    c_id = doc.get("counterparty_id")
    partner = conn.execute("SELECT description, tin FROM cat_counterparties WHERE id = ?", (c_id,)).fetchone()
    partner_name = partner["description"] if partner else "—"

    amt = float(doc.get("payment_amount", 0.0))

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title} {doc['number']}</title>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; font-size: 13px; }}
            .border-box {{ border: 2px solid #444; padding: 20px; border-radius: 6px; width: 650px; margin: 0 auto; }}
            .title {{ text-align: center; font-size: 18px; font-weight: bold; margin: 15px 0; color: #b25900; border-bottom: 1px solid #ccc; padding-bottom: 8px; }}
            .line {{ margin: 10px 0; display: flex; }}
            .lbl {{ width: 180px; font-weight: bold; color: #555; }}
            .val {{ flex: 1; border-bottom: 1px dotted #888; }}
            .amount-box {{ text-align: center; font-size: 20px; font-weight: bold; background: #fdf5e6; border: 1px solid #e0b400; padding: 10px; margin: 20px 0; }}
            .signs {{ display: flex; justify-content: space-between; margin-top: 40px; }}
            .sign {{ width: 45%; border-top: 1px solid #555; text-align: center; padding-top: 5px; }}
        </style>
    </head>
    <body>
        <div class="border-box">
            <div style="display:flex; justify-content:space-between;">
                <div><strong>{comp_name}</strong><br><small>VÖEN: {comp_tin}</small></div>
                <div style="font-weight:bold; color:#b25900;">1C:Jet</div>
            </div>

            <div class="title">{title} № {doc['number']}</div>

            <div class="line"><span class="lbl">Tarix:</span><span class="val">{doc['date']}</span></div>
            <div class="line"><span class="lbl">{'Kimdən qəbul edildi:' if is_rcpt else 'Kimə verildi:'}</span><span class="val"><strong>{partner_name}</strong></span></div>
            <div class="line"><span class="lbl">Əməliyyatın növü:</span><span class="val">{doc.get('operation', '')}</span></div>
            <div class="line"><span class="lbl">Əsas (Qeyd):</span><span class="val">{doc.get('comment') or '—'}</span></div>

            <div class="amount-box">Məbləğ: {amt:.2f} AZN</div>

            <div class="signs">
                <div class="sign">Baş mühasib / Rəhbər</div>
                <div class="sign">Kassir / Təhvil alan</div>
            </div>
        </div>
    </body>
    </html>
    """


def _render_bank_print(conn, doc_type, doc, comp_name, comp_tin):
    is_rcpt = (doc_type == "BankReceipt")
    title = "BANK MƏDAXİL ÇIXARIŞI" if is_rcpt else "BANK MƏXARİC TAPŞIRIĞI"
    c_id = doc.get("counterparty_id")
    partner = conn.execute("SELECT description, tin FROM cat_counterparties WHERE id = ?", (c_id,)).fetchone()
    partner_name = partner["description"] if partner else "—"

    b_id = doc.get("bank_account_id")
    bank = conn.execute("SELECT description, iban, bank FROM cat_bank_accounts WHERE id = ?", (b_id,)).fetchone()
    bank_name = bank["description"] if bank else "—"
    bank_iban = bank["iban"] if bank else "—"

    amt = float(doc.get("payment_amount", 0.0))

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title} {doc['number']}</title>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; font-size: 13px; }}
            .box {{ border: 1px solid #555; padding: 25px; width: 680px; margin: 0 auto; }}
            .title {{ font-size: 18px; font-weight: bold; text-align: center; margin-bottom: 20px; color: #0056b3; }}
            .row {{ display: flex; margin-bottom: 12px; }}
            .label {{ width: 180px; font-weight: bold; color: #444; }}
            .value {{ flex: 1; }}
            .signs {{ margin-top: 40px; display: flex; justify-content: space-between; }}
            .sign {{ width: 45%; border-top: 1px solid #333; text-align: center; padding-top: 5px; }}
        </style>
    </head>
    <body>
        <div class="box">
            <div style="text-align:right; font-weight:bold; color:#777;">1C:Jet Banking</div>
            <div class="title">{title} № {doc['number']}</div>

            <div class="row"><div class="label">Tarix:</div><div class="value">{doc['date']}</div></div>
            <div class="row"><div class="label">Təşkilat:</div><div class="value"><strong>{comp_name}</strong> (VÖEN: {comp_tin})</div></div>
            <div class="row"><div class="label">Bank Hesabı:</div><div class="value">{bank_name} / IBAN: {bank_iban}</div></div>
            <div class="row"><div class="label">Kontragent:</div><div class="value"><strong>{partner_name}</strong></div></div>
            <div class="row"><div class="label">Məbləğ:</div><div class="value" style="font-size:16px; font-weight:bold; color:#0056b3;">{amt:.2f} AZN</div></div>
            <div class="row"><div class="label">Təyinat / Qeyd:</div><div class="value">{doc.get('comment') or '—'}</div></div>

            <div class="signs">
                <div class="sign">Mühasibatlıq</div>
                <div class="sign">Bank Qeydi / İcraçı</div>
            </div>
        </div>
    </body>
    </html>
    """


def _render_inventory_print(conn, doc_type, doc, comp_name):
    titles = {
        "InventoryIncrease": "MALLARIN MƏDAXİL AKTI",
        "InventoryTransfer": "MALLARIN YERDƏYİŞMƏ AKTI",
        "InventoryWriteOff": "MALLARIN SİLİNMƏ AKTI",
    }
    title = titles.get(doc_type, "ANBAR AKTI")

    wh_from = conn.execute("SELECT description FROM cat_warehouses WHERE id = ?", (doc.get("warehouse_id"),)).fetchone()
    wh_from_name = wh_from["description"] if wh_from else "—"

    wh_to_name = ""
    if doc_type == "InventoryTransfer":
        wh_to = conn.execute("SELECT description FROM cat_warehouses WHERE id = ?", (doc.get("warehouse_receiver_id"),)).fetchone()
        wh_to_name = wh_to["description"] if wh_to else "—"

    items = doc.get("tabular_sections", {}).get("Inventory", [])
    rows_html = ""
    tot_qty = 0.0

    for idx, it in enumerate(items, start=1):
        q = float(it.get("quantity", 0.0))
        tot_qty += q
        rows_html += f"""
        <tr>
            <td style="text-align:center;">{idx}</td>
            <td>{it.get('product_code', '')}</td>
            <td><strong>{it.get('product_name', '')}</strong></td>
            <td style="text-align:center;">{it.get('unit_name', 'əd')}</td>
            <td style="text-align:right; font-weight:bold;">{q:.2f}</td>
        </tr>
        """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title} {doc['number']}</title>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 30px; font-size: 13px; }}
            .title {{ font-size: 18px; font-weight: bold; text-align: center; margin: 15px 0; color: #333; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
            th, td {{ border: 1px solid #888; padding: 8px; }}
            th {{ background: #eee; }}
            .signs {{ margin-top: 50px; display: flex; justify-content: space-between; }}
            .sign {{ width: 40%; border-top: 1px solid #444; text-align: center; padding-top: 5px; }}
        </style>
    </head>
    <body>
        <div style="font-weight:bold;">{comp_name}</div>
        <div class="title">{title} № {doc['number']}</div>
        <div>Tarix: <strong>{doc['date']}</strong></div>
        <div>Anbar (Göndərən): <strong>{wh_from_name}</strong></div>
        {f'<div>Anbar (Alan): <strong>{wh_to_name}</strong></div>' if wh_to_name else ''}
        <div>Qeyd: {doc.get('comment') or '—'}</div>

        <table>
            <thead>
                <tr>
                    <th style="width:30px;">№</th>
                    <th style="width:90px;">Kod</th>
                    <th>Malların adı</th>
                    <th style="width:60px;">Vahid</th>
                    <th style="width:80px;">Miqdar</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
                <tr style="font-weight:bold; background:#f9f9f9;">
                    <td colspan="4" style="text-align:right;">Cəmi:</td>
                    <td style="text-align:right;">{tot_qty:.2f}</td>
                </tr>
            </tbody>
        </table>

        <div class="signs">
            <div class="sign">Anbardar / Maddi-məsul şəxs</div>
            <div class="sign">Təsdiq edən rəhbər</div>
        </div>
    </body>
    </html>
    """
