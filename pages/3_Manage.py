"""Add, edit and delete country records."""

from contextlib import closing

import streamlit as st

from app_model.records import add_record, delete_record, get_columns, update_record
from app_model.session import connect_app_database, is_demo, require_login
from fetch_data import COUNT_COLUMNS


def clear_confirmation():
    """A deletion must be confirmed again if the selected row changes."""
    st.session_state.confirm_delete = False


st.set_page_config(page_title="Manage", layout="wide")
require_login()

st.title("Manage records")
if is_demo():
    st.caption("Changes last until you close or refresh this tab.")
else:
    st.caption("Changes are saved for everyone using this database.")
with closing(connect_app_database()) as conn:
    columns = get_columns(conn)

    add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

    with add_tab:
        with st.form("add_form"):
            values = {}
            for column in columns:
                if column in COUNT_COLUMNS:
                    values[column] = st.number_input(column.capitalize(), min_value=0, step=1)
                else:
                    values[column] = st.text_input(column.capitalize()).strip()
            if st.form_submit_button("Add row"):
                if not values["country"] or not values["continent"]:
                    st.error("Enter a country and a continent.")
                else:
                    added_id = add_record(conn, values)
                    st.success(f"Row added. ID {added_id}.")

    with edit_tab:
        row_id = st.number_input("Row ID", min_value=1, step=1, value=None, key="edit_id", help="Find row_id on the Data page.")
        column = st.selectbox("Column to change", columns, key="edit_col")
        if column in COUNT_COLUMNS:
            new_value = st.number_input("New value", min_value=0, step=1, key="edit_number")
        else:
            new_value = st.text_input("New value", key="edit_text").strip()
        if st.button("Save change", disabled=row_id is None):
            if new_value == "":
                st.error("Enter a value.")
            elif update_record(conn, int(row_id), column, new_value):
                st.success(f"Row {row_id} updated.")
            else:
                st.error("No record has that ID.")

    with delete_tab:
        delete_id = st.number_input(
            "Row ID to delete", min_value=1, step=1, value=None,
            key="delete_id", on_change=clear_confirmation,
        )
        deleted = st.session_state.pop("delete_result", None)
        if deleted is not None:
            clear_confirmation()
        sure = st.checkbox("Confirm permanent deletion", key="confirm_delete", disabled=delete_id is None)
        if st.button("Delete row", disabled=delete_id is None or not sure):
            st.session_state.delete_result = delete_record(conn, int(delete_id))
            st.rerun()
        if deleted:
            st.success(f"Row {delete_id} deleted.")
        elif deleted == 0:
            st.error("No record has that ID.")
