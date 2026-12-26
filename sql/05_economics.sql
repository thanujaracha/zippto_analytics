-- STEP 5: unit economics (M2).

-- 5a. Margin build-up per order, night and day, since launch.
-- Unallocated store cost (nights with zero orders) is added back so night never looks better than it is.
CREATE TABLE margin_bridge AS
WITH empty_nights AS (SELECT sum(unallocated_cost) AS cost FROM store_nights)
SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
       count(*)                                  AS orders,
       avg(gmv)                                  AS gmv,
       avg(discount)                             AS discount,
       avg(net_revenue - delivery_fee)           AS goods_margin,
       avg(delivery_fee)                         AS delivery_fee,
       avg(net_revenue)                          AS net_revenue,
       avg(rider_cost)                           AS rider_cost,
       avg(packaging_cost)                       AS packaging_cost,
       avg(margin_before_store)                  AS margin_before_store,
       (sum(store_cost) + CASE WHEN is_night THEN max(e.cost) ELSE 0 END) / count(*)    AS store_cost,
       (sum(margin) - CASE WHEN is_night THEN max(e.cost) ELSE 0 END) / count(*)        AS margin,
       (sum(margin_strict) - CASE WHEN is_night THEN max(e.cost) ELSE 0 END) / count(*) AS margin_strict
FROM fact_orders CROSS JOIN empty_nights e
WHERE since_launch
GROUP BY is_night ORDER BY period DESC;

-- 5b. Margin per order by city and hour band.
CREATE TABLE margin_city_band AS
WITH empty_nights AS (SELECT city, sum(unallocated_cost) AS cost FROM store_nights GROUP BY city)
SELECT f.city, f.hour_band, min(f.order_hour) AS first_hour, count(*) AS orders,
       avg(gmv) AS aov, avg(net_revenue) AS net_revenue, avg(rider_cost) AS rider_cost,
       avg(packaging_cost) AS packaging_cost, avg(margin_before_store) AS margin_before_store,
       (sum(margin) - CASE WHEN f.is_night THEN max(e.cost) ELSE 0 END) / count(*) AS margin,
       sum(margin) - CASE WHEN f.is_night THEN max(e.cost) ELSE 0 END AS total_margin
FROM fact_orders f JOIN empty_nights e USING (city)
WHERE since_launch
GROUP BY f.city, f.hour_band, f.is_night ORDER BY f.city, first_hour;

-- 5c. Each hour of the night.
CREATE TABLE margin_night_hour AS
SELECT city, order_hour, count(*) AS orders, avg(margin_before_store) AS margin_before_store, avg(margin) AS margin
FROM fact_orders WHERE since_launch AND is_night GROUP BY ALL ORDER BY ALL;

-- 5d. Break-even: orders each store needs per night to pay its Rs 2,300.
CREATE TABLE break_even AS
WITH nights AS (SELECT city, count(*) AS store_nights, sum(store_cost) AS store_cost FROM store_nights GROUP BY city)
SELECT f.city, n.store_nights,
       count(*) * 1.0 / n.store_nights                                            AS orders_per_store_night,
       avg(margin_before_store)                                                   AS margin_before_store_now,
       avg(margin_before_store) FILTER (experiment_group = 'control')             AS margin_before_store_paid,
       n.store_cost / n.store_nights / avg(margin_before_store)                   AS break_even_now,
       n.store_cost / n.store_nights / avg(margin_before_store) FILTER (experiment_group = 'control') AS break_even_paid,
       sum(margin_before_store) - n.store_cost                                    AS night_profit
FROM fact_orders f JOIN nights n USING (city)
WHERE since_launch AND is_night
GROUP BY f.city, n.store_nights, n.store_cost ORDER BY night_profit DESC;
