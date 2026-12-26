import streamlit as st

import common as c

st.title("The 12 business questions")
st.caption("Each answer is calculated from the cleaned data by the query shown under it. Night = 00:00 up to 04:00 IST. Since launch = from 28 September 2026.")
answers = c.result("answer_table")
c.text_table(answers.rename(columns={"no": "No.", "question": "Question", "answer": "Answer", "query_file": "Query file"}))
st.subheader("Queries")
for r in answers.itertuples():
    with st.expander(f"Q{r.no}. {r.question}"):
        st.markdown(f"**{r.answer}**")
        st.code((c.ROOT / r.query_file).read_text(encoding="utf-8"), language="sql")
        st.dataframe(c.result(f"q{r.no:02d}"), hide_index=True)
