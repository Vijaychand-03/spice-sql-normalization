# Spice Software Studio India: sales_flat normalization (3NF)

This repository normalizes the flat sales table `sales_flat` (1500 order lines) into a 3NF relational schema in SQLite, migrates the data, and validates correctness and lookup performance.

Job ID: xbmkVOBGTVK9hVYtNMaS

## Schema

| Table | Key | Holds |
|---|---|---|
| categories | category_code | category_name |
| products | product_id | product_name, category_code (FK) |
| customers | customer_id | customer_name, customer_city |
| orders | order_id | order_date, customer_id (FK), order_status |
| order_lines | (order_id, product_id) | quantity, unit_price_paise |

The ERD, functional dependencies and 1NF/2NF/3NF reasoning are in `docs/ERD.pdf`. The column by column mapping is in `Schema_Mapping.csv`.

## Files

| File | Purpose |
|---|---|
| `normalized_schema.sql` | DDL: tables, PK/FK, CHECK constraints, 2 indexes, view `v_sales_flat` |
| `migration.sql` | Loads the normalized tables from `legacy.sales_flat` |
| `build_normalized_db.py` | Creates `normalized.sqlite3` (runs schema then migration) |
| `normalized_queries.sql` | The three baseline queries rewritten for the new schema |
| `verify_normalized_db.py` | Lossless reconstruction, query equality, integrity and constraint tests |
| `normalized.sqlite3` | Built normalized database |
| `Schema_Mapping.csv` | Mapping of all 12 source columns |
| `Performance_Log.csv` | Benchmark results |
| `docs/ERD.pdf` | Entity relationship diagram and normalization notes |
| `docs/Performance_Validation_Report.pdf` | Timings, query plans, checks and limitations |
| `results/` | Raw output of every command below |
| `legacy.sqlite3`, `Data_Matrix.csv`, `legacy_schema.sql`, `legacy_queries.sql`, `benchmark.py`, `DATA_DICTIONARY.md` | Client inputs, unchanged |

## Reproduce

Requires Python 3.9 or later. Only the standard library is used.

```
python build_normalized_db.py
python verify_normalized_db.py
python benchmark.py legacy.sqlite3 legacy_queries.sql
python benchmark.py normalized.sqlite3 normalized_queries.sql
```

`build_normalized_db.py` opens `legacy.sqlite3` read-only and never writes to it. It replaces any existing `normalized.sqlite3`. Foreign keys are enabled on every connection.

## Results

All checks pass (see `results/verification_output.txt`).

| Query | Legacy median (ms) | Normalized median (ms) | Normalized max (ms) |
|---|---|---|---|
| Order detail | 0.1110 | 0.0589 | 0.1804 |
| Customer history | 0.1595 | 0.1027 | 0.1674 |
| Paid revenue by category | 0.2833 | 0.2984 | 0.3998 |

Every measured normalized execution was under 50 ms. These were measured on Windows 11, AMD Ryzen 5 7520U, Python 3.15.2, SQLite 3.53.4. They are local results and not a production guarantee.
