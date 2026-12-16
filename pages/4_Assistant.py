"""Ask questions about the country data or a classroom scenario."""

from contextlib import closing

import streamlit as st

from app_model.ai import (
    DOMAINS, INCIDENT, MODEL, SERVICE, ChatError, Conversation,
    build_data_summary, build_incident_prompt, check_key, contains_key,
)
from app_model.records import get_all_records
from app_model.session import configured_key, connect_app_database, is_demo, require_login


def topic(domain):
    if domain == "Cybersecurity":
        return build_incident_prompt(INCIDENT), INCIDENT["description"]
    if domain == "IT Operations":
        return SERVICE, SERVICE
    with closing(connect_app_database()) as conn:
        records = get_all_records(conn)
    context = build_data_summary(records)
    if "assistant_comparison" in st.session_state:
        context += "\n" + st.session_state["assistant_comparison"]
    return context, None


def conversation(domain, context, local):
    """Keep each topic and its local answers separate from the Groq history."""
    chats = st.session_state.setdefault("assistant_chats", {})
    chat_id = ("Local answers" if local else "Groq", domain)
    if chat_id not in chats or chats[chat_id].context != context:
        chats[chat_id] = Conversation(domain, context, local=local)
    return chats[chat_id]


st.set_page_config(page_title="Assistant", layout="centered")
require_login()
domain = st.sidebar.selectbox("Domain", list(DOMAINS), key="assistant_domain")
context, scenario = topic(domain)

key = configured_key()
shared = is_demo() and bool(key)
request_limit = 12
requests_used = st.session_state.get("demo_requests", 0)
if not key:
    key = st.sidebar.text_input(
        "Groq API key", type="password", key="assistant_key",
    ).strip()
    st.sidebar.markdown("[Get a Groq key](https://console.groq.com/keys)")
if key:
    try:
        check_key(key)
    except ChatError as error:
        st.sidebar.warning(str(error))
        key = ""

fallback = st.session_state.pop("assistant_fallback", None)
if fallback:
    st.session_state["assistant_offline"] = True
local = not key or st.sidebar.toggle(
    "Use local answers", key="assistant_offline", persist_state="session",
)
mode = "Local answers" if local else "Groq"

chat = conversation(domain, context, local)

st.title("Assistant")
if scenario:
    st.write(scenario)
if fallback:
    st.info(f"{fallback} Switched to local answers.")
if domain == "Data Science" and "assistant_comparison" in st.session_state:
    if st.button("Remove comparison"):
        del st.session_state["assistant_comparison"]
        st.rerun()
if st.sidebar.button("Clear chat"):
    chat.clear()

with st.expander("Local data" if local else "Shared with Groq"):
    if not local:
        st.write("Your question, the current context and up to 10 previous exchanges.")
    if domain == "Cybersecurity":
        st.json(INCIDENT)
    else:
        st.text(context)
    st.caption(f"Messages: {len(chat.history)}")
    if not local:
        st.caption(f"Model: {MODEL}")
        if chat.last_tokens is not None:
            st.caption(f"Last request: {chat.last_tokens:,} tokens")
        if shared:
            st.caption(f"Session requests: {requests_used} of {request_limit}")

for message in chat.history:
    is_reply = message["role"] == "assistant"
    with st.chat_message(message["role"], avatar=":material/chat:" if is_reply else None):
        content = message["content"]
        st.text(content.replace("**", "") if is_reply else content)

query = st.chat_input("Ask a question", max_chars=1000, key=f"assistant_input_{mode}_{domain}")
if query:
    if contains_key(query, key):
        st.error("Remove the API key from your question.")
        st.stop()
    with st.chat_message("user"):
        st.text(query)
    with st.chat_message("assistant", avatar=":material/chat:"):
        reply = st.empty()
        try:
            if shared and not local:
                if requests_used >= request_limit:
                    raise ChatError(f"This session has used its {request_limit} Groq requests.")
                st.session_state["demo_requests"] = requests_used + 1
            answer = ""
            for part in chat.ask(query, key):
                answer += part
                reply.text(answer.replace("**", ""))
        except ChatError as error:
            # Keep failed requests out of the Groq history. Only retry locally.
            if is_demo() and not local and query.strip():
                local_chat = conversation(domain, context, local=True)
                reply.text("".join(local_chat.ask(query, "")))
                st.session_state["assistant_fallback"] = str(error)
                st.rerun()
            reply.error(str(error))
        else:
            st.rerun()
