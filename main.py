"""
main.py - Week 11: the home page. Register and log in here.

Run it:  streamlit run main.py
"""

from contextlib import closing
import sqlite3

import streamlit as st

from app_model.records import load_csv
from app_model.schema import create_user_table
from app_model.session import connect_app_database, init_session, is_demo, log_in, log_out
from app_model.users import get_user, login_user, register_user
from fetch_data import RAW_FILE, tidy_data

st.set_page_config(page_title="Country explorer", page_icon=":material/public:", layout="centered")
init_session()

st.title("Country explorer", anchor=False)
st.caption("Historical COVID-19 totals and World Bank trends by country")
if is_demo():
    st.info("Use a temporary password. Accounts and edits last only in this tab until you refresh or close it.")

if st.session_state["logged_in"]:
    st.success(f"You are logged in as {st.session_state['username']}.")
    st.write("Search **Data**, view charts on **Dashboard** or edit records in **Manage**.")
    st.write("Open **Compare** to explore trends or **Assistant** to ask a question.")
    if st.button("Log out"):
        log_out()
        st.rerun()
else:
    with closing(connect_app_database()) as conn:
        try:
            create_user_table(conn)
            # A new checkout has the CSV only. Preserve edits on later visits.
            load_csv(conn, RAW_FILE, replace=False, clean_rows=tidy_data)
        except (ValueError, OSError, sqlite3.Error) as error:
            st.error("Could not prepare the database. Check DATA/raw.csv and run python load_data.py.")
            st.caption(str(error))
            st.stop()

        login_tab, register_tab = st.tabs(["Log in", "Register"])

        with login_tab:
            with st.form("login_form", clear_on_submit=True):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Log in")
            if submitted:
                ok, message = login_user(conn, username, password)
                if ok:
                    user = get_user(conn, username.strip())
                    log_in(user[1], user[3])          # the username and role stored in the database
                    st.rerun()
                else:
                    st.error(message)

        with register_tab:
            with st.form("register_form", clear_on_submit=True):
                new_name = st.text_input("Choose a username")
                new_password = st.text_input("Choose a password (8+ characters)", type="password")
                confirm = st.text_input("Confirm password", type="password")
                registered = st.form_submit_button("Register")
            if registered:
                if new_password != confirm:
                    st.error("The two passwords do not match.")
                else:
                    ok, message = register_user(conn, new_name, new_password)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)
