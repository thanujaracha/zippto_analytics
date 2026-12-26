-- STEP 1: load every file exactly as it arrived.
-- Orders are loaded as TEXT (all_varchar) so nothing is silently changed or dropped.
-- {data} is replaced by build.py with the folder that holds the unzipped files.

CREATE TABLE raw_orders AS
SELECT row_number() OVER () AS raw_row, *
FROM read_csv('{data}/orders.csv', all_varchar = true);

CREATE TABLE customers   AS SELECT * FROM read_csv('{data}/customers.csv');
CREATE TABLE stores      AS SELECT * FROM read_csv('{data}/stores.csv');
CREATE TABLE riders      AS SELECT * FROM read_csv('{data}/riders.csv');
CREATE TABLE assignment  AS SELECT * FROM read_csv('{data}/experiment_assignment.csv');
CREATE TABLE rider_costs AS SELECT * FROM read_csv('{data}/cost_rider_by_hour.csv');
CREATE TABLE costs       AS SELECT * FROM read_json('{data}/cost_sheet.json');

-- Fixed definitions from questions.md, kept in one place.
CREATE TABLE settings AS
SELECT TIMESTAMP '2026-08-03 00:00:00' AS data_start,   -- first Monday of the 16 weeks
       TIMESTAMP '2026-09-28 00:00:00' AS launch,       -- night delivery starts (IST)
       4                               AS night_end_hour;  -- night = 00:00 up to, not including, 04:00
