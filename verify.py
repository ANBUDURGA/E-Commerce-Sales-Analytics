"""verify.py - Run ETL and print summary (ASCII safe for Windows)."""
import sys, os
# Ensure UTF-8 output on Windows
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "etl"))

from extract   import extract, compute_quality_score
from transform import transform, _quality_score

df, metrics = extract()
tables = transform(df, metrics["quality_score"])

# Quality after on cleaned data
clean = df.dropna(subset=["order_date"])
clean = clean[clean["quantity"] > 0].drop_duplicates()
post  = _quality_score(clean)
improvement = (post - metrics["quality_score"]) / metrics["quality_score"] * 100

print("\n" + "="*48)
print("  VERIFICATION SUMMARY")
print("="*48)
print(f"  Raw rows ingested  : {len(df):,}")
print(f"  Clean orders       : {len(tables['fact_orders']):,}")
print(f"  Customers (dim)    : {len(tables['dim_customers']):,}")
print(f"  Products  (dim)    : {len(tables['dim_products']):,}")
print(f"  Order items (fact) : {len(tables['fact_order_items']):,}")
print(f"  Date dim rows      : {len(tables['dim_dates']):,}")
print(f"  Quality (before)   : {metrics['quality_score']}%")
print(f"  Quality (after)    : {post:.1f}%")
print(f"  Improvement        : +{improvement:.1f}%")
print("="*48)

# Check processed CSVs
pdir = os.path.join(os.path.dirname(__file__), "data", "processed")
csvs = os.listdir(pdir) if os.path.exists(pdir) else []
print(f"  Processed CSVs     : {csvs}")
print("="*48)
