"""
transform.py
------------
Transform phase: clean raw data, normalize into star-schema tables,
and report quality improvement percentage.
"""

import os
import re
import pandas as pd
import numpy as np

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")


# ── Quality scoring (same logic as extract.py) ───────────────────────────────
def _quality_score(df: pd.DataFrame) -> float:
    n = len(df)
    null_rate    = df.isnull().sum().sum() / (n * len(df.columns))
    dup_rate     = df.duplicated().sum() / n
    neg_qty      = (df["quantity"] < 0).sum() / n if "quantity" in df.columns else 0
    bad_dates    = 0
    if "order_date" in df.columns:
        parsed    = pd.to_datetime(df["order_date"], errors="coerce")
        bad_dates = parsed.isna().sum() / n
    return (1 - (0.4 * null_rate + 0.3 * dup_rate +
                 0.2 * bad_dates + 0.1 * neg_qty)) * 100


# ── Main transform ────────────────────────────────────────────────────────────
def transform(raw_df: pd.DataFrame, pre_score: float) -> dict[str, pd.DataFrame]:
    """
    Clean and normalize raw dataframe.
    Returns a dict of {table_name: dataframe} ready for loading.
    """
    print("🔄  Starting transform phase …")
    df = raw_df.copy()

    # ── 1. Remove exact duplicates ────────────────────────────────────────────
    before_dedup = len(df)
    df = df.drop_duplicates()
    print(f"   Dropped {before_dedup - len(df):,} duplicate rows")

    # ── 2. Standardise casing ─────────────────────────────────────────────────
    for col in ["category", "status", "region", "segment", "payment_method"]:
        if col in df.columns:
            df[col] = df[col].str.strip().str.title()

    # ── 3. Parse & validate dates ─────────────────────────────────────────────
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df["ship_date"]  = pd.to_datetime(df["ship_date"],  errors="coerce")

    # Drop rows with unrecoverable order_date
    bad_date_count = df["order_date"].isna().sum()
    df = df.dropna(subset=["order_date"])
    print(f"   Dropped {bad_date_count:,} rows with invalid order_date")

    # Fix ship_date: if missing, use order_date + 3 days
    df["ship_date"] = df["ship_date"].fillna(df["order_date"] + pd.Timedelta(days=3))

    # ── 4. Fix negative quantities ────────────────────────────────────────────
    neg_qty_count = (df["quantity"] < 0).sum()
    df = df[df["quantity"] > 0]
    print(f"   Removed {neg_qty_count:,} rows with negative quantity")

    # ── 5. Fill missing values ────────────────────────────────────────────────
    df["discount"]       = df["discount"].fillna(0.0).clip(0, 1)
    df["region"]         = df["region"].fillna("Unknown")
    df["payment_method"] = df["payment_method"].fillna("Unknown")
    df["email"]          = df["email"].fillna("")
    df["customer_name"]  = df["customer_name"].fillna("Anonymous")

    # ── 6. Derived columns ────────────────────────────────────────────────────
    df["revenue"]      = (df["unit_price"] * df["quantity"] * (1 - df["discount"])).round(2)
    df["discount_pct"] = (df["discount"] * 100).round(1)

    # ── 7. Post-clean quality score ───────────────────────────────────────────
    post_score = _quality_score(df)
    improvement = ((post_score - pre_score) / pre_score) * 100
    print(f"\n── Quality Improvement ────────────────────")
    print(f"   Before : {pre_score:.1f}%")
    print(f"   After  : {post_score:.1f}%")
    print(f"   Δ      : +{improvement:.1f}% improvement")
    print(f"   Clean rows remaining: {len(df):,}")
    print(f"───────────────────────────────────────────\n")

    # ── 8. Normalize into star-schema tables ──────────────────────────────────
    print("🔀  Normalizing into star-schema tables …")
    tables = _normalize(df)

    # ── 9. Save processed CSVs ────────────────────────────────────────────────
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    for name, tbl in tables.items():
        path = os.path.join(PROCESSED_DIR, f"{name}.csv")
        tbl.to_csv(path, index=False)
        print(f"   ✅  {name:<22} → {len(tbl):>6,} rows  → {path}")

    return tables


def _normalize(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split cleaned flat data into 5 normalized tables."""

    # ── dim_customers ─────────────────────────────────────────────────────────
    dim_customers = (
        df[["customer_id", "customer_name", "email", "region", "segment"]]
        .drop_duplicates(subset=["customer_id"])
        .reset_index(drop=True)
    )

    # ── dim_products ──────────────────────────────────────────────────────────
    dim_products = (
        df[["product_id", "product_name", "category", "unit_price"]]
        .drop_duplicates(subset=["product_id"])
        .reset_index(drop=True)
    )

    # ── dim_dates ─────────────────────────────────────────────────────────────
    all_dates = pd.Series(
        pd.concat([df["order_date"], df["ship_date"]]).unique()
    ).dropna().sort_values().reset_index(drop=True)
    all_dates = pd.to_datetime(all_dates)

    day_names   = ["Monday", "Tuesday", "Wednesday", "Thursday",
                   "Friday", "Saturday", "Sunday"]
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]

    dim_dates = pd.DataFrame({
        "date_key":    all_dates.dt.date,
        "year":        all_dates.dt.year,
        "quarter":     all_dates.dt.quarter,
        "month":       all_dates.dt.month,
        "month_name":  all_dates.dt.month.apply(lambda m: month_names[m - 1]),
        "week":        all_dates.dt.isocalendar().week.astype(int),
        "day_of_week": all_dates.dt.dayofweek,
        "day_name":    all_dates.dt.dayofweek.apply(lambda d: day_names[d]),
        "is_weekend":  all_dates.dt.dayofweek >= 5,
    }).drop_duplicates(subset=["date_key"]).reset_index(drop=True)

    # ── fact_orders ───────────────────────────────────────────────────────────
    order_agg = (
        df.groupby("order_id")
        .agg(
            customer_id    = ("customer_id", "first"),
            order_date_key = ("order_date", lambda x: x.iloc[0].date()),
            ship_date_key  = ("ship_date",  lambda x: x.iloc[0].date()),
            status         = ("status", "first"),
            payment_method = ("payment_method", "first"),
            total_revenue  = ("revenue", "sum"),
            total_items    = ("quantity", "sum"),
        )
        .reset_index()
    )
    fact_orders = order_agg

    # ── fact_order_items ──────────────────────────────────────────────────────
    fact_order_items = df[[
        "order_id", "product_id", "quantity", "unit_price", "discount", "revenue"
    ]].reset_index(drop=True)
    fact_order_items.index.name = "item_id"
    fact_order_items = fact_order_items.reset_index()
    fact_order_items["item_id"] = fact_order_items["item_id"] + 1  # 1-indexed

    return {
        "dim_customers":   dim_customers,
        "dim_products":    dim_products,
        "dim_dates":       dim_dates,
        "fact_orders":     fact_orders,
        "fact_order_items": fact_order_items,
    }


if __name__ == "__main__":
    from extract import extract
    df, metrics = extract()
    transform(df, metrics["quality_score"])
