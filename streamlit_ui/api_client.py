from __future__ import annotations

import asyncio
import base64
from typing import Any

import httpx

from cloud_api import fastapi_app

BASE_URL = "http://acnelyze.local"


class ApiError(Exception):
    def __init__(self, message: str, code: str = "request_failed", status_code: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def _detail_message(detail: Any) -> str:
    if isinstance(detail, str):
        return detail.strip()
    if isinstance(detail, list):
        parts: list[str] = []
        for item in detail:
            if isinstance(item, dict):
                value = str(item.get("msg") or item.get("message") or "").strip()
            else:
                value = str(item).strip()
            if value:
                parts.append(value)
        return "; ".join(parts)
    if isinstance(detail, dict):
        return str(detail.get("msg") or detail.get("message") or "").strip()
    return ""


def _error_payload(response: httpx.Response) -> tuple[str, str]:
    payload: Any = {}
    if response.content:
        try:
            payload = response.json()
        except ValueError:
            payload = {}
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "").strip()
            code = str(error.get("code") or "request_failed").strip()
            if message:
                return message, code
        detail = _detail_message(payload.get("detail"))
        if detail:
            return detail, "request_failed"
    return f"Request failed ({response.status_code}).", "request_failed"


async def _request(
    method: str,
    path: str,
    *,
    json_body: Any = None,
    data: dict[str, Any] | None = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
    params: dict[str, Any] | None = None,
    raw: bool = False,
) -> Any:
    transport = httpx.ASGITransport(app=fastapi_app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url=BASE_URL,
        timeout=120.0,
        headers={"X-User-Id": "streamlit-user"},
    ) as client:
        response = await client.request(
            method,
            path,
            json=json_body,
            data=data,
            files=files,
            params=params,
        )
    if not response.is_success:
        message, code = _error_payload(response)
        raise ApiError(message, code, response.status_code)
    if raw:
        return response
    if not response.content:
        return {}
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError("The API returned an invalid response.", "invalid_response", response.status_code) from exc


def call(
    method: str,
    path: str,
    *,
    json_body: Any = None,
    data: dict[str, Any] | None = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
    params: dict[str, Any] | None = None,
    raw: bool = False,
) -> Any:
    return asyncio.run(
        _request(
            method,
            path,
            json_body=json_body,
            data=data,
            files=files,
            params=params,
            raw=raw,
        )
    )


def get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    result = call("GET", path, params=params)
    return result if isinstance(result, dict) else {}


def post_json(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    result = call("POST", path, json_body=payload)
    return result if isinstance(result, dict) else {}


def post_upload(
    path: str,
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    fields: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = {key: str(value) for key, value in (fields or {}).items() if value is not None}
    files = {"file": (filename, file_bytes, mime_type)}
    result = call("POST", path, data=data, files=files)
    return result if isinstance(result, dict) else {}


def health() -> dict[str, Any]:
    return get("/api/health")


def config() -> dict[str, Any]:
    return get("/api/config")


def uploads_validate(file_bytes: bytes, filename: str, mime_type: str) -> dict[str, Any]:
    return post_upload("/api/uploads/validate", file_bytes, filename, mime_type)


def face_check(file_bytes: bytes, filename: str, mime_type: str) -> dict[str, Any]:
    return post_upload("/api/face-check", file_bytes, filename, mime_type)


def analyze(file_bytes: bytes, filename: str, mime_type: str) -> dict[str, Any]:
    return post_upload("/api/analyze", file_bytes, filename, mime_type)


def skin_analysis(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    confidence: float | None = None,
    iou: float | None = None,
    threshold: float | None = None,
) -> dict[str, Any]:
    fields = {
        "confidence": confidence,
        "iou": iou,
        "threshold": threshold,
    }
    return post_upload("/api/skin-analysis", file_bytes, filename, mime_type, fields)


def enhance(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    strength: int = 35,
) -> dict[str, Any]:
    return post_upload("/api/enhance", file_bytes, filename, mime_type, {"strength": strength})


def enhance_png(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    strength: int = 35,
) -> bytes:
    files = {"file": (filename, file_bytes, mime_type)}
    response = call(
        "POST",
        "/api/enhance/png",
        data={"strength": str(strength)},
        files=files,
        raw=True,
    )
    return bytes(response.content)


def tips(payload: dict[str, Any]) -> dict[str, Any]:
    return post_json("/api/tips", payload)


def diet(payload: dict[str, Any]) -> dict[str, Any]:
    return post_json("/api/diet", payload)


def chat(messages: list[dict[str, str]], language: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
    return post_json(
        "/api/chat",
        {
            "messages": messages,
            "language": language,
            "context": context,
        },
    )


def report_pdf(payload: dict[str, Any]) -> bytes:
    response = call("POST", "/api/report/pdf", json_body=payload, raw=True)
    return bytes(response.content)


def data_url_bytes(data_url: str) -> bytes:
    value = data_url.strip()
    if "," in value:
        value = value.split(",", 1)[1]
    return base64.b64decode(value)
