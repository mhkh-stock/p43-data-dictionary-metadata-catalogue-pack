#!/usr/bin/env python3
"""Generate SAMPLE source files for Attock Wholesale Mart (fictional).

Seed 43. Writes customers/products/stores/suppliers/sales CSVs plus a
manifest. NOT run on a real client file. All names, phones and emails
are invented sample values (example.invalid / 0300-0000xxx pattern).
"""
import csv, json, random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
rng = random.Random(43)
START, DAYS = date(2026, 9, 1), 90  # 2026-09-01 .. 2026-11-29

CITIES = ["Attock", "Kamra", "Hazro", "Fateh Jang", "Pindigheb", "Jand"]
SEGMENTS = ["Retailer", "Hotel/Restaurant", "Institution", "Walk-in Wholesale"]
FIRST = ["Ahmed", "Bilal", "Usman", "Hassan", "Ali", "Imran", "Shahid", "Tariq",
         "Naveed", "Waqas", "Asif", "Khalid", "Rashid", "Sajid", "Faisal", "Arshad"]
LAST = ["Khan", "Malik", "Ahmed", "Hussain", "Iqbal", "Mahmood", "Shah", "Akhtar"]
PRODUCTS = [
    ("SKU-001", "Basmati Rice 25kg", "Staples", "SampleBrand A", 8200, 9200),
    ("SKU-002", "Wheat Flour 20kg", "Staples", "SampleBrand A", 3100, 3600),
    ("SKU-003", "Sugar 50kg", "Staples", "SampleBrand B", 6400, 7100),
    ("SKU-004", "Cooking Oil 16L", "Staples", "SampleBrand C", 8800, 9900),
    ("SKU-005", "Black Tea 5kg", "Beverages", "SampleBrand D", 5400, 6400),
    ("SKU-006", "Soft Drink Crate 24x250ml", "Beverages", "SampleBrand E", 1450, 1750),
    ("SKU-007", "Mineral Water 12x1.5L", "Beverages", "SampleBrand E", 620, 780),
    ("SKU-008", "Laundry Detergent 10kg", "Household", "SampleBrand F", 3900, 4700),
    ("SKU-009", "Dishwash Liquid 5L", "Household", "SampleBrand F", 1150, 1450),
    ("SKU-010", "Toilet Tissue 48 rolls", "Household", "SampleBrand G", 2100, 2600),
    ("SKU-011", "Shampoo 12x340ml", "Personal Care", "SampleBrand H", 3600, 4400),
    ("SKU-012", "Soap Bars 72 pack", "Personal Care", "SampleBrand H", 2900, 3500),
    ("SKU-013", "Toothpaste 24x100g", "Personal Care", "SampleBrand I", 2400, 3000),
    ("SKU-014", "Red Lentils 25kg", "Staples", "SampleBrand B", 6800, 7700),
    ("SKU-015", "Chickpeas 25kg", "Staples", "SampleBrand B", 7200, 8100),
    ("SKU-016", "Biscuits Carton 48 packs", "Snacks", "SampleBrand J", 1950, 2400),
    ("SKU-017", "Potato Chips Carton 60 packs", "Snacks", "SampleBrand J", 2250, 2800),
    ("SKU-018", "Milk Powder 10kg", "Beverages", "SampleBrand D", 7600, 8700),
    ("SKU-019", "Salt 25kg", "Staples", "SampleBrand A", 780, 980),
    ("SKU-020", "Spice Mix 5kg", "Staples", "SampleBrand C", 3300, 4100),
    ("SKU-021", "Floor Cleaner 5L", "Household", "SampleBrand G", 980, 1250),
    ("SKU-022", "Hand Wash 12x250ml", "Personal Care", "SampleBrand I", 1750, 2200),
    ("SKU-023", "Instant Noodles Carton 40", "Snacks", "SampleBrand J", 1600, 2000),
    ("SKU-024", "Coffee 2kg", "Beverages", "SampleBrand D", 4800, 5900),
]
STORES = [
    ("ATK-01", "Attock Main Store (SAMPLE)", "Attock", "North", "Sample Manager One", "2019-03-15"),
    ("ATK-02", "Kamra Store (SAMPLE)", "Kamra", "North", "Sample Manager Two", "2021-07-01"),
    ("ATK-03", "Fateh Jang Store (SAMPLE)", "Fateh Jang", "South", "Sample Manager Three", "2023-01-20"),
]
SUPPLIERS = [
    (f"Sample Supplier {i:02d}", f"supplier{i:02d}@example.invalid",
     CITIES[i % len(CITIES)], 2 + (i % 6)) for i in range(1, 9)
]


def write_csv(name, header, rows):
    with open(RAW / name, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print(f"wrote data/raw/{name}: {len(rows)} rows")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    customers = []
    for i in range(1, 41):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)} (SAMPLE)"
        customers.append([f"CUST-{i:03d}", name, f"0300-0000{i:03d}",
                          f"customer{i:03d}@example.invalid", rng.choice(CITIES),
                          rng.choice(SEGMENTS), rng.choice([50000, 100000, 200000, 350000]),
                          1 if i % 13 else 0, f"LG-{1000+i}"])
    write_csv("customers_SAMPLE.csv",
              ["customer_id", "customer_name", "customer_phone", "customer_email",
               "city", "segment", "credit_limit_pkr", "is_active", "legacy_code_x"], customers)
    write_csv("products_SAMPLE.csv",
              ["sku", "product_name", "category", "brand", "unit_cost_pkr",
               "unit_price_pkr", "reorder_level", "old_barcode_ref"],
              [[*p, rng.choice([10, 20, 30, 50]), f"BC-{7000+i}"]
               for i, p in enumerate(PRODUCTS, 1)])
    write_csv("stores_SAMPLE.csv",
              ["store_code", "store_name", "city", "region", "manager_name", "opened_date"], STORES)
    write_csv("suppliers_SAMPLE.csv",
              ["supplier_name", "contact_email", "city", "lead_time_days"], SUPPLIERS)

    sales, inv = [], 5001
    price = {p[0]: p[5] for p in PRODUCTS}; cost = {p[0]: p[4] for p in PRODUCTS}
    for d in range(DAYS):
        day = START + timedelta(days=d)
        n = rng.randint(7, 12) if day.weekday() < 5 else rng.randint(4, 8)
        for _ in range(n):
            sku = rng.choice(PRODUCTS)[0]
            qty = rng.randint(1, 12)
            unit = price[sku]
            discount = round(unit * qty * rng.choice([0, 0, 0.02, 0.03, 0.05]))
            revenue = unit * qty - discount
            sales.append([day.isoformat(), f"INV-{inv}", rng.choice(customers)[0], sku,
                          rng.choice(STORES)[0], qty, unit, discount, revenue,
                          cost[sku] * qty, rng.choice(["Cash", "Bank Transfer", "Credit", "Card"]),
                          rng.choice([0, 0, 0, 1])])
            inv += 1
    write_csv("sales_SAMPLE.csv",
              ["sale_date", "invoice_no", "customer_id", "sku", "store_code", "quantity",
               "unit_price_pkr", "discount_pkr", "revenue_pkr", "cost_pkr",
               "payment_method", "tmp_flag_7"], sales)
    manifest = {
        "sample": True, "business": "Attock Wholesale Mart (fictional, SAMPLE)",
        "seed": 43, "period": [START.isoformat(), (START + timedelta(days=DAYS - 1)).isoformat()],
        "customers": len(customers), "products": len(PRODUCTS), "stores": len(STORES),
        "suppliers": len(SUPPLIERS), "sales_lines": len(sales),
        "planted_undocumented_columns": [
            "dim_customer.legacy_code_x", "dim_product.old_barcode_ref", "fact_sales.tmp_flag_7"],
        "note": "Demo data only. No real business, person, phone or email. "
                "The 3 planted undocumented columns exist so the catalogue's "
                "orphan detection can be proven, not hidden.",
    }
    (RAW / "data_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("wrote data/raw/data_manifest.json")


if __name__ == "__main__":
    main()
