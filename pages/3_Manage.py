"""
pages/3_Manage.py - Week 11: add, edit and delete rows.
"""

from contextlib import closing

import streamlit as st

from app_model.db import connect_database
from app_model.records import add_record, delete_record, get_columns, update_record
from app_model.session import require_login
from fetch_data import COUNT_COLUMNS


def clear_confirmation():
    """A deletion must be confirmed again if the selected row changes."""
    st.session_state.confirm_delete = False


st.set_page_config(page_title="Manage", layout="wide")
require_login()

st.title("Manage the data")
st.caption("Changes are saved in the local database. Use a new test row when trying the controls.")
with closing(connect_database()) as conn:
    columns = get_columns(conn)

    add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

    with add_tab:
        with st.form("add_form"):
            values = {}
            for column in columns:
                if column in COUNT_COLUMNS:
                    values[column] = st.number_input(column, min_value=0, step=1)
                else:
                    values[column] = st.text_input(column).strip()
            if st.form_submit_button("Add row"):
                if not values["country"] or not values["continent"]:
                    st.error("Enter a country and a continent.")
                else:
                    added_id = add_record(conn, values)
                    st.success(f"Row added. ID {added_id}.")

    with edit_tab:
        row_id = st.number_input("row_id (shown on the Data page)", min_value=1, step=1, key="edit_id")
        column = st.selectbox("Column to change", columns, key="edit_col")
        if column in COUNT_COLUMNS:
            new_value = st.number_input("New value", min_value=0, step=1, key="edit_number")
        else:
            new_value = st.text_input("New value", key="edit_text").strip()
        if st.button("Save change"):
            if new_value == "":
                st.error("Enter a value.")
            elif update_record(conn, int(row_id), column, new_value):
                st.success("Updated.")
            else:
                st.error("No row has that id.")

    with delete_tab:
        delete_id = st.number_input(
            "row_id of the row to delete", min_value=1, step=1, value=None,
            key="delete_id", on_change=clear_confirmation,
        )
        deleted = st.session_state.pop("delete_result", None)
        if deleted is not None:
            clear_confirmation()
        sure = st.checkbox("Yes, delete it for good", key="confirm_delete", disabled=delete_id is None)
        if st.button("Delete row", disabled=delete_id is None or not sure):
            st.session_state.delete_result = delete_record(conn, int(delete_id))
            st.rerun()
        if deleted:
            st.success("Deleted.")
        elif deleted == 0:
            st.error("No row has that id.")
