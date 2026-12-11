#!/usr/bin/env python3
"""Extract warehouse metadata and enrich it into a data catalogue.

Technical metadata is read live from sqlite_master / PRAGMA table_info /
PRAGMA foreign_key_list (never typed). Business metadata comes from the
curated dictionary below. Columns present in the warehouse but absent
from the dictionary are flagged UNDOCUMENTED — that detection is the
point of the pack, so the 3 planted legacy fields stay undocumented.
Outputs: outputs/catalogue_SAMPLE.csv/.json, tables_SAMPLE.csv,
lineage_SAMPLE.csv.
"""
import csv, json, re, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "catalogue_warehouse.db"
OUT = ROOT / "outputs"

# --- curated business dictionary: column name -> business definition ---
DEFS = {
    "sale_date": "Calendar date the sale was made.",
    "invoice_no": "Invoice number printed on the customer bill; one row per invoice line in this sample.",
    "customer_id": "Business key for the customer, as used in the source system.",
    "sku": "Stock-keeping unit code identifying the product.",
    "store_code": "Business key for the store that made the sale.",
    "quantity": "Units sold on this invoice line.",
    "unit_price_pkr": "Selling price per unit in PKR before discount.",
    "discount_pkr": "Discount given on this line in PKR.",
    "revenue_pkr": "Line revenue in PKR: quantity x unit price minus discount.",
    "cost_pkr": "Cost of goods sold for this line in PKR.",
    "payment_method": "How the customer paid: Cash, Bank Transfer, Credit or Card.",
    "load_batch": "Identifier of the load batch that brought the row into staging.",
    "customer_key": "Surrogate warehouse key for the customer (join key to dim_customer).",
    "customer_name": "Customer's name as recorded at registration.",
    "customer_phone": "Customer's mobile number for order and credit follow-up.",
    "customer_email": "Customer's email address for statements and offers.",
    "city": "City the record belongs to.",
    "segment": "Customer segment: Retailer, Hotel/Restaurant, Institution or Walk-in Wholesale.",
    "credit_limit_pkr": "Maximum credit (udhaar) allowed to this customer, in PKR.",
    "is_active": "1 if the customer account is active, 0 if closed/dormant.",
    "product_key": "Surrogate warehouse key for the product (join key to dim_product).",
    "product_name": "Product name as printed on the price list.",
    "category": "Product category used for reporting (Staples, Beverages, Household, Personal Care, Snacks).",
    "brand": "Brand/manufacturer label of the product.",
    "unit_cost_pkr": "Purchase cost per unit in PKR.",
    "reorder_level": "Stock level at which the product should be reordered.",
    "store_key": "Surrogate warehouse key for the store (join key to dim_store).",
    "store_name": "Trading name of the store.",
    "region": "Sales region the store belongs to (North/South).",
    "manager_name": "Name of the store manager accountable for the store.",
    "opened_date": "Date the store opened.",
    "supplier_key": "Surrogate warehouse key for the supplier.",
    "supplier_name": "Supplier company name.",
    "contact_email": "Supplier contact email for purchase orders.",
    "lead_time_days": "Typical days between purchase order and delivery.",
    "date_key": "Surrogate date key in YYYYMMDD form (join key to dim_date).",
    "full_date": "The calendar date itself (YYYY-MM-DD).",
    "year": "Calendar year of the date.",
    "month": "Calendar month number, 1-12.",
    "month_name": "Calendar month name, e.g. September.",
    "quarter": "Calendar quarter, 1-4.",
    "day_of_week": "Day name, e.g. Tuesday.",
    "is_weekend": "1 for Saturday/Sunday, else 0.",
    "sale_key": "Surrogate warehouse key for one sale line.",
    "return_key": "Surrogate warehouse key for one returned line.",
    "quantity_returned": "Units returned by the customer on this line.",
    "refund_pkr": "Refund paid for the return, in PKR.",
    "reason": "Recorded reason for the return.",
    "load_id": "Surrogate key for one load-log entry.",
    "table_name": "Warehouse table that was loaded.",
    "rows_loaded": "Rows inserted by that load.",
    "loaded_at": "Timestamp the load finished.",
    "status": "Load outcome, e.g. SUCCESS.",
    "source_file": "Source file or upstream table the load read from.",
    "sale_lines": "Count of sale lines in the group.",
    "units": "Total units sold in the group.",
    "gross_profit_pkr": "Revenue minus cost of goods sold, in PKR.",
}
# Deliberately NOT in DEFS (planted, must be detected): legacy_code_x,
# old_barcode_ref, tmp_flag_7.

OWNERS = {  # table -> accountable owner role
    "raw_sales": "Data Analyst", "stg_sales": "Data Analyst",
    "dim_customer": "Sales Manager", "dim_product": "Purchasing Lead",
    "dim_store": "Operations Manager", "dim_supplier": "Purchasing Lead",
    "dim_date": "Data Analyst", "fact_sales": "Finance Lead",
    "fact_returns": "Store Operations", "audit_load_log": "Data Analyst",
    "vw_daily_revenue": "Finance Lead", "vw_category_revenue": "Finance Lead",
    "vw_customer_revenue": "Sales Manager",
}
NO_OWNER = {("dim_date", "month_name"), ("audit_load_log", "loaded_at")}  # defined, owner TBD
FRESHNESS = {  # table -> refresh cadence / SLA
    "raw_sales": "Daily by 07:00", "stg_sales": "Daily by 07:30",
    "dim_customer": "Weekly (Mon)", "dim_product": "Weekly (Mon)",
    "dim_store": "On change", "dim_supplier": "Monthly",
    "dim_date": "Yearly (calendar)", "fact_sales": "Daily by 08:00",
    "fact_returns": "Daily by 08:00", "audit_load_log": "Every load",
    "vw_daily_revenue": "Live view (no SLA)", "vw_category_revenue": "Live view (no SLA)",
    "vw_customer_revenue": "Live view (no SLA)",
}
SOURCE = {
    "raw_sales": "POS export (sales_SAMPLE.csv)", "stg_sales": "raw_sales",
    "dim_customer": "Customer register (customers_SAMPLE.csv)",
    "dim_product": "Price list (products_SAMPLE.csv)",
    "dim_store": "Store register (stores_SAMPLE.csv)",
    "dim_supplier": "Supplier register (suppliers_SAMPLE.csv)",
    "dim_date": "Generated calendar", "fact_sales": "stg_sales + dimensions",
    "fact_returns": "Returns desk log (derived in SAMPLE)",
    "audit_load_log": "Pipeline itself",
    "vw_daily_revenue": "fact_sales + dim_date",
    "vw_category_revenue": "fact_sales + dim_product",
    "vw_customer_revenue": "fact_sales + dim_customer",
}
PII_COLS = {"customer_name", "customer_phone", "customer_email",
            "manager_name", "contact_email"}
CONFIDENTIAL = {"credit_limit_pkr", "unit_cost_pkr", "cost_pkr", "refund_pkr"}

LINEAGE = [  # (source, target, step, description)
    ("sales_SAMPLE.csv", "raw_sales", "Extract", "POS daily export landed unchanged"),
    ("customers_SAMPLE.csv", "dim_customer", "Load", "Customer register loaded as dimension"),
    ("products_SAMPLE.csv", "dim_product", "Load", "Price list loaded as dimension"),
    ("stores_SAMPLE.csv", "dim_store", "Load", "Store register loaded as dimension"),
    ("suppliers_SAMPLE.csv", "dim_supplier", "Load", "Supplier register loaded as dimension"),
    ("generated calendar", "dim_date", "Generate", "90-day calendar dimension generated"),
    ("raw_sales", "stg_sales", "Stage", "Typed staging copy with load batch stamp"),
    ("stg_sales", "fact_sales", "Transform", "Surrogate keys resolved from dimensions"),
    ("dim_customer", "fact_sales", "Transform", "customer_key lookup"),
    ("dim_product", "fact_sales", "Transform", "product_key lookup"),
    ("dim_store", "fact_sales", "Transform", "store_key lookup"),
    ("dim_date", "fact_sales", "Transform", "date_key lookup"),
    ("fact_sales", "fact_returns", "Derive", "SAMPLE returns derived from sale lines"),
    ("fact_sales", "vw_daily_revenue", "Report", "Daily revenue view for finance"),
    ("dim_date", "vw_daily_revenue", "Report", "Date labels for daily view"),
    ("fact_sales", "vw_category_revenue", "Report", "Category revenue view"),
    ("dim_product", "vw_category_revenue", "Report", "Category labels"),
    ("fact_sales", "vw_customer_revenue", "Report", "Customer revenue view (contains PII name)"),
    ("dim_customer", "vw_customer_revenue", "Report", "Customer labels"),
    ("pipeline", "audit_load_log", "Audit", "Every load writes one audit row"),
]


KNOWN_TABLES = set(OWNERS)
# Personal-data patterns: a NEW column named phone/cnic/address/email
# must be flagged PII and masked even though nobody curated it yet -
# that is exactly what a catalogue is for. Product/store/supplier
# names are business names, not personal data.
PII_PATTERNS = [r"customer_name", r"manager_name", r"contact_(email|phone|name|mobile)",
                r"(^|_)phone($|_)", r"(^|_)email($|_)", r"cnic", r"nic_no",
                r"passport", r"date_of_birth", r"(^|_)dob($|_)",
                r"(^|_)address($|_)", r"iban", r"account_no",
                r"full_name", r"person_name", r"mobile"]
CONF_PATTERNS = [r"credit_limit", r"(^|_)cost(_|$)", r"refund",
                 r"salary", r"unit_cost"]


def sensitivity(col):
    low = col.lower()
    if col in PII_COLS or any(re.search(pat, low) for pat in PII_PATTERNS):
        return "PII"
    if col in CONFIDENTIAL or any(re.search(pat, low)
                                  for pat in CONF_PATTERNS):
        return "Confidential"
    return "Internal"


def mask(col, val, sens=None, defined=True):
    if val is None:
        return ""
    s = str(val)
    if (sens or sensitivity(col)) == "PII":
        return s[:2] + "*** (masked, SAMPLE)"
    if (sens or sensitivity(col)) == "Confidential" or not defined:
        # Confidential values and undocumented legacy fields are never
        # shown in clear in a catalogue meant to be shared.
        return "*** (masked, SAMPLE)"
    return s[:40]


def qident(name):
    return '"' + name.replace('"', '""') + '"'


def main():
    if not DB.is_file():
        print(f"FAIL: missing {DB} - run src/build_pipeline.py first "
              "(no empty database created)", file=sys.stderr)
        raise SystemExit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); cur = con.cursor()
    objects = cur.execute(
        "SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
        "ORDER BY CASE type WHEN 'table' THEN 0 ELSE 1 END, name").fetchall()
    catalogue, tables = [], []
    if not objects:
        print("FAIL: warehouse has no tables/views - re-run "
              "src/build_pipeline.py", file=sys.stderr)
        raise SystemExit(1)
    for otype, name in objects:
        cols = cur.execute(f"PRAGMA table_info({qident(name)})").fetchall()
        fks = {r[3]: f"{r[2]}.{r[4]}" if r[4] else r[2]
               for r in cur.execute(
                   f"PRAGMA foreign_key_list({qident(name)})")}
        nrows = cur.execute(
            f"SELECT COUNT(*) FROM {qident(name)}").fetchone()[0]
        tables.append({"object_name": name, "object_type": otype, "row_count": nrows,
                       "column_count": len(cols), "owner": OWNERS.get(name, ""),
                       "freshness_sla": FRESHNESS.get(name, ""), "source_system": SOURCE.get(name, "")})
        for cid, cname, ctype, notnull, _dflt, pk in cols:
            # A curated definition only applies to the tables it was
            # written for: the same column name in a NEW table is
            # UNDOCUMENTED until a human defines it there, never
            # silently given another table's meaning.
            defined = cname in DEFS and name in KNOWN_TABLES
            sens = sensitivity(cname)
            example = cur.execute(
                f"SELECT {qident(cname)} FROM {qident(name)} "
                f"WHERE {qident(cname)} IS NOT NULL LIMIT 1").fetchone()
            catalogue.append({
                "table_name": name, "object_type": otype, "column_name": cname,
                "data_type": ctype or "—", "is_primary_key": int(bool(pk)),
                "is_foreign_key": int(cname in fks), "references": fks.get(cname, ""),
                "not_null": int(bool(notnull)), "table_row_count": nrows,
                "definition": DEFS.get(cname, ""),
                "definition_status": "Defined" if defined else "UNDOCUMENTED",
                "owner": "" if (name, cname) in NO_OWNER or not defined else OWNERS.get(name, ""),
                "freshness_sla": FRESHNESS.get(name, ""), "source_system": SOURCE.get(name, ""),
                "sensitivity": sens,
                "is_pii": int(sens == "PII"),
                "example_value": mask(cname,
                                      example[0] if example else None,
                                      sens, defined),
            })
    con.close()
    present = {name for _t, name in objects}
    lineage = [e for e in LINEAGE if e[1] in present]

    def dump(rows, stem):
        with open(OUT / f"{stem}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        print(f"wrote outputs/{stem}.csv: {len(rows)} rows")
    dump(catalogue, "catalogue_SAMPLE")
    dump(tables, "tables_SAMPLE")
    dump([{"source": s, "target": t, "step": st, "description": d}
          for s, t, st, d in lineage], "lineage_SAMPLE")
    (OUT / "catalogue_SAMPLE.json").write_text(json.dumps(
        {"sample": True, "business": "Attock Wholesale Mart (fictional, SAMPLE)",
         "tables": tables, "columns": catalogue,
         "lineage": [{"source": s, "target": t, "step": st, "description": d}
                     for s, t, st, d in lineage]}, indent=2) + "\n")
    undoc = [r for r in catalogue if r["definition_status"] == "UNDOCUMENTED"]
    print(f"objects {len(tables)}, columns {len(catalogue)}, undocumented {len(undoc)}, "
          f"PII {sum(r['is_pii'] for r in catalogue)}")
    for r in undoc:
        print("  UNDOCUMENTED", f"{r['table_name']}.{r['column_name']}")


if __name__ == "__main__":
    main()
