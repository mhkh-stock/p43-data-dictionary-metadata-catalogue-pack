# P43 — Data Dictionary & Metadata Catalogue Pack: know what every column means, who owns it, and where the personal data hides

**Client (SAMPLE):** Attock Wholesale Mart — fictional wholesale
business · **Warehouse period:** Tue 2026-09-01 → Sun 2026-11-29,
90 days · **Catalogued:** 13 objects (10 tables + 3 views), 106 columns
· **Status: SAMPLE delivery on DEMO data**
**Tools:** Python · SQL (SQLite metadata: `sqlite_master`, `PRAGMA`) ·
Excel (live formulas) · reportlab · matplotlib
**Deliverable:** `outputs/catalogue_workbook_SAMPLE.xlsx` +
`outputs/catalogue_report_SAMPLE.pdf` + machine-readable catalogue
(CSV/JSON) + lineage diagram — a governed warehouse, not another report

> ⚠️ **What this is and is not.** Attock Wholesale Mart is a fictional
> business and the 753 sale lines are demo data, generated to show the
> method. No real business, person, phone or email is involved, and
> this is never claimed as real client work. What is real is the
> method: the same metadata extraction, the same curated dictionary,
> the same undocumented-column detection and the same lineage map run
> on a real warehouse the same way, and every number below is computed
> from the warehouse, never typed.

## Business question it answers

> "Nobody knows what our tables and columns mean, who owns them, or which ones hold personal data. Can you catalogue the whole warehouse — and prove what is still undocumented?"

A business without a data dictionary guesses: new staff misread
columns, two reports disagree because each used a different definition,
and personal data gets copied into shared files because nobody marked
it. This delivery answers it by extracting the warehouse's own
metadata, enriching every column with a business definition, owner,
freshness SLA and sensitivity/PII flag, mapping lineage from source
file to report view — and naming the gaps instead of hiding them.

## Findings (computed from the SAMPLE warehouse)

- **106 columns catalogued** across 13 objects (10 tables + 3 views),
  with 8 primary keys and 7 foreign keys (the star-schema joins).
- **Definition coverage 95.3%** (101/106). The other 5 are named, not
  hidden: `dim_customer.legacy_code_x`, `dim_product.old_barcode_ref`,
  and `tmp_flag_7` in raw, staging **and** fact — three planted legacy
  fields, found by the detection exactly as designed.
- **Owner coverage 93.4%** (99/106). Two defined columns still need an
  owner: `dim_date.month_name`, `audit_load_log.loaded_at`.
- **6 PII columns**: `dim_customer.customer_name / customer_phone /
  customer_email`, `dim_store.manager_name`,
  `dim_supplier.contact_email`, and `vw_customer_revenue.customer_name`
  — the report view republishes customer names to anyone with access.
  A further 6 columns are Confidential (costs, credit limits, refunds);
  94 are Internal.
- **20 lineage edges** documented: 5 source CSVs + generated calendar
  → raw/staging → dimensions + `fact_sales` → 3 report views, plus the
  audit trail (`audit_load_log`, 9 loads) that proves freshness.
- The warehouse itself ties out: 753 fact sale lines, 4,872 units,
  revenue **PKR 19,693,357** identical in raw, fact and the daily
  view; gross profit PKR 2,617,987 (13.3% margin); top category
  Staples (PKR 9,009,646); 12 SAMPLE returns, PKR 58,160 refunded.

## The method (plainly stated)

**Extract, never type:** tables, columns, types, PK/FK and row counts
come live from `sqlite_master` and `PRAGMA table_info /
foreign_key_list`, so the catalogue cannot drift from the real schema.
**Enrich:** each column gets a curated business definition, owner,
freshness/SLA, sensitivity (Internal/Confidential/PII), source system
and a masked example value. **Detect:** any warehouse column with no
dictionary entry is flagged `UNDOCUMENTED` — the fix list is a filter,
not a meeting. **Lineage:** every source→target edge is recorded as
data and drawn as a diagram. **Verify:** `src/checks.py` re-extracts
the metadata and re-proves every number, including recalculating the
workbook in LibreOffice.

**Limits, stated upfront:** this catalogues one warehouse (other
systems need their own pass); it proves a definition exists, not that
it is well written; example values are one sample row, not a profile;
sensitivity flags are only as complete as the human dictionary review.

## What is inside

| File | What it does |
|---|---|
| `outputs/catalogue_workbook_SAMPLE.xlsx` | The deliverable: Overview (live-formula KPIs) + Catalogue (106 rows) + Tables + Coverage (COUNTIFS) + PII Register + Lineage + Method |
| `outputs/catalogue_report_SAMPLE.pdf` | The deliverable: 3-page catalogue report — coverage, inventory, named gaps, PII register, lineage |
| `outputs/catalogue_SAMPLE.csv` / `.json` | Machine-readable catalogue: all 106 columns with definitions, owners, SLA, sensitivity |
| `outputs/tables_SAMPLE.csv` | Object inventory: 13 objects, row/column counts, owner, freshness |
| `outputs/lineage_SAMPLE.csv` | All 20 lineage edges as data |
| `outputs/lineage_diagram.png` | Lineage diagram: source CSV → staging → dimensions/fact → report views |
| `outputs/coverage_by_table.png` | Definition coverage by object (red = undocumented) |
| `outputs/sensitivity_mix.png` | Columns by sensitivity (94 Internal / 6 Confidential / 6 PII) |
| `outputs/catalogue_summary.json` | Machine-readable headline numbers — every other file reads it |
| `data/raw/*_SAMPLE.csv` | SAMPLE sources: sales (753), customers (40), products (24), stores (3), suppliers (8) |
| `data/processed/catalogue_warehouse.db` | Built warehouse (SQLite — generated locally; NOT stored in the repo, rebuilds from scripts) |
| `data/schema.sql` | Raw + staging + 5 dimensions + 2 facts + audit + 3 views DDL |
| `data/README.md` | Data inventory + planted undocumented fields + quirks |
| `sql/analysis_queries.sql` | 10 queries: metadata extraction, tie-outs, category/customer/daily revenue, audit trail |
| `docs/method.md` + `docs/method.pdf` | Run-book: extraction, enrichment, gap workflow, lineage, limits |
| `src/generate_data.py` | Makes the SAMPLE files (seed 43; NOT run on a real client) |
| `src/build_pipeline.py` | Builds the star-schema warehouse + views from the CSVs |
| `src/catalogue.py` | Extracts metadata (sqlite_master/PRAGMA) + curated dictionary → catalogue CSV/JSON |
| `src/analysis.py` | Coverage/owner/PII + warehouse headlines → summary JSON |
| `src/build_charts.py` | Coverage + sensitivity charts and the lineage diagram |
| `src/build_workbook.py` | Workbook: 7 sheets, live formulas incl. `_xlfn.` MAXIFS |
| `src/recalc.py` | Recalculates the workbook in LibreOffice (headless) |
| `src/build_report.py` | Builds the 3-page catalogue report PDF |
| `src/build_method.py` | Renders docs/method.md as a PDF |
| `src/checks.py` | Verification suite — 1,134 checks, independent recompute incl. LibreOffice recalc |
| `src/run_all.py` | One-command rebuild + checks (`--client` skips SAMPLE generation) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4` (Python 3.12) |

## How it fits together

```
Source CSVs (SAMPLE) ──▶ raw/staging ──▶ dimensions + fact_sales ──▶ report views
                              │                    │                        │
                              └──── sqlite_master / PRAGMA extraction ──────┘
                                                   ▼
                              curated dictionary enrichment (definition,
                              owner, SLA, sensitivity/PII, source, example)
                                                   ▼
                    catalogue CSV/JSON + workbook + PDF + lineage diagram
                    (UNDOCUMENTED columns flagged, never hidden)
```

## How to run

First time only: `pip install -r requirements.txt`, then one command
rebuilds everything and runs all 1,134 checks:

```bash
python3 src/run_all.py          # SAMPLE rebuild + checks
python3 src/run_all.py --client # your CSVs in data/raw/, same pipeline
```

The individual steps it runs, for reference:

```bash
python3 src/generate_data.py     # SAMPLE only — skip on a real client
python3 src/build_pipeline.py
python3 src/catalogue.py
python3 src/analysis.py
python3 src/build_charts.py
python3 src/build_workbook.py
python3 src/recalc.py            # needs LibreOffice
python3 src/build_report.py
python3 src/build_method.py
python3 src/checks.py            # must end: ALL CHECKS PASSED
```

On a real client, `generate_data.py` and `build_pipeline.py` are
replaced by pointing `catalogue.py` at their existing warehouse; the
dictionary, detection, lineage and verification stay the same.
