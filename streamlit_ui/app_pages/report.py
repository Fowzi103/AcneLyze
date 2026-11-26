from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_ui import api_client, state

st.title("PDF Report")
st.caption("Creates a PDF from results produced by this session using the backend report service.")

scan = state.get_result("scan")
analysis = state.get_result("analysis")
enhancement = state.get_result("enhancement")
tips = state.get_result("tips")
diet = state.get_result("diet")

sections = {
    "Skin analysis": isinstance(analysis, dict) and bool(analysis),
    "Enhancement": isinstance(enhancement, dict) and bool(enhancement),
    "Beauty tips": isinstance(tips, dict) and bool(tips),
    "Diet plan": isinstance(diet, dict) and bool(diet),
}
for name, ready in sections.items():
    if ready:
        st.success(f"{name}: saved")
    else:
        st.warning(f"{name}: not saved yet")

if not any(sections.values()):
    st.info("Run at least one analysis, enhancement, tips, or diet workflow before generating a report.")
    st.stop()

scan_payload = scan if isinstance(scan, dict) else {}
payload = {
    "scan": scan_payload or None,
    "analysis": analysis if isinstance(analysis, dict) else None,
    "detection": scan_payload.get("detection"),
    "condition": scan_payload.get("condition"),
    "enhancement": enhancement if isinstance(enhancement, dict) else None,
    "input": scan_payload.get("input"),
    "tips": tips if isinstance(tips, dict) else None,
    "diet": diet if isinstance(diet, dict) else None,
}

if st.button("Generate PDF report", type="primary"):
    with st.spinner("Building PDF..."):
        try:
            pdf_bytes = api_client.report_pdf(payload)
        except api_client.ApiError as error:
            st.error(f"Report failed: {error.message} ({error.code})")
        else:
            state.set_result("report_pdf", pdf_bytes)
            st.success("Report ready.")

report_bytes = state.get_result("report_pdf")
if isinstance(report_bytes, (bytes, bytearray)) and report_bytes:
    st.download_button(
        "Download AcneLyze report",
        data=bytes(report_bytes),
        file_name="acnelyze-report.pdf",
        mime="application/pdf",
        width="stretch",
    )
    st.caption(f"PDF size: {len(report_bytes) / 1024:.1f} KB")
