"""Free-delivery experiment (M4). Everything is measured per USER, because users were randomised, not orders."""
import numpy as np
import pandas as pd
from scipy import stats

FREE, CONTROL = "free_delivery", "control"
Z95 = 1.96          # 95% confidence interval = estimate +/- 1.96 standard errors
BOOTSTRAP_RUNS = 2000
SEED = 42           # fixed, so the build gives the same numbers every time


def load_users(con):
    """One row per assigned user. Users with no orders stay in, with zeros."""
    return con.sql("""
        SELECT a.customer_id, a.experiment_group AS grp, c.city,
               count(f.order_id) FILTER (NOT f.since_launch)                      AS pre_orders,
               coalesce(sum(f.gmv) FILTER (NOT f.since_launch), 0)                AS pre_gmv,
               count(f.order_id) FILTER (f.since_launch AND f.is_night)           AS night_orders,
               count(f.order_id) FILTER (f.since_launch AND NOT f.is_night)       AS day_orders,
               coalesce(sum(f.gmv) FILTER (f.since_launch AND f.is_night), 0)     AS night_gmv,
               coalesce(sum(f.margin_before_store) FILTER (f.since_launch AND f.is_night), 0) AS night_margin,
               coalesce(sum(f.margin_before_store - (f.margin - f.margin_strict))
                        FILTER (f.since_launch AND f.is_night), 0)                AS night_margin_strict,
               count(f.order_id) FILTER (f.is_night AND f.week_no BETWEEN 9 AND 12)  AS night_first_half,
               count(f.order_id) FILTER (f.is_night AND f.week_no BETWEEN 13 AND 16) AS night_second_half
        FROM assignment a
        JOIN customers c USING (customer_id)
        LEFT JOIN fact_orders f USING (customer_id)
        GROUP BY ALL ORDER BY a.customer_id
    """).df()


def compare_means(free, control):
    """Difference in averages (free minus control), its 95% interval and Welch's t-test p-value."""
    diff = free.mean() - control.mean()
    se = np.sqrt(free.var(ddof=1) / len(free) + control.var(ddof=1) / len(control))
    return {"free_delivery": free.mean(), "control": control.mean(), "difference": diff,
            "ci_low": diff - Z95 * se, "ci_high": diff + Z95 * se,
            "p_value": stats.ttest_ind(free, control, equal_var=False).pvalue}


def compare_shares(free, control):
    """Two-proportion z-test for yes/no outcomes such as 'ordered at night at least once'."""
    p1, p0, n1, n0 = free.mean(), control.mean(), len(free), len(control)
    pooled = (free.sum() + control.sum()) / (n1 + n0)
    z = (p1 - p0) / np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0))
    se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
    return {"free_delivery": p1, "control": p0, "difference": p1 - p0,
            "ci_low": p1 - p0 - Z95 * se, "ci_high": p1 - p0 + Z95 * se,
            "p_value": 2 * stats.norm.sf(abs(z))}


def bootstrap_ratio(free, control, top, bottom):
    """Compare a ratio such as GMV per order. Whole USERS are resampled, so repeat orders by
    one person stay together. The p-value uses the spread of the resampled differences."""
    rng = np.random.default_rng(SEED)

    def resample(df):
        # Users with zero orders add nothing to either sum, so only users with orders are needed.
        d = df[df[bottom] > 0]
        t, b = d[top].to_numpy(float), d[bottom].to_numpy(float)
        out = np.empty(BOOTSTRAP_RUNS)
        for i in range(BOOTSTRAP_RUNS):
            pick = rng.integers(0, len(d), len(d))
            out[i] = t[pick].sum() / b[pick].sum()
        return t.sum() / b.sum(), out

    r1, b1 = resample(free)
    r0, b0 = resample(control)
    spread = b1 - b0
    low, high = np.percentile(spread, [2.5, 97.5])
    return {"free_delivery": r1, "control": r0, "difference": r1 - r0, "ci_low": low, "ci_high": high,
            "p_value": 2 * stats.norm.sf(abs((r1 - r0) / spread.std(ddof=1)))}


def holm(p_values):
    """Holm correction: testing several metrics raises the chance of a false alarm, so p-values go up."""
    p = np.asarray(p_values, float)
    order, m, running = np.argsort(p), len(p), 0.0
    adjusted = np.empty(m)
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def randomisation_checks(users):
    """Were the groups equal BEFORE launch? Large p-values mean no sign of a problem."""
    n = users.grp.value_counts()
    f, c = users[users.grp == FREE], users[users.grp == CONTROL]
    city = pd.crosstab(users.city, users.grp)
    rows = [
        {"check": "Group sizes (expected 50/50)", "free_delivery": n[FREE], "control": n[CONTROL],
         "p_value": stats.chisquare([n[FREE], n[CONTROL]]).pvalue},
        {"check": "Orders per user before launch", "free_delivery": f.pre_orders.mean(), "control": c.pre_orders.mean(),
         "p_value": stats.ttest_ind(f.pre_orders, c.pre_orders, equal_var=False).pvalue},
        {"check": "GMV per user before launch (₹)", "free_delivery": f.pre_gmv.mean(), "control": c.pre_gmv.mean(),
         "p_value": stats.ttest_ind(f.pre_gmv, c.pre_gmv, equal_var=False).pvalue},
    ]
    p_city = stats.chi2_contingency(city).pvalue
    for name, r in city.iterrows():
        rows.append({"check": f"Share of users in {name} (%)", "free_delivery": 100 * r[FREE] / n[FREE],
                     "control": 100 * r[CONTROL] / n[CONTROL], "p_value": p_city})
    return pd.DataFrame(rows)


def main_results(users):
    f, c = users[users.grp == FREE], users[users.grp == CONTROL]
    tests = [
        ("Margin per assigned user (₹)", "Decides the verdict", compare_means(f.night_margin, c.night_margin)),
        ("Margin per assigned user after refunds (₹)", "Stricter check", compare_means(f.night_margin_strict, c.night_margin_strict)),
        ("Night orders per assigned user", "Frequency", compare_means(f.night_orders, c.night_orders)),
        ("Users with a night order (share)", "Conversion", compare_shares(f.night_orders > 0, c.night_orders > 0)),
        ("Night orders per night customer", "Frequency", bootstrap_ratio(f.assign(one=(f.night_orders > 0) * 1), c.assign(one=(c.night_orders > 0) * 1), "night_orders", "one")),
        ("Average night order value (₹)", "AOV", bootstrap_ratio(f, c, "night_gmv", "night_orders")),
        ("Margin per night order (₹)", "Margin", bootstrap_ratio(f, c, "night_margin", "night_orders")),
    ]
    table = pd.DataFrame([{"metric": m, "role": r, **t} for m, r, t in tests])
    table["change_pct"] = 100 * table.difference / table.control
    table["p_adjusted"] = holm(table.p_value)
    table["significant"] = table.p_adjusted < 0.05
    return table


def weekly_effect(con, users):
    """Lift for each launch week, to see whether the effect wears off."""
    weekly = con.sql("""
        SELECT customer_id, week_no, count(*) AS orders, sum(margin_before_store) AS margin
        FROM fact_orders WHERE is_night AND since_launch GROUP BY ALL
    """).df()
    group_of = users.set_index("customer_id").grp
    rows = []
    for week, d in weekly.groupby("week_no"):
        d = d.set_index("customer_id")
        orders = d.orders.reindex(group_of.index, fill_value=0)
        margin = d.margin.reindex(group_of.index, fill_value=0.0)
        f, c = orders[group_of == FREE], orders[group_of == CONTROL]
        m1, m0 = f.mean(), c.mean()
        # Standard error of log(ratio): the usual way to get an interval for a % lift.
        se = np.sqrt(f.var(ddof=1) / len(f) / m1**2 + c.var(ddof=1) / len(c) / m0**2)
        money = compare_means(margin[group_of == FREE], margin[group_of == CONTROL])
        rows.append({"launch_week": int(week) - 8, "free_delivery": m1, "control": m0,
                     "lift_pct": 100 * (m1 / m0 - 1),
                     "lift_low": 100 * (m1 / m0 * np.exp(-Z95 * se) - 1),
                     "lift_high": 100 * (m1 / m0 * np.exp(Z95 * se) - 1),
                     "margin_difference": money["difference"],
                     "margin_low": money["ci_low"], "margin_high": money["ci_high"]})
    return pd.DataFrame(rows)


def halves(users):
    """Is the extra-orders effect smaller in weeks 5-8 than in weeks 1-4?"""
    f, c = users[users.grp == FREE], users[users.grp == CONTROL]
    first = compare_means(f.night_first_half, c.night_first_half)
    second = compare_means(f.night_second_half, c.night_second_half)
    fade = compare_means(f.night_first_half - f.night_second_half, c.night_first_half - c.night_second_half)
    return pd.DataFrame([{"period": "Weeks 1-4", **first}, {"period": "Weeks 5-8", **second},
                         {"period": "Fade (first minus second)", **fade}])


def city_scenario(con, users):
    """Estimated 8-week night profit per city if EVERY user behaved like control (pays the fee)
    or like free delivery. Interval covers user-to-user variation only."""
    cost = con.sql("SELECT city, sum(store_cost) AS cost FROM store_nights GROUP BY city").df().set_index("city").cost
    rows = []
    for (city, grp), d in users.groupby(["city", "grp"]):
        n = (users.city == city).sum()
        mean, se = d.night_margin.mean(), d.night_margin.std(ddof=1) / np.sqrt(len(d))
        rows.append({"city": city, "scenario": "Everyone pays the fee" if grp == CONTROL else "Free for everyone",
                     "profit": n * mean - cost[city], "profit_low": n * (mean - Z95 * se) - cost[city],
                     "profit_high": n * (mean + Z95 * se) - cost[city]})
    return pd.DataFrame(rows)


def run(con):
    users = load_users(con)
    results = main_results(users)
    margin = results.iloc[0]
    if margin.ci_high < 0:
        verdict = "Free delivery loses money"
    elif margin.ci_low > 0:
        verdict = "Free delivery makes money"
    else:
        verdict = "The profit effect is unclear"
    summary = {"verdict": verdict, "bootstrap_runs": BOOTSTRAP_RUNS,
               "users_free_delivery": int((users.grp == FREE).sum()), "users_control": int((users.grp == CONTROL).sum()),
               "margin_difference": margin.difference, "margin_low": margin.ci_low, "margin_high": margin.ci_high}
    return {"summary": summary, "tables": {
        "experiment_checks": randomisation_checks(users), "experiment_results": results,
        "experiment_weekly": weekly_effect(con, users), "experiment_halves": halves(users),
        "city_scenario": city_scenario(con, users)}}
