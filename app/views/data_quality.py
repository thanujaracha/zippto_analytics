import streamlit as st

import common as c

steps, issues, utc = c.result("cleaning_steps"), c.result("quality_issues"), c.result("utc_mistake").iloc[0]
st.title("Data quality")
a, b, d = st.columns(3)
a.metric("Raw rows", f"{steps.rows_before.iloc[0]:,}")
b.metric("Rows removed or moved", f"{steps.rows_removed.sum():,}")
d.metric("Clean delivered orders", f"{steps.rows_after.iloc[-1]:,}")

st.subheader("Issues found and fixed")
c.text_table(issues.assign(rows_affected=issues.rows_affected.map("{:,}".format)).rename(
    columns={"no": "No.", "issue": "Issue", "rows_affected": "Raw rows affected", "fix": "Fix", "why_it_matters": "Why it matters"}))
st.caption("One row can have more than one issue, so these counts don't add up to the rows removed.")

st.subheader("Rows before and after each step")
st.dataframe(steps.rename(columns={"step": "Step", "action": "Action", "rows_before": "Rows before", "rows_removed": "Rows removed", "rows_after": "Rows after"}),
             hide_index=True, width="stretch", column_config={x: st.column_config.NumberColumn(format="localized") for x in ["Rows before", "Rows removed", "Rows after"]})

st.subheader("Why the time fix matters most")
st.markdown(f"If the UTC rows weren't moved to IST, nights would look like **{utc.night_share_without_fix:.1f}%** of orders since launch. "
            f"The correct figure is **{utc.night_share_with_fix:.1f}%**.")

left, right = st.columns(2)
with left:
    st.subheader("City spellings")
    st.dataframe(c.result("city_spellings").rename(columns={"raw_spelling": "Raw spelling", "has_hidden_space": "Hidden space at the end?", "fixed_to": "Fixed to", "raw_rows": "Raw rows"}),
                 hide_index=True, width="stretch")
with right:
    st.subheader("What the duplicates were")
    st.dataframe(c.result("duplicate_breakdown").rename(columns={"row_type": "Type", "is_test": "Test order?", "duplicates_removed": "Duplicates removed"}),
                 hide_index=True, width="stretch")
    both = c.result("duplicate_source").set_index("source").duplicates_removed["Copies from both systems"]
    st.caption(f"Duplicates share an order_id. In {both:,} cases the two copies came from different systems, one in IST and one in UTC. "
               "Comparing raw rows would miss those, so we match on order_id.")
    st.subheader("Checks on the clean data")
    checks = c.result("clean_checks")
    c.text_table(checks.assign(result=checks.problems.map(lambda n: "✅ None" if n == 0 else f"❌ {n:,}"))[["check_name", "result"]]
                 .rename(columns={"check_name": "Check", "result": "Problems"}))
with st.expander("See the cleaning SQL"):
    st.code((c.ROOT / "sql" / "02_clean.sql").read_text(encoding="utf-8"), language="sql")
