import streamlit as st

import memo

st.title("CFO memo")
left, _ = st.columns([3, 1])
with left:
    for heading, lines in memo.sections():
        st.subheader(heading)
        for line in lines:
            st.markdown(line)
