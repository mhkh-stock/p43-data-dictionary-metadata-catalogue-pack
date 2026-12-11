# Method — Data Dictionary & Metadata Catalogue Pack (P43)

SAMPLE delivery: Attock Wholesale Mart is a fictional business and all
data is demo data. The method below is the real deliverable; it runs on
a client's warehouse the same way.

## The problem this solves

In most small businesses the warehouse (or the spreadsheet that acts as
one) has no dictionary: nobody can say what a column means, who owns
it, how fresh it is, or which columns hold personal data. New staff
guess, reports disagree, and PII gets copied into shared files. This
pack catalogues the whole warehouse and — just as important — proves
what is still undocumented, instead of presenting a clean-looking lie.

## Step 1 — Build (or point at) the warehouse

The SAMPLE warehouse is a small star schema in SQLite, built by
`src/build_pipeline.py` from five source CSVs:

```
sales_SAMPLE.csv ──▶ raw_sales ──▶ stg_sales ──┐
customers_SAMPLE.csv ──▶ dim_customer ─────────┤
products_SAMPLE.csv ───▶ dim_product ──────────┤
stores_SAMPLE.csv ─────▶ dim_store ────────────┼──▶ fact_sales ──▶ vw_daily_revenue
suppliers_SAMPLE.csv ──▶ dim_supplier          │                 vw_category_revenue
generated calendar ────▶ dim_date ─────────────┘                 vw_customer_revenue
fact_sales ──▶ fact_returns        every load ──▶ audit_load_log
```

10 tables + 3 views, 753 fact sale lines, 1 Sep – 29 Nov 2026.
On a real client this step is replaced by pointing the extractor at
their existing database; the rest of the pack is unchanged.

## Step 2 — Extract technical metadata (never type it)

`src/catalogue.py` reads the warehouse's own metadata:

- `sqlite_master` for the object list (tables and views),
- `PRAGMA table_info(...)` for columns, types, NOT NULL and primary keys,
- `PRAGMA foreign_key_list(...)` for foreign keys and their targets,
- `COUNT(*)` per object for row counts,
- one example value per column (masked for PII columns).

Because this is extracted, the catalogue cannot drift from the real
schema the way a hand-typed spreadsheet does. Re-run it after any
schema change and the catalogue is current again.

## Step 3 — Enrich from a curated dictionary

Technical metadata says a column is `TEXT`; it does not say what it
means. Each column is enriched from a curated dictionary with:
business definition, owner (accountable role), freshness/SLA,
sensitivity (Internal / Confidential / PII) with an explicit PII flag,
source system, and the masked example value. The dictionary is data in
code (`DEFS`, `OWNERS`, `FRESHNESS`, `SOURCE` in `src/catalogue.py`),
so it is versioned and reviewable like any other code.

## Step 4 — Detect the gaps honestly

Any column in the warehouse with no dictionary entry is flagged
**UNDOCUMENTED**. In this SAMPLE, three legacy fields were planted on
purpose — `legacy_code_x`, `old_barcode_ref`, `tmp_flag_7` — and the
catalogue finds all 5 instances (tmp_flag_7 exists in raw, staging and
fact: that is how an undocumented field spreads). Result: 101 of 106
columns defined (95.3%), 99 with an owner (93.4%), 6 PII columns.
Two defined columns (`dim_date.month_name`, `audit_load_log.loaded_at`)
still have no owner and are named as such.

The fix workflow for each flagged column: ask whoever added it what it
means → either write the definition and owner into the dictionary, or
drop the column. Never delete the flag to make coverage look better.

## Step 5 — Lineage

`outputs/lineage_SAMPLE.csv` records all 20 edges (source CSV →
raw/staging → dimensions/fact → report views, plus the audit trail),
and `outputs/lineage_diagram.png` draws them. Lineage answers "if this
source file breaks, which reports break?" and "where did this number
come from?" — including the warning that `vw_customer_revenue`
republishes `customer_name` (PII) to anyone with view access.

## Step 6 — Deliverables and verification

- `outputs/catalogue_workbook_SAMPLE.xlsx` — Overview KPIs and Coverage
  are live Excel formulas over the Catalogue sheet; fix a definition
  and coverage moves. Includes Tables, PII Register, Lineage, Method.
- `outputs/catalogue_report_SAMPLE.pdf` — the 3-page catalogue report.
- `outputs/catalogue_SAMPLE.csv` / `.json` — machine-readable catalogue.
- `src/checks.py` — verification suite: re-extracts metadata from the
  DB and compares every catalogue row, recomputes coverage, ties
  revenue raw = fact = view, and recalculates the workbook in
  LibreOffice. Run it after every rebuild.

## How to run

```
python3 src/generate_data.py     # SAMPLE only — skip on a real client
python3 src/build_pipeline.py
python3 src/catalogue.py
python3 src/analysis.py
python3 src/build_charts.py
python3 src/build_workbook.py
python3 src/recalc.py            # LibreOffice formula recalculation
python3 src/build_report.py
python3 src/build_method.py
python3 src/checks.py
```

## Limits, stated plainly

- This catalogues one warehouse. Other systems (POS, accounting,
  spreadsheets on someone's laptop) need their own extraction pass.
- It proves a definition exists; it cannot judge whether the
  definition is well written. That stays a human review.
- Example values are one sample row per column, not a data profile.
  Profiling (null rates, distinct counts, ranges) is a separate pack.
- Sensitivity flags follow the dictionary; a column wrongly marked
  Internal stays wrong until a human corrects the dictionary. The
  PII register is only as complete as that review.
