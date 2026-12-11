#!/usr/bin/env python3
"""Minimaler Backend-Prototyp für das KI-Notizbuch.

Standardmäßig läuft der Dienst im Mock-Modus und macht keine Netzwerk- oder
OpenAI-Anfrage. Der OpenAI-Adapter wird nur aktiviert, wenn
KI_NOTEBOOK_MODE=openai und OPENAI_API_KEY gesetzt sind.
"""

from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import os
import sys
import threading
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.request import Request, urlopen

MAX_BODY_BYTES = 12 * 1024 * 1024
MAX_IDEMPOTENCY_ENTRIES = 128
DEFAULT_MODEL = "gpt-6.3-astra"
VALID_CONFIDENCES = {"high", "medium", "low"}
VALID_LAYOUTS = {"append_below", "side", "continuation"}
VALID_STROKE_SOURCES = {"rm_v6_strokes"}
_response_cache: OrderedDict[str, tuple[str, dict[str, Any]]] = OrderedDict()
_response_cache_lock = threading.Lock()


class NotebookError(Exception):
    """Expected client or configuration error."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def mode() -> str:
    return os.environ.get("KI_NOTEBOOK_MODE", "mock").strip().lower()


def is_loopback_host(host: str) -> bool:
    normalized = host.strip().lower()
    if normalized == "localhost":
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False


def server_security_error(host: str, device_token: str | None, tls_terminated: str | None) -> str | None:
    if is_loopback_host(host):
        return None
    if not device_token:
        return "Non-loopback binding requires BACKEND_DEVICE_TOKEN."
    if tls_terminated != "1":
        return "Non-loopback binding requires TLS termination via a trusted reverse proxy."
    return None


def request_authorised(host: str, expected_token: str, authorization: str) -> bool:
    if expected_token:
        return authorization == f"Bearer {expected_token}"
    return is_loopback_host(host)


def validate_request(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise NotebookError("Request must be a JSON object.")
    required = ("page_id", "image", "layout")
    missing = [key for key in required if key not in payload]
    if missing:
        raise NotebookError("Missing fields: " + ", ".join(missing))
    if not isinstance(payload["page_id"], str) or not payload["page_id"].strip():
        raise NotebookError("page_id must be a non-empty string.")
    image = payload["image"]
    if not isinstance(image, dict) or image.get("content_type") != "image/png":
        raise NotebookError("Only image/png page payloads are accepted in this prototype.")
    encoded = image.get("base64")
    if not isinstance(encoded, str) or not encoded:
        raise NotebookError("image.base64 is required.")
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise NotebookError("image.base64 is not valid base64.") from exc
    if not decoded:
        raise NotebookError("The page image is empty.")
    layout = payload["layout"]
    if not isinstance(layout, dict) or layout.get("preferred") not in VALID_LAYOUTS:
        raise NotebookError("layout.preferred must be append_below, side or continuation.")
    continuation_allowed = layout.get("continuation_allowed", True)
    if not isinstance(continuation_allowed, bool):
        raise NotebookError("layout.continuation_allowed must be boolean.")
    if layout["preferred"] == "continuation" and not continuation_allowed:
        raise NotebookError("continuation layout requires continuation_allowed=true.")
    return payload


def _validate_layout(payload: dict[str, Any]) -> None:
    layout = payload.get("layout")
    if not isinstance(layout, dict) or layout.get("preferred") not in VALID_LAYOUTS:
        raise NotebookError("layout.preferred must be append_below, side or continuation.")
    continuation_allowed = layout.get("continuation_allowed", True)
    if not isinstance(continuation_allowed, bool):
        raise NotebookError("layout.continuation_allowed must be boolean.")
    if layout["preferred"] == "continuation" and not continuation_allowed:
        raise NotebookError("continuation layout requires continuation_allowed=true.")


def validate_stroke_request(payload: Any) -> dict[str, Any]:
    """Validate the offline adapter's decoded-stroke extension.

    This is deliberately separate from ``validate_request``: a decoded stroke
    model is not an image and must never be labelled as ``image/png``.
    """

    if not isinstance(payload, dict):
        raise NotebookError("Stroke request must be a JSON object.")
    required = ("page_id", "source", "stroke_model", "layout")
    missing = [key for key in required if key not in payload]
    if missing:
        raise NotebookError("Missing fields: " + ", ".join(missing))
    if not isinstance(payload["page_id"], str) or not payload["page_id"].strip():
        raise NotebookError("page_id must be a non-empty string.")
    if payload["source"] not in VALID_STROKE_SOURCES:
        raise NotebookError("source must be rm_v6_strokes.")
    model = payload["stroke_model"]
    if not isinstance(model, dict):
        raise NotebookError("stroke_model must be an object.")
    if model.get("format_version") != 6:
        raise NotebookError("stroke_model.format_version must be 6.")
    for field in ("block_count", "line_count", "point_count"):
        value = model.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise NotebookError(f"stroke_model.{field} must be a non-negative integer.")
    if not isinstance(model.get("unsupported_features", []), list) or not all(
        isinstance(item, str) for item in model.get("unsupported_features", [])
    ):
        raise NotebookError("stroke_model.unsupported_features must be a list of strings.")
    if "request_id" in payload and (
        not isinstance(payload["request_id"], str) or not payload["request_id"].strip()
    ):
        raise NotebookError("request_id must be a non-empty string.")
    if "language_hint" in payload and (
        not isinstance(payload["language_hint"], str) or not payload["language_hint"].strip()
    ):
        raise NotebookError("language_hint must be a non-empty string.")
    _validate_layout(payload)
    return payload


def mock_response(payload: dict[str, Any]) -> dict[str, Any]:
    preferred = payload["layout"]["preferred"]
    response = {
        "request_id": payload.get("request_id", "mock-request"),
        "language": payload.get("language_hint", "de"),
        "title": "Vorbereitung",
        "answer_markdown": (
            "Bereite dich mit einer kurzen Checkliste vor:\n"
            "- Ziel und gewünschtes Ergebnis notieren.\n"
            "- Die wichtigsten Fragen vorbereiten.\n"
            "- Relevante Unterlagen bereitlegen."
        ),
        "confidence": "high",
        "uncertainties": [],
        "needs_follow_up": False,
        "follow_up_question": None,
        "layout_hint": preferred,
        "continuation_allowed": bool(payload["layout"].get("continuation_allowed", True)),
        "mode": "mock",
    }
    return validate_response(response)


def mock_stroke_response(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a deterministic, explicitly non-OCR response for stroke data."""

    preferred = payload["layout"]["preferred"]
    line_count = payload["stroke_model"]["line_count"]
    if line_count:
        answer = (
            "Lokaler Mock: Die freigegebene Seite wurde als Stroke-Geometrie "
            f"mit {line_count} Linie(n) verarbeitet. Keine OCR- oder "
            "Inhaltsaussage wurde erzeugt."
        )
    else:
        answer = (
            "Lokaler Mock: Es wurden keine unterstützten Linien gefunden. "
            "Daraus wird keine Notiz oder Inhaltsaussage abgeleitet."
        )
    response = {
        "request_id": payload.get("request_id", "local-stroke-mock"),
        "language": payload.get("language_hint", "de"),
        "title": "Lokaler Stroke-Mock",
        "answer_markdown": answer,
        "confidence": "low",
        "uncertainties": ["Das Stroke-Modell enthält keine erkannte Textbedeutung."],
        "needs_follow_up": False,
        "follow_up_question": None,
        "layout_hint": preferred,
        "continuation_allowed": bool(payload["layout"].get("continuation_allowed", True)),
        "mode": "mock",
    }
    return validate_response(response)


def validate_response(response: Any) -> dict[str, Any]:
    if not isinstance(response, dict):
        raise NotebookError("Response must be a JSON object.", 502)
    allowed = {
        "request_id", "language", "title", "answer_markdown", "confidence",
        "uncertainties", "needs_follow_up", "follow_up_question", "layout_hint",
        "continuation_allowed", "mode",
    }
    unexpected = set(response) - allowed
    if unexpected:
        raise NotebookError("Response contains unexpected fields.", 502)
    required = {
        "request_id", "language", "title", "answer_markdown", "confidence",
        "uncertainties", "needs_follow_up", "follow_up_question", "layout_hint",
        "continuation_allowed", "mode",
    }
    missing = required - set(response)
    if missing:
        raise NotebookError("Response is missing required fields.", 502)
    if not all(isinstance(response[key], str) and response[key].strip() for key in ("request_id", "language", "title", "answer_markdown")):
        raise NotebookError("Response text fields are invalid.", 502)
    if response["confidence"] not in VALID_CONFIDENCES:
        raise NotebookError("Response confidence is invalid.", 502)
    if response["layout_hint"] not in VALID_LAYOUTS:
        raise NotebookError("Response layout_hint is invalid.", 502)
    if not isinstance(response["uncertainties"], list) or not all(isinstance(item, str) for item in response["uncertainties"]):
        raise NotebookError("Response uncertainties must be a list of strings.", 502)
    if not isinstance(response["needs_follow_up"], bool):
        raise NotebookError("Response needs_follow_up must be boolean.", 502)
    if response["follow_up_question"] is not None and not isinstance(response["follow_up_question"], str):
        raise NotebookError("Response follow_up_question must be null or a string.", 502)
    if not isinstance(response["continuation_allowed"], bool):
        raise NotebookError("Response continuation_allowed must be boolean.", 502)
    if response["layout_hint"] == "continuation" and not response["continuation_allowed"]:
        raise NotebookError("Continuation response must allow continuation.", 502)
    if response["mode"] not in {"mock", "openai"}:
        raise NotebookError("Response mode is invalid.", 502)
    return response


def response_text(response: dict[str, Any]) -> str:
    if isinstance(response.get("output_text"), str):
        return response["output_text"]
    parts: list[str] = []
    for item in response.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                parts.append(content["text"])
    return "\n".join(parts).strip()


def normalise_openai_text(text: str, payload: dict[str, Any]) -> dict[str, Any]:
    parsed: dict[str, Any] | None = None
    try:
        candidate = json.loads(text)
        if isinstance(candidate, dict):
            parsed = candidate
    except json.JSONDecodeError:
        parsed = None
    if parsed is None:
        parsed = {"answer_markdown": text}
    result = {
        "request_id": payload.get("request_id", "openai-request"),
        "language": parsed.get("language", payload.get("language_hint", "de")),
        "title": parsed.get("title", "KI-Antwort"),
        "answer_markdown": parsed.get("answer_markdown", text),
        "confidence": parsed.get("confidence", "medium"),
        "uncertainties": parsed.get("uncertainties", []),
        "needs_follow_up": bool(parsed.get("needs_follow_up", False)),
        "follow_up_question": parsed.get("follow_up_question"),
        "layout_hint": parsed.get("layout_hint", "append_below"),
        "continuation_allowed": bool(parsed.get("continuation_allowed", True)),
        "mode": "openai",
    }
    if not isinstance(result["answer_markdown"], str) or not result["answer_markdown"].strip():
        raise NotebookError("OpenAI returned no usable answer.", 502)
    return validate_response(result)


def openai_response(payload: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise NotebookError("OpenAI mode requires OPENAI_API_KEY in the backend environment.", 503)
    image = payload["image"]
    image_data_url = f"data:{image['content_type']};base64,{image['base64']}"
    prompt = (
        "Read the handwritten page image. Return only a JSON object with the keys "
        "language, title, answer_markdown, confidence, uncertainties, "
        "needs_follow_up, follow_up_question, layout_hint and continuation_allowed. "
        "Answer compactly in the language of the note. Do not invent details."
    )
    request_body = {
        "model": os.environ.get("OPENAI_MODEL", DEFAULT_MODEL),
        "input": [{
            "role": "user",
            "content": [
                {"type": "input_text", "text": prompt},
                {"type": "input_image", "image_url": image_data_url},
            ],
        }],
    }
    request = Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(request_body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            decoded = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - map network/provider errors to one safe response
        raise NotebookError("OpenAI request failed; no page content was stored.", 502) from exc
    return normalise_openai_text(response_text(decoded), payload)


def process_payload(payload: Any) -> dict[str, Any]:
    """Validate and process one request without opening a socket.

    Keeping this boundary pure makes the mock and schema contract testable in
    restricted host environments where binding a local port is unavailable.
    """
    validated = validate_request(payload)
    return openai_response(validated) if mode() == "openai" else mock_response(validated)


def process_stroke_model(payload: Any) -> dict[str, Any]:
    """Process decoded strokes locally; this path never calls OpenAI."""

    validated = validate_stroke_request(payload)
    if mode() == "openai":
        raise NotebookError("The local stroke-model adapter is mock-only; no OpenAI call is allowed.", 503)
    return mock_stroke_response(validated)


def process_request(payload: Any, raw_body: bytes, idempotency_header: str | None = None) -> dict[str, Any]:
    validated = validate_request(payload)
    fingerprint = hashlib.sha256(raw_body).hexdigest()
    request_key = idempotency_header or validated.get("request_id") or f"body:{fingerprint}"
    if not isinstance(request_key, str) or not request_key.strip():
        raise NotebookError("Idempotency-Key must be a non-empty string.")
    with _response_cache_lock:
        cached = _response_cache.get(request_key)
        if cached is not None:
            cached_fingerprint, cached_response = cached
            if cached_fingerprint != fingerprint:
                raise NotebookError("Idempotency-Key was reused for different content.", 409)
            _response_cache.move_to_end(request_key)
            return cached_response

        # Keep the first computation inside the lock. This serializes the
        # prototype's bounded in-memory cache and prevents two concurrent
        # identical requests from triggering two provider calls.
        response = process_payload(validated)
        _response_cache[request_key] = (fingerprint, response)
        _response_cache.move_to_end(request_key)
        while len(_response_cache) > MAX_IDEMPOTENCY_ENTRIES:
            _response_cache.popitem(last=False)
    return response


class Handler(BaseHTTPRequestHandler):
    server_version = "KI-Notizbuch-Backend/0.1"

    def log_message(self, _format: str, *_args: Any) -> None:
        # Do not log request bodies or URLs that could contain private context.
        return

    def send_json(self, status: int, body: dict[str, Any]) -> None:
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def device_authorised(self) -> bool:
        expected = os.environ.get("BACKEND_DEVICE_TOKEN", "").strip()
        host = str(self.server.server_address[0])
        return request_authorised(host, expected, self.headers.get("Authorization", ""))

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path == "/health":
            self.send_json(200, {"ok": True, "mode": mode(), "storage": "request_only"})
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path != "/v1/notebook/answers":
            self.send_json(404, {"error": "not_found"})
            return
        if not self.device_authorised():
            self.send_json(401, {"error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                raise NotebookError("Request body size is invalid.")
            raw_body = self.rfile.read(length)
            result = process_request(
                json.loads(raw_body.decode("utf-8")),
                raw_body,
                self.headers.get("Idempotency-Key"),
            )
            self.send_json(200, result)
        except json.JSONDecodeError:
            self.send_json(400, {"error": "invalid_json"})
        except NotebookError as exc:
            self.send_json(exc.status, {"error": str(exc)})
        except Exception:
            self.send_json(500, {"error": "internal_error"})


def main() -> int:
    host = os.environ.get("BACKEND_HOST", "127.0.0.1")
    port = int(os.environ.get("BACKEND_PORT", "8787"))
    security_error = server_security_error(
        host,
        os.environ.get("BACKEND_DEVICE_TOKEN", "").strip(),
        os.environ.get("BACKEND_TLS_TERMINATED", "0").strip(),
    )
    if security_error:
        print(security_error, file=sys.stderr)
        return 2
    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"KI-Notizbuch-Backend listening on {host}:{port} mode={mode()}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
