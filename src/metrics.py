"""Dashboard numbers. The app and the tests both use these functions, so what is tested is what is shown."""
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
NIGHT_BAND = "Night 0-4"
# The data has no orders from 04:00 to 06:00, so there is no band for those hours.
BANDS = [NIGHT_BAND, "Morning 6-12", "Afternoon 12-17", "Evening 17-22", "Late evening 22-24"]
GROUPS = ["free_delivery", "control"]
FIRST_LAUNCH_WEEK, LAST_WEEK = 9, 16
BREAKDOWNS = {"city", "store_id", "order_hour", "hour_band", "week_no", "experiment_group"}


@dataclass
class Filters:
    """What the user picked. The defaults mean 'everything since launch'."""
    cities: list = field(default_factory=lambda: list(CITIES))
    bands: list = field(default_factory=lambda: list(BANDS))
    groups: list = field(default_factory=lambda: list(GROUPS))
    first_week: int = FIRST_LAUNCH_WEEK
    last_week: int = LAST_WEEK
    store: str | None = None


def connect():
    con = duckdb.connect()
    for name in ["fact_orders", "store_nights", "assignment"]:
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{(CLEAN / (name + '.parquet')).as_posix()}')")
    return con


def _where(f):
    """Turn the filters into SQL. Values go in as parameters (?), never pasted into the text."""
    sql = ("list_contains(?, city) AND list_contains(?, hour_band) AND list_contains(?, experiment_group) "
           "AND week_no BETWEEN ? AND ?")
    values = [f.cities, f.bands, f.groups, f.first_week, f.last_week]
    if f.store:
        sql += " AND store_id = ?"
        values.append(f.store)
    return sql, values


def empty_night_cost(con, f):
    """Store cost of nights with no orders. No order can carry it, so it is added to the total here."""
    if NIGHT_BAND not in f.bands or set(f.groups) != set(GROUPS):
        return 0.0  # an empty night belongs to neither experiment group
    sql = "SELECT coalesce(sum(unallocated_cost), 0) FROM store_nights WHERE list_contains(?, city) AND week_no BETWEEN ? AND ?"
    values = [f.cities, f.first_week, f.last_week]
    if f.store:
        sql += " AND store_id = ?"
        values.append(f.store)
    return con.execute(sql, values).fetchall()[0][0]


def kpis(con, f):
    """The headline numbers for the current filters. Returns None if no orders match."""
    where, values = _where(f)
    row = con.execute(f"""
        WITH picked AS (SELECT * FROM fact_orders WHERE {where}),
        customers AS (SELECT customer_id, count(*) AS n FROM picked GROUP BY customer_id)
        SELECT count(*) AS orders, sum(gmv) AS gmv, avg(gmv) AS aov, sum(margin) AS margin_total,
               sum(margin_strict) AS margin_strict_total,
               100.0 * avg(CASE WHEN on_time THEN 1 ELSE 0 END) AS on_time_pct,
               (SELECT 100.0 * count(*) FILTER (n >= 2) / count(*) FROM customers) AS repeat_pct
        FROM picked""", values).df().iloc[0].to_dict()
    if not row["orders"]:
        return None
    extra = empty_night_cost(con, f)
    row["margin_total"] -= extra
    row["margin_per_order"] = row["margin_total"] / row["orders"]
    row["margin_strict_per_order"] = (row["margin_strict_total"] - extra) / row["orders"]
    return row


def breakdown(con, f, by):
    """The same numbers split by one column, for charts and tables."""
    if by not in BREAKDOWNS:
        raise ValueError(f"Cannot split by {by}")
    where, values = _where(f)
    return con.execute(f"""
        WITH picked AS (SELECT * FROM fact_orders WHERE {where}),
        customers AS (SELECT {by} AS part, customer_id, count(*) AS n FROM picked GROUP BY ALL),
        repeats AS (SELECT part, 100.0 * count(*) FILTER (n >= 2) / count(*) AS repeat_pct FROM customers GROUP BY part)
        SELECT {by}, count(*) AS orders, sum(gmv) AS gmv, avg(gmv) AS aov, avg(margin) AS margin_per_order,
               max(repeat_pct) AS repeat_pct, 100.0 * avg(CASE WHEN on_time THEN 1 ELSE 0 END) AS on_time_pct
        FROM picked JOIN repeats ON repeats.part = picked.{by}
        GROUP BY {by} ORDER BY {by}""", values).df()
