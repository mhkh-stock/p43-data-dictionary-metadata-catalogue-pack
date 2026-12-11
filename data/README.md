# Data — P43 Data Dictionary & Metadata Catalogue Pack

All data is SAMPLE: Attock Wholesale Mart is fictional, every name,
phone (0300-0000xxx pattern) and email (example.invalid) is invented.

## Files

| File | Rows | What it is |
|---|---|---|
| `raw/sales_SAMPLE.csv` | 753 | Sale lines, 1 Sep – 29 Nov 2026 (90 days) |
| `raw/customers_SAMPLE.csv` | 40 | Customer register (contains SAMPLE PII) |
| `raw/products_SAMPLE.csv` | 24 | Price list |
| `raw/stores_SAMPLE.csv` | 3 | Store register |
| `raw/suppliers_SAMPLE.csv` | 8 | Supplier register |
| `raw/data_manifest.json` | — | Generation contract + planted undocumented fields |
| `processed/catalogue_warehouse.db` | — | Built SQLite warehouse (NOT committed; rebuilds from scripts) |
| `schema.sql` | — | Raw + staging + 5 dimensions + 2 facts + audit + 3 views DDL |

## Warehouse objects (10 tables + 3 views, 106 columns)

| Object | Rows | Role |
|---|---|---|
| `raw_sales` | 753 | POS export landed unchanged |
| `stg_sales` | 753 | Typed staging copy with load batch stamp |
| `dim_customer` | 40 | Customer dimension (PII: name, phone, email) |
| `dim_product` | 24 | Product dimension |
| `dim_store` | 3 | Store dimension (PII: manager_name) |
| `dim_supplier` | 8 | Supplier dimension (PII: contact_email) |
| `dim_date` | 90 | Generated calendar, 2026-09-01 – 2026-11-29 |
| `fact_sales` | 753 | Sale lines; revenue PKR 19,693,357, margin 13.3% |
| `fact_returns` | 12 | SAMPLE returns (every 61st line), refunds PKR 58,160 |
| `audit_load_log` | 9 | One row per load — freshness evidence |
| `vw_daily_revenue` | 90 | Daily revenue view |
| `vw_category_revenue` | 5 | Category revenue view (top: Staples, PKR 9,009,646) |
| `vw_customer_revenue` | 40 | Customer revenue view (republishes PII name) |

The full column-by-column dictionary is the deliverable itself:
`outputs/catalogue_SAMPLE.csv` (106 rows) — definition, owner,
freshness/SLA, sensitivity/PII, source system, masked example.

## Planted undocumented fields (3 fields, 5 instances) — the catalogue must flag all

| Field | Where | Why planted |
|---|---|---|
| `legacy_code_x` | `dim_customer` | Legacy code nobody documented |
| `old_barcode_ref` | `dim_product` | Superseded barcode reference |
| `tmp_flag_7` | `raw_sales`, `stg_sales`, `fact_sales` | "Temporary" flag that spread through all layers |

These are deliberately absent from the curated dictionary in
`src/catalogue.py`. Definition coverage is therefore honestly
101/106 = 95.3%, not a fake 100%. Two defined columns also have no
owner yet: `dim_date.month_name`, `audit_load_log.loaded_at`
(owner coverage 99/106 = 93.4%).

## Known quirks of this SAMPLE

- Returns are derived by a stated SAMPLE rule (every 61st sale line,
  1 unit back), not from a real returns desk log.
- Revenue ties exactly across raw, fact and the daily view
  (PKR 19,693,357) — `src/checks.py` re-proves this on every run.
- PII example values in the catalogue are masked; the raw CSVs hold
  invented sample values only.
