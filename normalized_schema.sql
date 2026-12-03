-- Spice Software Studio India - normalized sales schema (3NF)
-- Target engine: SQLite 3 (foreign keys must be ON for every connection)
-- Source: sales_flat (one row per product line of an order)

PRAGMA foreign_keys = ON;

BEGIN;

-- Category catalogue. category_code -> category_name
CREATE TABLE categories (
    category_code  TEXT    NOT NULL PRIMARY KEY
                           CHECK (length(category_code) BETWEEN 1 AND 10
                                  AND category_code = upper(category_code)),
    category_name  TEXT    NOT NULL UNIQUE
                           CHECK (length(trim(category_name)) > 0)
);

-- Product catalogue. product_id -> product_name, category_code
CREATE TABLE products (
    product_id     INTEGER NOT NULL PRIMARY KEY CHECK (product_id > 0),
    product_name   TEXT    NOT NULL CHECK (length(trim(product_name)) > 0),
    category_code  TEXT    NOT NULL
                           REFERENCES categories (category_code)
                           ON UPDATE CASCADE ON DELETE RESTRICT
);

-- Customer accounts. customer_id -> customer_name, customer_city (current city)
CREATE TABLE customers (
    customer_id    INTEGER NOT NULL PRIMARY KEY CHECK (customer_id > 0),
    customer_name  TEXT    NOT NULL CHECK (length(trim(customer_name)) > 0),
    customer_city  TEXT    NOT NULL CHECK (length(trim(customer_city)) > 0)
);

-- Order header. order_id -> order_date, customer_id, order_status
-- Status is stored here because it applies to the whole order.
CREATE TABLE orders (
    order_id       INTEGER NOT NULL PRIMARY KEY CHECK (order_id > 0),
    order_date     TEXT    NOT NULL CHECK (date(order_date) IS order_date),  -- IS, so an invalid date (NULL from date()) fails
    customer_id    INTEGER NOT NULL
                           REFERENCES customers (customer_id)
                           ON UPDATE CASCADE ON DELETE RESTRICT,
    order_status   TEXT    NOT NULL
                           CHECK (order_status IN ('paid', 'pending', 'cancelled'))
);

-- Order lines. (order_id, product_id) -> quantity, unit_price_paise
-- unit_price_paise is the historical price charged on the line, so it stays
-- here and is not moved to products.
CREATE TABLE order_lines (
    order_id          INTEGER NOT NULL
                              REFERENCES orders (order_id)
                              ON UPDATE CASCADE ON DELETE CASCADE,
    product_id        INTEGER NOT NULL
                              REFERENCES products (product_id)
                              ON UPDATE CASCADE ON DELETE RESTRICT,
    quantity          INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity > 0),
    unit_price_paise  INTEGER NOT NULL CHECK (typeof(unit_price_paise) = 'integer' AND unit_price_paise >= 0),
    PRIMARY KEY (order_id, product_id)
) WITHOUT ROWID;

-- Indexes
-- order_lines lookups by order_id use the primary key (order_id, product_id).
-- orders lookups by order_id use the integer primary key.

-- Customer history: WHERE customer_id = ? ORDER BY order_date, order_id.
-- Also supports the customers -> orders foreign key check.
CREATE INDEX idx_orders_customer_id_order_date
    ON orders (customer_id, order_date, order_id);

-- Supports the products -> order_lines foreign key check on product
-- update/delete. Without it SQLite scans all order lines for each product change.
CREATE INDEX idx_order_lines_product_id
    ON order_lines (product_id);

-- Reporting view that rebuilds the original flat layout (same 12 columns,
-- same order). Used for the lossless reconstruction check.
CREATE VIEW v_sales_flat AS
SELECT o.order_id,
       o.order_date,
       o.customer_id,
       c.customer_name,
       c.customer_city,
       l.product_id,
       p.product_name,
       p.category_code,
       cat.category_name,
       l.quantity,
       l.unit_price_paise,
       o.order_status
FROM order_lines AS l
JOIN orders      AS o   ON o.order_id = l.order_id
JOIN customers   AS c   ON c.customer_id = o.customer_id
JOIN products    AS p   ON p.product_id = l.product_id
JOIN categories  AS cat ON cat.category_code = p.category_code;

COMMIT;
