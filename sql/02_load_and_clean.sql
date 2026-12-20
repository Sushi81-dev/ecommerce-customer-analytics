-- Load the raw (staging) tables into the clean schema.
-- Cleaning rules:
--   * duplicate order rows from the source export are removed
--   * missing city is kept as 'Unknown' so the customer still counts
--   * missing age band is kept as 'Unknown'

INSERT INTO customers
SELECT customer_id,
       DATE(signup_date),
       COALESCE(city, 'Unknown'),
       city_tier,
       acquisition_channel,
       gender,
       COALESCE(age_band, 'Unknown')
FROM stg_customers;

INSERT INTO products
SELECT product_id, product_name, category, sub_category, brand, mrp, DATE(launch_date)
FROM stg_products;

-- keep one row per order_id
INSERT INTO orders
SELECT order_id, customer_id, order_date, DATE(order_date), STRFTIME('%Y-%m', order_date),
       payment_method, order_status, coupon_discount, shipping_fee, device
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date) AS rn
    FROM stg_orders
)
WHERE rn = 1;

INSERT INTO order_items
SELECT order_id, line_no, product_id, quantity, mrp, selling_price
FROM stg_order_items;

DROP TABLE stg_customers;
DROP TABLE stg_products;
DROP TABLE stg_orders;
DROP TABLE stg_order_items;

-- One row per order with its value. Net revenue only counts orders the
-- customer kept (Delivered); returned, refused (RTO) and cancelled orders
-- bring in nothing.
DROP VIEW IF EXISTS v_order_value;
CREATE VIEW v_order_value AS
SELECT o.order_id,
       o.customer_id,
       o.order_date,
       o.order_month,
       o.payment_method,
       o.order_status,
       SUM(i.quantity)                                   AS units,
       SUM(i.quantity * i.mrp)                           AS mrp_value,
       SUM(i.quantity * i.selling_price)                 AS gmv,          -- before coupon
       SUM(i.quantity * i.selling_price) - o.coupon_discount AS order_value,
       CASE WHEN o.order_status = 'Delivered'
            THEN SUM(i.quantity * i.selling_price) - o.coupon_discount
            ELSE 0 END                                   AS net_revenue
FROM orders o
JOIN order_items i USING (order_id)
GROUP BY o.order_id;
