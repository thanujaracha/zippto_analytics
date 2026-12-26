"""Is the money right?"""
import duckdb
import pytest
from build import SQL
from targets import STORE_COST_TOTAL


def test_store_cost_total(con):
    allocated = con.execute("SELECT sum(store_cost) FROM fact_orders").fetchall()[0][0]
    unallocated = con.execute("SELECT sum(unallocated_cost) FROM store_nights").fetchall()[0][0]
    assert allocated + unallocated == pytest.approx(STORE_COST_TOTAL)


def test_one_order_by_hand(con):
    """Recalculate a few orders with plain arithmetic."""
    rows = con.execute("""SELECT gmv, discount, delivery_fee, order_hour, margin_before_store
                          FROM fact_orders ORDER BY order_id LIMIT 200""").fetchall()
    for gmv, discount, fee, hour, margin in rows:
        rider = 58 if hour < 4 else 42 if hour < 6 or hour >= 22 else 34
        assert margin == pytest.approx(0.22 * (gmv - discount) + fee - rider - 7)


def test_empty_store_night_still_costs_money():
    """Made-up example: 1 night store, 2 nights, but orders only on the second night."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE settings AS SELECT TIMESTAMP '2026-08-03' AS data_start, TIMESTAMP '2026-09-28' AS launch, 4 AS night_end_hour;
        CREATE TABLE stores AS SELECT 'S1' AS store_id, 'Mumbai' AS city, true AS night_enabled;
        CREATE TABLE assignment AS SELECT 'C1' AS customer_id, 'control' AS experiment_group;
        CREATE TABLE costs AS SELECT 0.22 AS gross_margin_on_goods, 7.0 AS packaging_cost_per_order,
                                     2300.0 AS night_store_cost_per_store_per_night_inr;
        CREATE TABLE rider_costs AS SELECT h AS hour, 58.0 AS rider_cost_per_order FROM range(24) t(h);
        CREATE TABLE clean_orders AS
          SELECT 'O' || i AS order_id, 'C1' AS customer_id, 'S1' AS store_id, 'Mumbai' AS city,
                 TIMESTAMP '2026-09-29 01:00:00' AS created_ist, 500.0 AS gmv, 0.0 AS discount, 25.0 AS delivery_fee,
                 NULL AS promo_code, 0.0 AS refund_gmv, 15.0 AS promised_minutes, 10.0 AS delivered_minutes
          FROM range(2) t(i);""")
    con.execute((SQL / "03_margin.sql").read_text(encoding="utf-8"))
    con.execute((SQL / "05_economics.sql").read_text(encoding="utf-8"))
    assert con.execute("SELECT sum(store_cost), sum(unallocated_cost) FROM store_nights").fetchall()[0] == (4600, 2300)
    assert con.execute("SELECT sum(store_cost) FROM fact_orders").fetchall()[0][0] == 2300
    before_store = 0.22 * 500 + 25 - 58 - 7                 # 70 per order
    expected = (2 * before_store - 4600) / 2                # both nights are paid for by 2 orders
    assert con.execute("SELECT margin FROM margin_bridge").fetchall()[0][0] == pytest.approx(expected)
    q6 = con.execute((SQL / "questions" / "q06.sql").read_text(encoding="utf-8")).fetchall()[0][0]
    q7 = con.execute((SQL / "questions" / "q07.sql").read_text(encoding="utf-8")).fetchall()[0][1]
    assert q6 == pytest.approx(expected) and q7 == pytest.approx(expected)
