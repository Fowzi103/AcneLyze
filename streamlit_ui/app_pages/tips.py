from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state


def _items(value: str) -> list[str]:
    return [item.strip()[:120] for item in value.split(",") if item.strip()]


st.title("Beauty Tips")
st.caption("Build a routine from your profile and, when available, your saved visible analysis.")

analysis = state.visible_analysis()
use_analysis = st.checkbox("Use saved analysis", value=bool(analysis), disabled=not bool(analysis))
if not analysis:
    st.caption("No saved analysis found. Run Skin Analysis first, or continue with profile details only.")

left, right = st.columns(2)
with left:
    skin_type = st.text_input("Skin type", value="combination", max_chars=80)
    goals = st.text_input("Goals (comma separated)", value="calm redness, reduce breakouts", max_chars=400)
with right:
    sensitivities = st.text_input("Sensitivities (comma separated)", value="", max_chars=400)
    current_routine = st.text_area("Current routine", value="", max_chars=800)

if st.button("Generate beauty tips", type="primary"):
    payload = {
        "analysis": analysis if use_analysis else None,
        "preferences": {
            "skin_type": skin_type.strip(),
            "goals": _items(goals),
            "sensitivities": _items(sensitivities),
            "current_routine": current_routine.strip(),
        },
        "language": state.language(),
    }
    with st.spinner("Preparing routine..."):
        try:
            result = api_client.tips(payload)
        except api_client.ApiError as error:
            st.error(f"Tips request failed: {error.message} ({error.code})")
        else:
            state.set_result("tips", result)
            st.success("Routine ready.")

result = state.get_result("tips")
if not isinstance(result, dict) or not result:
    st.stop()

generator = str(result.get("generator", "not reported"))
if generator == "gemini":
    st.success(f"Generated with Gemini: {result.get('model', result.get('language', ''))}")
else:
    st.warning(f"Generator: {generator}. This is not an AI-personalised result.")
if result.get("notice"):
    st.info(str(result["notice"]))

focus = result.get("focus") or []
if focus:
    st.subheader("Focus")
    st.markdown(", ".join(str(value) for value in focus))
for note in result.get("focus_notes") or []:
    st.caption(str(note))

morning, night = st.columns(2)
with morning:
    st.subheader("Morning")
    for step in result.get("morning") or []:
        if isinstance(step, dict):
            st.markdown(f"**{step.get('title', 'Step')}**")
            st.caption(str(step.get('detail', '')))
with night:
    st.subheader("Night")
    for step in result.get("night") or []:
        if isinstance(step, dict):
            st.markdown(f"**{step.get('title', 'Step')}**")
            st.caption(str(step.get('detail', '')))

habits, precautions = st.columns(2)
with habits:
    st.subheader("Habits")
    for value in result.get("habits") or []:
        st.markdown(f"- {value}")
with precautions:
    st.subheader("Precautions")
    for value in result.get("precautions") or []:
        st.markdown(f"- {value}")

st.info(str(state.load_config().get("disclaimer", "Educational guidance only.")))
