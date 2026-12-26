"""Text of the CFO memo and AI judgment page. The dashboard and the PDF both use it.
Every number is read from results/, so the memo can't disagree with the analysis."""
import json
from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"
KEEP, PAUSE = ["Bengaluru", "Mumbai"], ["Gurugram", "Hyderabad"]


def _read(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def rs(x, decimals=2):
    return f"{'-' if x < 0 else ''}₹{abs(x):,.{decimals}f}"


def lakh(x):
    return f"{'-' if x < 0 else ''}₹{abs(x) / 1e5:.1f} lakh"


def numbers():
    """Everything the memo quotes."""
    summary = json.loads((RESULTS / "experiment_summary.json").read_text(encoding="utf-8"))
    bridge, be = _read("margin_bridge").set_index("period"), _read("break_even").set_index("city")
    results, weekly = _read("experiment_results").set_index("metric"), _read("experiment_weekly")
    plan = _read("city_scenario")
    plan = plan[plan.scenario == "Everyone pays the fee"].set_index("city")
    if summary["verdict"] != "Free delivery loses money" or plan.profit[PAUSE].max() > 0:
        raise ValueError("The results no longer support this memo. Rewrite the recommendation.")
    return summary, bridge, be, results, weekly, plan


def sections():
    s, bridge, be, results, weekly, plan = numbers()
    night, day = bridge.loc["Night"], bridge.loc["Day"]
    orders = results.loc["Night orders per assigned user"]
    target = be.break_even_paid[KEEP].max()
    now, after = be.night_profit.sum(), plan.profit[KEEP].sum()
    mumbai = plan.loc["Mumbai"]
    return [
        ("Decision", [
            "**Stop free night delivery in all cities. Keep nights open in Bengaluru and Mumbai with the ₹25 fee. Pause nights in Gurugram and Hyderabad.** "
            f"Review after 4 weeks, and keep a city open only if its stores average at least {target:.0f} paid orders a night.",
            f"Over 8 weeks, nights lost {lakh(abs(now))}. We estimate this plan would have made about {lakh(after)} instead.",
        ]),
        ("Three pieces of evidence", [
            f"**1. Night orders lose money.** Each one loses {rs(abs(night.margin))}, while a day order earns {rs(day.margin)}. A night order earns "
            f"{rs(night.margin_before_store)} before store cost, but night stores cost {rs(night.store_cost)} per order.",
            f"**2. Free delivery buys orders, not profit.** It raised night orders per user by {orders.change_pct:.1f}%, but cut margin per user by "
            f"{rs(abs(s['margin_difference']))} (95% interval: {rs(abs(s['margin_high']))} to {rs(abs(s['margin_low']))}). The extra orders also faded, from "
            f"{weekly.lift_pct.iloc[0]:.0f}% in week 1 to {abs(weekly.lift_pct.iloc[-1]):.0f}% in week 8.",
            f"**3. Only two cities have enough orders.** A store needs about {target:.0f} paid orders a night to cover its cost. Bengaluru averages "
            f"{be.orders_per_store_night['Bengaluru']:.0f} and Mumbai {be.orders_per_store_night['Mumbai']:.0f}. Gurugram ({be.orders_per_store_night['Gurugram']:.0f}) "
            f"and Hyderabad ({be.orders_per_store_night['Hyderabad']:.0f}) are far below.",
        ]),
        ("Risks", [
            f"- **Mumbai is close to the line.** With the fee, our 8-week estimate runs from {rs(mumbai.profit_low, 0)} to {rs(mumbai.profit_high, 0)}, so it could still lose money. That is why we review it.",
            "- **Some customers may leave** when free delivery ends. The estimate assumes they behave like the control group, who always paid.",
            "- **Pausing two cities could cost some day orders** from night customers. We haven't measured this.",
            "- **Savings need stores to really close at night.** If staff or rent must still be paid, pausing saves less.",
            f"- **Refunds make nights slightly worse.** Counting them, a night order loses {rs(abs(night.margin_strict))}. The decision stays the same.",
        ]),
        ("What Growth gets right", [
            f"Night customers do come back: {_read('q08').repeat_rate_pct[0]:.0f}% ordered at night more than once. But free delivery didn't create that habit. "
            "It brought in almost no extra night customers, and people who paid the fee came back too.",
        ]),
    ]


AI_HELPED = """
## Where AI helped

- **Exploring the data:** listing every status, city spelling, time format and duplicate in minutes.
- **Writing code:** first drafts of the SQL, statistics, tests, dashboard and this text.
- **Asking questions first:** it raised choices we had to make, such as how to treat refunds in margin and whether a refund belongs to the night of its order.

## How the AI's work was checked

- **Two separate calculations:** all 12 answers are calculated once in SQL and again in pandas from the raw file, without sharing code.
- **Targets set before the build:** first-pass answers were written down in the plan, and the build had to match them or explain why not.
- **Automated tests:** they cover duplicates, time zones, refunds, store cost and dashboard numbers. One test fails if an answer is typed into the code.
- **A test of the statistics:** splitting the control group into two random halves many times gives a "significant" result only about 5% of the time, as it should.
"""
