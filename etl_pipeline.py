"""
etl_pipeline.py
---------------
Orchestrator: runs Extract → Transform → Load in sequence with timing.
Usage:  python etl/etl_pipeline.py
"""

import sys
import os
import time

# Allow imports from this folder
sys.path.insert(0, os.path.dirname(__file__))

from extract   import extract
from transform import transform
from load      import load


def run_pipeline() -> None:
    print("=" * 55)
    print("  E-COMMERCE SALES ANALYTICS — ETL PIPELINE")
    print("=" * 55)
    t0 = time.time()

    # ── EXTRACT ───────────────────────────────────────────────
    print("\n[1/3] EXTRACT")
    t1 = time.time()
    raw_df, metrics = extract()
    print(f"      Done in {time.time() - t1:.1f}s  |  {len(raw_df):,} raw rows loaded")

    # ── TRANSFORM ─────────────────────────────────────────────
    print("\n[2/3] TRANSFORM")
    t2 = time.time()
    tables = transform(raw_df, metrics["quality_score"])
    print(f"      Done in {time.time() - t2:.1f}s  |  {len(tables)} normalized tables")

    # ── LOAD ─────────────────────────────────────────────────
    print("\n[3/3] LOAD")
    t3 = time.time()
    db_loaded = load(tables)
    print(f"      Done in {time.time() - t3:.1f}s")

    # ── SUMMARY ──────────────────────────────────────────────
    total = time.time() - t0
    print("\n" + "=" * 55)
    print("  PIPELINE COMPLETE")
    print("=" * 55)
    print(f"  Total time        : {total:.1f}s")
    print(f"  Raw rows ingested : {len(raw_df):,}")
    print(f"  Clean rows        : {len(tables['fact_orders']):,} orders")
    print(f"  DB loaded         : {'✅ Yes' if db_loaded else '⚠️  No  (CSVs saved to data/processed/)'}")
    print("=" * 55)


if __name__ == "__main__":
    run_pipeline()
