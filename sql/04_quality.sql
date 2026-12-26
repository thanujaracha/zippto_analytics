-- STEP 4: the data-quality report (M1). Every count is calculated, never typed in.

-- 4a. Rows before and after each cleaning step.
CREATE TABLE cleaning_steps AS
WITH n AS (
  SELECT (SELECT count(*) FROM raw_orders)   AS raw,
         (SELECT count(*) FROM orders_dedup) AS dedup,
         (SELECT count(*) FROM orders_real)  AS real_rows,
         (SELECT count(*) FROM refunds)      AS refund_rows,
         (SELECT count(*) FROM orders_city WHERE status = 'CANCELLED') AS cancelled,
         (SELECT count(*) FROM clean_orders) AS clean
)
SELECT 1 AS step, 'Remove duplicate rows' AS action, raw AS rows_before, raw - dedup AS rows_removed, dedup AS rows_after FROM n
UNION ALL SELECT 2, 'Remove test orders', dedup, dedup - real_rows, real_rows FROM n
UNION ALL SELECT 3, 'Move refund rows onto their orders', real_rows, refund_rows, real_rows - refund_rows FROM n
UNION ALL SELECT 4, 'Leave out cancelled orders', real_rows - refund_rows, cancelled, clean FROM n
ORDER BY step;

-- 4b. Every issue, how many raw rows it touches, and the fix.
CREATE TABLE quality_issues AS
SELECT 1 AS no, 'UTC and IST times mixed' AS issue,
       (SELECT count(*) FROM raw_orders WHERE source_system = 'legacy_pos') AS rows_affected,
       'Added 5h30m to legacy_pos rows, which are stamped in UTC' AS fix,
       'Without this, orders land in the wrong hour and the night share is wrong' AS why_it_matters
UNION ALL SELECT 2, 'City spelled in several ways, some with a hidden space at the end',
       (SELECT count(*) FROM raw_orders o JOIN city_map m ON m.raw_city = trim(o.city) WHERE o.city <> m.city),
       'Trimmed spaces and mapped every spelling to one of 4 city names', 'City totals would be split into pieces'
UNION ALL SELECT 3, 'Refunds stored as negative rows',
       (SELECT count(*) FROM raw_orders WHERE status = 'REFUNDED'),
       'Linked each refund to its order through the -R ending', 'Refunds would be counted as extra orders'
UNION ALL SELECT 4, 'Cancelled orders mixed in',
       (SELECT count(*) FROM raw_orders WHERE status = 'CANCELLED'),
       'Left out of all metrics', 'They earned no money and were never delivered'
UNION ALL SELECT 5, 'Duplicate rows',
       (SELECT count(*) - count(DISTINCT order_id) FROM raw_orders),
       'Kept the first copy of each order_id', 'Orders and GMV would be counted twice'
UNION ALL SELECT 6, 'Test orders',
       (SELECT count(*) FROM raw_orders WHERE is_test = 'True'),
       'Removed rows where is_test is True', 'Fake Rs 1 orders would pull the averages down'
ORDER BY no;

-- 4c. What the duplicate rows were.
CREATE TABLE duplicate_breakdown AS
SELECT CASE WHEN status = 'REFUNDED' THEN 'Refund rows' ELSE 'Order rows' END AS row_type,
       is_test, count(*) - count(DISTINCT order_id) AS duplicates_removed
FROM orders_ist GROUP BY ALL ORDER BY ALL;

-- 4d. Were the copies written by one system or by both (once in IST, once in UTC)?
CREATE TABLE duplicate_source AS
SELECT CASE WHEN systems > 1 THEN 'Copies from both systems' ELSE 'Copies from the same system' END AS source,
       sum(copies - 1)::BIGINT AS duplicates_removed
FROM (SELECT order_id, count(*) AS copies, count(DISTINCT source_system) AS systems FROM orders_ist GROUP BY order_id)
WHERE copies > 1 GROUP BY ALL ORDER BY source;

-- 4e. Each raw spelling and how often it appears.
CREATE TABLE city_spellings AS
SELECT o.city AS raw_spelling, o.city <> trim(o.city) AS has_hidden_space, m.city AS fixed_to, count(*) AS raw_rows
FROM raw_orders o LEFT JOIN city_map m ON m.raw_city = trim(o.city)
GROUP BY ALL ORDER BY fixed_to, raw_rows DESC;

-- 4f. Checks that should all find 0 problems.
CREATE TABLE clean_checks AS
SELECT 'Duplicate copies that disagree on time, amount, customer or status' AS check_name,
       (SELECT count(*) FROM (SELECT order_id FROM orders_ist GROUP BY order_id
          HAVING count(DISTINCT (created_ist, gmv, customer_id, status)) > 1)) AS problems
UNION ALL SELECT 'City spellings not on our list', (SELECT count(*) FROM orders_city WHERE city IS NULL)
UNION ALL SELECT 'Orders whose city differs from their store''s city',
       (SELECT count(*) FROM orders_city o JOIN stores s USING (store_id) WHERE s.city IS DISTINCT FROM o.city)
UNION ALL SELECT 'Orders with an unknown store', (SELECT count(*) FROM orders_city WHERE store_id NOT IN (SELECT store_id FROM stores))
UNION ALL SELECT 'Orders with an unknown rider', (SELECT count(*) FROM orders_city WHERE rider_id NOT IN (SELECT rider_id FROM riders))
UNION ALL SELECT 'Orders with an unknown customer', (SELECT count(*) FROM orders_city WHERE customer_id NOT IN (SELECT customer_id FROM customers))
UNION ALL SELECT 'Refunds with no matching delivered order', (SELECT count(*) FROM refunds WHERE order_id NOT IN (SELECT order_id FROM clean_orders))
UNION ALL SELECT 'Refunds larger than their order', (SELECT count(*) FROM clean_orders WHERE refund_gmv > gmv)
UNION ALL SELECT 'Night orders before launch', (SELECT count(*) FROM fact_orders WHERE is_night AND NOT since_launch)
UNION ALL SELECT 'Night orders from stores not open at night',
       (SELECT count(*) FROM fact_orders f JOIN stores s USING (store_id) WHERE f.is_night AND NOT s.night_enabled);

-- 4g. How wrong the night share would be if UTC rows were not converted.
CREATE TABLE utc_mistake AS
SELECT 100.0 * avg(CASE WHEN hour(CASE WHEN source_system = 'legacy_pos' THEN created_ist - INTERVAL 330 MINUTE ELSE created_ist END) < 4 THEN 1 ELSE 0 END) AS night_share_without_fix,
       100.0 * avg(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_share_with_fix
FROM orders_labelled WHERE since_launch;
