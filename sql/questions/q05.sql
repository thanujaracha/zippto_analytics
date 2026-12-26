-- On-time % (delivered within the promised minutes) for night and day orders since launch.
SELECT 100.0 * count(*) FILTER (is_night AND on_time)     / count(*) FILTER (is_night)     AS night_on_time_pct,
       100.0 * count(*) FILTER (NOT is_night AND on_time) / count(*) FILTER (NOT is_night) AS day_on_time_pct
FROM fact_orders
WHERE since_launch;
