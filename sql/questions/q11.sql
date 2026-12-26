-- How many raw rows have timestamps in UTC? (UTC rows end in Z; all come from legacy_pos)
SELECT count(*) AS utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z';
