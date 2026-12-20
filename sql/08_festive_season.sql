-- Festive season vs the rest of the year.
-- Festive window = the 25 days up to and including Diwali.

WITH diwali(year, day) AS (
    VALUES ('2023', '2023-11-12'), ('2024', '2024-11-01'), ('2025', '2025-10-20')
),
tagged AS (
    SELECT v.*,
           CASE WHEN JULIANDAY(d.day) - JULIANDAY(v.order_date) BETWEEN 0 AND 24
                THEN 'Festive (25 days to Diwali)' ELSE 'Rest of year' END AS period
    FROM v_order_value v
    JOIN diwali d ON d.year = STRFTIME('%Y', v.order_date)
)
SELECT STRFTIME('%Y', order_date)                             AS year,
       period,
       COUNT(DISTINCT order_date)                             AS days,
       COUNT(*)                                               AS orders,
       ROUND(1.0 * COUNT(*) / COUNT(DISTINCT order_date), 1)  AS orders_per_day,
       ROUND(1.0 * SUM(net_revenue) / COUNT(DISTINCT order_date)) AS net_revenue_per_day,
       ROUND(100.0 * (1 - 1.0 * SUM(gmv) / SUM(mrp_value)), 1) AS avg_discount_pct
FROM tagged
GROUP BY year, period
ORDER BY year, period;
