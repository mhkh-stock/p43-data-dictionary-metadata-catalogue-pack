#!/usr/bin/env python3
"""Charts + lineage diagram (matplotlib only, no external service)."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "catalogue_summary.json").is_file():
    print("FAIL: missing outputs/catalogue_summary.json - run "
          "src/catalogue.py + src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "catalogue_summary.json").read_text())
NAVY, TEAL, RED, GREY = "#1f3a5f", "#1b8a6b", "#c0392b", "#8a94a6"


def coverage_chart():
    rows = S["per_table"]
    labels = [r["table"] for r in rows]
    defined = [r["defined"] for r in rows]
    undoc = [r["columns"] - r["defined"] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(labels[::-1], defined[::-1], color=TEAL, label="Defined columns")
    ax.barh(labels[::-1], undoc[::-1], left=defined[::-1], color=RED,
            label="UNDOCUMENTED columns")
    for i, r in enumerate(rows[::-1]):
        ax.text(r["columns"] + 0.2, i, f"{r['coverage_pct']:.0f}%", va="center", fontsize=9)
    ax.set_xlabel("Columns")
    ax.set_title("Definition coverage by table/view — Attock Wholesale Mart (SAMPLE)\n"
                 f"Overall {S['definition_coverage_pct']}% "
                 f"({S['columns_defined']}/{S['columns_total']} columns defined)")
    ax.legend(loc="lower right"); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "coverage_by_table.png", dpi=200); plt.close(fig)


def sensitivity_chart():
    counts = S["sensitivity_counts"]
    order = [k for k in ("Internal", "Confidential", "PII")
             if counts.get(k, 0)] + [k for k in counts
                                      if k not in ("Internal",
                                                   "Confidential", "PII")]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    bars = ax.bar(order, [counts.get(k, 0) for k in order], color=[GREY, NAVY, RED])
    for b, k in zip(bars, order):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5,
                str(counts.get(k, 0)), ha="center", fontsize=12)
    ax.set_ylabel("Columns"); ax.set_ylim(0, max(counts.values(), default=1) * 1.18)
    ax.set_title("Columns by sensitivity — Attock Wholesale Mart (SAMPLE)\n"
                 f"{S['pii_columns']} PII columns need access control")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "sensitivity_mix.png", dpi=200); plt.close(fig)


def lineage_diagram():
    cols = [
        ("Source files (SAMPLE)", ["sales_SAMPLE.csv", "customers_SAMPLE.csv",
         "products_SAMPLE.csv", "stores_SAMPLE.csv", "suppliers_SAMPLE.csv",
         "generated calendar"]),
        ("Raw / staging", ["raw_sales", "stg_sales", "audit_load_log"]),
        ("Warehouse (star schema)", ["dim_customer", "dim_product", "dim_store",
         "dim_supplier", "dim_date", "fact_sales", "fact_returns"]),
        ("Report views", ["vw_daily_revenue", "vw_category_revenue",
         "vw_customer_revenue"]),
    ]
    edges = [(0, 1), (1, 2), (2, 3)]  # column-to-column flow
    fig, ax = plt.subplots(figsize=(13, 6.4))
    ax.set_xlim(0, 13); ax.set_ylim(0, 6.4); ax.axis("off")
    ax.set_title("Data lineage — Attock Wholesale Mart (SAMPLE)\n"
                 f"{S['lineage_edges']} documented edges: source CSV -> staging -> "
                 "dimensions/fact -> report views", fontsize=13, color=NAVY)
    centres = []
    for ci, (title, items) in enumerate(cols):
        x = 0.4 + ci * 3.25
        ax.text(x + 1.35, 5.75, title, ha="center", fontsize=11, weight="bold", color=NAVY)
        ys = []
        top = 5.25
        for i, item in enumerate(items):
            y = top - i * 0.72
            fc = "#fdecea" if "customer" in item and ci == 3 else "#eaf2f8"
            ax.add_patch(FancyBboxPatch((x, y - 0.28), 2.7, 0.56,
                         boxstyle="round,pad=0.04", fc=fc, ec=NAVY, lw=1))
            ax.text(x + 1.35, y, item, ha="center", va="center", fontsize=9.5)
            ys.append(y)
        centres.append((x, 3.6))
    for a, b in edges:
        ax.add_patch(FancyArrowPatch((centres[a][0] + 2.75, centres[a][1]),
                     (centres[b][0] - 0.05, centres[b][1]),
                     arrowstyle="->", mutation_scale=22, color=TEAL, lw=2.2))
    ax.text(6.5, 0.25, "Red-tinted view carries customer_name (PII). "
            "Full edge list: outputs/lineage_SAMPLE.csv",
            ha="center", fontsize=9.5, color=GREY)
    fig.tight_layout(); fig.savefig(OUT / "lineage_diagram.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    coverage_chart(); sensitivity_chart(); lineage_diagram()
    print("wrote outputs/coverage_by_table.png, sensitivity_mix.png, lineage_diagram.png")
