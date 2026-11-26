from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state


@st.dialog("Clear this chat?")
def _confirm_clear_chat() -> None:
    st.write("This removes messages from the selected conversation only. Other chats stay unchanged.")
    cancel_column, confirm_column = st.columns(2)
    with cancel_column:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with confirm_column:
        if st.button("Clear chat", type="primary", width="stretch"):
            state.clear_active_chat()
            st.rerun()


st.title("AI Chat")
st.caption("Ask skincare questions. The assistant uses the configured Gemini service on this server.")

config = state.load_config()
features = config.get("features") if isinstance(config.get("features"), dict) else {}
if not features.get("chat_available"):
    st.warning("AI chat is not configured on this deployment. Requests will return the real service error.")

conversations = state.ensure_chat()
active_id = st.session_state.get(state.CHAT_ACTIVE_KEY)
options = [str(conversation["id"]) for conversation in conversations]
index = options.index(active_id) if active_id in options else 0

selector_column, new_column, clear_column = st.columns([3, 1, 1])
with selector_column:
    st.selectbox(
        "Conversation",
        options=options,
        index=index,
        format_func=lambda value: next(
            (str(item["title"]) for item in conversations if item["id"] == value),
            "Chat",
        ),
        key=state.CHAT_ACTIVE_KEY,
        label_visibility="collapsed",
    )
with new_column:
    if st.button("New chat", width="stretch"):
        state.new_chat()
        st.rerun()
with clear_column:
    if st.button("Clear chat", width="stretch"):
        _confirm_clear_chat()

conversation = state.active_conversation()
analysis = state.visible_analysis()
use_context = st.toggle(
    "Include latest analysis context",
    value=bool(st.session_state.get(state.CHAT_CONTEXT_KEY, False) and analysis),
    disabled=not bool(analysis),
)
st.session_state[state.CHAT_CONTEXT_KEY] = use_context
if not analysis:
    st.caption("Run Skin Analysis first to include image-supported context in chat.")

messages = conversation["messages"]
if not messages:
    st.info("Start a new conversation below.")
for message in messages:
    with st.chat_message(str(message.get("role", "user"))):
        st.markdown(str(message.get("content", "")))

prompt = st.chat_input("Ask about your skincare routine")
if prompt:
    conversation_id = str(conversation["id"])
    state.append_chat_message(conversation_id, "user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)

    outgoing = [
        {"role": str(item.get("role", "user")), "content": str(item.get("content", ""))}
        for item in state.active_conversation()["messages"]
        if item.get("role") in {"user", "assistant"} and str(item.get("content", "")).strip()
    ]
    context = analysis if use_context else None
    with st.chat_message("assistant"):
        with st.spinner("Waiting for the AI assistant..."):
            try:
                response = api_client.chat(outgoing, state.language(), context)
            except api_client.ApiError as error:
                st.error(f"Chat failed: {error.message} ({error.code})")
            else:
                reply = str(response.get("reply", "")).strip()
                if not reply:
                    st.error("The AI service returned an empty answer.")
                else:
                    state.append_chat_message(conversation_id, "assistant", reply)
                    st.markdown(reply)
                    st.caption(
                        f"Generator: {response.get('generator', 'not reported')} • "
                        f"Model: {response.get('model', 'not reported')}"
                    )
                    st.rerun()
