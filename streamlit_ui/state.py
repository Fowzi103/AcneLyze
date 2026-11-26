from __future__ import annotations

from typing import Any
from uuid import uuid4

import streamlit as st

from streamlit_ui import api_client

LANGUAGES = {
    "en": "English",
    "hi": "हिन्दी",
    "kn": "ಕನ್ನಡ",
    "te": "తెలుగు",
}

RESULTS_KEY = "acnelyze_results"
LANGUAGE_KEY = "acnelyze_language"
CHAT_KEY = "acnelyze_chat_conversations"
CHAT_ACTIVE_KEY = "acnelyze_chat_active_id"
CHAT_CONTEXT_KEY = "acnelyze_chat_use_context"

_DEFAULT_DISCLAIMER = (
    "AcneLyze provides educational visual estimates and cosmetic enhancement. "
    "It is not a medical device and does not diagnose skin conditions."
)

_VALID_REGIONS = {"forehead", "left_cheek", "right_cheek", "nose", "chin"}


@st.cache_data(show_spinner=False, ttl=60)
def load_config() -> dict[str, Any]:
    try:
        return api_client.config()
    except api_client.ApiError as error:
        return {
            "features": {},
            "limits": {},
            "disclaimer": _DEFAULT_DISCLAIMER,
            "error": error.message,
        }


def _results() -> dict[str, Any]:
    results = st.session_state.get(RESULTS_KEY)
    if not isinstance(results, dict):
        results = {}
        st.session_state[RESULTS_KEY] = results
    return results


def get_result(key: str, default: Any = None) -> Any:
    return _results().get(key, default)


def set_result(key: str, value: Any) -> None:
    _results()[key] = value


def clear_result(key: str) -> None:
    _results().pop(key, None)


def visible_analysis() -> dict[str, Any] | None:
    analysis = get_result("analysis")
    if not isinstance(analysis, dict) or not analysis:
        scan = get_result("scan")
        if isinstance(scan, dict):
            analysis = scan.get("analysis")
    if not isinstance(analysis, dict) or not analysis:
        return None

    regions: list[dict[str, Any]] = []
    for item in analysis.get("regions") or []:
        if not isinstance(item, dict):
            continue
        region_id = item.get("id")
        if region_id not in _VALID_REGIONS:
            continue
        concerns = [str(value) for value in (item.get("concerns") or []) if str(value)]
        metrics = {
            str(key): float(value)
            for key, value in (item.get("metrics") or {}).items()
            if isinstance(value, (int, float))
        }
        regions.append(
            {
                "id": region_id,
                "score": float(item.get("score") or 0),
                "concerns": concerns[:5],
                "metrics": metrics,
                "spots_detected": item.get("spots_detected"),
            }
        )

    return {
        "overall_score": analysis.get("overall_score"),
        "concerns": [str(value) for value in (analysis.get("concerns") or []) if str(value)][:5],
        "focus_regions": [
            str(value) for value in (analysis.get("focus_regions") or []) if value in _VALID_REGIONS
        ][:5],
        "regions": regions[:5],
    }


def language() -> str:
    value = st.session_state.get(LANGUAGE_KEY, "en")
    return value if isinstance(value, str) and value in LANGUAGES else "en"


def _conversation_title(content: str) -> str:
    text = " ".join(content.split())
    return text[:38] + ("..." if len(text) > 38 else "")


def ensure_chat() -> list[dict[str, Any]]:
    conversations = st.session_state.get(CHAT_KEY)
    if not isinstance(conversations, list) or not conversations:
        conversations = [
            {
                "id": uuid4().hex,
                "title": "Chat 1",
                "messages": [],
            }
        ]
        st.session_state[CHAT_KEY] = conversations

    for index, conversation in enumerate(conversations):
        if not isinstance(conversation, dict):
            conversation = {"id": uuid4().hex, "title": f"Chat {index + 1}", "messages": []}
            conversations[index] = conversation
        if not conversation.get("id"):
            conversation["id"] = uuid4().hex
        if not conversation.get("title"):
            conversation["title"] = f"Chat {index + 1}"
        if not isinstance(conversation.get("messages"), list):
            conversation["messages"] = []

    active_id = st.session_state.get(CHAT_ACTIVE_KEY)
    if active_id not in {conversation["id"] for conversation in conversations}:
        st.session_state[CHAT_ACTIVE_KEY] = conversations[0]["id"]
    return conversations


def active_conversation() -> dict[str, Any]:
    conversations = ensure_chat()
    active_id = st.session_state.get(CHAT_ACTIVE_KEY)
    for conversation in conversations:
        if conversation["id"] == active_id:
            return conversation
    return conversations[0]


def new_chat() -> None:
    conversations = ensure_chat()
    conversation = {
        "id": uuid4().hex,
        "title": f"Chat {len(conversations) + 1}",
        "messages": [],
    }
    conversations.insert(0, conversation)
    st.session_state[CHAT_ACTIVE_KEY] = conversation["id"]


def clear_active_chat() -> None:
    conversation = active_conversation()
    conversations = ensure_chat()
    index = next(
        (position for position, item in enumerate(conversations) if item["id"] == conversation["id"]),
        0,
    )
    conversation["messages"] = []
    conversation["title"] = f"Chat {index + 1}"


def append_chat_message(conversation_id: str, role: str, content: str) -> None:
    conversations = ensure_chat()
    for conversation in conversations:
        if conversation["id"] != conversation_id:
            continue
        messages = conversation["messages"]
        messages.append({"role": role, "content": content})
        if role == "user" and len(messages) == 1:
            conversation["title"] = _conversation_title(content)
        conversation["messages"] = messages[-24:]
        return
