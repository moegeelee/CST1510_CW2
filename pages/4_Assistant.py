"""Ask questions about the country data or a classroom scenario."""

from contextlib import closing

import streamlit as st

from app_model.ai import (
    DOMAINS, INCIDENT, SERVICE, ChatError, Conversation,
    build_data_summary, build_incident_prompt, environment_key,
)
from app_model.records import get_all_records
from app_model.session import connect_app_database, is_demo, require_login


def configured_key():
    if is_demo():
        return ""
    if key := environment_key():
        return key
    try:
        return (st.secrets.get("GROQ_API_KEY") or st.secrets.get("AI_API_KEY") or "").strip()
    except FileNotFoundError:
        return ""


def topic(domain):
    if domain == "Cybersecurity":
        return (
            build_incident_prompt(INCIDENT),
            "Review a fictional report sent to the wrong team.",
            "What should the team do first, and why?",
        )
    if domain == "IT Operations":
        return (
            SERVICE,
            "The morning import failed, but the dashboard is still available.",
            "What can users still do while the import is checked?",
        )
    with closing(connect_app_database()) as conn:
        records = get_all_records(conn)
    context = build_data_summary(records)
    if "assistant_comparison" in st.session_state:
        context += "\n" + st.session_state["assistant_comparison"]
        return (
            context,
            "Your World Bank comparison is included in this conversation.",
            "How did these countries change over the selected years?",
        )
    return (
        context,
        "Explore country statistics. Open Compare first to include a World Bank comparison.",
        "What percentage of the entries are in Africa?",
    )


st.set_page_config(page_title="Assistant", layout="centered")
require_login()
domain = st.sidebar.selectbox("Domain", list(DOMAINS), key="assistant_domain")
context, description, example = topic(domain)
chats = st.session_state.setdefault("assistant_chats", {})
if domain not in chats or chats[domain].context != context:
    chats[domain] = Conversation(domain, context)
chat = chats[domain]

st.title("Assistant")
st.write(description)
if domain == "Data Science" and "assistant_comparison" in st.session_state:
    if st.button("Remove comparison"):
        del st.session_state["assistant_comparison"]
        st.rerun()
st.caption("Groq receives your question, recent messages in this domain and the context below. Keep personal details and passwords out of chat.")
with st.expander("Context shared with Groq"):
    st.text(context)
    st.caption("Each domain keeps its last 10 exchanges. Changing the data summary starts a new conversation.")

if st.sidebar.button("Clear chat"):
    chat.clear()
count = st.sidebar.empty()
count.caption(f"Messages: {len(chat.history)}")
usage = st.sidebar.empty()
if chat.last_tokens is not None:
    usage.caption(f"Last request: {chat.last_tokens:,} tokens")

key = configured_key()
if not key:
    key = st.sidebar.text_input("Groq API key", type="password", key="assistant_key",
                                help="Used only for this page. Remove the key or log out when finished.").strip()
if not key:
    st.info("Add a [Groq API key](https://console.groq.com/keys) in the sidebar to chat. You can use the other pages without one.")

for message in chat.history:
    with st.chat_message(message["role"]):
        st.text(message["content"])

suggestion = None
if not chat.history:
    if st.button(example, disabled=not key):
        suggestion = example
question = st.chat_input("Ask a question", disabled=not key, max_chars=1000, key="assistant_input")
if suggestion or question:
    query = suggestion or question
    if "gsk_" in query or (key and key in query):
        st.error("Remove the API key from your question.")
        st.stop()
    with st.chat_message("user"):
        st.text(query)
    with st.chat_message("assistant"):
        reply = st.empty()
        try:
            answer = ""
            for part in chat.ask(query, key):
                answer += part
                reply.text(answer)
        except ChatError as error:
            reply.error(str(error))
        else:
            st.rerun()
