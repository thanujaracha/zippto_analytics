import plotly.graph_objects as go
import streamlit as st

import common as c
import metrics as m

bridge = c.result("margin_bridge").set_index("period")
night, day = bridge.loc["Night"], bridge.loc["Day"]
be = c.result("break_even")

st.title("Unit economics")
st.markdown(f"**Are night orders margin-positive? No.** Each night order loses **{c.rupees(abs(night.margin))}**, while each day order "
            f"earns **{c.rupees(day.margin)}**. Before store cost a night order does earn {c.rupees(night.margin_before_store)}, "
            f"but keeping stores open costs {c.rupees(night.store_cost)} per night order.")

st.subheader("From order value to margin (average per order, since launch)")
pick = st.radio("Period", ["Night", "Day"], horizontal=True, label_visibility="collapsed")
r = bridge.loc[pick]
steps = [("22% of GMV after discount", r.goods_margin, "relative"), ("Delivery fee", r.delivery_fee, "relative"),
         ("Net revenue", r.net_revenue, "total"), ("Rider", -r.rider_cost, "relative"), ("Packaging", -r.packaging_cost, "relative"),
         ("Night store cost", -r.store_cost, "relative"), ("Margin", r.margin, "total")]
fig = go.Figure(go.Waterfall(
    x=[s[0] for s in steps], y=[s[1] for s in steps], measure=[s[2] for s in steps], text=[c.rupees(s[1]) for s in steps],
    textposition="outside", cliponaxis=False, connector_line_color=c.GRID, increasing_marker_color=c.BLUE,
    decreasing_marker_color=c.RED, totals_marker_color="#666666", hovertemplate="%{x}: %{text}<extra></extra>"))
c.show(fig, height=380, y_title="₹ per order")
st.caption(f"Starts from an average order of {c.rupees(r.gmv)} with {c.rupees(r.discount)} discount. Refunds are left out because the cost "
           f"sheet's formula leaves them out. Taking off the lost margin on refunds gives {c.rupees(r.margin_strict)}.")

st.subheader("Margin per order by city and hour band")
grid = c.result("margin_city_band").pivot(index="city", columns="hour_band", values="margin").loc[m.CITIES, m.BANDS]
top = grid.abs().to_numpy().max()
fig = go.Figure(go.Heatmap(
    z=grid, x=grid.columns, y=grid.index, zmin=-top, zmax=top, colorscale=[[0, c.RED], [0.5, c.NEUTRAL], [1, c.BLUE]],
    text=grid.map(c.rupees), texttemplate="%{text}", xgap=2, ygap=2, showscale=False,
    hovertemplate="%{y}, %{x}<br>Margin per order: %{text}<extra></extra>"))
fig.update_yaxes(autorange="reversed")
c.show(fig, height=300)
st.caption("There are no orders between 4 and 6 AM. Nights are the only loss-making band, and the loss is far bigger in Gurugram and Hyderabad.")

st.subheader("How many orders does a night store need?")
fig = go.Figure()
fig.add_bar(name="Orders per store per night now", x=be.city, y=be.orders_per_store_night, marker_color=c.BLUE, marker_cornerradius=4,
            text=be.orders_per_store_night.map("{:.1f}".format), textposition="outside", cliponaxis=False)
fig.add_bar(name="Needed to break even if everyone pays the fee", x=be.city, y=be.break_even_paid, marker_color=c.ORANGE, marker_cornerradius=4,
            text=be.break_even_paid.map("{:.1f}".format), textposition="outside", cliponaxis=False)
c.show(fig, legend=True, y_title="Orders per store per night")
st.dataframe(be.rename(columns={
    "city": "City", "store_nights": "Store-nights", "orders_per_store_night": "Orders per store-night", "margin_before_store_now": "Margin before store cost now (₹)",
    "margin_before_store_paid": "Same, if the fee is paid (₹)", "break_even_now": "Break-even orders now", "break_even_paid": "Break-even orders if paid",
    "night_profit": "8-week night profit (₹)"}).round(1), hide_index=True, width="stretch")
