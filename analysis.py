"""
analysis.py
-----------
Generates 7 publication-quality analytical charts from processed data.
Charts are saved as PNGs to outputs/charts/.

Run:  python analysis/analysis.py
"""

import os
import sys
import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.gridspec import GridSpec
import matplotlib.patches as mpatches

ROOT_DIR    = os.path.join(os.path.dirname(__file__), "..")
DATA_DIR    = os.path.join(ROOT_DIR, "data", "processed")
OUT_DIR     = os.path.join(ROOT_DIR, "outputs", "charts")

# ── Design System ─────────────────────────────────────────────────────────────
PALETTE = {
    "bg":       "#0f1117",
    "surface":  "#1a1d27",
    "border":   "#2e3147",
    "accent1":  "#6c63ff",
    "accent2":  "#00d9c5",
    "accent3":  "#ff6b6b",
    "accent4":  "#ffd166",
    "accent5":  "#06d6a0",
    "text":     "#e8e8f0",
    "subtext":  "#8888aa",
}
CAT_COLORS = [PALETTE["accent1"], PALETTE["accent2"], PALETTE["accent3"],
              PALETTE["accent4"], PALETTE["accent5"], "#a78bfa", "#f9a8d4"]

plt.rcParams.update({
    "figure.facecolor":  PALETTE["bg"],
    "axes.facecolor":    PALETTE["surface"],
    "axes.edgecolor":    PALETTE["border"],
    "axes.labelcolor":   PALETTE["text"],
    "axes.titlecolor":   PALETTE["text"],
    "xtick.color":       PALETTE["subtext"],
    "ytick.color":       PALETTE["subtext"],
    "grid.color":        PALETTE["border"],
    "grid.alpha":        0.6,
    "text.color":        PALETTE["text"],
    "font.family":       "DejaVu Sans",
    "axes.spines.top":   False,
    "axes.spines.right": False,
})


def _savefig(fig: plt.Figure, name: str) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=PALETTE["bg"])
    plt.close(fig)
    print(f"   ✅  Saved → {path}")
    return path


def _fmt_currency(x, _):
    if x >= 1_000_000:
        return f"${x/1_000_000:.1f}M"
    if x >= 1_000:
        return f"${x/1_000:.0f}K"
    return f"${x:.0f}"


# ── Load data ─────────────────────────────────────────────────────────────────
def _load() -> tuple:
    orders    = pd.read_csv(os.path.join(DATA_DIR, "fact_orders.csv"))
    items     = pd.read_csv(os.path.join(DATA_DIR, "fact_order_items.csv"))
    customers = pd.read_csv(os.path.join(DATA_DIR, "dim_customers.csv"))
    products  = pd.read_csv(os.path.join(DATA_DIR, "dim_products.csv"))
    dates     = pd.read_csv(os.path.join(DATA_DIR, "dim_dates.csv"))

    orders["order_date_key"] = pd.to_datetime(orders["order_date_key"])
    orders["ship_date_key"]  = pd.to_datetime(orders["ship_date_key"])

    # Active orders only
    active = orders[~orders["status"].isin(["Cancelled", "Returned"])].copy()
    return orders, active, items, customers, products, dates


# ── Chart 1: Monthly Revenue Trend ────────────────────────────────────────────
def chart_monthly_revenue(active: pd.DataFrame) -> None:
    monthly = (
        active.set_index("order_date_key")["total_revenue"]
        .resample("ME").sum()
        .reset_index()
    )
    monthly.columns = ["month", "revenue"]
    monthly["rolling3"] = monthly["revenue"].rolling(3).mean()

    fig, ax = plt.subplots(figsize=(12, 5))
    fig.patch.set_facecolor(PALETTE["bg"])

    ax.fill_between(monthly["month"], monthly["revenue"],
                    alpha=0.25, color=PALETTE["accent1"])
    ax.plot(monthly["month"], monthly["revenue"],
            color=PALETTE["accent1"], lw=1.5, label="Monthly Revenue", zorder=3)
    ax.plot(monthly["month"], monthly["rolling3"],
            color=PALETTE["accent2"], lw=2.5, linestyle="--",
            label="3-Month Rolling Avg", zorder=4)

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_currency))
    ax.set_title("Monthly Revenue Trend (2022–2024)", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue")
    ax.legend(facecolor=PALETTE["surface"], edgecolor=PALETTE["border"])
    ax.grid(axis="y", ls="--")
    _savefig(fig, "01_monthly_revenue_trend.png")


# ── Chart 2: Top 10 Products by Revenue ──────────────────────────────────────
def chart_top_products(items: pd.DataFrame, products: pd.DataFrame) -> None:
    merged = items.merge(products, on="product_id")
    top10 = (
        merged.groupby("product_name")["revenue"].sum()
        .nlargest(10).reset_index()
        .sort_values("revenue")
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top10["product_name"], top10["revenue"],
                   color=CAT_COLORS[:len(top10)], edgecolor="none", height=0.65)

    for bar in bars:
        w = bar.get_width()
        ax.text(w * 1.01, bar.get_y() + bar.get_height() / 2,
                f"${w/1000:.1f}K", va="center", fontsize=9, color=PALETTE["subtext"])

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_fmt_currency))
    ax.set_title("Top 10 Products by Revenue", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Total Revenue")
    ax.grid(axis="x", ls="--")
    _savefig(fig, "02_top10_products.png")


# ── Chart 3: Sales by Category (Donut) ───────────────────────────────────────
def chart_category_donut(items: pd.DataFrame, products: pd.DataFrame) -> None:
    merged = items.merge(products, on="product_id")
    by_cat = merged.groupby("category")["revenue"].sum().sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(8, 8))
    wedges, texts, autotexts = ax.pie(
        by_cat.values,
        labels=by_cat.index,
        autopct="%1.1f%%",
        colors=CAT_COLORS[:len(by_cat)],
        startangle=140,
        pctdistance=0.78,
        wedgeprops={"width": 0.55, "edgecolor": PALETTE["bg"], "linewidth": 2},
    )
    for t in texts:
        t.set_color(PALETTE["text"])
        t.set_fontsize(11)
    for at in autotexts:
        at.set_color(PALETTE["bg"])
        at.set_fontsize(9)
        at.set_fontweight("bold")

    centre = plt.Circle((0, 0), 0.45, color=PALETTE["surface"])
    ax.add_patch(centre)
    ax.text(0, 0, f"${by_cat.sum()/1e6:.1f}M\nTotal", ha="center", va="center",
            fontsize=14, fontweight="bold", color=PALETTE["text"])

    ax.set_title("Revenue by Category", fontsize=16, fontweight="bold", pad=15)
    _savefig(fig, "03_sales_by_category.png")


# ── Chart 4: Revenue by Region ────────────────────────────────────────────────
def chart_regional_revenue(active: pd.DataFrame, customers: pd.DataFrame) -> None:
    merged = active.merge(customers[["customer_id", "region"]], on="customer_id")
    by_region = (
        merged.groupby("region")
        .agg(revenue=("total_revenue", "sum"), orders=("order_id", "count"))
        .sort_values("revenue", ascending=False)
        .reset_index()
    )

    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax2 = ax1.twinx()

    bars = ax1.bar(by_region["region"], by_region["revenue"],
                   color=PALETTE["accent1"], alpha=0.85, width=0.55, label="Revenue")
    ax2.plot(by_region["region"], by_region["orders"],
             color=PALETTE["accent2"], marker="o", lw=2.5, label="Orders")

    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_currency))
    ax1.set_ylabel("Total Revenue", color=PALETTE["accent1"])
    ax2.set_ylabel("No. of Orders", color=PALETTE["accent2"])
    ax2.tick_params(colors=PALETTE["accent2"])
    ax1.set_title("Revenue & Order Volume by Region", fontsize=16, fontweight="bold", pad=15)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
               facecolor=PALETTE["surface"], edgecolor=PALETTE["border"], loc="upper right")
    ax1.grid(axis="y", ls="--")
    _savefig(fig, "04_revenue_by_region.png")


# ── Chart 5: Customer Segment Over Time ──────────────────────────────────────
def chart_customer_segments(active: pd.DataFrame, customers: pd.DataFrame) -> None:
    merged = active.merge(customers[["customer_id", "segment"]], on="customer_id")
    merged["quarter"] = merged["order_date_key"].dt.to_period("Q")
    seg_trend = (
        merged.groupby(["quarter", "segment"])["total_revenue"].sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    seg_trend["quarter"] = seg_trend["quarter"].astype(str)

    fig, ax = plt.subplots(figsize=(12, 5))
    segments = [c for c in seg_trend.columns if c != "quarter"]
    bottom = np.zeros(len(seg_trend))
    for seg, color in zip(segments, CAT_COLORS):
        ax.bar(seg_trend["quarter"], seg_trend[seg], bottom=bottom,
               label=seg, color=color, alpha=0.88, width=0.6)
        bottom += seg_trend[seg].values

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_currency))
    ax.set_title("Revenue by Customer Segment (Quarterly)", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Quarter")
    ax.set_ylabel("Revenue")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(facecolor=PALETTE["surface"], edgecolor=PALETTE["border"])
    ax.grid(axis="y", ls="--")
    _savefig(fig, "05_customer_segment_analysis.png")


# ── Chart 6: Order Status Distribution ───────────────────────────────────────
def chart_order_status(orders: pd.DataFrame) -> None:
    by_status = orders["status"].value_counts().reset_index()
    by_status.columns = ["status", "count"]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(by_status["status"], by_status["count"],
                  color=CAT_COLORS[:len(by_status)], width=0.55)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 20, f"{h:,}",
                ha="center", va="bottom", fontsize=11, fontweight="bold",
                color=PALETTE["text"])

    ax.set_title("Order Status Distribution", fontsize=16, fontweight="bold", pad=15)
    ax.set_ylabel("No. of Orders")
    ax.grid(axis="y", ls="--")
    _savefig(fig, "06_order_status_distribution.png")


# ── Chart 7: Average Order Value Over Time ────────────────────────────────────
def chart_aov(active: pd.DataFrame) -> None:
    monthly = (
        active.set_index("order_date_key")["total_revenue"]
        .resample("ME")
        .agg(["sum", "count"])
        .reset_index()
    )
    monthly.columns = ["month", "revenue", "orders"]
    monthly["aov"] = monthly["revenue"] / monthly["orders"]
    monthly["rolling_aov"] = monthly["aov"].rolling(3).mean()

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(monthly["month"], monthly["aov"],
                    alpha=0.15, color=PALETTE["accent4"])
    ax.plot(monthly["month"], monthly["aov"],
            color=PALETTE["accent4"], lw=1.5, alpha=0.7, label="Monthly AOV")
    ax.plot(monthly["month"], monthly["rolling_aov"],
            color=PALETTE["accent3"], lw=2.5, label="3-Month Rolling AOV")

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}"))
    ax.set_title("Average Order Value Over Time", fontsize=16, fontweight="bold", pad=15)
    ax.set_xlabel("Month")
    ax.set_ylabel("AOV ($)")
    ax.legend(facecolor=PALETTE["surface"], edgecolor=PALETTE["border"])
    ax.grid(axis="y", ls="--")
    _savefig(fig, "07_average_order_value.png")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("📊  E-Commerce Sales Analytics — Generating Charts")
    print("=" * 52)

    if not os.path.exists(os.path.join(DATA_DIR, "fact_orders.csv")):
        print("❌  Processed data not found!")
        print("   Run  python etl/etl_pipeline.py  first.")
        sys.exit(1)

    orders, active, items, customers, products, dates = _load()
    print(f"   Loaded {len(orders):,} orders  |  {len(items):,} line items\n")

    print("🎨  Rendering charts …")
    chart_monthly_revenue(active)
    chart_top_products(items, products)
    chart_category_donut(items, products)
    chart_regional_revenue(active, customers)
    chart_customer_segments(active, customers)
    chart_order_status(orders)
    chart_aov(active)

    print(f"\n✅  All 7 charts saved to: {OUT_DIR}")


if __name__ == "__main__":
    main()
