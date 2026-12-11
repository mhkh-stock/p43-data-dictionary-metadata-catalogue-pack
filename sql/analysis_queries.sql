-- P43 analysis queries (SAMPLE warehouse: data/processed/catalogue_warehouse.db)
-- Q1. Every object in the warehouse
SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name;
-- Q2. Columns of the fact table (technical metadata, as the catalogue extracts it)
PRAGMA table_info(fact_sales);
-- Q3. Foreign keys of the fact table (star-schema joins)
PRAGMA foreign_key_list(fact_sales);
-- Q4. Row counts per table
SELECT 'fact_sales' AS tbl, COUNT(*) AS rows FROM fact_sales
UNION ALL SELECT 'dim_customer', COUNT(*) FROM dim_customer
UNION ALL SELECT 'dim_product', COUNT(*) FROM dim_product;
-- Q5. Revenue tie-out: raw vs fact vs daily view (all three must match)
SELECT (SELECT SUM(revenue_pkr) FROM raw_sales) AS raw_revenue,
       (SELECT SUM(revenue_pkr) FROM fact_sales) AS fact_revenue,
       (SELECT SUM(revenue_pkr) FROM vw_daily_revenue) AS view_revenue;
-- Q6. Revenue and margin by category
SELECT category, sale_lines, units, revenue_pkr, gross_profit_pkr,
       ROUND(100.0 * gross_profit_pkr / revenue_pkr, 1) AS margin_pct
FROM vw_category_revenue ORDER BY revenue_pkr DESC;
-- Q7. Top 10 customers by revenue (contains PII name — handle with care)
SELECT customer_id, customer_name, segment, sale_lines, revenue_pkr
FROM vw_customer_revenue ORDER BY revenue_pkr DESC LIMIT 10;
-- Q8. Daily revenue trend
SELECT full_date, sale_lines, units, revenue_pkr FROM vw_daily_revenue ORDER BY full_date;
-- Q9. Returns summary
SELECT reason, COUNT(*) AS returns, SUM(refund_pkr) AS refunds_pkr
FROM fact_returns GROUP BY reason;
-- Q10. Load audit trail (freshness evidence)
SELECT table_name, rows_loaded, loaded_at, status, source_file FROM audit_load_log;
