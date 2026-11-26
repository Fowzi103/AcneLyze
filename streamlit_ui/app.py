from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import state

st.set_page_config(page_title="AcneLyze", layout="wide")

config = state.load_config()
features = config.get("features") if isinstance(config.get("features"), dict) else {}
limits = config.get("limits") if isinstance(config.get("limits"), dict) else {}

with st.sidebar:
    st.title("AcneLyze")
    st.caption("Educational skin insights")
    st.selectbox("Language", options=list(state.LANGUAGES), format_func=lambda code: state.LANGUAGES[code], key=state.LANGUAGE_KEY)
    st.divider()
    if config.get("error"):
        st.warning(f"API status unavailable: {config['error']}")
    else:
        if features.get("gfpgan"):
            st.success("Enhancement ready")
        else:
            st.warning("Enhancement unavailable")
        if features.get("acne_detection"):
            st.success("Lesion detection ready")
        else:
            st.warning("Lesion detection unavailable")
        if features.get("skin_condition_classification"):
            st.success("Condition model ready")
        else:
            st.warning("Condition model unavailable")
        if features.get("chat_available"):
            st.success("AI chat ready")
        else:
            st.warning("AI chat unavailable")
    if limits.get("max_upload_mb"):
        st.caption(f"Maximum upload: {limits['max_upload_mb']} MB")
    st.caption(config.get("disclaimer", "Educational use only."))

pages = [
    st.Page("app_pages/home.py", title="Overview", icon=":material/home:"),
    st.Page("app_pages/analysis.py", title="Skin Analysis", icon=":material/face:"),
    st.Page("app_pages/enhancement.py", title="Enhancement", icon=":material/auto_awesome:"),
    st.Page("app_pages/tips.py", title="Beauty Tips", icon=":material/lightbulb:"),
    st.Page("app_pages/diet.py", title="Diet Planner", icon=":material/restaurant:"),
    st.Page("app_pages/chat.py", title="AI Chat", icon=":material/chat:"),
    st.Page("app_pages/report.py", title="PDF Report", icon=":material/description:"),
]

navigation = st.navigation(pages, position="sidebar", expanded=True)
navigation.run()
