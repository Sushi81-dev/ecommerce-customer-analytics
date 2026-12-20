-- Which acquisition channels bring customers who come back?
-- 180-day value per customer, for customers who joined before July 2025
-- (so everyone has had a full 180 days).

WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders
    GROUP BY customer_id
),
value_180 AS (
    SELECT f.customer_id,
           COUNT(v.order_id)                        AS orders_180d,
           COALESCE(SUM(v.net_revenue), 0)          AS revenue_180d
    FROM first_order f
    LEFT JOIN v_order_value v
           ON v.customer_id = f.customer_id
          AND JULIANDAY(v.order_date) - JULIANDAY(f.first_date) < 180
    WHERE f.first_date < '2025-07-01'
    GROUP BY f.customer_id
)
SELECT c.acquisition_channel,
       COUNT(*)                                                  AS customers,
       ROUND(100.0 * SUM(x.orders_180d >= 2) / COUNT(*), 1)      AS repeat_rate_180d_pct,
       ROUND(AVG(x.orders_180d), 2)                              AS orders_per_customer,
       ROUND(AVG(x.revenue_180d))                                AS revenue_per_customer_180d
FROM value_180 x
JOIN customers c USING (customer_id)
GROUP BY c.acquisition_channel
ORDER BY revenue_per_customer_180d DESC;
