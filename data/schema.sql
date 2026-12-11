-- P43 SAMPLE warehouse schema (Attock Wholesale Mart, fictional)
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
