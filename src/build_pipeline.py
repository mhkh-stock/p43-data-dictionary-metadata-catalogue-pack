#!/usr/bin/env python3
"""Build the SAMPLE warehouse: raw CSVs -> raw/staging -> star schema -> views.

Writes data/schema.sql and data/processed/catalogue_warehouse.db.
The .db is a local build artefact (rebuildable, not committed).
"""
import csv, sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, DB = ROOT / "data" / "raw", ROOT / "data" / "processed" / "catalogue_warehouse.db"

SCHEMA = """-- P43 SAMPLE warehouse schema (Attock Wholesale Mart, fictional)
PRAGMA foreign_keys = ON;
CREATE TABLE raw_sales (
  sale_date TEXT, invoice_no TEXT, customer_id TEXT, sku TEXT, store_code TEXT,
  quantity INTEGER, unit_price_pkr REAL, discount_pkr REAL, revenue_pkr REAL,
  cost_pkr REAL, payment_method TEXT, tmp_flag_7 INTEGER);
CREATE TABLE stg_sales (
  sale_date TEXT, invoice_no TEXT, customer_id TEXT, sku TEXT, store_code TEXT,
  quantity INTEGER, unit_price_pkr REAL, discount_pkr REAL, revenue_pkr REAL,
  cost_pkr REAL, payment_method TEXT, tmp_flag_7 INTEGER, load_batch TEXT);
CREATE TABLE dim_customer (
  customer_key INTEGER PRIMARY KEY, customer_id TEXT UNIQUE NOT NULL,
  customer_name TEXT NOT NULL, customer_phone TEXT, customer_email TEXT,
  city TEXT, segment TEXT, credit_limit_pkr REAL, is_active INTEGER,
  legacy_code_x TEXT);
CREATE TABLE dim_product (
  product_key INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL,
  product_name TEXT NOT NULL, category TEXT, brand TEXT,
  unit_cost_pkr REAL, unit_price_pkr REAL, reorder_level INTEGER,
  old_barcode_ref TEXT);
CREATE TABLE dim_store (
  store_key INTEGER PRIMARY KEY, store_code TEXT UNIQUE NOT NULL,
  store_name TEXT NOT NULL, city TEXT, region TEXT, manager_name TEXT,
  opened_date TEXT);
CREATE TABLE dim_supplier (
  supplier_key INTEGER PRIMARY KEY, supplier_name TEXT NOT NULL,
  contact_email TEXT, city TEXT, lead_time_days INTEGER);
CREATE TABLE dim_date (
  date_key INTEGER PRIMARY KEY, full_date TEXT UNIQUE NOT NULL,
  year INTEGER, month INTEGER, month_name TEXT, quarter INTEGER,
  day_of_week TEXT, is_weekend INTEGER);
CREATE TABLE fact_sales (
  sale_key INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  customer_key INTEGER NOT NULL REFERENCES dim_customer(customer_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  invoice_no TEXT NOT NULL, quantity INTEGER NOT NULL,
  unit_price_pkr REAL, discount_pkr REAL, revenue_pkr REAL NOT NULL,
  cost_pkr REAL, payment_method TEXT, tmp_flag_7 INTEGER);
CREATE TABLE fact_returns (
  return_key INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  invoice_no TEXT, quantity_returned INTEGER, refund_pkr REAL, reason TEXT);
CREATE TABLE audit_load_log (
  load_id INTEGER PRIMARY KEY, table_name TEXT NOT NULL,
  rows_loaded INTEGER, loaded_at TEXT, status TEXT, source_file TEXT);
CREATE VIEW vw_daily_revenue AS
  SELECT d.full_date, COUNT(*) AS sale_lines, SUM(f.quantity) AS units,
         SUM(f.revenue_pkr) AS revenue_pkr, SUM(f.revenue_pkr - f.cost_pkr) AS gross_profit_pkr
  FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
  GROUP BY d.full_date;
CREATE VIEW vw_category_revenue AS
  SELECT p.category, COUNT(*) AS sale_lines, SUM(f.quantity) AS units,
         SUM(f.revenue_pkr) AS revenue_pkr, SUM(f.revenue_pkr - f.cost_pkr) AS gross_profit_pkr
  FROM fact_sales f JOIN dim_product p ON p.product_key = f.product_key
  GROUP BY p.category;
CREATE VIEW vw_customer_revenue AS
  SELECT c.customer_id, c.customer_name, c.segment, COUNT(*) AS sale_lines,
         SUM(f.revenue_pkr) AS revenue_pkr
  FROM fact_sales f JOIN dim_customer c ON c.customer_key = f.customer_key
  GROUP BY c.customer_id, c.customer_name, c.segment;
"""


def rows(name):
    with open(RAW / name, newline="") as f:
        return list(csv.DictReader(f))


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    (ROOT / "data" / "schema.sql").write_text(SCHEMA)
    con = sqlite3.connect(DB); cur = con.cursor()
    cur.executescript(SCHEMA)
    log = []
    def audit(table, n, source):
        log.append((table, n, "2026-11-30 08:00:00", "SUCCESS", source))

    sales = rows("sales_SAMPLE.csv")
    cols = list(sales[0].keys())
    cur.executemany(f"INSERT INTO raw_sales VALUES ({','.join('?'*len(cols))})",
                    [[r[c] for c in cols] for r in sales]); audit("raw_sales", len(sales), "sales_SAMPLE.csv")
    cur.executemany(f"INSERT INTO stg_sales VALUES ({','.join('?'*(len(cols)+1))})",
                    [[r[c] for c in cols] + ["BATCH-2026-11-30"] for r in sales])
    audit("stg_sales", len(sales), "sales_SAMPLE.csv")

    cust = rows("customers_SAMPLE.csv")
    cur.executemany("INSERT INTO dim_customer VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [[i, r["customer_id"], r["customer_name"], r["customer_phone"],
                      r["customer_email"], r["city"], r["segment"],
                      float(r["credit_limit_pkr"]), int(r["is_active"]), r["legacy_code_x"]]
                     for i, r in enumerate(cust, 1)]); audit("dim_customer", len(cust), "customers_SAMPLE.csv")
    prod = rows("products_SAMPLE.csv")
    cur.executemany("INSERT INTO dim_product VALUES (?,?,?,?,?,?,?,?,?)",
                    [[i, r["sku"], r["product_name"], r["category"], r["brand"],
                      float(r["unit_cost_pkr"]), float(r["unit_price_pkr"]),
                      int(r["reorder_level"]), r["old_barcode_ref"]]
                     for i, r in enumerate(prod, 1)]); audit("dim_product", len(prod), "products_SAMPLE.csv")
    stores = rows("stores_SAMPLE.csv")
    cur.executemany("INSERT INTO dim_store VALUES (?,?,?,?,?,?,?)",
                    [[i, r["store_code"], r["store_name"], r["city"], r["region"],
                      r["manager_name"], r["opened_date"]]
                     for i, r in enumerate(stores, 1)]); audit("dim_store", len(stores), "stores_SAMPLE.csv")
    supp = rows("suppliers_SAMPLE.csv")
    cur.executemany("INSERT INTO dim_supplier VALUES (?,?,?,?,?)",
                    [[i, r["supplier_name"], r["contact_email"], r["city"], int(r["lead_time_days"])]
                     for i, r in enumerate(supp, 1)]); audit("dim_supplier", len(supp), "suppliers_SAMPLE.csv")

    dates = [date(2026, 9, 1) + timedelta(days=i) for i in range(90)]
    cur.executemany("INSERT INTO dim_date VALUES (?,?,?,?,?,?,?,?)",
                    [[int(d.strftime("%Y%m%d")), d.isoformat(), d.year, d.month,
                      d.strftime("%B"), (d.month - 1) // 3 + 1, d.strftime("%A"),
                      1 if d.weekday() >= 5 else 0] for d in dates])
    audit("dim_date", len(dates), "generated calendar")

    ck = {r[1]: r[0] for r in cur.execute("SELECT customer_key, customer_id FROM dim_customer")}
    pk = {r[1]: r[0] for r in cur.execute("SELECT product_key, sku FROM dim_product")}
    sk = {r[1]: r[0] for r in cur.execute("SELECT store_key, store_code FROM dim_store")}
    cur.executemany(
        "INSERT INTO fact_sales VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [[i, int(r["sale_date"].replace("-", "")), ck[r["customer_id"]], pk[r["sku"]],
          sk[r["store_code"]], r["invoice_no"], int(r["quantity"]),
          float(r["unit_price_pkr"]), float(r["discount_pkr"]), float(r["revenue_pkr"]),
          float(r["cost_pkr"]), r["payment_method"], int(r["tmp_flag_7"])]
         for i, r in enumerate(sales, 1)])
    audit("fact_sales", len(sales), "stg_sales")

    # Deterministic SAMPLE returns: every 61st sale line, 1 unit back.
    rets = [r for i, r in enumerate(sales, 1) if i % 61 == 0]
    reasons = ["Damaged packaging (SAMPLE)", "Wrong item (SAMPLE)", "Expired stock (SAMPLE)"]
    cur.executemany("INSERT INTO fact_returns VALUES (?,?,?,?,?,?,?,?)",
                    [[i, int(r["sale_date"].replace("-", "")), pk[r["sku"]], sk[r["store_code"]],
                      r["invoice_no"], 1, float(r["unit_price_pkr"]), reasons[i % 3]]
                     for i, r in enumerate(rets, 1)])
    audit("fact_returns", len(rets), "derived from fact_sales (SAMPLE rule)")

    cur.executemany("INSERT INTO audit_load_log(table_name,rows_loaded,loaded_at,status,source_file)"
                    " VALUES (?,?,?,?,?)", log)
    con.commit()
    for t in ["raw_sales", "stg_sales", "dim_customer", "dim_product", "dim_store",
              "dim_supplier", "dim_date", "fact_sales", "fact_returns", "audit_load_log"]:
        print(t, cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    print("fact revenue PKR", cur.execute("SELECT ROUND(SUM(revenue_pkr)) FROM fact_sales").fetchone()[0])
    con.close(); print(f"wrote {DB} and data/schema.sql")


if __name__ == "__main__":
    main()
