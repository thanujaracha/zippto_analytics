-- Share of orders since launch that are night orders (%).
SELECT 100.0 * count(*) FILTER (is_night) / count(*) AS night_share_pct,
       count(*) FILTER (is_night) AS night_orders,
       count(*) AS all_orders
FROM fact_orders
WHERE since_launch;
