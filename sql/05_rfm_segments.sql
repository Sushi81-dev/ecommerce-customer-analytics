-- RFM segmentation at the end of the data (31 Dec 2025).
-- Recency  = days since the last kept order
-- Frequency = number of kept orders
-- Monetary  = net revenue from the customer
-- Each is scored 1-5 with NTILE, then mapped to named segments.

WITH base AS (
    SELECT customer_id,
           JULIANDAY('2025-12-31') - JULIANDAY(MAX(order_date)) AS recency_days,
           COUNT(*)                                            AS frequency,
           SUM(net_revenue)                                    AS monetary
    FROM v_order_value
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
),
scored AS (
    SELECT *,
           6 - NTILE(5) OVER (ORDER BY recency_days)           AS r,     -- recent = 5
           CASE WHEN frequency >= 5 THEN 5
                WHEN frequency = 4  THEN 4
                WHEN frequency = 3  THEN 3
                WHEN frequency = 2  THEN 2
                ELSE 1 END                                     AS f,     -- most buy once, so fixed bands
           NTILE(5) OVER (ORDER BY monetary)                   AS m
    FROM base
)
SELECT customer_id, ROUND(recency_days) AS recency_days, frequency, monetary, r, f, m,
       CASE
           WHEN r >= 4 AND f >= 4                 THEN 'Champions'
           WHEN r >= 3 AND f >= 3                 THEN 'Loyal'
           WHEN r >= 4 AND f = 2                  THEN 'Promising'
           WHEN r >= 4 AND f = 1                  THEN 'New'
           WHEN r <= 2 AND f >= 3                 THEN 'At Risk'
           WHEN r = 3  AND f <= 2                 THEN 'Needs Attention'
           WHEN r <= 2 AND f = 2                  THEN 'Hibernating'
           ELSE 'Lost'
       END AS segment
FROM scored;
