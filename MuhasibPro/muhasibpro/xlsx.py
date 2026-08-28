# -*- coding: utf-8 -*-
"""Minimal XLSX yazıcısı (Excel faylı ixracı) - heç bir xarici kitabxana tələb etmir.

İstifadə:
    from muhasibpro import xlsx
    xlsx.save("hesabat.xlsx", [
        xlsx.Sheet("OSV", [["Hesab","Ad","DT","KT"]], number_cols={"DT","KT"}),
    ])
"""

import zipfile
from datetime import date, datetime
from xml.sax.saxutils import escape

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
{SHEETS}
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.00;[Red]-#,##0.00"/></numFmts>
<fonts count="3">
<font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="12"/><color rgb="FF1F3864"/><name val="Calibri"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"/><right style="thin"/><top style="thin"/><bottom style="thin"/><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="6">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>
<xf numFmtId="164" fontId="1" fillId="2" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
<dxfs count="0"/>
</styleSheet>"""

STYLE_TEXT = 0
STYLE_HEADER = 1
STYLE_MONEY = 2
STYLE_MONEY_BOLD = 3
STYLE_BORDER = 4
STYLE_TITLE = 5


class Sheet(object):
    def __init__(self, name, rows=None, title=None, number_cols=(), bold_rows=(),
                 widths=None, money_cols=()):
        self.name = name[:31]
        self.rows = rows or []
        self.title = title
        self.number_cols = set(number_cols) | set(money_cols)
        self.bold_rows = set(bold_rows)
        self.widths = widths or {}


def _col_letter(idx):
    s = ""
    idx += 1
    while idx:
        idx, r = divmod(idx - 1, 26)
        s = chr(65 + r) + s
    return s


def _cell(ref, value, style):
    if value is None or value == "":
        return '<c r="%s" s="%d"/>' % (ref, style)
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, (int, float)):
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, repr(float(value))
                                                   if isinstance(value, float) else value)
    if isinstance(value, (date, datetime)):
        return '<c r="%s" s="%d" t="inlineStr"><is><t>%s</t></is></c>' % (
            ref, style, escape(value.isoformat()))
    return '<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (
        ref, style, escape(str(value)))


def _sheet_xml(sheet: Sheet) -> str:
    parts = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">']
    if sheet.widths:
        parts.append("<cols>")
        for i, w in sorted(sheet.widths.items()):
            parts.append('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, w))
        parts.append("</cols>")
    parts.append("<sheetData>")
    row_idx = 0
    if sheet.title:
        row_idx += 1
        parts.append('<row r="1" ht="18">%s</row>' % _cell("A1", sheet.title, STYLE_TITLE))
        row_idx += 1   # boş sətir
    for r_no, row in enumerate(sheet.rows):
        row_idx += 1
        cells = []
        for c_no, val in enumerate(row):
            ref = "%s%d" % (_col_letter(c_no), row_idx)
            style = STYLE_BORDER
            if r_no == 0:
                style = STYLE_HEADER
            elif r_no in sheet.bold_rows or (r_no + 1) in sheet.bold_rows:
                style = STYLE_MONEY_BOLD
            elif isinstance(val, (int, float)) and not isinstance(val, bool):
                style = STYLE_MONEY
            if r_no == 0 and (isinstance(val, (int, float))):
                style = STYLE_HEADER
            cells.append(_cell(ref, val, style))
        parts.append('<row r="%d">%s</row>' % (row_idx, "".join(cells)))
    parts.append("</sheetData>")
    if sheet.rows and not sheet.title:
        parts.append('<autoFilter ref="A1:%s%d"/>' % (
            _col_letter(max(len(r) for r in sheet.rows) - 1), len(sheet.rows)))
    parts.append("</worksheet>")
    return "".join(parts)


def _write(target, sheets):
    if isinstance(sheets, Sheet):
        sheets = [sheets]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES.format(SHEETS="".join(
            '<Override PartName="/xl/worksheets/sheet%d.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(len(sheets)))))
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("xl/styles.xml", STYLES)
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   "<sheets>%s</sheets></workbook>" % "".join(
                       '<sheet name="%s" sheetId="%d" r:id="rId%d"/>'
                       % (escape(s.name), i + 1, i + 1) for i, s in enumerate(sheets)))
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                   'relationships">%s</Relationships>' % "".join(
                       '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/'
                       'officeDocument/2006/relationships/worksheet" '
                       'Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1)
                       for i in range(len(sheets))))
        for i, s in enumerate(sheets):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), _sheet_xml(s))
    return target


def save(path, sheets):
    """Fayla yazır və yolu qaytarır."""
    return _write(path, sheets)


def save_bytes(sheets) -> bytes:
    """Yaddaşda byte kimi qaytarır (HTTP yükləmə üçün)."""
    import io
    buf = io.BytesIO()
    _write(buf, sheets)
    return buf.getvalue()


to_bytes = save_bytes


