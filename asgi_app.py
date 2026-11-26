from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from starlette.routing import Mount

_SECRET_CANDIDATES = {
    "GEMINI_API_KEY": ("GEMINI_API_KEY", "gemini_api_key", "GOOGLE_API_KEY", "google_api_key"),
    "GEMINI_MODEL": ("GEMINI_MODEL", "gemini_model"),
    "GEMINI_TIMEOUT_SECONDS": ("GEMINI_TIMEOUT_SECONDS", "gemini_timeout_seconds"),
    "MAX_UPLOAD_MB": ("MAX_UPLOAD_MB", "max_upload_mb"),
    "GFPGAN_WEIGHTS": ("GFPGAN_WEIGHTS", "gfpgan_weights"),
    "YOLO_WEIGHTS": ("YOLO_WEIGHTS", "yolo_weights"),
    "SKIN_CONDITION_WEIGHTS": ("SKIN_CONDITION_WEIGHTS", "skin_condition_weights"),
    "SKIN_CONDITION_LABEL_MAP": ("SKIN_CONDITION_LABEL_MAP", "skin_condition_label_map"),
    "CORS_ORIGINS": ("CORS_ORIGINS", "cors_origins"),
    "SUPABASE_URL": ("SUPABASE_URL", "supabase_url"),
    "SUPABASE_JWT_SECRET": ("SUPABASE_JWT_SECRET", "supabase_jwt_secret"),
}


def _secret_value(candidates: tuple[str, ...]) -> str:
    try:
        secrets = st.secrets
    except Exception:
        return ""
    for key in candidates:
        try:
            value = secrets.get(key)
        except Exception:
            continue
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            text = ",".join(str(item).strip() for item in value if str(item).strip())
        else:
            text = str(value).strip()
        if text:
            return text
    return ""


def _configure_environment() -> None:
    for env_key, candidates in _SECRET_CANDIDATES.items():
        if os.environ.get(env_key, "").strip():
            continue
        value = _secret_value(candidates)
        if value:
            os.environ[env_key] = value


_configure_environment()

from cloud_api import PrefixedFastAPI, fastapi_app

ROOT = Path(__file__).resolve().parent

app = st.App(
    str(ROOT / "streamlit_ui" / "app.py"),
    routes=[Mount("/api", app=PrefixedFastAPI(fastapi_app, "/api"))],
)
