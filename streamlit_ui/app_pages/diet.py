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


st.title("Diet Planner")
st.caption("Builds a labelled meal plan from your preferences and saved visible analysis when available.")

analysis = state.visible_analysis()
use_analysis = st.checkbox("Use saved analysis", value=bool(analysis), disabled=not bool(analysis))
if not analysis:
    st.caption("No saved analysis found. The planner can still use profile details only.")

left, right = st.columns(2)
with left:
    diet_type = st.selectbox(
        "Diet type",
        options=["vegetarian", "vegan", "eggetarian", "non_vegetarian"],
        format_func=lambda value: value.replace("_", " ").title(),
    )
    allergies = st.text_input("Allergies (comma separated)", value="", max_chars=400)
with right:
    dislikes = st.text_input("Dislikes (comma separated)", value="", max_chars=400)
    use_weight = st.checkbox("Set weight", value=False)
    weight_kg = st.number_input("Weight (kg)", 25.0, 250.0, 70.0, 0.5) if use_weight else None
meals_per_day = st.slider("Meals per day", 3, 6, 4)

if st.button("Generate meal plan", type="primary"):
    payload = {
        "analysis": analysis if use_analysis else None,
        "preferences": {
            "diet_type": diet_type,
            "allergies": _items(allergies),
            "dislikes": _items(dislikes),
            "weight_kg": weight_kg,
            "meals_per_day": meals_per_day,
        },
        "language": state.language(),
    }
    with st.spinner("Preparing meal plan..."):
        try:
            result = api_client.diet(payload)
        except api_client.ApiError as error:
            st.error(f"Diet request failed: {error.message} ({error.code})")
        else:
            state.set_result("diet", result)
            st.success("Meal plan ready.")

result = state.get_result("diet")
if not isinstance(result, dict) or not result:
    st.stop()

generator = str(result.get("generator", "not reported"))
if generator == "gemini":
    st.success(f"Generated with Gemini: {result.get('model', result.get('language', ''))}")
else:
    st.warning(f"Generator: {generator}. This is not an AI-personalised result.")
if result.get("notice"):
    st.info(str(result["notice"]))

columns = st.columns(4)
for column, key in zip(columns, ["breakfast", "lunch", "snacks", "dinner"]):
    with column:
        st.subheader(key.title())
        for value in result.get(key) or []:
            st.markdown(f"- {value}")

hydration = result.get("hydration")
if isinstance(hydration, dict):
    st.subheader("Hydration")
    st.metric("Illustrative target", f"{hydration.get('target_ml', 'not reported')} ml")
    for value in hydration.get("tips") or []:
        st.markdown(f"- {value}")
    if hydration.get("note"):
        st.caption(str(hydration["note"]))

avoid = result.get("avoid") or []
if avoid:
    st.subheader("Avoid or limit")
    for value in avoid:
        st.markdown(f"- {value}")

weekly = result.get("weekly_plan") or []
if weekly:
    with st.expander("7-day plan"):
        for day in weekly:
            if not isinstance(day, dict):
                continue
            st.markdown(f"**{day.get('day', 'Day')}**")
            st.caption(
                f"Breakfast: {day.get('breakfast', 'not reported')} • "
                f"Lunch: {day.get('lunch', 'not reported')}"
            )
            st.caption(
                f"Snacks: {day.get('snacks', 'not reported')} • "
                f"Dinner: {day.get('dinner', 'not reported')}"
            )

notes = result.get("notes") or []
if notes:
    st.subheader("Notes")
    for value in notes:
        st.caption(str(value))

st.info(str(state.load_config().get("disclaimer", "Educational guidance only.")))
