"""Conservative .rm inspection and synthetic stroke renderer.

This module intentionally does not claim to decode the proprietary v6 block
payload. It recognizes the public v6 header prefix and provides a separate,
explicit JSON fixture contract for testing stroke models and SVG rendering.
No device file is opened by this module.
"""

from __future__ import annotations

import html
import json
import math
import re
from dataclasses import dataclass
from typing import Any


RM_HEADER_RE = re.compile(rb"^reMarkable \.lines file, version=(\d+)")
SYNTHETIC_FIXTURE_FORMAT = "remarkable-stroke-fixture-v1"


@dataclass(frozen=True)
class StrokePoint:
    x: float
    y: float
    pressure: float = 1.0


@dataclass(frozen=True)
class Stroke:
    points: tuple[StrokePoint, ...]
    color: str
    width: float
    opacity: float = 1.0


@dataclass(frozen=True)
class StrokeDocument:
    width: int
    height: int
    strokes: tuple[Stroke, ...]
    source: str


@dataclass(frozen=True)
class ParseResult:
    ok: bool
    status: str
    message: str
    version: int | None = None
    document: StrokeDocument | None = None


def inspect_rm_header(data: bytes) -> ParseResult:
    """Recognize the public header only; never parse the binary payload."""

    match = RM_HEADER_RE.match(data[:64])
    if match is None:
        return ParseResult(False, "invalid_header", "Kein bekannter reMarkable-.rm-Header.")

    version = int(match.group(1))
    if version != 6:
        return ParseResult(
            False,
            "unsupported_version",
            f"Erkanntes .rm-Format v{version}; dieser Proof of Concept unterstützt nur Header v6.",
            version=version,
        )

    if len(data) < 43:
        return ParseResult(
            False,
            "truncated_header",
            "Erkanntes v6-Headerpräfix, aber die öffentliche Headerlänge von 43 Bytes ist nicht erreicht.",
            version=6,
        )

    return ParseResult(
        False,
        "v6_payload_not_implemented",
        "v6-Header erkannt; der proprietäre Blockpayload wird in diesem Skeleton nicht dekodiert.",
        version=6,
    )


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field} muss eine endliche Zahl sein.")
    return float(value)


def parse_synthetic_fixture(data: bytes) -> ParseResult:
    """Parse the repository-owned fixture format, not a device .rm file."""

    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return ParseResult(False, "invalid_fixture", f"Fixture ist kein gültiges UTF-8-JSON: {exc}")

    try:
        if not isinstance(payload, dict) or payload.get("format") != SYNTHETIC_FIXTURE_FORMAT:
            raise ValueError(f"format muss {SYNTHETIC_FIXTURE_FORMAT!r} sein.")
        width = int(_number(payload.get("width"), "width"))
        height = int(_number(payload.get("height"), "height"))
        if width <= 0 or height <= 0:
            raise ValueError("width und height müssen größer als 0 sein.")

        strokes: list[Stroke] = []
        raw_strokes = payload.get("strokes")
        if not isinstance(raw_strokes, list):
            raise ValueError("strokes muss eine Liste sein.")
        for index, raw_stroke in enumerate(raw_strokes):
            if not isinstance(raw_stroke, dict):
                raise ValueError(f"stroke {index} muss ein Objekt sein.")
            color = raw_stroke.get("color")
            if not isinstance(color, str) or re.fullmatch(r"#[0-9a-fA-F]{6}", color) is None:
                raise ValueError(f"stroke {index} hat keine gültige #RRGGBB-Farbe.")
            stroke_width = _number(raw_stroke.get("width"), f"stroke {index}.width")
            opacity = _number(raw_stroke.get("opacity", 1.0), f"stroke {index}.opacity")
            if stroke_width <= 0 or not 0 < opacity <= 1:
                raise ValueError(f"stroke {index} hat width/opacity außerhalb des erlaubten Bereichs.")
            raw_points = raw_stroke.get("points")
            if not isinstance(raw_points, list) or len(raw_points) < 2:
                raise ValueError(f"stroke {index} braucht mindestens zwei Punkte.")
            points = tuple(
                StrokePoint(
                    _number(point.get("x"), f"stroke {index}.point.x"),
                    _number(point.get("y"), f"stroke {index}.point.y"),
                    _number(point.get("pressure", 1.0), f"stroke {index}.point.pressure"),
                )
                for point in raw_points
            )
            if any(point.pressure < 0 or point.pressure > 1 for point in points):
                raise ValueError(f"stroke {index} hat pressure außerhalb von 0..1.")
            strokes.append(Stroke(points, color, stroke_width, opacity))
        document = StrokeDocument(width, height, tuple(strokes), "synthetic_fixture")
        return ParseResult(True, "fixture_ok", "Synthetisches Stroke-Modell gelesen.", document=document)
    except (AttributeError, TypeError, ValueError) as exc:
        return ParseResult(False, "invalid_fixture", str(exc))


def render_svg(document: StrokeDocument) -> str:
    """Render the explicit stroke model to dependency-free SVG."""

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{document.width}" '
        f'height="{document.height}" viewBox="0 0 {document.width} {document.height}" '
        'data-source="synthetic-stroke-fixture-v1">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for stroke in document.strokes:
        points = " ".join(f"{point.x:.3f},{point.y:.3f}" for point in stroke.points)
        parts.append(
            f'<polyline points="{html.escape(points, quote=True)}" '
            f'fill="none" stroke="{html.escape(stroke.color, quote=True)}" '
            f'stroke-width="{stroke.width:.3f}" stroke-opacity="{stroke.opacity:.3f}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    parts.append("</svg>")
    return "".join(parts)

