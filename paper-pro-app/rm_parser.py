"""Small, dependency-free reader for the documented subset of ``.rm`` v6.

The v6 format is not officially specified by reMarkable.  This module therefore
implements only structures reproduced by public MIT-licensed references and
fixtures: the 43-byte header, bounded top-level blocks, scene line items and
their point payloads (line versions 1 and 2).  Unknown blocks are skipped and
unsupported CRDT/text/layer semantics are reported explicitly.  The module
never opens a device path; callers provide bytes and choose how to obtain them.

The repository also keeps a separate JSON fixture contract for synthetic tests.
"""

from __future__ import annotations

import html
import json
import math
import re
import struct
from dataclasses import dataclass
from typing import Any


RM_HEADER_RE = re.compile(rb"^reMarkable \.lines file, version=(\d+)")
RM_V6_HEADER = b"reMarkable .lines file, version=6          "
SYNTHETIC_FIXTURE_FORMAT = "remarkable-stroke-fixture-v1"

_PEN_COLORS = {
    0: "#20211f",  # black
    1: "#858585",  # gray
    2: "#ffffff",  # white
    3: "#f2c94c",  # yellow
    4: "#35a66f",  # green
    5: "#e88ca6",  # pink
    6: "#4e8bd6",  # blue
    7: "#d95656",  # red
    8: "#6e6e6e",  # gray overlap
    9: "#f2c94c",  # highlight; opacity is reduced below
    11: "#3ca6b8",  # cyan
    12: "#b05ac7",  # magenta
}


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
    block_count: int = 0
    line_count: int = 0
    unsupported_features: tuple[str, ...] = ()


class _RMDecodeError(ValueError):
    """Malformed or unsupported bytes in the bounded v6 reader."""


class _Reader:
    """Little-endian reader with a hard end position."""

    def __init__(self, data: bytes, start: int = 0, end: int | None = None):
        self.data = data
        self.pos = start
        self.end = len(data) if end is None else end
        if not 0 <= start <= self.end <= len(data):
            raise _RMDecodeError("Ungültiger Reader-Bereich.")

    def remaining(self) -> int:
        return self.end - self.pos

    def take(self, count: int) -> bytes:
        if count < 0 or self.pos + count > self.end:
            raise _RMDecodeError(".rm-Payload ist abgeschnitten.")
        result = self.data[self.pos : self.pos + count]
        self.pos += count
        return result

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.take(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.take(4))[0]

    def f32(self) -> float:
        return struct.unpack("<f", self.take(4))[0]

    def f64(self) -> float:
        return struct.unpack("<d", self.take(8))[0]

    def varuint(self) -> int:
        value = 0
        shift = 0
        while True:
            byte = self.u8()
            value |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return value
            shift += 7
            if shift > 63:
                raise _RMDecodeError("Ungültige varuint-Kodierung.")

    def crdt_id(self) -> tuple[int, int]:
        return self.u8(), self.varuint()

    def tag(self) -> tuple[int, int]:
        value = self.varuint()
        return value >> 4, value & 0x0F

    def expect(self, index: int, kind: int) -> None:
        actual_index, actual_kind = self.tag()
        if (actual_index, actual_kind) != (index, kind):
            raise _RMDecodeError(
                f"Unerwartetes Tag ({actual_index}, {actual_kind}); "
                f"erwartet ({index}, {kind})."
            )


def _read_subblock(reader: _Reader, index: int) -> _Reader:
    reader.expect(index, 0x0C)
    length = reader.u32()
    start = reader.pos
    end = start + length
    if end > reader.end:
        raise _RMDecodeError("Subblock reicht über den umschließenden Block hinaus.")
    reader.pos = end
    return _Reader(reader.data, start, end)


def _read_id(reader: _Reader, index: int) -> tuple[int, int]:
    reader.expect(index, 0x0F)
    return reader.crdt_id()


def _read_int(reader: _Reader, index: int) -> int:
    reader.expect(index, 0x04)
    return reader.u32()


def _read_color_rgba(reader: _Reader, index: int) -> str | None:
    if reader.remaining() <= 0:
        return None
    saved = reader.pos
    try:
        reader.expect(index, 0x04)
    except _RMDecodeError:
        reader.pos = saved
        return None
    packed = reader.u32()
    red, green, blue, alpha = (packed >> 16) & 0xFF, (packed >> 8) & 0xFF, packed & 0xFF, (packed >> 24) & 0xFF
    if alpha == 0:
        return None
    return f"#{red:02x}{green:02x}{blue:02x}"


def _read_line_points(payload: _Reader, version: int) -> tuple[StrokePoint, ...]:
    point_size = 24 if version == 1 else 14 if version == 2 else 0
    if not point_size:
        raise _RMDecodeError(f"Nicht unterstützte Line-Version {version}.")
    if payload.remaining() % point_size:
        raise _RMDecodeError("Punkt-Payload hat keine ganzzahlige Punktanzahl.")
    points = []
    while payload.remaining():
        x, y = payload.f32(), payload.f32()
        if version == 1:
            payload.f32()  # speed, not needed by the render model
            payload.f32()  # direction, stored as radians
            payload.f32()  # width, handled by the line thickness
            pressure = payload.f32()
            pressure = max(0.0, min(1.0, pressure))
        else:
            payload.u16()  # speed
            payload.u16()  # width
            payload.u8()  # direction
            pressure = payload.u8() / 255.0
        if not all(math.isfinite(value) for value in (x, y, pressure)):
            raise _RMDecodeError("Stroke-Punkt enthält keine endlichen Werte.")
        points.append(StrokePoint(x, y, pressure))
    return tuple(points)


def _read_line_item(block: _Reader, current_version: int) -> Stroke | None:
    # SceneItemBlock envelope.  IDs are consumed for structural validation;
    # the current renderer does not expose CRDT identity in the stroke model.
    for index in range(1, 5):
        _read_id(block, index)
    _read_int(block, 5)  # deleted_length
    if block.remaining() <= 0:
        return None
    value = _read_subblock(block, 6)
    if value.u8() != 3:  # SceneLineItemBlock.ITEM_TYPE
        raise _RMDecodeError("Scene-Line-Block hat keinen bekannten ITEM_TYPE 3.")

    tool = _read_int(value, 1)
    color_id = _read_int(value, 2)
    thickness = struct.unpack("<d", value.take(8))[0] if (value.tag() == (3, 8)) else None
    if thickness is None or not math.isfinite(thickness) or thickness <= 0:
        raise _RMDecodeError("Line-Block hat eine ungültige Dicke.")
    value.expect(4, 0x04)
    value.f32()  # starting_length
    points_payload = _read_subblock(value, 5)
    points = _read_line_points(points_payload, current_version)
    _read_id(value, 6)  # line timestamp
    if value.remaining() >= 3:
        saved = value.pos
        try:
            _read_id(value, 7)  # optional move id
        except _RMDecodeError:
            value.pos = saved
    rgba = _read_color_rgba(value, 8)
    if value.remaining() != 0:
        raise _RMDecodeError("Line-Block enthält unbekannte Restdaten.")
    if not points:
        return None

    color = rgba or _PEN_COLORS.get(color_id)
    if color is None:
        raise _RMDecodeError(f"Unbekannte PenColor-ID {color_id}.")
    opacity = 0.45 if color_id == 9 or tool in (23,) else 1.0
    return Stroke(points=points, color=color, width=thickness, opacity=opacity)


def parse_rm_v6(data: bytes) -> ParseResult:
    """Decode the supported v6 line subset from bytes supplied by the caller."""

    if not isinstance(data, bytes):
        return ParseResult(False, "invalid_input", "Der .rm-Decoder erwartet bytes.")
    if len(data) < len(RM_V6_HEADER):
        return ParseResult(False, "truncated_header", "Die v6-Kopfzeile ist unvollständig.", version=6)
    if data[: len(RM_V6_HEADER)] != RM_V6_HEADER:
        inspected = inspect_rm_header(data)
        return inspected

    reader = _Reader(data, len(RM_V6_HEADER))
    strokes: list[Stroke] = []
    block_count = 0
    unsupported: set[str] = set()
    try:
        while reader.remaining():
            if reader.remaining() < 8:
                raise _RMDecodeError("Abgeschnittener Top-Level-Blockheader.")
            block_length = reader.u32()
            unknown, minimum, current, block_type = (reader.u8(), reader.u8(), reader.u8(), reader.u8())
            if unknown != 0 or minimum > current:
                raise _RMDecodeError("Ungültige v6-Blockversion im Blockheader.")
            block_payload = _Reader(reader.data, reader.pos, reader.pos + block_length)
            reader.pos += block_length
            block_count += 1
            if block_type == 5:
                stroke = _read_line_item(block_payload, current)
                if stroke is not None:
                    strokes.append(stroke)
            else:
                unsupported.add({0: "migration", 1: "scene_tree", 2: "layers", 3: "text_glyphs", 4: "crdt_groups", 6: "text", 7: "text_document", 8: "crdt_tombstones", 9: "authors", 10: "page_info", 13: "scene_info"}.get(block_type, f"block_type_{block_type}"))
                block_payload.pos = block_payload.end
            if block_payload.remaining() != 0:
                raise _RMDecodeError(f"Blocktyp {block_type} enthält nicht dekodierte Restdaten.")
    except (EOFError, IndexError, struct.error, _RMDecodeError, ValueError) as exc:
        return ParseResult(False, "invalid_v6_payload", f"v6-Payload konnte nicht sicher gelesen werden: {exc}", version=6, block_count=block_count, line_count=len(strokes), unsupported_features=tuple(sorted(unsupported)))

    document = StrokeDocument(1404, 1872, tuple(strokes), "rm_v6_line_subset")
    if strokes:
        status = "rm_v6_lines_ok"
        message = "v6-Line-Blöcke gelesen; nicht unterstützte Szenenbestandteile bleiben sichtbar markiert."
    else:
        status = "rm_v6_structure_ok_no_lines"
        message = "v6-Struktur gelesen, aber keine unterstützten Line-Blöcke gefunden; Inhalt bleibt außerhalb des Stroke-Subsets."
    return ParseResult(True, status, message, version=6, document=document, block_count=block_count, line_count=len(strokes), unsupported_features=tuple(sorted(unsupported)))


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

    if len(data) < len(RM_V6_HEADER):
        return ParseResult(
            False,
            "truncated_header",
            "Erkanntes v6-Headerpräfix, aber die öffentliche Headerlänge von 43 Bytes ist nicht erreicht.",
            version=6,
        )

    return ParseResult(
        False,
        "v6_header_ok",
        "v6-Header erkannt; parse_rm_v6 dekodiert den unterstützten Line-Subset.",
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
        f'data-source="{html.escape(document.source, quote=True)}">',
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

