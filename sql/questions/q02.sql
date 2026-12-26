-- Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT rank() OVER (ORDER BY sum(gmv - refund_gmv) DESC) AS city_rank,
       city,
       sum(gmv - refund_gmv) AS net_gmv
FROM fact_orders
WHERE since_launch
GROUP BY city
ORDER BY city_rank;
