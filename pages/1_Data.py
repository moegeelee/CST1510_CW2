"""
pages/1_Data.py - Week 11: look at the data, search it and sort it.
"""

from contextlib import closing

import streamlit as st

from app_model.db import connect_database
from app_model.records import count_records, get_all_records, get_columns, search_records
from app_model.selection import CountrySelection
from app_model.session import require_login

st.set_page_config(page_title="Data", layout="wide")
require_login()

st.title("Data")
with closing(connect_database()) as conn:
    columns = get_columns(conn)
    total = count_records(conn)
    left, right = st.columns([1, 2])
    search_column = left.selectbox("Search in column", columns)
    search_text = right.text_input("Contains").strip()
    if search_text:
        df = search_records(conn, search_column, search_text)
    else:
        df = get_all_records(conn)

sort, threshold = st.columns(2)
sort_column = sort.selectbox("Sort by", df.columns)
minimum_cases = threshold.number_input("Minimum cases", min_value=0, step=1)
if minimum_cases:
    df = df[df["cases"] >= minimum_cases]

largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)

selection = CountrySelection(len(df), total)
share = selection.percent()
st.caption(selection.summary() if share is None else f"{selection.summary()} ({share:.1f}%)")
st.dataframe(df, hide_index=True, width="stretch")
