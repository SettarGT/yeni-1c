# -*- coding: utf-8 -*-
"""1C:Jet Hesabat və Sənədlərin Excel (.xlsx) və CSV İxracı."""

import csv
import io
from . import db
from . import reports
from . import xlsx


def export_report_to_xlsx(conn, report_name, filters=None):
    """Hesabatı XLSX formatında baytlara çevirir."""
    if report_name == "Sales":
        rep = reports.get_sales_report(conn, filters)
        headers = ["Tarix", "Qaimə №", "Müştəri", "VÖEN", "Məhsul Kodu", "Məhsul Adı", "Vahid", "Miqdar", "ƏDV-siz", "ƏDV", "Yekun"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["period"], it["recorder_number"], it["customer_name"], it["customer_tin"],
                it["product_code"], it["product_name"], it["unit_name"],
                it["quantity"], it["amount"], it["vat_amount"], it["total_amount"]
            ])
        t = rep["totals"]
        rows.append(["", "", "", "", "", "", "CƏMİ", t["quantity"], t["amount"], t["vat_amount"], t["total_amount"]])
        sheet = xlsx.Sheet("Satis", rows, title=rep["title"])

    elif report_name == "Purchases":
        rep = reports.get_purchases_report(conn, filters)
        headers = ["Tarix", "Qaimə №", "Təchizatçı", "VÖEN", "Məhsul Kodu", "Məhsul Adı", "Vahid", "Miqdar", "ƏDV-siz", "ƏDV", "Yekun"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["period"], it["recorder_number"], it["supplier_name"], it["supplier_tin"],
                it["product_code"], it["product_name"], it["unit_name"],
                it["quantity"], it["amount"], it["vat_amount"], it["total_amount"]
            ])
        t = rep["totals"]
        rows.append(["", "", "", "", "", "", "CƏMİ", t["quantity"], t["amount"], t["vat_amount"], t["total_amount"]])
        sheet = xlsx.Sheet("Alis", rows, title=rep["title"])

    elif report_name == "ProfitOnSales":
        rep = reports.get_profit_on_sales_report(conn, filters)
        headers = ["Tarix", "Qaimə №", "Müştəri", "Məhsul", "Miqdar", "Gəlir", "Maya Dəyəri (COGS)", "Mənfəət", "Rentabellik (%)"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["period"], it["recorder_number"], it["customer_name"], it["product_name"],
                it["quantity"], it["sales_revenue"], it["cogs_amount"], it["gross_profit"], it["profit_margin"]
            ])
        t = rep["totals"]
        rows.append(["", "", "", "CƏMİ", "", t["sales_revenue"], t["cogs_amount"], t["gross_profit"], t["profit_margin"]])
        sheet = xlsx.Sheet("Menfeet", rows, title=rep["title"])

    elif report_name == "CustomerBalance":
        rep = reports.get_customer_balance_report(conn, filters)
        headers = ["Kod", "Müştəri", "VÖEN", "Əvvəlki Qalıq", "Satış Məbləği", "Ödənilən", "Son Qalıq (Borc)"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["customer_code"], it["customer_name"], it["customer_tin"],
                it["opening_balance"], it["sales_amount"], it["paid_amount"], it["closing_balance"]
            ])
        t = rep["totals"]
        rows.append(["", "CƏMİ", "", t["opening_balance"], t["sales_amount"], t["paid_amount"], t["closing_balance"]])
        sheet = xlsx.Sheet("MusteriBorclari", rows, title=rep["title"])

    elif report_name == "SupplierBalance":
        rep = reports.get_supplier_balance_report(conn, filters)
        headers = ["Kod", "Təchizatçı", "VÖEN", "Əvvəlki Qalıq", "Alış Məbləği", "Ödənilən", "Son Qalıq"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["supplier_code"], it["supplier_name"], it["supplier_tin"],
                it["opening_balance"], it["purchases_amount"], it["paid_amount"], it["closing_balance"]
            ])
        t = rep["totals"]
        rows.append(["", "CƏMİ", "", t["opening_balance"], t["purchases_amount"], t["paid_amount"], t["closing_balance"]])
        sheet = xlsx.Sheet("TechizatciBorclari", rows, title=rep["title"])

    elif report_name == "StockStatement":
        rep = reports.get_stock_statement_report(conn, filters)
        headers = ["Anbar", "Məhsul Kodu", "Məhsul Adı", "Vahid", "Əvvəl Qalıq (M)", "Əvvəl Qalıq (A)", "Mədaxil (M)", "Mədaxil (A)", "Məxaric (M)", "Məxaric (A)", "Son Qalıq (M)", "Son Qalıq (A)"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["warehouse_name"], it["product_code"], it["product_name"], it["unit_name"],
                it["open_qty"], it["open_amt"], it["in_qty"], it["in_amt"],
                it["out_qty"], it["out_amt"], it["close_qty"], it["close_amt"]
            ])
        t = rep["totals"]
        rows.append(["", "", "CƏMİ", "", t["open_qty"], t["open_amt"], t["in_qty"], t["in_amt"], t["out_qty"], t["out_amt"], t["close_qty"], t["close_amt"]])
        sheet = xlsx.Sheet("AnbarDovriyyesi", rows, title=rep["title"])

    elif report_name == "AvailableStock":
        rep = reports.get_available_stock_report(conn, filters)
        headers = ["Anbar", "Kod", "Məhsul", "Vahid", "Mövcud Miqdar", "Orta Maya Dəyəri", "Ümumi Dəyər"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["warehouse_name"], it["product_code"], it["product_name"], it["unit_name"],
                it["available_quantity"], it["unit_cost"], it["total_cost"]
            ])
        t = rep["totals"]
        rows.append(["", "", "CƏMİ", "", t["available_quantity"], "", t["total_cost"]])
        sheet = xlsx.Sheet("MovcudQaliq", rows, title=rep["title"])

    elif report_name == "CashStatement":
        rep = reports.get_cash_statement_report(conn, filters)
        headers = ["Hesab", "Növ", "Əvvəlki Qalıq", "Mədaxil", "Məxaric", "Son Qalıq"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["account_name"], it["cash_type"], it["opening_balance"],
                it["receipt_amount"], it["expense_amount"], it["closing_balance"]
            ])
        t = rep["totals"]
        rows.append(["CƏMİ", "", t["opening_balance"], t["receipt_amount"], t["expense_amount"], t["closing_balance"]])
        sheet = xlsx.Sheet("KassaBank", rows, title=rep["title"])

    elif report_name == "PriceList":
        rep = reports.get_price_list_report(conn, filters)
        headers = ["Qiymət Növü", "Kod", "Məhsul Adı", "Vahid", "ƏDV Dərəcəsi", "Qiymət"]
        rows = [headers]
        for it in rep["items"]:
            rows.append([
                it["price_type_name"], it["product_code"], it["product_name"],
                it["unit_name"], it["vat_rate_name"], it["price"]
            ])
        sheet = xlsx.Sheet("QiymetSiyahisi", rows, title=rep["title"])

    else:
        raise ValueError(f"İxrac dəstəklənməyən hesabat: {report_name}")

    return xlsx.to_bytes([sheet])


def export_report_to_csv(conn, report_name, filters=None):
    """Hesabatı CSV formatında mətnə çevirir."""
    # Hesabatı XLSX-dəki eyni struktura çevirib CSV-yə yazırıq
    output = io.StringIO()
    writer = csv.writer(output)

    # Dispatch to report function
    rep_map = {
        "Sales": reports.get_sales_report,
        "Purchases": reports.get_purchases_report,
        "ProfitOnSales": reports.get_profit_on_sales_report,
        "CustomerBalance": reports.get_customer_balance_report,
        "SupplierBalance": reports.get_supplier_balance_report,
        "StockStatement": reports.get_stock_statement_report,
        "AvailableStock": reports.get_available_stock_report,
        "CashStatement": reports.get_cash_statement_report,
        "PriceList": reports.get_price_list_report,
    }
    fn = rep_map.get(report_name)
    if not fn:
        raise ValueError(f"Naməlum hesabat: {report_name}")

    rep = fn(conn, filters)
    items = rep.get("items", [])
    if items:
        keys = list(items[0].keys())
        writer.writerow(keys)
        for it in items:
            writer.writerow([it.get(k, "") for k in keys])

    return output.getvalue()
