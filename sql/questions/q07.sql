-- Which city has the most negative contribution margin per night order?
WITH city_cost AS (
  SELECT city, sum(store_cost) AS total FROM store_nights GROUP BY city
)
SELECT f.city,
       (sum(f.margin_before_store) - max(c.total)) / count(*) AS night_margin
FROM fact_orders f JOIN city_cost c USING (city)
WHERE f.since_launch AND f.is_night
GROUP BY f.city
ORDER BY night_margin;
