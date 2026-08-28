# -*- coding: utf-8 -*-
"""Hesabatların və jurnalların Excel (.xlsx) faylına ixracı."""

from . import core, db, reports, xlsx


def _kv_rows(rep):
    rows = [["Göstərici", "Məbləğ (AZN)"]]
    for r in rep.get("rows", []):
        rows.append([("    " * r.get("indent", 0)) + r["label"], r.get("value")])
    for e in rep.get("extra", []):
        rows.append([e["label"], e["value"]])
    return rows


def report_to_sheets(conn, report_id, org_id=None, **params):
    rep = reports.run(conn, report_id, org_id=org_id, **params)
    title = rep.get("title", report_id)

    if report_id == "trial_balance":
        rows = [["Hesab", "Adı", "DT qalığı (əvvəl)", "KT qalığı (əvvəl)",
                 "DT dövriyyə", "KT dövriyyə", "DT qalığı (son)", "KT qalığı (son)"]]
        for r in rep["rows"]:
            rows.append([r["code"], r["name"], r["dt_in"], r["ct_in"],
                         r["dt_turn"], r["ct_turn"], r["dt_out"], r["ct_out"]])
        t = rep["totals"]
        rows.append(["", "CƏMİ", t["dt_in"], t["ct_in"], t["dt_turn"],
                     t["ct_turn"], t["dt_out"], t["ct_out"]])
        return [xlsx.Sheet("OSV", rows, title=title,
                           widths={0: 10, 1: 46, 2: 15, 3: 15, 4: 15, 5: 15, 6: 15, 7: 15})]

    if report_id == "general_ledger":
        rows = [["Tarix", "Sənəd", "DT", "DT hesabı", "DT analitika",
                 "KT", "KT hesabı", "KT analitika", "Məbləğ", "Qeyd"]]
        for r in rep["rows"]:
            rows.append([r["date"], r["doc"], r["dt"], r["dt_name"], r["dt_sub"],
                         r["ct"], r["ct_name"], r["ct_sub"], r["amount"], r["note"]])
        rows.append(["", "", "", "", "", "", "", "CƏMİ", rep["total"], ""])
        return [xlsx.Sheet("Boyuk kitab", rows, title=title,
                           widths={0: 12, 1: 24, 2: 8, 3: 34, 4: 22, 5: 8, 6: 34,
                                   7: 22, 8: 14, 9: 30})]

    if report_id == "account_analysis":
        rows = [["Tarix", "Sənəd", "DT", "KT", "DT məbləğ", "KT məbləğ", "Qeyd"]]
        for r in rep["rows"]:
            rows.append([r["date"], r["doc"], r["dt"], r["ct"],
                         r["dt_amount"], r["ct_amount"], r["note"]])
        rows.append([])
        rows.append([rep.get("dim_label", "Analitika"), "", "DT", "KT", "Saldo"])
        for g in rep.get("groups", []):
            rows.append([g["key"], "", g["dt"], g["ct"], g["saldo"]])
        return [xlsx.Sheet("Hesab analizi", rows, title=title,
                           widths={0: 12, 1: 24, 2: 10, 3: 10, 4: 15, 5: 15, 6: 34})]

    if report_id == "payroll_report":
        rows = [["Dövr", "Kod", "İşçi", "Vəzifə", "Gross", "Gəlir vergisi",
                 "S.sığorta (işçi)", "S.sığorta (işəgötürən)", "Tibbi (işçi)",
                 "Tibbi (işəgötürən)", "İşsizlik (işçi)", "İşsizlik (işəg.)",
                 "Netto", "Ümumi xərc"]]
        for r in rep["rows"]:
            rows.append([r["period"], r["emp_code"], r["emp"], r["position"],
                         r["gross"], r["income_tax"], r["ss_emp"], r["ss_erp"],
                         r["its_emp"], r["its_erp"], r["ui_emp"], r["ui_erp"],
                         r["net"], r["cost"]])
        t = rep["totals"]
        rows.append(["", "", "CƏMİ", "", t["gross"], t["income_tax"], t["ss_emp"],
                     t["ss_erp"], t["its_emp"], t["its_erp"], t["ui_emp"],
                     t["ui_erp"], t["net"], t["cost"]])
        return [xlsx.Sheet("Emek haqqi", rows, title=title)]

    if report_id == "cash_report":
        rows = [["Tarix", "Sənəd", "Mənbə", "Hesab", "Kontr-hesab", "Daxil", "Xaric", "Qeyd"]]
        for r in rep["rows"]:
            rows.append([r["date"], r["doc"], r["source"], r["account"], r["counter"],
                         r["in"], r["out"], r["note"]])
        t = rep["totals"]
        rows.append(["", "", "", "", "CƏMİ", t["in"], t["out"], ""])
        return [xlsx.Sheet("Kassa-bank", rows, title=title,
                           widths={0: 12, 1: 24, 2: 22, 3: 10, 4: 10, 5: 14, 6: 14, 7: 30})]

    if report_id == "counterparty_report":
        rows = [["Tarix", "Sənəd", "DT", "KT", "Borcumuz", "Bizə borc", "Saldo", "Qeyd"]]
        for r in rep["rows"]:
            rows.append([r["date"], r["doc"], r["dt"], r["ct"], r["credit"],
                         r["debit"], r["saldo"], r["note"]])
        t = rep["totals"]
        rows.append(["", "", "", "CƏMİ", t["credit"], t["debit"], t["saldo"], ""])
        return [xlsx.Sheet("Akt", rows, title=title)]

    if report_id == "debtors_creditors":
        rows = [["Hesab", "Təyinat", "Debitor", "Kreditor"]]
        for r in rep["rows"]:
            rows.append([r["code"], r["label"], r["debtor"], r["creditor"]])
        t = rep["totals"]
        rows.append(["", "CƏMİ", t["debtor"], t["creditor"]])
        return [xlsx.Sheet("Borclar", rows, title=title)]

    if report_id == "stock_report":
        rows = [["Kod", "Ad", "Vahid", "Daxil olub", "Xaric olub", "Qalıq",
                 "Maya dəyəri", "Dəyər"]]
        for r in rep["rows"]:
            rows.append([r["code"], r["name"], r["unit"], r["in"], r["out"],
                         r["qty"], r["cost"], r["value"]])
        rows.append(["", "CƏMİ", "", "", "", "", "", rep["total_value"]])
        return [xlsx.Sheet("Anbar", rows, title=title)]

    if report_id == "fixed_assets":
        rows = [["Kod", "Ad", "İnventar №", "Qrup", "İstismara verilib", "Ay (müddət)",
                 "Vəziyyət", "İlkin dəyər", "Amortizasiya", "Qalıq dəyər", "Aylıq"]]
        for r in rep["rows"]:
            rows.append([r["code"], r["name"], r["inv_no"], r["group"], r["start"],
                         r["months"], r["status"], r["cost"], r["accumulated"],
                         r["residual"], r["monthly"]])
        t = rep["totals"]
        rows.append(["", "CƏMİ", "", "", "", "", "", t["cost"], t["accumulated"],
                     t["residual"], t["monthly"]])
        return [xlsx.Sheet("Esas vesaitler", rows, title=title)]

    # balance_sheet / income_statement / vat_report / balance_check
    return [xlsx.Sheet("Hesabat", _kv_rows(rep), title=title,
                       widths={0: 60, 1: 18})]


def journal_to_sheet(conn, doc_type, date_from=None, date_to=None, org_id=None):
    sql = ["doc_type=?"]
    args = [doc_type]
    if org_id:
        sql.append("org_id=?")
        args.append(org_id)
    if date_from:
        sql.append("doc_date>=?")
        args.append(date_from)
    if date_to:
        sql.append("doc_date<=?")
        args.append(date_to)
    rows = conn.execute("SELECT * FROM documents WHERE %s ORDER BY doc_date, id"
                        % " AND ".join(sql), args).fetchall()
    data = [["№", "Tarix", "Təşkilat", "Kontragent", "Məbləğ (AZN)", "Vəziyyət", "Qeyd"]]
    total = 0
    for r in rows:
        org = core.dim_name(conn, "org", r["org_id"])
        party = core.dim_name(conn, "party", r["party_id"])
        data.append([r["number"], r["doc_date"], org, party,
                     db.to_major(r["total_minor"]),
                     "Keçirilib" if r["status"] == "posted" else "Layihə",
                     r["comment"] or ""])
        if r["status"] == "posted":
            total += int(r["total_minor"])
    data.append(["", "", "", "CƏMİ (keçirilmiş)", db.to_major(total), "", ""])
    return xlsx.Sheet(doc_type[:31], data, widths={0: 10, 1: 12, 2: 26, 3: 30,
                                                   4: 16, 5: 12, 6: 34})


def export_report_bytes(conn, report_id, org_id=None, **params):
    return xlsx.save_bytes(report_to_sheets(conn, report_id, org_id=org_id, **params))


def export_journal_bytes(conn, doc_type, date_from=None, date_to=None, org_id=None):
    return xlsx.save_bytes([journal_to_sheet(conn, doc_type, date_from, date_to, org_id)])
