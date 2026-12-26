-- How many duplicate order rows did you remove?
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM raw_orders;
