# End-to-End Data Pipeline — Pakistani Retail Business

A complete ETL pipeline built for a simulated Pakistani retail business, developed as part of the Database Systems for Business course at FAST-NUCES.

## What It Does

Reads raw customer and order data from flat files, cleans it, loads it into a staging layer, normalizes it to 3NF, and runs business queries — all in SQLite.

## Pipeline Overview

```
customers.csv  ──┐
                 ├──▶  ETL (etl.py)  ──▶  Staging Layer  ──▶  Reporting Layer (3NF)  ──▶  SQL Queries
orders.xls     ──┘
```

| Step | What Happens |
|------|-------------|
| Extract | Read `customers.csv` and `orders.xls` into pandas DataFrames |
| Transform | Clean nulls, remove duplicates, fix dates, validate emails & phones |
| Load (Staging) | Insert cleaned data into `stg_customers` and `stg_orders` |
| Normalize | Create 5 reporting tables satisfying 1NF, 2NF, and 3NF |
| Migrate | Move data from staging → reporting in dependency order |
| Query | Run 3 business queries against the reporting layer |

## Data

- **3,000** customer records with intentional quality issues (nulls, duplicates, invalid emails, mixed date formats)
- **3,000+** order records across 13 products in 4 categories (Electronics, Furniture, Accessories, Stationery)

## Reporting Layer (Normalized Schema)

```
rpt_category ──< rpt_product ──< rpt_order_line >── rpt_order >── rpt_customer
```

5 tables, fully normalized, with proper PKs, FKs, and constraints.

## Business Queries

1. **Total Revenue (2025)** — `SUM(UnitPrice × Quantity)` across all order lines
2. **Top 5 Customers** — ranked by total purchase volume
3. **Q1 vs Q4 Sales Comparison** — monthly breakdown with percentage change

## Stack

`Python 3` · `pandas` · `SQLite` · `sqlite3` · `xlwt` · `re`

## How to Run

```bash
python make_data.py   # Generate source files
python etl.py         # Extract, transform, load into staging
python run_queries.py # Normalize, migrate, and run queries
```

The full database is output to `output/database.db`.
