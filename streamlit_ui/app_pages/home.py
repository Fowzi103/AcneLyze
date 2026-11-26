from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state

st.title("AcneLyze")
st.caption("Upload a clear facial photo, review visible measurements, and build an educational care plan.")

config = state.load_config()
features = config.get("features") if isinstance(config.get("features"), dict) else {}
limits = config.get("limits") if isinstance(config.get("limits"), dict) else {}

left, right = st.columns(2)
with left:
    st.subheader("What is available")
    st.markdown(f"- Image validation: **ready**")
    st.markdown(f"- Region analysis: **ready**")
    st.markdown(f"- Enhancement: **{'ready' if features.get('gfpgan') else 'unavailable'}**")
    st.markdown(f"- Lesion detection: **{'ready' if features.get('acne_detection') else 'unavailable'}**")
    st.markdown(f"- Condition classification: **{'ready' if features.get('skin_condition_classification') else 'unavailable'}**")
    st.markdown(f"- AI chat: **{'ready' if features.get('chat_available') else 'unavailable'}**")
with right:
    st.subheader("Limits")
    st.markdown(f"- Maximum upload: **{limits.get('max_upload_mb', 'not reported')} MB**")
    st.markdown(f"- Minimum dimension: **{limits.get('min_dimension', 'not reported')} px**")
    st.markdown(f"- Maximum dimension: **{limits.get('max_dimension', 'not reported')} px**")
    st.markdown(f"- Languages: **{', '.join(state.LANGUAGES.values())}**")

st.divider()
st.subheader("Recommended flow")
st.markdown("1. Run **Skin Analysis** on a clear, well-lit frontal portrait.")
st.markdown("2. Use **Enhancement** only when the enhancer reports ready.")
st.markdown("3. Build **Beauty Tips** and a **Diet Planner** from the saved analysis.")
st.markdown("4. Ask follow-up questions in **AI Chat** when the service is configured.")
st.markdown("5. Export a **PDF Report** from saved results.")

if config.get("error"):
    st.error(f"Backend status could not be loaded: {config['error']}")

try:
    health = api_client.health()
except api_client.ApiError as error:
    st.warning(f"Detailed health check unavailable: {error.message}")
else:
    services = health.get("services") if isinstance(health.get("services"), dict) else {}
    st.caption("Service flags: " + ", ".join(f"{key}={value}" for key, value in sorted(services.items())))

st.info(config.get("disclaimer", "This app provides educational estimates only."))
