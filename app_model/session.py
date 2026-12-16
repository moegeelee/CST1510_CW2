"""Login state and per-session settings for Country explorer."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from app_model.ai import environment_key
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


def configured_key():
    """Only use the explicit demo setting when serving public sessions."""
    try:
        if is_demo():
            return st.secrets.get("demo", {}).get("groq_key", "").strip()
        return environment_key() or environment_key(st.secrets)
    except FileNotFoundError:
        return ""


def connect_app_database():
    """Open the database used by this browser session."""
    if not is_demo():
        return connect_database()

    # Keep the temporary database alive across reruns in this tab.
    if "demo_folder" not in st.session_state:
        st.session_state["demo_folder"] = TemporaryDirectory(prefix="country-")
    folder = st.session_state["demo_folder"]
    return connect_database(Path(folder.name) / "app.db")


def init_session():
    """Start new sessions signed out."""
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
    """Stop a protected page before it loads data for a signed-out visitor."""
    init_session()
    if not st.session_state["logged_in"]:
        st.warning("Log in to open this page.")
        st.page_link("main.py", label="Go to login")
        st.stop()
    st.sidebar.text(f"Logged in as {st.session_state['username']}")
