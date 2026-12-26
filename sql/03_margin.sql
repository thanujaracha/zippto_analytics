-- STEP 3: contribution margin for every order.
--   net revenue = 22% x (GMV - discount) + delivery fee          (formula from cost_sheet.json)
--   margin      = net revenue - rider cost - packaging - night store cost

-- 3a. Label each order with its hour, week, night/day and experiment group.
CREATE TABLE orders_labelled AS
SELECT o.*,
       CAST(o.created_ist AS DATE)                                   AS order_date,
       hour(o.created_ist)                                           AS order_hour,
       CAST(floor(date_diff('day', s.data_start, o.created_ist) / 7) AS INTEGER) + 1 AS week_no,
       hour(o.created_ist) < s.night_end_hour                        AS is_night,
       o.created_ist >= s.launch                                     AS since_launch,
       CASE WHEN hour(o.created_ist) <  4 THEN 'Night 0-4'
            WHEN hour(o.created_ist) <  6 THEN 'Early morning 4-6'   -- no orders in this data
            WHEN hour(o.created_ist) < 12 THEN 'Morning 6-12'
            WHEN hour(o.created_ist) < 17 THEN 'Afternoon 12-17'
            WHEN hour(o.created_ist) < 22 THEN 'Evening 17-22'
            ELSE 'Late evening 22-24' END                            AS hour_band,
       a.experiment_group,
       o.delivered_minutes <= o.promised_minutes                     AS on_time
FROM clean_orders o
CROSS JOIN settings s
LEFT JOIN assignment a USING (customer_id);

-- 3b. A calendar of every night-enabled store on every night since launch.
-- It starts from the STORES, not from the orders, so a night with zero orders still costs money.
CREATE TABLE store_nights AS
WITH nights AS (
  SELECT CAST(d AS DATE) AS night_date
  FROM settings, generate_series(launch, (SELECT max(created_ist) FROM clean_orders), INTERVAL 1 DAY) AS g(d)
),
night_orders AS (
  SELECT store_id, order_date, count(*) AS orders
  FROM orders_labelled WHERE is_night AND since_launch
  GROUP BY ALL
)
SELECT st.store_id, st.city, n.night_date,
       CAST(floor(date_diff('day', se.data_start, n.night_date) / 7) AS INTEGER) + 1 AS week_no,
       coalesce(o.orders, 0)                                   AS orders,
       c.night_store_cost_per_store_per_night_inr              AS store_cost,
       CASE WHEN o.orders IS NULL THEN c.night_store_cost_per_store_per_night_inr ELSE 0 END AS unallocated_cost
FROM stores st
CROSS JOIN nights n
CROSS JOIN costs c
CROSS JOIN settings se
LEFT JOIN night_orders o ON o.store_id = st.store_id AND o.order_date = n.night_date
WHERE st.night_enabled;

-- 3c. The final table used by every question, test and dashboard page.
CREATE TABLE fact_orders AS
WITH priced AS (
  SELECT o.*,
         c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
         r.rider_cost_per_order                                          AS rider_cost,
         c.packaging_cost_per_order                                      AS packaging_cost,
         coalesce(sn.store_cost / sn.orders, 0)                          AS store_cost,
         c.gross_margin_on_goods * o.refund_gmv                          AS refund_margin_loss
  FROM orders_labelled o
  CROSS JOIN costs c
  JOIN rider_costs r ON r.hour = o.order_hour
  LEFT JOIN store_nights sn
         ON o.is_night AND sn.store_id = o.store_id AND sn.night_date = o.order_date
)
SELECT order_id, customer_id, store_id, city, experiment_group,
       created_ist, order_date, order_hour, hour_band, week_no, is_night, since_launch,
       gmv, discount, delivery_fee, promo_code, refund_gmv, on_time,
       net_revenue, rider_cost, packaging_cost, store_cost,
       net_revenue - rider_cost - packaging_cost                                   AS margin_before_store,
       net_revenue - rider_cost - packaging_cost - store_cost                      AS margin,
       net_revenue - rider_cost - packaging_cost - store_cost - refund_margin_loss AS margin_strict
FROM priced;
