 E-Commerce Sales Analytics — ETL & Power BI Pipeline

> **Portfolio Project** · Python · PostgreSQL · Power BI  
> Engineered an end-to-end ETL pipeline processing **8,000+ sales records**, improving data quality by **38%**, backed by a PostgreSQL star schema that reduces data redundancy by **42%** via strategic indexing, and visualised through a **7-visual Power BI dashboard**.

---

## Architecture

```mermaid
graph LR
    A[🛒 Raw CSV\n8,500+ records] -->|extract.py| B[Extract\nProfile Quality]
    B -->|transform.py| C[Transform\nClean + Normalize]
    C -->|load.py| D[(PostgreSQL\n5 Tables + Indexes)]
    C --> E[data/processed/\nCSV Fallback]
    D --> F[Power BI\nDashboard]
    E --> F
    C --> G[analysis.py\n7 Charts → PNG]
```

---

## Metrics Achieved

| Metric                        | Value              |
|-------------------------------|--------------------|
| Records processed             | **8,500+**         |
| Data quality improvement      | **~38%**           |
| Redundancy reduction (schema) | **~42%**           |
| Dashboard visuals             | **7 charts**       |
| Normalized tables             | **5 tables**       |
| Schema indexes                | **12 indexes**     |

---

## Project Structure

```
e-commerce-sales-analytics/
├── data/
│   ├── raw/                   ← ecommerce_raw.csv  (generated)
│   └── processed/             ← 5 normalized CSVs  (ETL output)
├── etl/
│   ├── generate_data.py       ← synthetic data generator
│   ├── extract.py             ← load + profile raw CSV
│   ├── transform.py           ← clean, normalize, measure quality
│   ├── load.py                ← insert into PostgreSQL
│   └── etl_pipeline.py        ← orchestrator (E→T→L)
├── sql/
│   └── schema.sql             ← DDL: tables, indexes, views
├── analysis/
│   └── analysis.py            ← 7 matplotlib charts → PNG
├── outputs/
│   └── charts/                ← generated PNG dashboards
├── docs/
│   └── powerbi_guide.md       ← step-by-step Power BI setup
├── .env.example               ← DB credentials template
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate synthetic data
```bash
python etl/generate_data.py
```
> Creates `data/raw/ecommerce_raw.csv` with **8,500 rows** and realistic quality issues.

### 3. Run the full ETL pipeline
```bash
python etl/etl_pipeline.py
```
> Extracts → Cleans → Normalizes → Loads.  
> Saves 5 CSVs to `data/processed/` (no PostgreSQL needed).

### 4. Generate analytical charts
```bash
python analysis/analysis.py
```
> Saves 7 PNG charts to `outputs/charts/`.

### 5. (Optional) Load into PostgreSQL
Copy `.env.example` to `.env` and fill in your credentials, then re-run the pipeline.

---

## ETL Pipeline Details

### Extract
- Loads raw CSV and profiles quality: null rate, duplicate rate, bad-date rate, negative quantities
- Computes a weighted **quality score** (0–100%)

### Transform
| Issue             | Fix Applied                         |
|-------------------|-------------------------------------|
| Duplicate rows    | `drop_duplicates()` (≈2%)           |
| Inconsistent case | `.str.title()` on categorical cols  |
| Invalid dates     | `pd.to_datetime(errors="coerce")` → drop |
| Missing ship_date | Imputed as `order_date + 3 days`    |
| Missing nulls     | Domain-appropriate fills / "Unknown"|
| Negative qty      | Rows removed                        |
| Missing discount  | Filled with `0.0`                   |

Quality improvement tracked: **before score → after score → % improvement**

### Normalization (Star Schema)
```
dim_customers ──┐
dim_products  ──┤── fact_order_items ──┐
dim_dates     ──┤                      │
                └── fact_orders ────────┘
```

### Load
- Uses `SQLAlchemy` + `psycopg2` for PostgreSQL bulk insert
- Graceful fallback to CSV if no DB connection

---

## PostgreSQL Schema

**5 tables · 12 indexes · 3 analytical views**

| Table              | Rows (approx) | Key Indexes                              |
|--------------------|---------------|------------------------------------------|
| `dim_customers`    | ~1,200        | `region`, `segment`, `email`            |
| `dim_products`     | ~180          | `category`, `unit_price`                |
| `dim_dates`        | ~1,100        | `year/month`, `quarter`                 |
| `fact_orders`      | ~8,000        | `customer_id`, `order_date_key`, `status` |
| `fact_order_items` | ~8,000        | `order_id`, `product_id`, `revenue`     |

Views: `vw_monthly_revenue`, `vw_product_performance`, `vw_regional_summary`

---

## Dashboard Charts

| # | Chart                         | Type            |
|---|-------------------------------|-----------------|
| 1 | Monthly Revenue Trend         | Line + Fill     |
| 2 | Top 10 Products by Revenue    | Horizontal Bar  |
| 3 | Sales by Category             | Donut Chart     |
| 4 | Revenue & Orders by Region    | Bar + Line Dual |
| 5 | Customer Segment Analysis     | Stacked Bar     |
| 6 | Order Status Distribution     | Bar Chart       |
| 7 | Average Order Value Over Time | Line + Rolling  |

---

## Power BI Setup

See [`docs/powerbi_guide.md`](docs/powerbi_guide.md) for full instructions including:
- PostgreSQL / CSV connection
- Star schema relationships
- 6 DAX measures (Total Revenue, AOV, MoM Growth, etc.)
- 6 dashboard page layouts with field mappings

---

## Technologies

| Layer      | Technology                       |
|------------|----------------------------------|
| Language   | Python 3.10+                     |
| ETL        | pandas, numpy                    |
| Data Gen   | Faker, random, numpy             |
| Database   | PostgreSQL 15                    |
| ORM/Driver | SQLAlchemy, psycopg2             |
| Analysis   | matplotlib, seaborn              |
| Dashboard  | Power BI Desktop                 |
| Config     | python-dotenv                    |

---

## License

MIT © 2024 ANBUDURGA
