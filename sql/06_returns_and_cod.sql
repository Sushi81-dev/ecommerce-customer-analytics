-- What goes wrong after an order is placed?
-- Share of orders returned, refused at the door (RTO) or cancelled,
-- by payment type and city tier, plus the revenue lost.

SELECT c.city_tier,
       CASE WHEN o.payment_method = 'COD' THEN 'COD' ELSE 'Prepaid' END AS payment_type,
       COUNT(*)                                                          AS orders,
       ROUND(100.0 * SUM(o.order_status = 'Returned')  / COUNT(*), 1)    AS returned_pct,
       ROUND(100.0 * SUM(o.order_status = 'RTO')       / COUNT(*), 1)    AS rto_pct,
       ROUND(100.0 * SUM(o.order_status = 'Cancelled') / COUNT(*), 1)    AS cancelled_pct,
       ROUND(100.0 * SUM(o.order_status <> 'Delivered') / COUNT(*), 1)   AS not_kept_pct,
       SUM(CASE WHEN o.order_status <> 'Delivered' THEN v.order_value END) AS value_not_kept
FROM orders o
JOIN customers c     USING (customer_id)
JOIN v_order_value v USING (order_id)
GROUP BY c.city_tier, payment_type
ORDER BY c.city_tier, payment_type;
