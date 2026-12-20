-- Monthly business KPIs: orders, net revenue, average order value,
-- new vs returning customers, and the share of orders that were not kept.

WITH first_order AS (
    SELECT customer_id, MIN(order_month) AS first_month
    FROM orders
    GROUP BY customer_id
),
monthly AS (
    SELECT v.order_month,
           COUNT(*)                                                AS orders,
           COUNT(DISTINCT v.customer_id)                           AS active_customers,
           COUNT(DISTINCT CASE WHEN f.first_month = v.order_month
                               THEN v.customer_id END)             AS new_customers,
           SUM(v.gmv)                                              AS gmv,
           SUM(v.net_revenue)                                      AS net_revenue,
           SUM(v.order_status <> 'Delivered')                      AS not_kept_orders
    FROM v_order_value v
    JOIN first_order f USING (customer_id)
    GROUP BY v.order_month
)
SELECT order_month,
       orders,
       active_customers,
       new_customers,
       active_customers - new_customers                            AS returning_customers,
       gmv,
       net_revenue,
       ROUND(1.0 * net_revenue / NULLIF(orders - not_kept_orders, 0), 0) AS aov_kept_orders,
       ROUND(100.0 * not_kept_orders / orders, 1)                  AS pct_not_kept,
       ROUND(100.0 * (net_revenue - LAG(net_revenue, 12) OVER (ORDER BY order_month))
             / LAG(net_revenue, 12) OVER (ORDER BY order_month), 1) AS revenue_yoy_pct
FROM monthly
ORDER BY order_month;
