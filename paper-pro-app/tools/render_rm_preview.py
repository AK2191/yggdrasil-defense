"""Explicit local preview bridge for one user-approved .rm test page.

This tool is intentionally separate from the native Qt application and from
DevicePageSource's metadata-only Xochitl scanner. It reads a page only when the
caller supplies --input or KI_NOTEBOOK_TEST_PAGE, and it writes only the
explicitly supplied local SVG output path. It performs no network or device
operation.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path


PAPER_PRO_APP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PAPER_PRO_APP_ROOT))

from rm_parser import parse_rm_v6, render_svg  # noqa: E402


@dataclass(frozen=True)
class PreviewResult:
    ok: bool
    status: str
    message: str
    block_count: int = 0
    line_count: int = 0
    svg_bytes: int = 0


def render_local_rm_preview(
    input_path: Path,
    output_path: Path,
    *,
    overwrite: bool = False,
) -> PreviewResult:
    """Render exactly one explicitly selected local .rm file to SVG."""

    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_absolute() or not output_path.is_absolute():
        return PreviewResult(False, "paths_must_be_absolute", "Eingabe und Ausgabe müssen absolute Pfade sein.")
    if input_path.suffix.lower() != ".rm":
        return PreviewResult(False, "input_not_rm", "Die explizite Eingabe muss die Endung .rm haben.")
    if output_path.suffix.lower() != ".svg":
        return PreviewResult(False, "output_not_svg", "Die explizite Ausgabe muss die Endung .svg haben.")
    if input_path.resolve() == output_path.resolve():
        return PreviewResult(False, "input_output_same", "Eingabe und Ausgabe dürfen nicht dieselbe Datei sein.")
    if not input_path.is_file():
        return PreviewResult(False, "input_missing", "Die explizit konfigurierte Testseite fehlt.")
    if output_path.exists() and not overwrite:
        return PreviewResult(False, "output_exists", "Die lokale SVG-Ausgabe existiert bereits; --force ist erforderlich.")

    try:
        parsed = parse_rm_v6(input_path.read_bytes())
    except OSError:
        return PreviewResult(False, "input_read_failed", "Die explizite Testseite konnte lokal nicht gelesen werden.")
    if not parsed.ok or parsed.document is None:
        return PreviewResult(
            False,
            "parse_failed",
            f"Der lokale .rm-Parser meldet {parsed.status}.",
            block_count=parsed.block_count,
            line_count=parsed.line_count,
        )

    svg = render_svg(parsed.document).encode("utf-8")
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(svg)
    except OSError:
        return PreviewResult(
            False,
            "output_write_failed",
            "Die lokale SVG-Ausgabe konnte nicht geschrieben werden.",
            block_count=parsed.block_count,
            line_count=parsed.line_count,
        )
    return PreviewResult(
        True,
        parsed.status,
        "Lokale SVG-Vorschau erzeugt.",
        block_count=parsed.block_count,
        line_count=parsed.line_count,
        svg_bytes=len(svg),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Opt-in lokale .rm-v6-SVG-Vorschau")
    parser.add_argument(
        "--input",
        default=os.environ.get("KI_NOTEBOOK_TEST_PAGE"),
        help="absolute .rm-Datei; alternativ KI_NOTEBOOK_TEST_PAGE",
    )
    parser.add_argument("--output", required=True, help="absolute lokale .svg-Ausgabe")
    parser.add_argument("--force", action="store_true", help="bestehende SVG-Ausgabe überschreiben")
    args = parser.parse_args(argv)
    if not args.input:
        print("status=missing_explicit_test_page")
        return 2

    result = render_local_rm_preview(Path(args.input), Path(args.output), overwrite=args.force)
    print(f"status={result.status}")
    print(f"ok={result.ok}")
    print(f"block_count={result.block_count}")
    print(f"line_count={result.line_count}")
    print(f"svg_bytes={result.svg_bytes}")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

