-- Average order value (GMV) of night and of day orders since launch.
SELECT avg(gmv) FILTER (is_night)     AS night_aov,
       avg(gmv) FILTER (NOT is_night) AS day_aov
FROM fact_orders
WHERE since_launch;
