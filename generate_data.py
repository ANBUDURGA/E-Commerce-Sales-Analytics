"""
generate_data.py
----------------
Generates 8,000+ synthetic e-commerce sales records with intentional
data quality issues (missing values, duplicates, inconsistent casing,
bad dates) to demonstrate ETL cleaning effectiveness.
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ── Reproducibility ──────────────────────────────────────────────────────────
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

# ── Constants ─────────────────────────────────────────────────────────────────
NUM_RECORDS   = 8500
NUM_CUSTOMERS = 1200
NUM_PRODUCTS  = 180
OUTPUT_DIR    = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE   = os.path.join(OUTPUT_DIR, "ecommerce_raw.csv")

REGIONS = ["North", "South", "East", "West", "Central"]
CATEGORIES = {
    "Electronics":    ["Laptop", "Smartphone", "Tablet", "Headphones", "Smartwatch",
                       "Camera", "Speaker", "Monitor", "Keyboard", "Mouse"],
    "Clothing":       ["T-Shirt", "Jeans", "Jacket", "Dress", "Sweater",
                       "Shorts", "Shoes", "Socks", "Hat", "Scarf"],
    "Home & Kitchen": ["Blender", "Coffee Maker", "Air Fryer", "Toaster",
                       "Vacuum Cleaner", "Cookware Set", "Knife Set", "Mattress",
                       "Pillow", "Curtains"],
    "Books":          ["Fiction Novel", "Science Textbook", "Biography",
                       "Self-Help Book", "Children's Book", "Cookbook",
                       "Travel Guide", "History Book", "Art Book", "Comics"],
    "Sports":         ["Yoga Mat", "Dumbbells", "Running Shoes", "Cycling Helmet",
                       "Tennis Racket", "Football", "Basketball", "Swim Goggles",
                       "Protein Powder", "Water Bottle"],
    "Beauty":         ["Face Cream", "Shampoo", "Lipstick", "Foundation",
                       "Perfume", "Sunscreen", "Hair Dryer", "Nail Polish",
                       "Eye Shadow", "Moisturiser"],
}
STATUSES = ["Delivered", "Shipped", "Processing", "Cancelled", "Returned"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "UPI", "Bank Transfer", "Cash on Delivery"]

# ── Helpers ───────────────────────────────────────────────────────────────────
def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days),
                             hours=random.randint(0, 23),
                             minutes=random.randint(0, 59))


def build_product_catalog() -> pd.DataFrame:
    products = []
    pid = 1
    for cat, items in CATEGORIES.items():
        for item in items:
            base_price = {
                "Electronics": random.uniform(50, 2000),
                "Clothing": random.uniform(15, 200),
                "Home & Kitchen": random.uniform(20, 500),
                "Books": random.uniform(8, 60),
                "Sports": random.uniform(10, 300),
                "Beauty": random.uniform(10, 150),
            }[cat]
            products.append({
                "product_id":   f"P{pid:04d}",
                "product_name": item,
                "category":     cat,
                "unit_price":   round(base_price, 2),
            })
            pid += 1
    return pd.DataFrame(products)


def build_customer_pool() -> pd.DataFrame:
    first_names = [
        "Arun", "Priya", "Rahul", "Sneha", "Vikram", "Divya", "Karthik", "Meena",
        "Suresh", "Lakshmi", "Ajay", "Pooja", "Ravi", "Anita", "Deepak", "Kavitha",
        "Sachin", "Geeta", "Mohan", "Shweta", "James", "Emily", "Michael", "Sarah",
        "David", "Emma", "John", "Olivia", "Robert", "Sophia"
    ]
    last_names = [
        "Kumar", "Sharma", "Patel", "Reddy", "Singh", "Nair", "Gupta", "Iyer",
        "Rao", "Verma", "Das", "Joshi", "Mishra", "Shah", "Mehta", "Pillai",
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Davis", "Wilson", "Taylor"
    ]
    domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"]
    customers = []
    for cid in range(1, NUM_CUSTOMERS + 1):
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        customers.append({
            "customer_id":   f"C{cid:05d}",
            "customer_name": f"{fn} {ln}",
            "email":         f"{fn.lower()}.{ln.lower()}{cid}@{random.choice(domains)}",
            "region":        random.choice(REGIONS),
            "segment":       random.choice(["New", "Returning", "VIP"]),
        })
    return pd.DataFrame(customers)


def inject_quality_issues(df: pd.DataFrame) -> pd.DataFrame:
    """Inject realistic data quality problems (~15–18% noise)."""
    n = len(df)
    rng = np.random.default_rng(SEED)

    # Missing values
    for col, rate in [("customer_name", 0.04), ("email", 0.07),
                      ("region", 0.05), ("discount", 0.06),
                      ("ship_date", 0.08), ("payment_method", 0.04)]:
        idx = rng.choice(n, size=int(n * rate), replace=False)
        df.loc[idx, col] = np.nan

    # Inconsistent casing on category & region
    for col in ["category", "status"]:
        idx = rng.choice(n, size=int(n * 0.12), replace=False)
        df.loc[idx, col] = df.loc[idx, col].str.upper()

    # Duplicate rows (~2%)
    dup_idx = rng.choice(n, size=int(n * 0.02), replace=False)
    dups = df.iloc[dup_idx].copy()
    df = pd.concat([df, dups], ignore_index=True)

    # Corrupt some dates (string typos)
    bad_idx = rng.choice(len(df), size=int(len(df) * 0.015), replace=False)
    df.loc[bad_idx, "order_date"] = "0000-00-00"

    # Negative quantities (data entry errors)
    neg_idx = rng.choice(len(df), size=int(len(df) * 0.01), replace=False)
    df.loc[neg_idx, "quantity"] = -1

    return df


def generate() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("🔧  Building product catalog and customer pool …")
    products  = build_product_catalog()
    customers = build_customer_pool()

    start_date = datetime(2022, 1, 1)
    end_date   = datetime(2024, 12, 31)

    print(f"📦  Generating {NUM_RECORDS} sales records …")
    rows = []
    for i in range(NUM_RECORDS):
        cust    = customers.sample(1).iloc[0]
        prod    = products.sample(1).iloc[0]
        qty     = random.randint(1, 10)
        disc    = round(random.choice([0, 0, 0, 0.05, 0.10, 0.15, 0.20, 0.25]), 2)
        o_date  = random_date(start_date, end_date)
        s_date  = o_date + timedelta(days=random.randint(1, 14))
        status  = random.choices(
            STATUSES, weights=[0.60, 0.15, 0.10, 0.10, 0.05]
        )[0]

        rows.append({
            "order_id":       f"ORD{i+1:06d}",
            "customer_id":    cust["customer_id"],
            "customer_name":  cust["customer_name"],
            "email":          cust["email"],
            "region":         cust["region"],
            "segment":        cust["segment"],
            "product_id":     prod["product_id"],
            "product_name":   prod["product_name"],
            "category":       prod["category"],
            "unit_price":     prod["unit_price"],
            "quantity":       qty,
            "discount":       disc,
            "order_date":     o_date.strftime("%Y-%m-%d"),
            "ship_date":      s_date.strftime("%Y-%m-%d"),
            "status":         status,
            "payment_method": random.choice(PAYMENT_METHODS),
        })

    df = pd.DataFrame(rows)

    print("💉  Injecting data quality issues …")
    df = inject_quality_issues(df)

    df.to_csv(OUTPUT_FILE, index=False)
    print(f"\n✅  Raw data saved → {OUTPUT_FILE}")
    print(f"   Total rows  : {len(df):,}")
    print(f"   Columns     : {list(df.columns)}")
    print(f"   Null counts :")
    print(df.isnull().sum().to_string())


if __name__ == "__main__":
    generate()
