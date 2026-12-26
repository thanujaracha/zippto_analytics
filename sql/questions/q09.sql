-- Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
-- A refund counts in the period of its original order.
SELECT 100.0 * sum(refund_gmv) FILTER (is_night)     / sum(gmv) FILTER (is_night)     AS night_refund_pct,
       100.0 * sum(refund_gmv) FILTER (NOT is_night) / sum(gmv) FILTER (NOT is_night) AS day_refund_pct
FROM fact_orders
WHERE since_launch;
