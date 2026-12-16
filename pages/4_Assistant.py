"""Ask questions about the country data or a classroom scenario."""

from contextlib import closing

import streamlit as st

from app_model.ai import (
    DOMAINS, INCIDENT, MODEL, SERVICE, ChatError, Conversation,
    build_data_summary, build_incident_prompt, check_key, contains_key,
)
from app_model.records import get_all_records
from app_model.session import configured_key, connect_app_database, require_login


def topic(domain):
    if domain == "Cybersecurity":
        return (
            build_incident_prompt(INCIDENT),
            "Scenario · A report went to the wrong team.",
            "What should the team do first, and why?",
        )
    if domain == "IT Operations":
        return (
            SERVICE,
            "Scenario · The morning import failed. The dashboard is still online.",
            "What can users still do while the import is checked?",
        )
    with closing(connect_app_database()) as conn:
        records = get_all_records(conn)
    context = build_data_summary(records)
    if "assistant_comparison" in st.session_state:
        context += "\n" + st.session_state["assistant_comparison"]
        return (
            context,
            "Your comparison from the World Bank data is attached.",
            "How did these countries change over the selected years?",
        )
    return (
        context,
        "Ask about the country totals. Use Compare to include yearly figures.",
        "What percentage of the entries are in Africa?",
    )


st.set_page_config(page_title="Assistant", layout="centered")
require_login()
domain = st.sidebar.selectbox("Domain", list(DOMAINS), key="assistant_domain")
context, description, example = topic(domain)

key = configured_key()
if not key:
    key = st.sidebar.text_input(
        "Groq API key", type="password", key="assistant_key",
        help="Use a key from a Free plan account. Leave blank for local answers.",
    ).strip()
    st.sidebar.markdown("[Get a Groq key](https://console.groq.com/keys)")
if key:
    try:
        check_key(key)
    except ChatError as error:
        st.sidebar.warning(str(error))
        key = ""

local = not key or st.sidebar.toggle(
    "Use local answers", key="assistant_offline", persist_state="session",
)
mode = "Local answers" if local else "Groq"

# Never send the local conversation when the user adds a Groq key.
chats = st.session_state.setdefault("assistant_chats", {})
chat_id = (mode, domain)
if chat_id not in chats or chats[chat_id].context != context:
    chats[chat_id] = Conversation(domain, context, local=local)
chat = chats[chat_id]

st.title("Assistant")
st.write(description)
if domain == "Data Science" and "assistant_comparison" in st.session_state:
    if st.button("Remove comparison"):
        del st.session_state["assistant_comparison"]
        st.rerun()
if local:
    st.caption("Local answers use saved figures and examples. No request goes to Groq.")
else:
    st.caption("Groq receives your question, recent messages and the context below. Leave out private details.")
with st.expander("Local context" if local else "Context shared with Groq"):
    st.text(context)
    if not local:
        st.caption(f"Model · {MODEL}. Up to 10 previous exchanges are included.")

if st.sidebar.button("Clear chat"):
    chat.clear()
st.sidebar.caption(f"Messages: {len(chat.history)}")
if chat.last_tokens is not None:
    st.sidebar.caption(f"Last request: {chat.last_tokens:,} tokens")

for message in chat.history:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            st.caption(mode)
        st.text(message["content"])

use_example = not chat.history and st.button(example)
question = st.chat_input("Ask a question", max_chars=1000, key=f"assistant_input_{mode}_{domain}")
query = example if use_example else question
if query:
    if contains_key(query, key):
        st.error("Remove the API key from your question.")
        st.stop()
    with st.chat_message("user"):
        st.text(query)
    with st.chat_message("assistant"):
        st.caption(mode)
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
