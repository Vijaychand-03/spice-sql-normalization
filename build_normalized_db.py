"""Build normalized.sqlite3 from legacy.sqlite3.

Usage:  python build_normalized_db.py [legacy.sqlite3] [normalized.sqlite3]

Runs normalized_schema.sql then migration.sql. The legacy database is opened
read-only and is never modified. Any existing normalized.sqlite3 is replaced.
"""
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
legacy = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "legacy.sqlite3").resolve()
target = Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "normalized.sqlite3").resolve()

if legacy == target:
    sys.exit("Refusing to write into the legacy database.")
if not legacy.exists():
    sys.exit(f"Legacy database not found: {legacy}")

if target.exists():
    target.unlink()

con = sqlite3.connect(target, uri=True)  # uri=True so ATTACH accepts ?mode=ro
con.isolation_level = None  # the SQL files manage their own transactions
con.execute("PRAGMA foreign_keys = ON")
if con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
    sys.exit("Foreign keys could not be enabled.")

con.executescript((HERE / "normalized_schema.sql").read_text(encoding="utf-8"))
con.execute("ATTACH DATABASE ? AS legacy", (legacy.as_uri() + "?mode=ro",))
try:
    con.executescript((HERE / "migration.sql").read_text(encoding="utf-8"))
except sqlite3.Error as exc:
    con.close()
    target.unlink(missing_ok=True)
    sys.exit(f"Migration failed and was rolled back: {exc}")
con.execute("DETACH DATABASE legacy")

for table in ("categories", "products", "customers", "orders", "order_lines"):
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table:<12} {count:>5} rows")

problems = con.execute("PRAGMA foreign_key_check").fetchall()
print("foreign_key_check:", "ok" if not problems else problems)
print("integrity_check:  ", con.execute("PRAGMA integrity_check").fetchone()[0])
con.execute("VACUUM")
con.close()
print(f"Built {target.name}")
