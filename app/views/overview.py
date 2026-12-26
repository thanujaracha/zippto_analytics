import plotly.graph_objects as go
import streamlit as st

import common as c
import metrics as m

st.title("🦉 Zippto Night Owl")
st.caption("Are midnight-to-4 AM orders making or losing money? Cleaned, delivered orders only. All times in IST.")

bridge = c.result("margin_bridge").set_index("period")
st.markdown(f"#### Losing money: each night order loses {c.rupees(abs(bridge.margin['Night']))}, while each day order earns {c.rupees(bridge.margin['Day'])}")
st.caption("Averages since launch. The numbers below follow your filters.")

# --- Filters: one row above everything ---
con = c.database()
a, b, w, g = st.columns([1.2, 1.4, 1.2, 1])
cities = a.multiselect("City", m.CITIES, placeholder="All cities")
bands = b.multiselect("Hour band", m.BANDS, placeholder="All hours")
weeks = w.slider("Weeks", 1, m.LAST_WEEK, (m.FIRST_LAUNCH_WEEK, m.LAST_WEEK), help="Night delivery starts in week 9.")
group = g.selectbox("Experiment group", ["Both", *m.GROUPS], format_func=lambda x: c.GROUP_NAME.get(x, x))
filters = m.Filters(cities=cities or m.CITIES, bands=bands or m.BANDS, first_week=weeks[0], last_week=weeks[1],
                    groups=m.GROUPS if group == "Both" else [group])

k = m.kpis(con, filters)
if k is None:
    st.info("No orders match these filters. Night delivery only exists from week 9 onwards.")
    st.stop()

# --- Headline numbers ---
tiles = [*st.columns(3), *st.columns(3)]  # two rows of three, so numbers fit on a small screen
tiles[0].metric("Orders", f"{k['orders']:,.0f}")
tiles[1].metric("GMV", c.big_rupees(k["gmv"]))
tiles[2].metric("Average order value", c.rupees(k["aov"]))
tiles[3].metric("Margin per order", c.rupees(k["margin_per_order"]),
                help="After discounts, rider, packaging and night store cost. Refunds are left out, as in the cost sheet.")
tiles[4].metric("Repeat rate", f"{k['repeat_pct']:.1f}%", help="Of customers in this selection, the share with 2 or more orders in it.")
tiles[5].metric("On-time", f"{k['on_time_pct']:.1f}%",
                help="Night orders are promised in 15 minutes and day orders in 10, so the two aren't directly comparable.")
st.caption(f"Total margin {c.big_rupees(k['margin_total'])}. If refunds are also taken off, margin per order is "
           f"{c.rupees(k['margin_strict_per_order'])}.")

# --- Trend and split ---
MEASURES = {
    "Margin per order": ("margin_per_order", c.rupees), "Orders": ("orders", lambda v: f"{v:,.0f}"),
    "GMV": ("gmv", c.big_rupees), "Average order value": ("aov", c.rupees),
    "Repeat rate": ("repeat_pct", lambda v: f"{v:.1f}%"), "On-time": ("on_time_pct", lambda v: f"{v:.1f}%"),
}
st.divider()
measure = st.radio("Show in the charts", list(MEASURES), horizontal=True)
column, fmt = MEASURES[measure]

left, right = st.columns(2)
with left:
    st.subheader(f"{measure} by week")
    d = m.breakdown(con, filters, "week_no")
    fig = go.Figure(go.Scatter(
        x=d.week_no, y=d[column], mode="lines+markers", line=dict(color=c.BLUE, width=2), marker_size=8,
        text=[fmt(v) for v in d[column]], hovertemplate="Week %{x}<br>" + measure + ": %{text}<extra></extra>"))
    if weeks[0] < m.FIRST_LAUNCH_WEEK <= weeks[1]:
        fig.add_vline(x=m.FIRST_LAUNCH_WEEK - 0.5, line_dash="dot", line_color=c.MUTED, annotation_text="Night launch")
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(rangemode="tozero")  # start at zero so small changes don't look big
    c.show(fig, x_title="Week")
with right:
    st.subheader(f"{measure} by hour band")
    d = m.breakdown(con, filters, "hour_band").set_index("hour_band").reindex([x for x in m.BANDS if x in filters.bands]).dropna().reset_index()
    colors = c.profit_colors(d[column]) if column == "margin_per_order" else c.BLUE
    c.show(c.bars(d.hour_band.str.replace(r" (?=\d)", "<br>", regex=True), d[column], [fmt(v) for v in d[column]], measure, colors))

# --- Drill-down: city, then store, then hour ---
st.divider()
st.subheader("Drill down: city → store → hour")
p1, p2, _ = st.columns([1, 1, 2])
city = p1.selectbox("1. Pick a city to see its stores", ["All cities", *filters.cities])
store = "All stores"
level, chosen = "city", filters
if city != "All cities":
    level, chosen = "store_id", m.Filters(**{**filters.__dict__, "cities": [city]})
    store = p2.selectbox("2. Pick a store to see its hours", ["All stores", *m.breakdown(con, chosen, "store_id").store_id])
    if store != "All stores":
        level, chosen = "order_hour", m.Filters(**{**chosen.__dict__, "store": store})
d = m.breakdown(con, chosen, level)
labels = [f"{h:02d}:00" for h in d[level]] if level == "order_hour" else d[level]
colors = c.profit_colors(d[column]) if column == "margin_per_order" else c.BLUE
c.show(c.bars(labels, d[column], [fmt(v) for v in d[column]], measure, colors))
st.dataframe(
    d.rename(columns={level: {"city": "City", "store_id": "Store", "order_hour": "Hour"}[level], "orders": "Orders",
                      "gmv": "GMV (₹)", "aov": "AOV (₹)", "margin_per_order": "Margin per order (₹)",
                      "repeat_pct": "Repeat rate (%)", "on_time_pct": "On-time (%)"}),
    hide_index=True, width="stretch",
    column_config={"GMV (₹)": st.column_config.NumberColumn(format="localized"),
                   **{x: st.column_config.NumberColumn(format="%.2f") for x in
                      ["AOV (₹)", "Margin per order (₹)", "Repeat rate (%)", "On-time (%)"]}})
