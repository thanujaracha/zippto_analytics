-- Night repeat rate: of customers with a night order since launch, what % placed 2 or more?
WITH per_customer AS (
  SELECT customer_id, count(*) AS night_orders
  FROM fact_orders
  WHERE since_launch AND is_night
  GROUP BY customer_id
)
SELECT 100.0 * count(*) FILTER (night_orders >= 2) / count(*) AS repeat_rate_pct,
       count(*) AS night_customers
FROM per_customer;
