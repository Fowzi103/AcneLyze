from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state

st.title("Skin Analysis")
st.caption("Uses real image measurements and reports model availability instead of inventing results.")

config = state.load_config()
features = config.get("features") if isinstance(config.get("features"), dict) else {}

uploaded = st.file_uploader(
    "Upload a clear frontal portrait",
    type=["jpg", "jpeg", "png", "webp"],
    max_upload_size=10,
)

if uploaded is None:
    st.info("Upload an image to validate and analyse it.")
else:
    image_bytes = uploaded.getvalue()
    filename = uploaded.name
    mime_type = uploaded.type or "image/jpeg"

    preview_column, action_column = st.columns([2, 1])
    with preview_column:
        st.image(image_bytes, caption=f"{filename} ({len(image_bytes) / 1024 / 1024:.2f} MB)", width="stretch")
    with action_column:
        st.subheader("Checks")
        if st.button("Validate image", width="stretch"):
            with st.spinner("Validating image..."):
                try:
                    validation = api_client.uploads_validate(image_bytes, filename, mime_type)
                except api_client.ApiError as error:
                    st.error(f"{error.message} ({error.code})")
                else:
                    st.success(validation.get("note", "Image is valid."))
                    st.caption(
                        f"{validation.get('width')} x {validation.get('height')} "
                        f"{validation.get('format', '')} • {validation.get('size_bytes')} bytes"
                    )
        if st.button("Optional face check", width="stretch"):
            with st.spinner("Checking for a face..."):
                try:
                    face = api_client.face_check(image_bytes, filename, mime_type)
                except api_client.ApiError as error:
                    st.error(f"{error.message} ({error.code})")
                else:
                    if face.get("face_detected"):
                        st.success(face.get("message", "Face detected."))
                    else:
                        st.warning(face.get("message", "No clear frontal face detected."))

        confidence = st.slider("Detection confidence", 0.05, 0.95, 0.25, 0.05)
        iou = st.slider("Detection overlap", 0.05, 0.95, 0.45, 0.05)
        use_threshold = st.checkbox("Set condition threshold", value=False)
        threshold = st.slider("Condition threshold", 0.05, 0.95, 0.70, 0.05) if use_threshold else None

        if not features.get("acne_detection"):
            st.caption("Lesion detection model is unavailable on this deployment.")
        if not features.get("skin_condition_classification"):
            st.caption("Skin-condition classifier is unavailable on this deployment.")

        analyse = st.button("Run skin analysis", type="primary", width="stretch")

    if analyse:
        with st.spinner("Running real image analysis..."):
            try:
                result = api_client.skin_analysis(
                    image_bytes,
                    filename,
                    mime_type,
                    confidence=confidence,
                    iou=iou,
                    threshold=threshold,
                )
            except api_client.ApiError as error:
                st.error(f"Analysis failed: {error.message} ({error.code})")
            else:
                state.set_result("scan", result)
                state.set_result("analysis", result.get("analysis"))
                state.set_result("source_image", {
                    "bytes": image_bytes,
                    "filename": filename,
                    "mime_type": mime_type,
                })
                st.success("Analysis complete. Results saved for tips, chat, enhancement, and reporting.")

    result = state.get_result("scan") if isinstance(state.get_result("scan"), dict) else None
    if not result:
        st.stop()

    analysis = result.get("analysis") if isinstance(result.get("analysis"), dict) else {}
    st.divider()
    st.subheader("Visible measurements")
    overall = analysis.get("overall_score")
    if isinstance(overall, (int, float)):
        st.metric("Overall visible score", f"{float(overall):.1f}/100")
        st.progress(min(max(float(overall) / 100, 0.0), 1.0))
    if analysis.get("severity"):
        st.markdown(f"**Severity:** {analysis['severity']}")
    if analysis.get("concerns"):
        st.markdown("**Concerns:** " + ", ".join(str(value) for value in analysis["concerns"]))
    if analysis.get("focus_regions"):
        st.markdown("**Focus regions:** " + ", ".join(str(value) for value in analysis["focus_regions"]))

    for region in analysis.get("regions") or []:
        if not isinstance(region, dict):
            continue
        with st.expander(f"{str(region.get('label') or region.get('id', 'Region')).replace('_', ' ').title()}"):
            score = region.get("score")
            if isinstance(score, (int, float)):
                st.metric("Region score", f"{float(score):.1f}/100")
            st.markdown(f"Primary concern: **{region.get('primary_concern', 'not reported')}**")
            st.markdown(f"Measurement quality: **{region.get('measurement_quality', 'not reported')}**")
            st.json(region.get("metrics", {}))

    detection_error = result.get("detection_error")
    if isinstance(detection_error, dict):
        st.warning(f"Lesion detection unavailable: {detection_error.get('message', 'unknown error')}")
    detection = result.get("detection")
    if isinstance(detection, dict):
        st.subheader("Lesion detection")
        st.markdown(str(detection.get("summary", "")))
        counts = detection.get("lesion_counts")
        if isinstance(counts, dict) and counts:
            st.json(counts)
        else:
            st.caption("No lesion counts were reported.")

    condition_error = result.get("condition_error")
    if isinstance(condition_error, dict):
        st.warning(f"Condition classification unavailable: {condition_error.get('message', 'unknown error')}")
    condition = result.get("condition")
    if isinstance(condition, dict):
        st.subheader("Skin condition")
        st.markdown(str(condition.get("summary", "")))
        primary = condition.get("primary_condition")
        if isinstance(primary, dict):
            st.markdown(
                f"**Primary:** {primary.get('label', 'not reported')} "
                f"(score: {primary.get('score')})"
            )
        st.caption(str(condition.get("disclaimer", "")))

    st.caption(str(analysis.get("disclaimer", config.get("disclaimer", "Educational estimate only."))))
