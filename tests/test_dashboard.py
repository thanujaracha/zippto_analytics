"""Does the dashboard show the same numbers as the answer table, and does every page open?"""
import metrics as m
import pytest
from build import ROOT


@pytest.fixture(scope="module")
def app_con():
    return m.connect()


def test_night_and_day_match_saved_answers(app_con, saved):
    night = m.kpis(app_con, m.Filters(bands=[m.NIGHT_BAND]))
    day = m.kpis(app_con, m.Filters(bands=[b for b in m.BANDS if b != m.NIGHT_BAND]))
    q3, q4, q5, q6, q8 = (saved(q).iloc[0] for q in ("q03", "q04", "q05", "q06", "q08"))
    assert night["orders"] == q3.night_orders and night["orders"] + day["orders"] == q3.all_orders
    assert night["aov"] == pytest.approx(q4.night_aov) and day["aov"] == pytest.approx(q4.day_aov)
    assert night["on_time_pct"] == pytest.approx(q5.night_on_time_pct) and day["on_time_pct"] == pytest.approx(q5.day_on_time_pct)
    assert night["margin_per_order"] == pytest.approx(q6.night_margin) and day["margin_per_order"] == pytest.approx(q6.day_margin)
    assert night["margin_strict_per_order"] == pytest.approx(q6.night_margin_after_refunds)
    assert night["repeat_pct"] == pytest.approx(q8.repeat_rate_pct)


def test_all_weeks_match_question_1(app_con, saved):
    assert m.kpis(app_con, m.Filters(first_week=1))["orders"] == saved("q01").delivered_orders[0]


def test_city_margin_matches_question_7(app_con, saved):
    for row in saved("q07").itertuples():
        k = m.kpis(app_con, m.Filters(cities=[row.city], bands=[m.NIGHT_BAND]))
        assert k["margin_per_order"] == pytest.approx(row.night_margin)


@pytest.mark.parametrize("by", sorted(m.BREAKDOWNS))
def test_parts_add_up_to_the_total(app_con, by):
    f = m.Filters()
    parts, total = m.breakdown(app_con, f, by), m.kpis(app_con, f)
    assert parts.orders.sum() == total["orders"] and parts.gmv.sum() == pytest.approx(total["gmv"])


def test_empty_selection_does_not_crash(app_con):
    assert m.kpis(app_con, m.Filters(bands=[m.NIGHT_BAND], first_week=1, last_week=2)) is None


@pytest.mark.parametrize("page", sorted(p.name for p in (ROOT / "app" / "views").glob("*.py")))
def test_every_page_opens(page):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "views" / page), default_timeout=60).run()
    assert not at.exception
    assert at.title or at.markdown


def open_overview():
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(ROOT / "app" / "views" / "overview.py"), default_timeout=60).run()


def tile(at, label):
    return next(x.value for x in at.metric if x.label == label)


def test_filters_change_the_tiles(app_con):
    at = open_overview()
    at.multiselect[0].set_value(["Mumbai"])
    at.multiselect[1].set_value([m.NIGHT_BAND])
    at.slider[0].set_value((10, 12))
    at.selectbox[0].set_value("control").run()
    assert not at.exception
    k = m.kpis(app_con, m.Filters(cities=["Mumbai"], bands=[m.NIGHT_BAND], first_week=10, last_week=12, groups=["control"]))
    assert tile(at, "Orders") == f"{k['orders']:,.0f}"


def test_drill_down_city_store_hour():
    at = open_overview()
    at.selectbox[1].set_value("Hyderabad").run()
    assert list(at.dataframe[0].value["Store"])[0].startswith("SHYD")
    at.selectbox[2].set_value("SHYD00").run()
    assert not at.exception and "Hour" in at.dataframe[0].value.columns


def test_message_when_nothing_matches():
    at = open_overview()
    at.multiselect[1].set_value([m.NIGHT_BAND])
    at.slider[0].set_value((1, 4)).run()
    assert not at.exception and at.info
