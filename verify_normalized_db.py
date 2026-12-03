"""Correctness checks for the normalized database.

Usage:  python verify_normalized_db.py

1. Row counts per table
2. Lossless reconstruction: all source lines rebuilt by joins, compared as
   sorted typed tuples with Data_Matrix.csv and with legacy.sales_flat
3. Query equivalence: each baseline query on legacy vs its normalized
   version, full result sets compared row by row (not just counts)
4. PRAGMA integrity_check and foreign_key_check
5. Constraint tests: invalid rows must be rejected (run on an in-memory copy,
   so normalized.sqlite3 is not touched)

Exits with code 1 if any check fails.
"""
import csv
import platform
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "Data_Matrix.csv"
LEGACY = HERE / "legacy.sqlite3"
NORMAL = HERE / "normalized.sqlite3"
INT_COLS = {"order_id", "customer_id", "product_id", "quantity", "unit_price_paise"}
failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


def ro(path):
    con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def statements(path):
    return [s.strip() for s in path.read_text(encoding="utf-8").split(";") if s.strip()]


print("Environment:", platform.platform(), "| Python", platform.python_version(),
      "| SQLite", sqlite3.sqlite_version)
print()

legacy, normal = ro(LEGACY), ro(NORMAL)

# 1. Row counts
print("Row counts")
for table in ("categories", "products", "customers", "orders", "order_lines"):
    print(f"  {table:<12} {normal.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]}")
legacy_count = legacy.execute("SELECT COUNT(*) FROM sales_flat").fetchone()[0]
print(f"  legacy sales_flat {legacy_count}")
print()

# 2. Lossless reconstruction
with CSV_PATH.open(newline="", encoding="utf-8") as fh:
    reader = csv.DictReader(fh)
    header = reader.fieldnames
    csv_rows = sorted(tuple(int(r[c]) if c in INT_COLS else r[c] for c in header) for r in reader)

rebuilt_cur = normal.execute("SELECT * FROM v_sales_flat")
rebuilt_cols = [d[0] for d in rebuilt_cur.description]
rebuilt = sorted(rebuilt_cur.fetchall())
legacy_rows = sorted(legacy.execute("SELECT * FROM sales_flat").fetchall())

check("Rebuilt view has the 12 source columns in source order", rebuilt_cols == header)
check("CSV has 1500 lines", len(csv_rows) == 1500, f"{len(csv_rows)}")
check("Rebuilt line count equals CSV", len(rebuilt) == len(csv_rows), f"{len(rebuilt)} vs {len(csv_rows)}")
check("Rebuilt tuples equal CSV tuples (sorted, typed)", rebuilt == csv_rows)
check("Rebuilt tuples equal legacy.sales_flat", rebuilt == legacy_rows)
check("Total value preserved (sum quantity x unit_price_paise)",
      normal.execute("SELECT SUM(quantity*unit_price_paise) FROM order_lines").fetchone()
      == legacy.execute("SELECT SUM(quantity*unit_price_paise) FROM sales_flat").fetchone())
print()

# 3. Query equivalence
names = ["Order detail", "Customer history", "Paid revenue by category"]
base_q, norm_q = statements(HERE / "legacy_queries.sql"), statements(HERE / "normalized_queries.sql")
check("Three queries in each file", len(base_q) == len(norm_q) == 3)
for name, bq, nq in zip(names, base_q, norm_q):
    b_cur, n_cur = legacy.execute(bq), normal.execute(nq)
    b_rows, n_rows = b_cur.fetchall(), n_cur.fetchall()
    same_cols = [d[0] for d in b_cur.description] == [d[0] for d in n_cur.description]
    check(f"{name}: same columns, same rows, same order", same_cols and b_rows == n_rows,
          f"{len(n_rows)} rows")
print()

# 4. Database integrity
check("PRAGMA integrity_check", normal.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
check("PRAGMA foreign_key_check", normal.execute("PRAGMA foreign_key_check").fetchall() == [])
print()

# 5. Constraint tests on an in-memory copy
mem = sqlite3.connect(":memory:")
normal.backup(mem)
mem.execute("PRAGMA foreign_keys = ON")
check("foreign_keys enabled on test connection", mem.execute("PRAGMA foreign_keys").fetchone()[0] == 1)
bad_cases = [
    ("order line with unknown order_id", "INSERT INTO order_lines VALUES (999999, 1, 1, 100)"),
    ("order line with unknown product_id", "INSERT INTO order_lines VALUES (1, 999, 1, 100)"),
    ("duplicate (order_id, product_id) line", "INSERT INTO order_lines SELECT order_id, product_id, 1, 100 FROM order_lines LIMIT 1"),
    ("quantity zero", "INSERT INTO order_lines VALUES (1, 1, 0, 100)"),
    ("negative price", "INSERT INTO order_lines VALUES (1, 1, 1, -5)"),
    ("non-integer price", "INSERT INTO order_lines VALUES (1, 1, 1, 99.5)"),
    ("order with unknown customer_id", "INSERT INTO orders VALUES (999999, '2026-12-01', 9999, 'paid')"),
    ("order with invalid status", "INSERT INTO orders VALUES (999998, '2026-12-01', 1, 'shipped')"),
    ("order with non-ISO date", "INSERT INTO orders VALUES (999997, '01/12/2026', 1, 'paid')"),
    ("order with impossible date", "INSERT INTO orders VALUES (999996, '2026-02-30', 1, 'paid')"),
    ("product with unknown category", "INSERT INTO products VALUES (99, 'Test', 'XXX')"),
    ("null customer name", "INSERT INTO customers VALUES (9999, NULL, 'Pune')"),
    ("delete customer that has orders", "DELETE FROM customers WHERE customer_id = 1"),
    ("delete product used on lines", "DELETE FROM products WHERE product_id = 1"),
    ("delete category used by products", "DELETE FROM categories WHERE category_code = 'SUB'"),
]
for label, sql in bad_cases:
    try:
        mem.execute(sql)
        rejected, msg = False, "accepted"
    except sqlite3.IntegrityError as exc:
        rejected, msg = True, str(exc)
    check(f"Rejects {label}", rejected, msg)
try:
    mem.execute("INSERT INTO orders VALUES (999990, '2026-12-01', 1, 'paid')")
    mem.execute("INSERT INTO order_lines VALUES (999990, 1, 2, 499900)")
    valid_ok = True
except sqlite3.Error:
    valid_ok = False
check("Accepts a valid new order and line", valid_ok)
mem.close()

print()
print("RESULT:", "ALL CHECKS PASSED" if not failures else f"{len(failures)} FAILED: {failures}")
sys.exit(1 if failures else 0)
