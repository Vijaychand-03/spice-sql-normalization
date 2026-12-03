-- Baseline query 1: order detail
SELECT * FROM sales_flat WHERE order_id = 101 ORDER BY product_id;
-- Baseline query 2: customer history
SELECT * FROM sales_flat WHERE customer_id = 17 ORDER BY order_date, order_id, product_id;
-- Baseline query 3: paid sales by category (paise)
SELECT category_code, SUM(quantity*unit_price_paise) AS revenue_paise FROM sales_flat WHERE order_status='paid' GROUP BY category_code ORDER BY category_code;
