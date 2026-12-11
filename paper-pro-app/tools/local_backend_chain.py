"""Offline chain: one explicit .rm file -> parser -> mock backend result.

The input is opt-in and explicit. This tool is not used by the native app, does
not scan Xochitl, opens no socket, and never sends page data to a provider.
Only parser counts and the deterministic mock response are written to the
result JSON; no source path or raw stroke data is included.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
PAPER_PRO_APP_ROOT = REPO_ROOT / "paper-pro-app"
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(PAPER_PRO_APP_ROOT))

from backend import server  # noqa: E402
from rm_parser import ParseResult, parse_rm_v6, render_svg  # noqa: E402


@dataclass(frozen=True)
class ChainResult:
    ok: bool
    status: str
    message: str
    parser_status: str = ""
    block_count: int = 0
    line_count: int = 0
    point_count: int = 0
    svg_bytes: int = 0
    response: dict[str, Any] | None = None


def _failure(status: str, message: str) -> ChainResult:
    return ChainResult(False, status, message)


def _validate_paths(input_path: Path, output_path: Path | None, svg_output: Path | None) -> ChainResult | None:
    if not input_path.is_absolute() or any(
        path is not None and not path.is_absolute() for path in (output_path, svg_output)
    ):
        return _failure("paths_must_be_absolute", "Eingabe und Ausgaben müssen absolute Pfade sein.")
    if input_path.suffix.lower() != ".rm":
        return _failure("input_not_rm", "Die explizite Eingabe muss die Endung .rm haben.")
    if output_path is not None and output_path.suffix.lower() != ".json":
        return _failure("output_not_json", "Die Ergebnisdatei muss die Endung .json haben.")
    if svg_output is not None and svg_output.suffix.lower() != ".svg":
        return _failure("svg_output_not_svg", "Die SVG-Ausgabe muss die Endung .svg haben.")
    for path in (output_path, svg_output):
        if path is not None and path.resolve() == input_path.resolve():
            return _failure("input_output_same", "Eingabe und Ausgabe dürfen nicht dieselbe Datei sein.")
    return None


def _point_count(parsed: ParseResult) -> int:
    if parsed.document is None:
        return 0
    return sum(len(stroke.points) for stroke in parsed.document.strokes)


def build_stroke_request(
    parsed: ParseResult,
    *,
    layout: str = "append_below",
    request_id: str = "local-rm-chain",
) -> dict[str, Any]:
    """Build only metadata from a parsed document; never include stroke data."""

    return {
        "request_id": request_id,
        "page_id": "local-approved-page",
        "source": "rm_v6_strokes",
        "stroke_model": {
            "format_version": parsed.version,
            "block_count": parsed.block_count,
            "line_count": parsed.line_count,
            "point_count": _point_count(parsed),
            "unsupported_features": list(parsed.unsupported_features),
        },
        "layout": {"preferred": layout, "continuation_allowed": True},
        "language_hint": "de",
    }


def _write_json(output_path: Path, result: ChainResult, *, overwrite: bool) -> ChainResult:
    if output_path.exists() and not overwrite:
        return _failure("output_exists", "Die lokale JSON-Ausgabe existiert bereits; --force ist erforderlich.")
    payload = {
        "ok": result.ok,
        "status": result.status,
        "parser_status": result.parser_status,
        "block_count": result.block_count,
        "line_count": result.line_count,
        "point_count": result.point_count,
        "svg_bytes": result.svg_bytes,
        "backend_response": result.response,
    }
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        return _failure("output_write_failed", "Die lokale JSON-Ausgabe konnte nicht geschrieben werden.")
    return result


def run_local_backend_chain(
    input_path: Path,
    output_path: Path | None = None,
    *,
    svg_output: Path | None = None,
    layout: str = "append_below",
    request_id: str = "local-rm-chain",
    overwrite: bool = False,
    simulate: str | None = None,
) -> ChainResult:
    """Run the parser and the deterministic local backend contract."""

    input_path = Path(input_path)
    output_path = Path(output_path) if output_path is not None else None
    svg_output = Path(svg_output) if svg_output is not None else None
    path_error = _validate_paths(input_path, output_path, svg_output)
    if path_error:
        return path_error
    if layout not in server.VALID_LAYOUTS:
        return _failure("invalid_layout", "layout muss append_below, side oder continuation sein.")
    if not input_path.is_file():
        return _failure("input_missing", "Die explizit konfigurierte Testseite fehlt.")
    try:
        parsed = parse_rm_v6(input_path.read_bytes())
    except OSError:
        return _failure("input_read_failed", "Die explizite Testseite konnte lokal nicht gelesen werden.")
    if not parsed.ok or parsed.document is None:
        return ChainResult(False, "parse_failed", f"Der lokale .rm-Parser meldet {parsed.status}.", parsed.status, parsed.block_count, parsed.line_count)

    points = _point_count(parsed)
    if simulate in {"timeout", "abort"}:
        result = ChainResult(
            False,
            f"simulated_{simulate}",
            f"Lokale {simulate}-Simulation vor dem Backend-Aufruf.",
            parsed.status,
            parsed.block_count,
            parsed.line_count,
            points,
        )
        return _write_json(output_path, result, overwrite=overwrite) if output_path else result

    request = build_stroke_request(parsed, layout=layout, request_id=request_id)
    try:
        response = server.process_stroke_model(request)
    except server.NotebookError as exc:
        result = ChainResult(False, "backend_schema_error", str(exc), parsed.status, parsed.block_count, parsed.line_count, points)
        return _write_json(output_path, result, overwrite=overwrite) if output_path else result

    svg_bytes = 0
    if svg_output is not None:
        if svg_output.exists() and not overwrite:
            result = ChainResult(False, "output_exists", "Die lokale SVG-Ausgabe existiert bereits; --force ist erforderlich.", parsed.status, parsed.block_count, parsed.line_count, points)
            return _write_json(output_path, result, overwrite=overwrite) if output_path else result
        try:
            svg = render_svg(parsed.document).encode("utf-8")
            svg_output.parent.mkdir(parents=True, exist_ok=True)
            svg_output.write_bytes(svg)
            svg_bytes = len(svg)
        except OSError:
            result = ChainResult(False, "svg_output_write_failed", "Die lokale SVG-Ausgabe konnte nicht geschrieben werden.", parsed.status, parsed.block_count, parsed.line_count, points)
            return _write_json(output_path, result, overwrite=overwrite) if output_path else result

    status = "mock_response_ready" if parsed.line_count else "no_supported_lines"
    result = ChainResult(True, status, "Lokale Mock-Antwort validiert.", parsed.status, parsed.block_count, parsed.line_count, points, svg_bytes, response)
    return _write_json(output_path, result, overwrite=overwrite) if output_path else result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline .rm-v6 -> validierter Mock-Backend-Vertrag")
    parser.add_argument("--input", default=os.environ.get("KI_NOTEBOOK_TEST_PAGE"), help="absolute .rm-Datei; alternativ KI_NOTEBOOK_TEST_PAGE")
    parser.add_argument("--output", required=True, help="absolute lokale JSON-Ergebnisdatei")
    parser.add_argument("--svg-output", help="optionale absolute lokale SVG-Vorschau")
    parser.add_argument("--layout", default="append_below", choices=sorted(server.VALID_LAYOUTS))
    parser.add_argument("--request-id", default="local-rm-chain")
    parser.add_argument("--simulate-timeout", action="store_true")
    parser.add_argument("--simulate-abort", action="store_true")
    parser.add_argument("--force", action="store_true", help="bestehende lokale Ausgaben überschreiben")
    args = parser.parse_args(argv)
    if not args.input:
        print("status=missing_explicit_test_page")
        return 2
    if args.simulate_timeout and args.simulate_abort:
        print("status=invalid_simulation")
        return 2
    simulate = "timeout" if args.simulate_timeout else "abort" if args.simulate_abort else None
    result = run_local_backend_chain(
        Path(args.input),
        Path(args.output),
        svg_output=Path(args.svg_output) if args.svg_output else None,
        layout=args.layout,
        request_id=args.request_id,
        overwrite=args.force,
        simulate=simulate,
    )
    print(f"status={result.status}")
    print(f"ok={result.ok}")
    print(f"parser_status={result.parser_status}")
    print(f"block_count={result.block_count}")
    print(f"line_count={result.line_count}")
    print(f"point_count={result.point_count}")
    print(f"svg_bytes={result.svg_bytes}")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
