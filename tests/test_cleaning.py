"""Is the data clean?"""


def one(con, sql):
    return con.execute(sql).fetchall()[0][0]


def test_no_duplicate_orders(con):
    assert one(con, "SELECT count(*) - count(DISTINCT order_id) FROM fact_orders") == 0


def test_no_test_orders(con):
    assert one(con, "SELECT count(*) FROM clean_orders WHERE is_test OR customer_id = 'C_TEST_QA'") == 0


def test_only_delivered_orders(con):
    assert one(con, "SELECT count(*) FROM clean_orders WHERE status <> 'DELIVERED'") == 0


def test_utc_rows_moved_exactly_330_minutes(con):
    wrong = one(con, """
        SELECT count(*) FROM raw_orders r JOIN orders_ist o USING (raw_row)
        WHERE date_diff('second', CAST(replace(replace(r.created_at, 'T', ' '), 'Z', '') AS TIMESTAMP), o.created_ist)
              <> CASE WHEN r.created_at LIKE '%Z' THEN 330 * 60 ELSE 0 END""")
    assert wrong == 0


def test_z_ending_and_legacy_pos_are_the_same_rows(con):
    assert one(con, "SELECT count(*) FROM raw_orders WHERE (created_at LIKE '%Z') <> (source_system = 'legacy_pos')") == 0


def test_copies_from_both_systems_show_the_same_ist_time(con):
    pairs, disagree = con.execute("""
        SELECT count(*), count(*) FILTER (t > 1) FROM (
          SELECT count(DISTINCT source_system) AS s, count(DISTINCT created_ist) AS t FROM orders_ist GROUP BY order_id
        ) WHERE s > 1""").fetchall()[0]
    assert pairs > 0 and disagree == 0


def test_every_refund_has_exactly_one_delivered_order(con):
    refunds = one(con, "SELECT count(*) FROM refunds")
    matched = one(con, "SELECT count(*) FROM refunds JOIN clean_orders USING (order_id)")
    assert refunds == matched == one(con, "SELECT count(*) FROM clean_orders WHERE refund_gmv > 0")
    assert one(con, "SELECT count(*) FROM clean_orders WHERE refund_gmv > gmv") == 0


def test_cities_are_clean_and_match_the_store(con):
    names = {r[0] for r in con.execute("SELECT DISTINCT city FROM fact_orders").fetchall()}
    assert names == {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
    assert one(con, """SELECT count(*) FROM fact_orders f JOIN stores s USING (store_id)
                       WHERE f.city IS DISTINCT FROM s.city""") == 0


def test_row_counts_add_up(con):
    steps = con.sql("SELECT * FROM cleaning_steps ORDER BY step").df()
    assert (steps.rows_before - steps.rows_removed == steps.rows_after).all()
    assert list(steps.rows_before[1:]) == list(steps.rows_after[:-1])
    assert steps.rows_before.iloc[0] == one(con, "SELECT count(*) FROM raw_orders")
    assert steps.rows_after.iloc[-1] == one(con, "SELECT count(*) FROM fact_orders")


def test_all_quality_checks_find_nothing(con):
    assert one(con, "SELECT sum(problems) FROM clean_checks") == 0
