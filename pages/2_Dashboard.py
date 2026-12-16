"""Summarise historical figures by continent or country."""

from contextlib import closing

import streamlit as st

from app_model.records import get_all_records
from app_model.selection import CountrySelection
from app_model.session import connect_app_database, require_login

st.set_page_config(page_title="Dashboard", layout="wide")
require_login()

st.title("Dashboard")
st.caption("Historical COVID-19 figures by country or territory.")
with closing(connect_app_database()) as conn:
    df = get_all_records(conn)

if df.empty:
    st.info("There are no country records. Add a row on the Manage page.")
    st.stop()

text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]

category = st.sidebar.selectbox("Group by", text_columns, index=text_columns.index("continent"))
value = st.sidebar.selectbox("Measure", number_columns)

total = len(df)
choices = sorted(df[category].dropna().unique())
label = "Continents" if category == "continent" else "Countries"
# Avoid filling the sidebar with every country name.
defaults = choices if category == "continent" else []
chosen = st.sidebar.multiselect(label, choices, default=defaults)
df = df[df[category].isin(chosen)].dropna(subset=[value])

selection = CountrySelection(len(df), total)
st.caption(f"{selection.summary()} ({selection.percent():.1f}%)")

if df.empty:
    st.info(f"Select at least one {category} to see the charts." if not chosen else "No matching records.")
    st.stop()

count, average, highest = st.columns(3)
count.metric("Entries", f"{len(df):,}")
average.metric(f"Average {value}", f"{df[value].mean():,.2f}")
highest.metric(f"Highest {value}", f"{df[value].max():,}")

left, right = st.columns(2)
left.subheader(f"Entries by {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(df.groupby(category)[value].mean())

st.subheader(f"Highest {value} by country")
st.dataframe(df.nlargest(10, value)[["country", "continent", value]], hide_index=True, width="stretch")
