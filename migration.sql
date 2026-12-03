-- Migration: legacy.sales_flat -> normalized tables
-- Run by build_normalized_db.py after normalized_schema.sql.
-- The legacy database is attached read-only as "legacy".
--
-- Each parent table is loaded with SELECT DISTINCT. If the source ever had
-- two different values for the same key (for example one customer_id with two
-- cities), the INSERT fails on the primary key and the whole migration rolls
-- back. That is the functional dependency check built into the load.

PRAGMA foreign_keys = ON;

BEGIN;

INSERT INTO categories (category_code, category_name)
SELECT DISTINCT category_code, category_name
FROM legacy.sales_flat;

INSERT INTO products (product_id, product_name, category_code)
SELECT DISTINCT product_id, product_name, category_code
FROM legacy.sales_flat;

INSERT INTO customers (customer_id, customer_name, customer_city)
SELECT DISTINCT customer_id, customer_name, customer_city
FROM legacy.sales_flat;

INSERT INTO orders (order_id, order_date, customer_id, order_status)
SELECT DISTINCT order_id, order_date, customer_id, order_status
FROM legacy.sales_flat;

-- Every source line is kept. (order_id, product_id) is unique in the source.
INSERT INTO order_lines (order_id, product_id, quantity, unit_price_paise)
SELECT order_id, product_id, quantity, unit_price_paise
FROM legacy.sales_flat;

COMMIT;

-- Planner statistics for the new database only (a bare ANALYZE would also
-- try to write into the attached legacy database).
ANALYZE main;
