import streamlit as st

import common as c
import memo

st.title("AI judgment")
st.caption("AI tool used: Claude Code.")
st.markdown(memo.AI_HELPED)
st.divider()
st.markdown((c.ROOT / "ai_log.md").read_text(encoding="utf-8").replace("# AI mistakes log", "## Where AI was wrong", 1).replace("\n## 1.", "\n### 1.").replace("\n## 2.", "\n### 2.").replace("\n## 3.", "\n### 3."))
