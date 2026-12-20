-- Monthly acquisition cohorts: of the customers whose first order was in a
-- given month, how many ordered again 1, 2, 3 ... months later?

WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT
           o.customer_id,
           STRFTIME('%Y-%m', f.first_date)                                   AS cohort,
           (CAST(STRFTIME('%Y', o.order_date) AS INT) - CAST(STRFTIME('%Y', f.first_date) AS INT)) * 12
         + (CAST(STRFTIME('%m', o.order_date) AS INT) - CAST(STRFTIME('%m', f.first_date) AS INT)) AS month_number
    FROM orders o
    JOIN first_order f USING (customer_id)
),
cohort_size AS (
    SELECT cohort, COUNT(*) AS customers
    FROM activity
    WHERE month_number = 0
    GROUP BY cohort
)
SELECT a.cohort,
       s.customers                                       AS cohort_size,
       a.month_number,
       COUNT(*)                                          AS active_customers,
       ROUND(100.0 * COUNT(*) / s.customers, 1)          AS retention_pct
FROM activity a
JOIN cohort_size s USING (cohort)
GROUP BY a.cohort, a.month_number
ORDER BY a.cohort, a.month_number;
