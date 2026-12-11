#!/usr/bin/env python3
"""Build outputs/catalogue_report_SAMPLE.pdf (reportlab, 3 pages)."""
import json, sys
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, Image, PageBreak)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "catalogue_summary.json").is_file():
    print("FAIL: missing outputs/catalogue_summary.json - run "
          "src/catalogue.py + src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "catalogue_summary.json").read_text())
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=19, leading=23, textColor=colors.HexColor("#1f3a5f"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=colors.HexColor("#1f3a5f"))
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10.5, leading=15)


def tbl(data, widths, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b9c6d6")),
             ("FONTSIZE", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eaf2f8")])]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style)); return t


def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(15 * mm, 12 * mm,
                      "SAMPLE — Attock Wholesale Mart is fictional; demo data only.")
    canvas.drawRightString(195 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    doc = SimpleDocTemplate(str(OUT / "catalogue_report_SAMPLE.pdf"), pagesize=A4,
                            leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Data Dictionary & Metadata Catalogue (SAMPLE)")
    e = []
    e.append(Paragraph("Data Dictionary &amp; Metadata Catalogue", H1))
    e.append(Paragraph("Attock Wholesale Mart (SAMPLE — fictional wholesale business) · "
                       f"Warehouse period {S['period'][0]} to {S['period'][1]}", BODY)); e.append(Spacer(1, 4 * mm))
    e.append(Paragraph(
        "<b>Business question:</b> “Nobody knows what our tables and columns mean, who owns "
        "them, or which ones hold personal data. Can you catalogue the whole warehouse — "
        "and prove what is still undocumented?” This pack answers it by extracting the "
        "warehouse's own metadata, enriching every column with a business definition, "
        "owner, freshness SLA and sensitivity flag, mapping lineage from source file to "
        "report view, and naming the gaps instead of hiding them.", BODY))
    e.append(Spacer(1, 3 * mm))
    kpis = [["Measure", "Result"],
            ["Warehouse objects catalogued", f"{S['objects_total']} ({S['tables']} tables + {S['views']} views)"],
            ["Columns catalogued", str(S["columns_total"])],
            ["Definition coverage", f"{S['definition_coverage_pct']}% ({S['columns_defined']}/{S['columns_total']})"],
            ["Owner coverage", f"{S['owner_coverage_pct']}% ({S['columns_with_owner']}/{S['columns_total']})"],
            ["UNDOCUMENTED columns", f"{S['undocumented_columns']} instances of {len(S['undocumented_distinct_fields'])} undocumented fields"],
            ["PII columns", str(S["pii_columns"])],
            ["Lineage edges documented", str(S["lineage_edges"])],
            ["Fact sale lines (SAMPLE)", f"{S['fact_rows']:,}"],
            ["Warehouse revenue (SAMPLE)", f"PKR {S['revenue_pkr']:,} (raw = fact = daily view)"]]
    e.append(tbl(kpis, [80 * mm, 95 * mm])); e.append(Spacer(1, 4 * mm))
    e.append(Image(str(OUT / "coverage_by_table.png"), width=175 * mm, height=91 * mm))
    e.append(PageBreak())

    e.append(Paragraph("Table inventory", H2))
    rows = [["Object", "Type", "Rows", "Cols", "Defined", "Coverage", "PII", "Owner", "Freshness"]]
    for t in S["per_table"]:
        rows.append([t["table"], t["type"], f"{t['rows']:,}", t["columns"], t["defined"],
                     f"{t['coverage_pct']:.0f}%", t["pii_columns"], t["owner"], t["freshness_sla"]])
    e.append(tbl(rows, [38 * mm, 13 * mm, 14 * mm, 12 * mm, 15 * mm, 17 * mm, 10 * mm, 28 * mm, 28 * mm]))
    e.append(Spacer(1, 4 * mm))
    e.append(Paragraph("The gaps, named plainly", H2))
    e.append(Paragraph(
        f"{S['undocumented_columns']} column instances have no business definition — "
        f"{', '.join(S['undocumented_list']) or 'none'}. Distinct fields: "
        f"{', '.join(S['undocumented_distinct_fields']) or 'none'}. "
        f"{len(S['defined_without_owner'])} defined columns still have no "
        f"owner: {', '.join(S['defined_without_owner']) or 'none'}. "
        "Recommendation: confirm what each legacy field means with whoever added it, then "
        "either define it in the dictionary or drop it — do not leave it flagged forever.", BODY))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph("Personal data (PII) register", H2))
    e.append(Paragraph(
        f"{S['pii_columns']} columns hold personal data: {', '.join(S['pii_list'])}. "
        "These need access control and must not be copied into shared reports. "
        + ("Note vw_customer_revenue republishes customer_name — anyone "
           "with view access sees PII. "
           if "vw_customer_revenue.customer_name" in S["pii_list"] else "")
        + f"A further {S['sensitivity_counts'].get('Confidential', 0)} columns are Confidential "
        "(costs, credit limits, refunds). Example values for PII columns are masked in "
        "the catalogue.", BODY))
    e.append(Spacer(1, 3 * mm))
    e.append(Image(str(OUT / "sensitivity_mix.png"), width=130 * mm, height=80 * mm))
    e.append(PageBreak())

    e.append(Paragraph("Lineage: source file to report", H2))
    e.append(Image(str(OUT / "lineage_diagram.png"), width=180 * mm, height=89 * mm))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph(
        f"All {S['lineage_edges']} edges are listed in "
        "outputs/lineage_SAMPLE.csv, from source file to report view. "
        "The audit_load_log records every load, so “when did this table "
        "last refresh?” has an answer in the warehouse itself.", BODY))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph("How it was built, and its limits", H2))
    e.append(Paragraph(
        "Technical metadata (tables, columns, types, primary/foreign keys, row counts) "
        "was extracted live from SQLite's sqlite_master and PRAGMA statements — never "
        "typed by hand — then enriched from a curated dictionary (definition, owner, "
        "freshness SLA, sensitivity, source system, masked example). Coverage numbers "
        "in the workbook are live formulas over the catalogue, and a verification suite "
        "re-proves every number from the raw files. Limits: this catalogues one small "
        "warehouse; it cannot judge whether a definition is well written, and it does "
        "not scan other systems. The business and all data are SAMPLE — the method is "
        "the deliverable, and it runs on a real warehouse the same way.", BODY))
    doc.build(e, onFirstPage=footer, onLaterPages=footer)
    print("wrote outputs/catalogue_report_SAMPLE.pdf")


if __name__ == "__main__":
    main()
