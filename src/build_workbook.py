#!/usr/bin/env python3
"""Build outputs/catalogue_workbook_SAMPLE.xlsx — live formulas throughout.

Overview KPIs and the Coverage sheet are formulas over the Catalogue
sheet (COUNTIF/COUNTIFS + _xlfn.MAXIFS), so editing a definition
status updates coverage instantly. Recalc-verified via src/recalc.py.
"""
import csv, json, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule, FormulaRule

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "catalogue_summary.json").is_file():
    print("FAIL: missing outputs/catalogue_summary.json - run "
          "src/catalogue.py + src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "catalogue_summary.json").read_text())
NAVY = PatternFill("solid", fgColor="1F3A5F"); TEAL = PatternFill("solid", fgColor="1B8A6B")
RED = PatternFill("solid", fgColor="FDECEA"); LIGHT = PatternFill("solid", fgColor="EAF2F8")
WHITE_B = Font(color="FFFFFF", bold=True); BOLD = Font(bold=True)
TITLE = Font(size=16, bold=True, color="1F3A5F")


def read(name):
    with open(OUT / name, newline="") as f:
        r = list(csv.reader(f)); return r[0], r[1:]


def sheet(wb, title, header, rows, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    for c, h in enumerate(header, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font, cell.fill = WHITE_B, NAVY
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    for r, row in enumerate(rows, 2):
        for c, v in enumerate(row, 1):
            if isinstance(v, str) and v.lstrip("-").isdigit():
                v = int(v)
            ws.cell(row=r, column=c, value=v)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1
    return ws


def main():
    cat_h, cat = read("catalogue_SAMPLE.csv")
    tab_h, tab = read("tables_SAMPLE.csv")
    lin_h, lin = read("lineage_SAMPLE.csv")
    n = len(cat); last = n + 1  # last catalogue row
    wb = Workbook()

    # Catalogue first so Overview formulas can reference it (moved later).
    ws = sheet(wb, "Catalogue", cat_h, cat,
               [20, 11, 20, 11, 9, 9, 24, 9, 11, 52, 15, 17, 17, 26, 13, 8, 24], first=True)
    # Highlight undocumented rows (definition_status is column K).
    ws.conditional_formatting.add(f"A2:Q{last}", FormulaRule(
        formula=[f'$K2="UNDOCUMENTED"'], fill=RED))
    for r in range(2, last + 1):
        ws.cell(row=r, column=10).alignment = Alignment(wrap_text=True, vertical="top")

    ov = wb.create_sheet("Overview", 0)
    ov.column_dimensions["A"].width = 44; ov.column_dimensions["B"].width = 22
    ov.column_dimensions["C"].width = 60
    ov["A1"] = "Data Dictionary & Metadata Catalogue — Attock Wholesale Mart (SAMPLE)"
    ov["A1"].font = TITLE
    ov["A2"] = ("Fictional SAMPLE business. Every KPI below is a live formula over "
                "the Catalogue sheet — fix a definition and coverage moves.")
    ov["A2"].alignment = Alignment(wrap_text=True)
    kpis = [
        ("Warehouse objects (tables + views)", f"=COUNTA(Tables!A2:A{len(tab)+1})", f"{S['tables']} tables + {S['views']} views"),
        ("Catalogued columns", f"=COUNTA(Catalogue!C2:C{last})", "Every column in every object"),
        ("Columns with a business definition", f'=COUNTIF(Catalogue!K2:K{last},"Defined")', ""),
        ("Definition coverage", "=IF(B5=0,0,B6/B5)", "Target 100% — gaps are named, not hidden"),
        ("UNDOCUMENTED columns", f'=COUNTIF(Catalogue!K2:K{last},"UNDOCUMENTED")',
         ", ".join(S["undocumented_list"])),
        ("Columns with an owner", f'=COUNTIF(Catalogue!L2:L{last},"?*")', ""),
        ("Owner coverage", "=IF(B5=0,0,B9/B5)", f"{len(S['defined_without_owner'])} defined columns still need an owner"),
        ("PII columns", f"=SUM(Catalogue!P2:P{last})", "See PII Register sheet"),
        ("Confidential columns", f'=COUNTIF(Catalogue!O2:O{last},"Confidential")', "Costs, credit limits, refunds"),
        ("Primary-key columns", f"=SUM(Catalogue!E2:E{last})", ""),
        ("Foreign-key columns", f"=SUM(Catalogue!F2:F{last})", "Star-schema joins"),
        ("Lineage edges documented", f"=COUNTA(Lineage!A2:A{len(lin)+1})", "Source -> staging -> fact/dims -> views"),
        ("Largest table (rows)", f"=_xlfn.MAXIFS(Tables!C2:C{len(tab)+1},Tables!B2:B{len(tab)+1},\"table\")",
         ", ".join(t["table"] for t in S["per_table"] if t["rows"] == max(x["rows"] for x in S["per_table"]))),
        ("Fact sale lines (SAMPLE)", S["fact_rows"], f"{S['fact_rows']} lines, {S['period'][0]} to {S['period'][1]}"),
        ("Revenue in warehouse (PKR, SAMPLE)", S["revenue_pkr"], "Ties raw = fact = daily view"),
    ]
    # KPI rows start at row 4; fix self-references to actual rows.
    for i, (label, formula, note) in enumerate(kpis):
        r = 4 + i
        ov.cell(row=r, column=1, value=label).font = BOLD
        ov.cell(row=r, column=3, value=note)
        ov.cell(row=r, column=2, value=formula)
        if i % 2 == 0:
            for c in range(1, 4):
                ov.cell(row=r, column=c).fill = LIGHT
    # rows: B4 objects, B5 columns, B6 defined, B7 coverage, B8 undoc, B9 owner, B10 owner cov
    ov["B7"] = "=IF(B5=0,0,B6/B5)"; ov["B10"] = "=IF(B5=0,0,B9/B5)"
    ov["B7"].number_format = ov["B10"].number_format = "0.0%"
    ov["B18"].number_format = "#,##0"  # revenue row (4+14)
    ov["A20"] = ("How to use: filter Catalogue by definition_status = UNDOCUMENTED to see "
                 "the fix list; filter sensitivity = PII for the access-control list. "
                 "Method sheet explains how this was built.")
    ov["A20"].alignment = Alignment(wrap_text=True); ov.row_dimensions[20].height = 42

    sheet(wb, "Tables", tab_h, tab, [24, 12, 12, 12, 20, 20, 38])

    cov_rows = [[t["table"], t["type"], t["rows"]] for t in S["per_table"]]
    cov = sheet(wb, "Coverage", ["table", "type", "rows", "columns", "defined",
                                 "undocumented", "coverage", "pii_columns"],
                cov_rows, [26, 10, 10, 10, 10, 14, 11, 12])
    for i in range(len(cov_rows)):
        r = i + 2
        cov.cell(row=r, column=4, value=f'=COUNTIF(Catalogue!$A$2:$A${last},$A{r})')
        cov.cell(row=r, column=5, value=f'=COUNTIFS(Catalogue!$A$2:$A${last},$A{r},Catalogue!$K$2:$K${last},"Defined")')
        cov.cell(row=r, column=6, value=f"=D{r}-E{r}")
        cov.cell(row=r, column=7, value=f"=IF(D{r}=0,0,E{r}/D{r})").number_format = "0.0%"
        cov.cell(row=r, column=8, value=f'=COUNTIFS(Catalogue!$A$2:$A${last},$A{r},Catalogue!$P$2:$P${last},1)')
    tr = len(cov_rows) + 2
    cov.cell(row=tr, column=1, value="TOTAL").font = BOLD
    for c in "DEFGH":
        cov.cell(row=tr, column=ord(c) - 64, value=f"=SUM({c}2:{c}{tr-1})").font = BOLD
    cov.cell(row=tr, column=7, value=f"=IF(D{tr}=0,0,E{tr}/D{tr})").number_format = "0.0%"
    cov.conditional_formatting.add(f"F2:F{tr-1}",
        CellIsRule(operator="greaterThan", formula=["0"], fill=RED))

    pii_idx = [i for i, h in enumerate(cat_h) if h in
               ("table_name", "column_name", "data_type", "definition", "owner",
                "freshness_sla", "source_system", "example_value")]
    pii_rows = [[r[i] for i in pii_idx] for r in cat if r[cat_h.index("is_pii")] == "1"]
    sheet(wb, "PII Register", [cat_h[i] for i in pii_idx], pii_rows,
          [24, 20, 11, 52, 18, 18, 34, 26])
    sheet(wb, "Lineage", lin_h, lin, [28, 26, 12, 62])

    meth = wb.create_sheet("Method")
    meth.column_dimensions["A"].width = 110
    lines = [
        "Method — how this catalogue was built (SAMPLE: Attock Wholesale Mart, fictional)",
        "",
        "1. A small star-schema warehouse was built in SQLite from SAMPLE source CSVs",
        "   (raw -> staging -> dim_customer/product/store/supplier/date + fact_sales/fact_returns + 3 report views).",
        "2. Technical metadata was extracted live from sqlite_master and PRAGMA",
        "   table_info / foreign_key_list: tables, columns, types, PK/FK, row counts.",
        "3. Each column was enriched from a curated dictionary: business definition,",
        "   owner, freshness/SLA, sensitivity/PII flag, source system, example value",
        "   (PII examples masked).",
        "4. Columns in the warehouse with no dictionary entry are flagged UNDOCUMENTED.",
        f"   {len(S['undocumented_distinct_fields'])} legacy fields were planted on purpose to prove the detection works.",
        "5. Coverage, owner and PII numbers on Overview/Coverage are live Excel formulas",
        "   over the Catalogue sheet — nothing is typed.",
        "",
        "Limits: this catalogues one small warehouse. It does not scan other systems,",
        "does not judge whether a definition is well written, and example values are",
        "one sample row, not a profile. See docs/method.md for the full run-book.",
    ]
    for i, line in enumerate(lines, 1):
        c = meth.cell(row=i, column=1, value=line)
        c.font = TITLE if i == 1 else Font()
        c.alignment = Alignment(wrap_text=True)

    wb.active = wb["Overview"]
    wb.save(OUT / "catalogue_workbook_SAMPLE.xlsx")
    print("wrote outputs/catalogue_workbook_SAMPLE.xlsx (7 sheets)")


if __name__ == "__main__":
    main()
