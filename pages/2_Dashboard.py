"""
pages/2_Dashboard.py - Week 11: numbers and charts about the data.
"""

from contextlib import closing

import streamlit as st

from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.selection import CountrySelection
from app_model.session import require_login

st.set_page_config(page_title="Dashboard", layout="wide")
require_login()

st.title("Dashboard")
st.caption("Historical COVID-19 counts. Each row represents one country or territory.")
with closing(connect_database()) as conn:
    df = get_all_records(conn)

if df.empty:
    st.info("There are no country records. Add a row on the Manage page.")
    st.stop()

# choose what to look at
text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]

# Six continent groups are easier to compare than hundreds of country labels.
category = st.sidebar.selectbox("Group by (text column)", text_columns, index=text_columns.index("continent"))
value = st.sidebar.selectbox("Measure (number column)", number_columns)

# Compare the filtered count with the original number of rows.
total = len(df)
choices = sorted(df[category].dropna().unique())
chosen = st.sidebar.multiselect(f"Show these {category} values", choices, default=choices)
df = df[df[category].isin(chosen)].dropna(subset=[value])

selection = CountrySelection(len(df), total)
st.caption(f"{selection.summary()} ({selection.percent():.1f}%)")

if df.empty:
    st.warning("No rows match these filters.")
    st.stop()

# headline numbers
c1, c2, c3 = st.columns(3)
c1.metric("Rows", len(df))
c2.metric(f"Average {value}", round(df[value].mean(), 2))
c3.metric(f"Highest {value}", df[value].max())

# charts
left, right = st.columns(2)
left.subheader(f"Rows per {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(df.groupby(category)[value].mean())

st.subheader(f"Highest {value} by country")
st.dataframe(df.nlargest(10, value)[["country", "continent", value]], hide_index=True, width="stretch")
