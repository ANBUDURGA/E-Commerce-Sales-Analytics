"""
extract.py
----------
Extract phase: load raw CSV data and profile its quality.
"""

import os
import pandas as pd

RAW_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "ecommerce_raw.csv")


def compute_quality_score(df: pd.DataFrame) -> dict:
    """Return a dict of quality metrics for a raw dataframe."""
    n = len(df)
    null_rate     = df.isnull().sum().sum() / (n * len(df.columns))
    dup_rate      = df.duplicated().sum() / n
    neg_qty_rate  = (df["quantity"] < 0).sum() / n if "quantity" in df.columns else 0
    bad_date_rate = 0
    if "order_date" in df.columns:
        parsed = pd.to_datetime(df["order_date"], errors="coerce")
        bad_date_rate = parsed.isna().sum() / n

    # Weighted quality score (higher = better)
    score = 1 - (0.4 * null_rate + 0.3 * dup_rate +
                 0.2 * bad_date_rate + 0.1 * neg_qty_rate)
    return {
        "total_rows":      n,
        "null_rate":       round(null_rate * 100, 2),
        "duplicate_rate":  round(dup_rate * 100, 2),
        "bad_date_rate":   round(bad_date_rate * 100, 2),
        "neg_qty_rate":    round(neg_qty_rate * 100, 2),
        "quality_score":   round(score * 100, 2),
    }


def extract(filepath: str = RAW_FILE) -> tuple[pd.DataFrame, dict]:
    """Load raw CSV and return (dataframe, quality_metrics)."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Raw data not found at {filepath}.\n"
            "Run  python etl/generate_data.py  first."
        )

    print(f"📂  Extracting raw data from: {filepath}")
    df = pd.read_csv(filepath, low_memory=False)

    metrics = compute_quality_score(df)

    print(f"\n── Raw Data Profile ───────────────────────")
    print(f"   Rows          : {metrics['total_rows']:,}")
    print(f"   Null rate     : {metrics['null_rate']}%")
    print(f"   Duplicate rate: {metrics['duplicate_rate']}%")
    print(f"   Bad dates     : {metrics['bad_date_rate']}%")
    print(f"   Neg qty rows  : {metrics['neg_qty_rate']}%")
    print(f"   Quality score : {metrics['quality_score']}%")
    print(f"───────────────────────────────────────────\n")

    return df, metrics


if __name__ == "__main__":
    df, m = extract()
    print(df.head())
