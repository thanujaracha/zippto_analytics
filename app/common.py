"""Shared helpers for every page: data loading, number formats and chart style."""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import metrics

ROOT = metrics.ROOT
BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"
INK, MUTED, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#efefef"
GROUP_COLOR = {"free_delivery": BLUE, "control": ORANGE}
GROUP_NAME = {"free_delivery": "Free delivery", "control": "Control"}


@st.cache_resource
def _database():
    return metrics.connect()


def database():
    """Each page run gets its own cursor, so two visitors never share one."""
    return _database().cursor()


@st.cache_data
def result(name):
    """A table saved by src/build.py."""
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


@st.cache_data
def summary():
    return json.loads((ROOT / "results" / "experiment_summary.json").read_text(encoding="utf-8"))


def rupees(x, decimals=2):
    return f"{'-' if x < 0 else ''}₹{abs(x):,.{decimals}f}"


def big_rupees(x):
    """Indian style: lakh and crore."""
    sign, x = "-" if x < 0 else "", abs(x)
    if x >= 1e7:
        return f"{sign}₹{x / 1e7:.2f} cr"
    if x >= 1e5:
        return f"{sign}₹{x / 1e5:.2f} lakh"
    return f"{sign}₹{x:,.0f}"


def show(fig, height=340, y_title="", x_title="", legend=False):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=30, b=8), showlegend=legend, bargap=0.35,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK, size=13),
        legend=dict(orientation="h", y=1.12, x=0), hoverlabel=dict(bgcolor="white", font_color=INK))
    fig.update_xaxes(title=x_title, showgrid=False, linecolor=GRID, tickfont_color=MUTED, title_font_color=MUTED)
    fig.update_yaxes(title=y_title, gridcolor=GRID, zerolinecolor="#999999", tickfont_color=MUTED, title_font_color=MUTED)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def text_table(df):
    """A plain table that wraps long text, so nothing is cut off."""
    first = df.columns[0]
    st.table(df.assign(**{first: df[first].astype(str)}).set_index(first))


def bars(labels, values, texts, hover_name, colors=BLUE):
    """One bar per label, with its value written on it."""
    return go.Figure(go.Bar(
        x=labels, y=values, text=texts, textposition="outside", cliponaxis=False, marker_color=colors, marker_cornerradius=4,
        hovertemplate="%{x}<br>" + hover_name + ": %{text}<extra></extra>"))


def profit_colors(values):
    """Blue for profit, red for loss. The number on the bar says the same thing."""
    return [BLUE if v >= 0 else RED for v in values]
