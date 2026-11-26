from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state

st.title("Image Enhancement")
st.caption("Uses the real GFPGAN model when its checkpoint is available. No fallback image is presented as a result.")

config = state.load_config()
features = config.get("features") if isinstance(config.get("features"), dict) else {}
if not features.get("gfpgan"):
    st.warning("Enhancement model is unavailable on this deployment. A request will return the real service error.")

saved = state.get_result("source_image")
source_options = ["Upload a new image"]
if isinstance(saved, dict) and saved.get("bytes"):
    source_options.append("Use the last analysed image")
source_choice = st.radio("Image source", source_options, horizontal=True)

image_bytes: bytes | None = None
filename = "enhancement-input.png"
mime_type = "image/png"
if source_choice == "Use the last analysed image":
    image_bytes = bytes(saved["bytes"])
    filename = str(saved.get("filename") or filename)
    mime_type = str(saved.get("mime_type") or mime_type)
else:
    uploaded = st.file_uploader(
        "Upload a clear facial portrait",
        type=["jpg", "jpeg", "png", "webp"],
        max_upload_size=10,
    )
    if uploaded is not None:
        image_bytes = uploaded.getvalue()
        filename = uploaded.name
        mime_type = uploaded.type or "image/jpeg"

strength = st.slider("Restoration strength", 5, 85, 35, 5)

if image_bytes is None:
    st.info("Choose an image to enhance.")
else:
    st.image(image_bytes, caption="Input", width="stretch")
    if st.button("Enhance image", type="primary"):
        with st.spinner("Enhancing with the configured model..."):
            try:
                result = api_client.enhance(image_bytes, filename, mime_type, strength)
            except api_client.ApiError as error:
                st.error(f"Enhancement failed: {error.message} ({error.code})")
            else:
                state.set_result("enhancement", result)
                st.success("Enhancement complete.")

    enhancement = state.get_result("enhancement")
    if isinstance(enhancement, dict) and enhancement.get("image"):
        enhanced_bytes = api_client.data_url_bytes(str(enhancement["image"]))
        detail_column, image_column = st.columns([1, 2])
        with detail_column:
            st.subheader("Result")
            st.markdown(f"**Method:** {enhancement.get('method', 'not reported')}")
            st.markdown(f"**Mode:** {enhancement.get('mode_label', 'not reported')}")
            st.markdown(f"**Strength:** {enhancement.get('strength', strength)}")
            st.markdown(f"**Face detected:** {enhancement.get('face_detected')}")
            st.markdown(f"**Processing:** {enhancement.get('processing_ms', 'not reported')} ms")
            for note in enhancement.get("notes") or []:
                st.caption(str(note))
            acne_note = enhancement.get("acne_specific_retouch")
            if isinstance(acne_note, dict):
                st.caption(str(acne_note.get("reason", "")))
            st.download_button(
                "Download enhanced PNG",
                data=enhanced_bytes,
                file_name="acnelyze-enhancement.png",
                mime="image/png",
                width="stretch",
            )
        with image_column:
            st.image(enhanced_bytes, caption="Enhanced", width="stretch")
        st.info(str(enhancement.get("disclaimer", config.get("disclaimer", "Cosmetic enhancement only."))))
