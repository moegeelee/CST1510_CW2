"""Search and sort the saved country records."""

from contextlib import closing

import streamlit as st

from app_model.records import count_records, get_all_records, get_columns, search_records
from app_model.selection import CountrySelection
from app_model.session import connect_app_database, require_login

st.set_page_config(page_title="Data", layout="wide")
require_login()

st.title("Data")
with closing(connect_app_database()) as conn:
    columns = get_columns(conn)
    total = count_records(conn)
    left, right = st.columns([1, 2])
    search_column = left.selectbox("Search in", columns)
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

descending = st.checkbox("Descending", value=True)
df = df.sort_values(sort_column, ascending=not descending)

selection = CountrySelection(len(df), total)
share = selection.percent()
summary = selection.summary()
st.caption(summary if share is None else f"{summary} ({share:.1f}%)")
st.dataframe(df, hide_index=True, width="stretch")
