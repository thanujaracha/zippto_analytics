-- Contribution margin per order for night and day orders since launch.
-- Store cost comes from the store_nights calendar, so nights with no orders are included.
WITH night_store_cost AS (
  SELECT sum(store_cost) AS total FROM store_nights
)
SELECT (sum(margin_before_store) FILTER (is_night) - max(c.total)) / count(*) FILTER (is_night) AS night_margin,
       avg(margin_before_store) FILTER (NOT is_night)                                           AS day_margin,
       (sum(margin_before_store - (margin - margin_strict)) FILTER (is_night) - max(c.total))
         / count(*) FILTER (is_night)                                                           AS night_margin_after_refunds,
       avg(margin_strict) FILTER (NOT is_night)                                                 AS day_margin_after_refunds
FROM fact_orders CROSS JOIN night_store_cost c
WHERE since_launch;
