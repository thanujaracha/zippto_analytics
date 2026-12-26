import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common as c

s, res = c.summary(), c.result("experiment_results").set_index("metric")
weekly, halves, checks = c.result("experiment_weekly"), c.result("experiment_halves").set_index("period"), c.result("experiment_checks")
money, freq = res.loc["Margin per assigned user (₹)"], res.loc["Night orders per assigned user"]
conv = res.loc["Users with a night order (share)"]

st.title("Free delivery experiment")
st.markdown(f"### {s['verdict']}: more orders, less profit")
a, b, d = st.columns(3)
a.metric("Night orders per user", f"{freq.free_delivery:.3f}", f"{freq.change_pct:+.1f}% vs control")
b.metric("Margin per user", c.rupees(money.free_delivery), f"{money.change_pct:+.1f}% vs control")
d.metric("Users who ordered at night", f"{conv.free_delivery:.1%}", f"{100 * conv.difference:+.2f} points, not significant" if not conv.significant
         else f"{100 * conv.difference:+.2f} points", delta_color="off" if not conv.significant else "normal")
st.markdown(f"On average, each user given free delivery earned Zippto **{c.rupees(abs(money.difference))} less** over 8 weeks than a control user "
            f"(95% interval: {c.rupees(abs(money.ci_high))} to {c.rupees(abs(money.ci_low))} less). Free delivery did not bring in more night "
            "customers. It made existing ones order more often, and that extra margin was smaller than the fees given up.")

st.subheader("1. Was the split fair?")
c.text_table(checks.assign(free_delivery=checks.free_delivery.map("{:,.5g}".format), control=checks.control.map("{:,.5g}".format),
                          p_value=checks.p_value.map("{:.3f}".format))
             .rename(columns={"check": "Check", "free_delivery": "Free delivery", "control": "Control", "p_value": "p-value"}))
st.caption("Large p-values mean no sign of a problem. The groups were the same size and ordered the same amount before launch.")

st.subheader("2. What did free delivery change?")
c.text_table(pd.DataFrame([{
    "Metric": x.Index, "Free delivery": f"{x.free_delivery:,.3f}", "Control": f"{x.control:,.3f}",
    "Difference (95% interval)": f"{x.difference:+,.3f} ({x.ci_low:+,.3f} to {x.ci_high:+,.3f})", "Change": f"{x.change_pct:+.1f}%",
    "Adjusted p-value": "< 0.001" if x.p_adjusted < 0.001 else f"{x.p_adjusted:.3f}", "Real effect?": "Yes" if x.significant else "Not proven"}
    for x in res.itertuples()]))
st.caption("Margin here is before store cost, which is fixed and the same whichever group a user is in. p-values are adjusted (Holm) because we test several metrics.")

st.subheader("3. Did the effect wear off?")
left, right = st.columns(2)


def weekly_chart(column, low, high, color, name, text, y_title):
    x = [f"Week {w}" for w in weekly.launch_week]
    fig = go.Figure(go.Scatter(
        x=x, y=weekly[column], mode="lines+markers", line=dict(color=color, width=2), marker_size=8,
        error_y=dict(type="data", symmetric=False, array=weekly[high] - weekly[column], arrayminus=weekly[column] - weekly[low], color=color, thickness=1),
        text=[text(r) for r in weekly.itertuples()], hovertemplate="%{x}<br>" + name + ": %{text}<extra></extra>"))
    fig.add_hline(y=0, line_color="#999999")
    c.show(fig, y_title=y_title)


with left:
    st.markdown("**Extra night orders from free delivery (%)**")
    weekly_chart("lift_pct", "lift_low", "lift_high", c.BLUE, "Lift", lambda r: f"{r.lift_pct:+.1f}% ({r.lift_low:+.1f} to {r.lift_high:+.1f})", "% vs control")
with right:
    st.markdown("**Margin gained or lost per user each week (₹)**")
    weekly_chart("margin_difference", "margin_low", "margin_high", c.RED, "Difference",
                 lambda r: f"{c.rupees(r.margin_difference)} ({c.rupees(r.margin_low)} to {c.rupees(r.margin_high)})", "₹ vs control")
first, second, fade = halves.loc["Weeks 1-4"], halves.loc["Weeks 5-8"], halves.loc["Fade (first minus second)"]
st.markdown(f"**Yes, this looks like a novelty effect.** The lift was {weekly.lift_pct.iloc[0]:.0f}% in week 1 and {abs(weekly.lift_pct.iloc[-1]):.0f}% in week 8. "
            f"Extra orders per user fell from {first.difference:.3f} in weeks 1-4 to {second.difference:.3f} in weeks 5-8, a drop that is very unlikely to be chance "
            f"(p {'< 0.001' if fade.p_value < 0.001 else f'= {fade.p_value:.3f}'}). The money lost per user grew as the extra orders faded.")

st.subheader("4. Could this result be wrong?")
st.markdown("""
- **The 8-week average hides the trend.** Because the lift is fading, the average overstates what free delivery would do in future.
- **Only two fees were tested**, ₹0 and ₹25. A smaller fee, such as ₹10, might do better. We can't tell from this data.
- **Longer-term value isn't measured.** Eight weeks can't show whether these users stay for longer.
- **Several metrics were tested**, which raises the chance of a false alarm. We adjusted for that and chose margin per user as the deciding metric.
- **Refunds are left out of the main margin.** Taking them off gives the same conclusion, as the "after refunds" row shows.
""")
with st.expander("How the numbers were calculated"):
    st.markdown(f"""
- **Users, not orders, are compared**, because users were assigned at random and one person's orders aren't independent. Users with no night orders count as zero.
- **Averages per user:** Welch's t-test, with interval = difference ± 1.96 standard errors.
- **Share of users who ordered:** two-proportion z-test.
- **Per-order figures** (order value, margin per order): bootstrap with {s['bootstrap_runs']:,} resamples of whole users.
- Code: `src/experiment.py`
""")
