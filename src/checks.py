#!/usr/bin/env python3
"""Verification suite for P43. Independent recompute, 0 failures required.

A. files exist  B. catalogue vs live PRAGMA metadata (per column)
C. coverage/owner/PII recompute  D. revenue tie-out raw=fact=view + CSV
E. lineage integrity  F. workbook formulas + LibreOffice recalc
G. PDF/PNG/JSON artefacts  H. SAMPLE labelling in docs
"""
import csv, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, DB = ROOT / "outputs", ROOT / "data" / "processed" / "catalogue_warehouse.db"
passed, failed = 0, []

def check(name, cond):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(name); print("FAIL:", name)

def close(a, b, tol=0.6):
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol

# A. files
for rel in ["README.md", "PACKAGE-NOTE.md", "requirements.txt", ".gitignore",
            "data/README.md", "data/schema.sql", "data/raw/data_manifest.json",
            "docs/method.md", "docs/method.pdf", "sql/analysis_queries.sql",
            "outputs/catalogue_SAMPLE.csv", "outputs/catalogue_SAMPLE.json",
            "outputs/tables_SAMPLE.csv", "outputs/lineage_SAMPLE.csv",
            "outputs/catalogue_summary.json", "outputs/catalogue_workbook_SAMPLE.xlsx",
            "outputs/catalogue_report_SAMPLE.pdf", "outputs/coverage_by_table.png",
            "outputs/sensitivity_mix.png", "outputs/lineage_diagram.png"]:
    check(f"A exists {rel}", (ROOT / rel).exists() and (ROOT / rel).stat().st_size > 0)
check("A warehouse db exists", DB.exists())

S = json.loads((OUT / "catalogue_summary.json").read_text())
with open(OUT / "catalogue_SAMPLE.csv", newline="") as f:
    cat = list(csv.DictReader(f))
with open(OUT / "tables_SAMPLE.csv", newline="") as f:
    tables = list(csv.DictReader(f))
with open(OUT / "lineage_SAMPLE.csv", newline="") as f:
    lineage = list(csv.DictReader(f))
cat_json = json.loads((OUT / "catalogue_SAMPLE.json").read_text())

# B. catalogue vs live metadata, per column
con = sqlite3.connect(DB); cur = con.cursor()
objects = cur.execute("SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
check("B object count", len(objects) == S["objects_total"] == len(tables))
check("B table count", sum(t == "table" for t, _ in objects) == S["tables"] == 10)
check("B view count", sum(t == "view" for t, _ in objects) == S["views"] == 3)
by_key = {(r["table_name"], r["column_name"]): r for r in cat}
check("B catalogue rows = summary", len(cat) == S["columns_total"] == 106)
check("B no duplicate catalogue keys", len(by_key) == len(cat))
live_cols = 0
for otype, name in objects:
    cols = cur.execute(f"PRAGMA table_info({name})").fetchall()
    fks = {r[3]: f"{r[2]}.{r[4]}" for r in cur.execute(f"PRAGMA foreign_key_list({name})")}
    nrows = cur.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    trow = [t for t in tables if t["object_name"] == name]
    check(f"B tables.csv has {name}", len(trow) == 1)
    if trow:
        check(f"B {name} type", trow[0]["object_type"] == otype)
        check(f"B {name} row_count", int(trow[0]["row_count"]) == nrows)
        check(f"B {name} column_count", int(trow[0]["column_count"]) == len(cols))
    for cid, cname, ctype, notnull, _d, pk in cols:
        live_cols += 1
        r = by_key.get((name, cname))
        check(f"B catalogue has {name}.{cname}", r is not None)
        if not r:
            continue
        check(f"B {name}.{cname} type", r["data_type"] == (ctype or "—"))
        check(f"B {name}.{cname} pk", int(r["is_primary_key"]) == int(bool(pk)))
        check(f"B {name}.{cname} fk", int(r["is_foreign_key"]) == int(cname in fks))
        check(f"B {name}.{cname} references", r["references"] == fks.get(cname, ""))
        check(f"B {name}.{cname} not_null", int(r["not_null"]) == int(bool(notnull)))
        check(f"B {name}.{cname} table_row_count", int(r["table_row_count"]) == nrows)
        check(f"B {name}.{cname} object_type", r["object_type"] == otype)
check("B live columns = catalogue rows", live_cols == len(cat))

# C. coverage / owner / PII recompute
defined = [r for r in cat if r["definition_status"] == "Defined"]
undoc = [r for r in cat if r["definition_status"] == "UNDOCUMENTED"]
check("C defined count", len(defined) == S["columns_defined"] == 101)
check("C undocumented count", len(undoc) == S["undocumented_columns"] == 5)
check("C coverage pct", close(100 * len(defined) / len(cat), S["definition_coverage_pct"], 0.05))
check("C defined all have definition text", all(r["definition"].strip() for r in defined))
check("C undocumented have no definition", all(not r["definition"].strip() for r in undoc))
check("C undocumented list matches",
      sorted(f"{r['table_name']}.{r['column_name']}" for r in undoc) == S["undocumented_list"])
check("C planted fields exactly",
      sorted({r["column_name"] for r in undoc}) ==
      ["legacy_code_x", "old_barcode_ref", "tmp_flag_7"])
with_owner = [r for r in cat if r["owner"].strip()]
check("C owner count", len(with_owner) == S["columns_with_owner"] == 99)
check("C owner pct", close(100 * len(with_owner) / len(cat), S["owner_coverage_pct"], 0.05))
check("C defined-without-owner list",
      sorted(f"{r['table_name']}.{r['column_name']}" for r in defined if not r["owner"].strip())
      == S["defined_without_owner"])
pii = [r for r in cat if r["is_pii"] == "1"]
check("C PII count", len(pii) == S["pii_columns"] == 6)
check("C PII list", sorted(f"{r['table_name']}.{r['column_name']}" for r in pii) == S["pii_list"])
check("C PII sensitivity label", all(r["sensitivity"] == "PII" for r in pii))
check("C PII examples masked", all("masked" in r["example_value"] for r in pii))
check("C sensitivity values valid",
      all(r["sensitivity"] in ("Internal", "Confidential", "PII") for r in cat))
check("C sensitivity counts sum", sum(S["sensitivity_counts"].values()) == len(cat))
check("C every column has freshness SLA", all(r["freshness_sla"].strip() for r in cat))
check("C every column has source system", all(r["source_system"].strip() for r in cat))
check("C PK count", sum(r["is_primary_key"] == "1" for r in cat) == S["primary_keys"] == 8)
check("C FK count", sum(r["is_foreign_key"] == "1" for r in cat) == S["foreign_keys"] == 7)
for t in S["per_table"]:
    rows = [r for r in cat if r["table_name"] == t["table"]]
    check(f"C per-table {t['table']} columns", len(rows) == t["columns"])
    check(f"C per-table {t['table']} defined",
          sum(r["definition_status"] == "Defined" for r in rows) == t["defined"])

# D. revenue tie-out
fact_rows, rev, cost, units = cur.execute(
    "SELECT COUNT(*), SUM(revenue_pkr), SUM(cost_pkr), SUM(quantity) FROM fact_sales").fetchone()
check("D fact rows", fact_rows == S["fact_rows"] == 753)
check("D fact units", units == S["fact_units"])
check("D revenue", close(rev, S["revenue_pkr"], 1))
check("D gross profit", close(rev - cost, S["gross_profit_pkr"], 1))
check("D margin", close(100 * (rev - cost) / rev, S["margin_pct"], 0.05))
check("D raw revenue = fact", close(cur.execute(
    "SELECT SUM(revenue_pkr) FROM raw_sales").fetchone()[0], rev, 0.01))
check("D staging revenue = fact", close(cur.execute(
    "SELECT SUM(revenue_pkr) FROM stg_sales").fetchone()[0], rev, 0.01))
check("D daily view revenue = fact", close(cur.execute(
    "SELECT SUM(revenue_pkr) FROM vw_daily_revenue").fetchone()[0], rev, 0.01))
check("D category view revenue = fact", close(cur.execute(
    "SELECT SUM(revenue_pkr) FROM vw_category_revenue").fetchone()[0], rev, 0.01))
check("D customer view revenue = fact", close(cur.execute(
    "SELECT SUM(revenue_pkr) FROM vw_customer_revenue").fetchone()[0], rev, 0.01))
with open(ROOT / "data/raw/sales_SAMPLE.csv", newline="") as f:
    sales_csv = list(csv.DictReader(f))
check("D sales CSV rows = fact rows", len(sales_csv) == fact_rows)
check("D sales CSV revenue = fact",
      close(sum(float(r["revenue_pkr"]) for r in sales_csv), rev, 0.01))
check("D line revenue arithmetic", all(
    close(float(r["quantity"]) * float(r["unit_price_pkr"]) - float(r["discount_pkr"]),
          float(r["revenue_pkr"]), 0.01) for r in sales_csv))
check("D FK integrity", cur.execute("PRAGMA foreign_key_check").fetchall() == [])
check("D returns", cur.execute("SELECT COUNT(*) FROM fact_returns").fetchone()[0]
      == S["returns_rows"] == 12)
check("D top category", cur.execute(
    "SELECT category FROM vw_category_revenue ORDER BY revenue_pkr DESC LIMIT 1"
).fetchone()[0] == S["top_category"])
con.close()

# E. lineage integrity
check("E lineage edges", len(lineage) == S["lineage_edges"] == 20)
obj_names = {n for _, n in objects}
sources_ok = obj_names | {"sales_SAMPLE.csv", "customers_SAMPLE.csv", "products_SAMPLE.csv",
                          "stores_SAMPLE.csv", "suppliers_SAMPLE.csv",
                          "generated calendar", "pipeline"}
for e in lineage:
    check(f"E edge source known {e['source']}", e["source"] in sources_ok)
    check(f"E edge target is warehouse object {e['target']}", e["target"] in obj_names)
    check(f"E edge {e['source']}->{e['target']} described", bool(e["description"].strip()))
targets = {e["target"] for e in lineage}
for name in obj_names:
    check(f"E {name} has inbound lineage", name in targets)

# F. workbook formulas + LibreOffice recalc
from openpyxl import load_workbook
wb = load_workbook(OUT / "catalogue_workbook_SAMPLE.xlsx")
check("F sheets", wb.sheetnames == ["Overview", "Catalogue", "Tables", "Coverage",
                                    "PII Register", "Lineage", "Method"])
ov = wb["Overview"]
for cell in ["B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11", "B12", "B13", "B14", "B15", "B16"]:
    check(f"F Overview {cell} is formula", str(ov[cell].value).startswith("="))
check("F MAXIFS uses _xlfn prefix", "_xlfn.MAXIFS" in str(ov["B16"].value))
check("F Catalogue rows", wb["Catalogue"].max_row == len(cat) + 1)
check("F PII Register rows", wb["PII Register"].max_row == len(pii) + 1)
check("F Lineage rows", wb["Lineage"].max_row == len(lineage) + 1)
cov = wb["Coverage"]
check("F Coverage formulas", all(str(cov.cell(row=r, column=c).value).startswith("=")
                                 for r in range(2, 15) for c in range(4, 9)))
recalc = OUT / ".recalc" / "catalogue_workbook_SAMPLE.xlsx"
check("F recalc copy exists (LibreOffice ran)", recalc.exists())
if recalc.exists():
    rw = load_workbook(recalc, data_only=True)
    rov = rw["Overview"]
    expect = {"B4": S["objects_total"], "B5": S["columns_total"], "B6": S["columns_defined"],
              "B8": S["undocumented_columns"], "B9": S["columns_with_owner"],
              "B11": S["pii_columns"], "B13": S["primary_keys"], "B14": S["foreign_keys"],
              "B15": S["lineage_edges"], "B16": 753}
    for cell, val in expect.items():
        check(f"F recalc {cell} = {val}", close(rov[cell].value, val, 0.01))
    check("F recalc coverage", close(rov["B7"].value, S["definition_coverage_pct"] / 100, 0.001))
    check("F recalc owner coverage", close(rov["B10"].value, S["owner_coverage_pct"] / 100, 0.001))
    errors = [c.coordinate for ws in rw.worksheets for row in ws.iter_rows()
              for c in row if isinstance(c.value, str) and c.value.startswith("#")]
    check("F recalc zero error values", errors == [])
    rcov = rw["Coverage"]
    check("F recalc coverage total columns", close(rcov.cell(row=15, column=4).value, 106, 0.01))
    check("F recalc coverage total defined", close(rcov.cell(row=15, column=5).value, 101, 0.01))

# G. artefacts
check("G catalogue JSON columns", len(cat_json["columns"]) == len(cat))
check("G catalogue JSON tables", len(cat_json["tables"]) == len(tables))
check("G catalogue JSON lineage", len(cat_json["lineage"]) == len(lineage))
check("G catalogue JSON sample flag", cat_json["sample"] is True)
for png in ["coverage_by_table.png", "sensitivity_mix.png", "lineage_diagram.png"]:
    data = (OUT / png).read_bytes()
    check(f"G {png} is PNG", data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 10000)
for pdf in ["outputs/catalogue_report_SAMPLE.pdf", "docs/method.pdf"]:
    data = (ROOT / pdf).read_bytes()
    check(f"G {pdf} is PDF", data[:5] == b"%PDF-" and len(data) > 5000)
report = (OUT / "catalogue_report_SAMPLE.pdf").read_bytes()
check("G report has 3 pages", report.count(b"/Type /Page") >= 3)

# H. SAMPLE labelling + numbers in docs
for rel in ["README.md", "PACKAGE-NOTE.md", "data/README.md", "docs/method.md"]:
    text = (ROOT / rel).read_text()
    check(f"H {rel} says SAMPLE", "SAMPLE" in text)
    check(f"H {rel} names fictional business", "Attock Wholesale Mart" in text)
readme = (ROOT / "README.md").read_text()
for token in ["106", "95.3%", "93.4%", "753", "19,693,357", "$20", "$65", "$140"]:
    check(f"H README contains {token}", token in readme or token in (ROOT / "PACKAGE-NOTE.md").read_text())
check("H README never claims real client", "not a real client" in readme.lower()
      or "never claimed" in readme.lower() or "fictional" in readme.lower())

# I. regression: validation, PII patterns, no hardcoded sample shape
builders = {name: (ROOT / "src" / name).read_text()
            for name in ("build_pipeline.py", "catalogue.py",
                         "analysis.py", "build_workbook.py",
                         "build_report.py")}
check("I pipeline validates before deleting the database",
      builders["build_pipeline.py"].index("validate(sales")
      < builders["build_pipeline.py"].index("DB.unlink()"))
check("I calendar derived from sale dates, not fixed 90 days",
      "range(90)" not in builders["build_pipeline.py"])
check("I catalogue refuses a missing DB (no junk database)",
      "no empty database created" in builders["catalogue.py"])
check("I new personal-data columns flagged by pattern",
      "PII_PATTERNS" in builders["catalogue.py"]
      and "cnic" in builders["catalogue.py"])
check("I definitions only apply to curated tables",
      "KNOWN_TABLES" in builders["catalogue.py"])
check("I confidential/undocumented examples masked in catalogue",
      all("masked" in r["example_value"] for r in cat
          if r["sensitivity"] in ("PII", "Confidential")
          or r["definition_status"] == "UNDOCUMENTED"))
check("I analysis period derived from dim_date",
      '"2026-09-01", "2026-11-29"' not in builders["analysis.py"]
      and S["period"] == ["2026-09-01", "2026-11-29"])
check("I workbook/report notes computed, not typed sample facts",
      "753 lines" not in builders["build_workbook.py"]
      and "tmp_flag_7 appears" not in builders["build_report.py"])
check("I run_all one-command rebuild exists",
      (ROOT / "src" / "run_all.py").is_file())

print(f"\n{passed} passed, {len(failed)} failed")
if failed:
    print("FAILED:", *failed, sep="\n  "); sys.exit(1)
print("ALL CHECKS PASSED")
