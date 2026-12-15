"""Explore changes in a second dataset, separate from the editable COVID-19 totals."""

import pandas as pd
import streamlit as st

from app_model.session import require_login
from app_model.trends import CountryComparison, MEASURES
from fetch_indicators import OUTPUT, SERIES

st.set_page_config(page_title="Compare countries", layout="centered")
require_login()
st.title("Compare countries")

try:
    data = pd.read_csv(OUTPUT)
    countries = sorted(data["country"].unique())
    years = sorted(data["year"].unique())
    if len(countries) < 2 or len(years) < 2 or not set(SERIES).issubset(data):
        raise ValueError
except (OSError, KeyError, ValueError):
    st.error("The comparison data is unavailable. Run python fetch_indicators.py to refresh it.")
    st.stop()

measure = st.selectbox("Indicator", list(MEASURES))
left, right = st.columns(2)
first = left.selectbox("First country", countries, index=countries.index("Nigeria") if "Nigeria" in countries else 0)
others = [name for name in countries if name != first]
second = right.selectbox("Second country", others, index=others.index("UAE") if "UAE" in others else 0)
start, end = st.slider("Years", int(years[0]), int(years[-1]), (int(years[0]), int(years[-1])))
if start == end:
    st.info("Move one end of the slider to compare two different years.")
    st.stop()

comparison = CountryComparison(data, [first, second], measure, start, end)
values = comparison.values
st.subheader(f"{measure} · {comparison.unit}")
for column, country in zip(st.columns(2), values):
    change = comparison.change(country)
    delta = None if change is None else f"{comparison.display(change, True)} {comparison.change_unit}"
    column.metric(f"{country} in {end}", comparison.display(values.at[end, country]),
                  delta=delta, delta_color="off")

if values.isna().any().any():
    st.caption("A missing value means no observation was reported. A change needs both end years.")
available = values.notna().any().any()
if available:
    chart = values.copy()
    chart.index = chart.index.astype(str)
    st.line_chart(chart, x_label="Year", y_label=comparison.unit, height=235)
else:
    st.info("No observations for this selection. Try another indicator or country.")

if st.button("Ask about this comparison", disabled=not available):
    st.session_state["assistant_comparison"] = comparison.summary()
    st.session_state["assistant_domain"] = "Data Science"
    st.switch_page("pages/4_Assistant.py")

with st.expander("Annual figures", expanded=bool(values.isna().any().any())):
    st.dataframe(values.map(comparison.display))
    st.download_button("Download CSV", values.to_csv(), "comparison.csv", "text/csv")

indicator = SERIES[MEASURES[measure][0]]
st.caption(f"[World Bank · World Development Indicators](https://data.worldbank.org/indicator/{indicator}) "
           f"· {len(countries)} matched countries and territories · {years[0]}–{years[-1]}")
