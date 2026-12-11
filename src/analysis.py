#!/usr/bin/env python3
"""Coverage + warehouse headline numbers -> outputs/catalogue_summary.json.
Every number is computed from the catalogue CSVs and the warehouse DB.
"""
import csv, json, sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, DB = ROOT / "outputs", ROOT / "data" / "processed" / "catalogue_warehouse.db"


def read(name):
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def main():
    cat, tables, lineage = read("catalogue_SAMPLE.csv"), read("tables_SAMPLE.csv"), read("lineage_SAMPLE.csv")
    total = len(cat)
    defined = [r for r in cat if r["definition_status"] == "Defined"]
    undoc = [r for r in cat if r["definition_status"] == "UNDOCUMENTED"]
    with_owner = [r for r in cat if r["owner"].strip()]
    pii = [r for r in cat if r["is_pii"] == "1"]
    con = sqlite3.connect(DB); cur = con.cursor()
    fact_rows, revenue, cost, units = cur.execute(
        "SELECT COUNT(*), SUM(revenue_pkr), SUM(cost_pkr), SUM(quantity) FROM fact_sales").fetchone()
    raw_revenue = cur.execute("SELECT SUM(revenue_pkr) FROM raw_sales").fetchone()[0]
    view_revenue = cur.execute("SELECT SUM(revenue_pkr) FROM vw_daily_revenue").fetchone()[0]
    top_cat = cur.execute(
        "SELECT category, revenue_pkr FROM vw_category_revenue ORDER BY revenue_pkr DESC LIMIT 1").fetchone()
    returns = cur.execute("SELECT COUNT(*), SUM(refund_pkr) FROM fact_returns").fetchone()
    con.close()
    per_table = []
    for t in tables:
        rows = [r for r in cat if r["table_name"] == t["object_name"]]
        per_table.append({
            "table": t["object_name"], "type": t["object_type"],
            "rows": int(t["row_count"]), "columns": len(rows),
            "defined": sum(r["definition_status"] == "Defined" for r in rows),
            "coverage_pct": pct(sum(r["definition_status"] == "Defined" for r in rows), len(rows)),
            "pii_columns": sum(r["is_pii"] == "1" for r in rows),
            "owner": t["owner"], "freshness_sla": t["freshness_sla"]})
    summary = {
        "sample": True, "business": "Attock Wholesale Mart (fictional, SAMPLE)",
        "period": ["2026-09-01", "2026-11-29"],
        "objects_total": len(tables),
        "tables": sum(t["object_type"] == "table" for t in tables),
        "views": sum(t["object_type"] == "view" for t in tables),
        "columns_total": total, "columns_defined": len(defined),
        "definition_coverage_pct": pct(len(defined), total),
        "columns_with_owner": len(with_owner),
        "owner_coverage_pct": pct(len(with_owner), total),
        "undocumented_columns": len(undoc),
        "undocumented_list": sorted(f"{r['table_name']}.{r['column_name']}" for r in undoc),
        "undocumented_distinct_fields": sorted({r["column_name"] for r in undoc}),
        "defined_without_owner": sorted(
            f"{r['table_name']}.{r['column_name']}" for r in defined if not r["owner"].strip()),
        "pii_columns": len(pii),
        "pii_list": sorted(f"{r['table_name']}.{r['column_name']}" for r in pii),
        "sensitivity_counts": dict(Counter(r["sensitivity"] for r in cat)),
        "primary_keys": sum(r["is_primary_key"] == "1" for r in cat),
        "foreign_keys": sum(r["is_foreign_key"] == "1" for r in cat),
        "lineage_edges": len(lineage),
        "fact_rows": fact_rows, "fact_units": units,
        "revenue_pkr": round(revenue), "cost_pkr": round(cost),
        "gross_profit_pkr": round(revenue - cost),
        "margin_pct": round(100.0 * (revenue - cost) / revenue, 1),
        "raw_revenue_pkr": round(raw_revenue), "view_revenue_pkr": round(view_revenue),
        "top_category": top_cat[0], "top_category_revenue_pkr": round(top_cat[1]),
        "returns_rows": returns[0], "refunds_pkr": round(returns[1]),
        "per_table": per_table,
    }
    (OUT / "catalogue_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "per_table"}, indent=2))


if __name__ == "__main__":
    main()
