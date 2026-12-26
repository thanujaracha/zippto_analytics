"""Zippto Night Owl dashboard. Run: .venv\\Scripts\\python.exe -m streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
for folder in (HERE, HERE.parent / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")

st.navigation([
    st.Page("views/overview.py", title="Overview", icon="📊", default=True),
    st.Page("views/cfo_memo.py", title="CFO memo", icon="📝"),
    st.Page("views/unit_economics.py", title="Unit economics", icon="💰"),
    st.Page("views/experiment_page.py", title="Experiment", icon="🧪"),
    st.Page("views/questions.py", title="12 questions", icon="❓"),
    st.Page("views/data_quality.py", title="Data quality", icon="🧹"),
    st.Page("views/ai_judgment.py", title="AI judgment", icon="🤖"),
]).run()
