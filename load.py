"""
load.py
-------
Load phase: insert normalized tables into PostgreSQL.
Falls back to CSV export (already done in transform.py) if no DB connection.
"""

import os
import sys
import pandas as pd
from dotenv import dotenv_values

# ── Config ────────────────────────────────────────────────────────────────────
ROOT_DIR      = os.path.join(os.path.dirname(__file__), "..")
PROCESSED_DIR = os.path.join(ROOT_DIR, "data", "processed")
SCHEMA_FILE   = os.path.join(ROOT_DIR, "sql", "schema.sql")

# Load .env (if present)
env = dotenv_values(os.path.join(ROOT_DIR, ".env"))

DB_HOST = env.get("DB_HOST", "localhost")
DB_PORT = env.get("DB_PORT", "5432")
DB_NAME = env.get("DB_NAME", "ecommerce_db")
DB_USER = env.get("DB_USER", "postgres")
DB_PASS = env.get("DB_PASS", "")

# Table load order respects FK dependencies
LOAD_ORDER = [
    "dim_customers",
    "dim_products",
    "dim_dates",
    "fact_orders",
    "fact_order_items",
]


def get_engine():
    """Create SQLAlchemy engine. Raises if psycopg2/sqlalchemy not installed."""
    from sqlalchemy import create_engine
    conn_str = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    engine = create_engine(conn_str, pool_pre_ping=True)
    return engine


def apply_schema(engine) -> None:
    """Execute schema.sql DDL against the connected database."""
    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        ddl = f.read()
    with engine.begin() as conn:
        conn.execute(__import__("sqlalchemy").text(ddl))
    print("   ✅  Schema applied (tables + indexes created)")


def load_tables(tables: dict[str, pd.DataFrame], engine) -> None:
    """Bulk-insert all normalized tables."""
    for name in LOAD_ORDER:
        df = tables.get(name)
        if df is None:
            print(f"   ⚠️  Table '{name}' not found in tables dict — skipping")
            continue
        df.to_sql(name, con=engine, if_exists="append", index=False, method="multi")
        print(f"   ✅  {name:<22} → {len(df):,} rows loaded")


def load(tables: dict[str, pd.DataFrame]) -> bool:
    """
    Attempt to load normalized tables into PostgreSQL.
    Returns True on success, False on connection failure.
    Processed CSVs are always available as the fallback output.
    """
    print("\n📡  Connecting to PostgreSQL …")
    print(f"   Host: {DB_HOST}:{DB_PORT}  DB: {DB_NAME}  User: {DB_USER}")

    try:
        engine = get_engine()
        # Test connection
        with engine.connect():
            pass
        print("   ✅  Connection established\n")

        print("📐  Applying schema …")
        apply_schema(engine)

        print("\n📥  Loading data …")
        load_tables(tables, engine)

        print("\n✅  All tables loaded into PostgreSQL successfully!")
        return True

    except ImportError:
        print("   ⚠️  sqlalchemy / psycopg2 not installed — skipping DB load")
        print("   📂  Processed CSVs are available in data/processed/")
        return False
    except Exception as exc:
        print(f"\n   ⚠️  PostgreSQL connection failed: {exc}")
        print("   📂  Processed CSVs are available in data/processed/")
        print("   💡  Configure .env with your DB credentials to enable DB loading.")
        return False


if __name__ == "__main__":
    # Load from processed CSVs (for standalone testing)
    tables = {}
    for name in LOAD_ORDER:
        path = os.path.join(PROCESSED_DIR, f"{name}.csv")
        if os.path.exists(path):
            tables[name] = pd.read_csv(path)
    load(tables)
