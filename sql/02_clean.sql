-- STEP 2: clean the orders. Each fix is its own table, so rows can be counted before and after.

-- 2a. Put every time in IST. 'legacy_pos' rows are stamped in UTC (they end in Z); IST = UTC + 5h30m.
CREATE TABLE orders_ist AS
SELECT raw_row, order_id, customer_id, store_id, rider_id,
       city AS raw_city,
       source_system, status,
       CASE WHEN source_system = 'legacy_pos'
            THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S')
       END                               AS created_ist,
       CAST(gmv AS DOUBLE)               AS gmv,
       CAST(discount AS DOUBLE)          AS discount,
       CAST(delivery_fee AS DOUBLE)      AS delivery_fee,
       promo_code,
       CAST(promised_minutes AS DOUBLE)  AS promised_minutes,
       CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
       (is_test = 'True')                AS is_test
FROM raw_orders;

-- 2b. Remove duplicates: keep the first copy of each order_id.
-- The copies agree on IST time, amount, customer and status, so it does not matter which one stays.
CREATE TABLE orders_dedup AS
SELECT * EXCLUDE (copy_no)
FROM (SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY raw_row) AS copy_no
      FROM orders_ist)
WHERE copy_no = 1;

-- 2c. Remove test orders.
CREATE TABLE orders_real AS
SELECT * FROM orders_dedup WHERE NOT is_test;

-- 2d. Fix city spellings with an explicit list, so a new spelling fails loudly instead of being guessed.
-- trim() matters: 'bengaluru ' and 'hyderabad ' arrive with an invisible space at the end.
CREATE TABLE city_map AS
SELECT * FROM (VALUES
  ('Bengaluru', 'Bengaluru'), ('bengaluru', 'Bengaluru'), ('Bangalore', 'Bengaluru'), ('BLR', 'Bengaluru'),
  ('Mumbai', 'Mumbai'), ('mumbai', 'Mumbai'), ('Bombay', 'Mumbai'),
  ('Gurugram', 'Gurugram'), ('gurugram', 'Gurugram'), ('Gurgaon', 'Gurugram'),
  ('Hyderabad', 'Hyderabad'), ('hyderabad', 'Hyderabad'), ('Hyd', 'Hyderabad')
) AS t(raw_city, city);

CREATE TABLE orders_city AS
SELECT o.* EXCLUDE (raw_city), m.city
FROM orders_real o LEFT JOIN city_map m ON m.raw_city = trim(o.raw_city);

-- 2e. Refunds arrive as separate negative rows whose id is the order's id plus '-R'.
-- Turn them into a positive amount that can be joined to the original order.
CREATE TABLE refunds AS
SELECT replace(order_id, '-R', '') AS order_id,
       -gmv                        AS refund_gmv,
       created_ist                 AS refunded_ist
FROM orders_city
WHERE status = 'REFUNDED';

-- 2f. The clean table: one row per delivered order, with its refund (0 if none).
-- A refund therefore belongs to the day or night of its ORIGINAL order, not of the refund time.
CREATE TABLE clean_orders AS
SELECT o.*, coalesce(r.refund_gmv, 0) AS refund_gmv
FROM orders_city o LEFT JOIN refunds r USING (order_id)
WHERE o.status = 'DELIVERED';
