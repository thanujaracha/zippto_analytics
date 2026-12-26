"""Are the 12 answers right? Three independent checks."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from build import ROOT, SQL
from targets import FORBIDDEN, TARGETS


@pytest.fixture(scope="module")
def answers(con):
    return {f"q{i:02d}": con.sql((SQL / "questions" / f"q{i:02d}.sql").read_text(encoding="utf-8")).df() for i in range(1, 13)}


def test_answers_match_validation_targets(answers):
    for q, columns in TARGETS.items():
        for column, target in columns.items():
            targets = target if isinstance(target, list) else [target]
            decimals = max(len(str(t).split(".")[1]) if "." in str(t) else 0 for t in targets)
            assert [round(float(v), decimals) for v in answers[q][column]] == targets, f"{q} {column}"


def test_saved_results_are_up_to_date(answers, saved):
    for q, fresh in answers.items():
        pd.testing.assert_frame_equal(fresh, saved(q), check_dtype=False)


def test_answers_match_a_separate_pandas_calculation(con, raw_folder, answers):
    """Start again from the raw CSV in pandas, sharing no code with the SQL. City comes from the store table."""
    raw = pd.read_csv(raw_folder / "orders.csv")
    utc = raw.created_at.str.endswith("Z")
    raw["t"] = pd.to_datetime(raw.created_at.str.replace("T", " ").str.rstrip("Z"))
    raw.loc[utc, "t"] += pd.Timedelta(hours=5, minutes=30)
    assert answers["q10"].duplicate_rows[0] == raw.order_id.duplicated().sum()
    assert answers["q11"].utc_rows[0] == utc.sum()

    d = raw.drop_duplicates("order_id")
    d = d[~d.is_test].drop(columns="city").merge(pd.read_csv(raw_folder / "stores.csv"), on="store_id")
    back = d[d.status == "REFUNDED"].assign(order_id=lambda x: x.order_id.str[:-2]).set_index("order_id").gmv.abs()
    o = d[d.status == "DELIVERED"].copy()
    o["refund"] = o.order_id.map(back).fillna(0)
    assert answers["q01"].delivered_orders[0] == len(o)

    s = o[o.t >= "2026-09-28"].copy()
    s["night"] = s.t.dt.hour < 4
    s["rider"] = s.t.dt.hour.map(pd.read_csv(raw_folder / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order)
    s["m"] = 0.22 * (s.gmv - s.discount) + s.delivery_fee - s.rider - 7
    n, day = s[s.night], s[~s.night]
    per_city_cost = 4 * 56 * 2300

    net = (s.gmv - s.refund).groupby(s.city).sum().sort_values(ascending=False)
    assert list(answers["q02"].city) == list(net.index)
    np.testing.assert_allclose(answers["q02"].net_gmv, net)
    by_city = ((n.groupby("city").m.sum() - per_city_cost) / n.groupby("city").size()).sort_values()
    assert list(answers["q07"].city) == list(by_city.index)
    np.testing.assert_allclose(answers["q07"].night_margin, by_city)

    groups = pd.read_csv(raw_folder / "experiment_assignment.csv").set_index("customer_id").experiment_group
    rate = n.customer_id.map(groups).value_counts() / groups.value_counts()
    per_customer = n.customer_id.value_counts()
    cost = 4 * per_city_cost
    expected = {
        "q03": [100 * s.night.mean()], "q04": [n.gmv.mean(), day.gmv.mean()],
        "q05": [100 * (x.delivered_minutes <= x.promised_minutes).mean() for x in (n, day)],
        "q06": [(n.m.sum() - cost) / len(n), day.m.mean(),
                (n.m.sum() - 0.22 * n.refund.sum() - cost) / len(n), (day.m - 0.22 * day.refund).mean()],
        "q08": [100 * (per_customer >= 2).mean()],
        "q09": [100 * x.refund.sum() / x.gmv.sum() for x in (n, day)],
        "q12": [rate["free_delivery"], rate["control"], 100 * (rate["free_delivery"] / rate["control"] - 1)],
    }
    for q, values in expected.items():
        np.testing.assert_allclose(answers[q].iloc[0, :len(values)].astype(float), values, err_msg=q)


def test_no_answer_is_hardcoded():
    files = [f for folder in ("sql", "src", "app") for f in (Path(ROOT) / folder).rglob("*") if f.suffix in (".py", ".sql")]
    assert files
    found = [(f.name, v) for f in files for v in FORBIDDEN if v in f.read_text(encoding="utf-8")]
    assert not found
