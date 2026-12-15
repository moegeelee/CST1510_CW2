"""
session.py - Week 11: remember who is logged in. (st.session_state survives page reruns.)
"""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from app_model.db import connect_database


def is_demo():
    """The hosted app uses temporary data. A local run keeps DATA/app.db."""
    flag = os.environ.get("CW2_DEMO")
    if flag is None:
        try:
            flag = st.secrets.get("CW2_DEMO", False)
        except FileNotFoundError:
            return False
    return str(flag).strip().lower() in {"1", "true", "yes"}


def connect_app_database():
    """Open the database used by this browser session."""
    if not is_demo():
        return connect_database()

    # Keeping the directory object in session state preserves edits across
    # reruns and removes the files when Streamlit releases the session.
    if "demo_folder" not in st.session_state:
        st.session_state["demo_folder"] = TemporaryDirectory(prefix="country-")
    folder = st.session_state["demo_folder"]
    return connect_database(Path(folder.name) / "app.db")


def init_session():
    """Make sure the three login values exist."""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.session_state["role"] = ""


def log_in(username, role):
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role


def log_out():
    for key in list(st.session_state):
        if key.startswith("assistant_"):
            del st.session_state[key]
    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""


def require_login():
    """Put this at the top of every page that needs a login. Logged out? The page stops here."""
    init_session()
    if not st.session_state["logged_in"]:
        st.warning("Please log in first on the main page.")
        st.page_link("main.py", label="Go to login")
        st.stop()
    st.sidebar.text(f"Logged in as {st.session_state['username']}")
