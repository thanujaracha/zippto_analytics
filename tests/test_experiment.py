"""Do the statistics behave as they should?"""
import experiment as ex
import numpy as np
import pytest


def test_every_assigned_user_is_counted(con):
    users = ex.load_users(con)
    assert len(users) == users.customer_id.nunique() == con.execute("SELECT count(*) FROM assignment").fetchall()[0][0]


def test_saved_verdict_follows_the_interval(saved):
    import json
    from build import RESULTS
    s = json.loads((RESULTS / "experiment_summary.json").read_text(encoding="utf-8"))
    expected = ("Free delivery loses money" if s["margin_high"] < 0 else
                "Free delivery makes money" if s["margin_low"] > 0 else "The profit effect is unclear")
    assert s["verdict"] == expected


def test_no_false_alarm_when_groups_are_the_same(con):
    """Split control users at random into two fake groups many times: about 5% should look 'significant'."""
    users = ex.load_users(con)
    margin = users[users.grp == ex.CONTROL].night_margin.to_numpy()
    rng, alarms, runs = np.random.default_rng(1), 0, 400
    for _ in range(runs):
        pick = rng.random(len(margin)) < 0.5
        alarms += ex.compare_means(margin[pick], margin[~pick])["p_value"] < 0.05
    assert 0.02 < alarms / runs < 0.09


def test_holm_example():
    assert ex.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
