import json
import pathlib
import re
import struct
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rm_parser import inspect_rm_header, parse_rm_v6, parse_synthetic_fixture, render_svg  # noqa: E402


FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "synthetic_strokes.json"
V6_PREFIX = b"reMarkable .lines file, version=6"
PUBLIC_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "public_dot.stroke.rm.b64"
PUBLIC_LAYER_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "public_layers.rm.b64"
PUBLIC_TEXT_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "public_text_multiple_lines.rm.b64"
PUBLIC_V2_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "public_lines_v2.rm.b64"


def _read_public_fixture(path):
    import base64

    encoded = "".join(path.read_text(encoding="ascii").split())
    return base64.b64decode(encoded, validate=True)


def _tag(index, kind):
    return bytes(((index << 4) | kind,))


def _crdt_id(part1=0, part2=1):
    return bytes((part1, part2))


def _minimal_v6_line(version):
    point = struct.pack("<ffHHBB", 100.0, 200.0, 0, 10, 0, 255)
    line = (
        bytes((3,))
        + _tag(1, 4) + struct.pack("<I", 0)
        + _tag(2, 4) + struct.pack("<I", 0)
        + _tag(3, 8) + struct.pack("<d", 1.0)
        + _tag(4, 4) + struct.pack("<f", 0.0)
        + _tag(5, 12) + struct.pack("<I", len(point)) + point
        + _tag(6, 15) + _crdt_id()
    )
    item = b"".join(
        (
            _tag(index, 15) + _crdt_id()
            for index in range(1, 5)
        )
    ) + _tag(5, 4) + struct.pack("<I", 0) + _tag(6, 12) + struct.pack("<I", len(line)) + line
    return b"reMarkable .lines file, version=6          " + struct.pack("<I", len(item)) + bytes((0, 1, version, 5)) + item


class RmParserProofOfConceptTests(unittest.TestCase):
    def test_public_v6_header_is_recognized(self):
        result = inspect_rm_header(V6_PREFIX + b" " * (43 - len(V6_PREFIX)) + b"synthetic-payload")
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "v6_header_ok")
        self.assertEqual(result.version, 6)
        self.assertIsNone(result.document)

    def test_public_mit_v6_fixture_decodes_line_points(self):
        result = parse_rm_v6(_read_public_fixture(PUBLIC_FIXTURE))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.status, "rm_v6_lines_ok")
        self.assertEqual(result.version, 6)
        self.assertGreaterEqual(result.block_count, 1)
        self.assertEqual(result.line_count, 1)
        self.assertIsNotNone(result.document)
        self.assertTrue(all(len(stroke.points) > 0 for stroke in result.document.strokes))
        svg = render_svg(result.document)
        self.assertEqual(svg.count("<polyline"), 1)
        self.assertIn('data-source="rm_v6_line_subset"', svg)

    def test_public_fixture_reports_unsupported_scene_semantics(self):
        result = parse_rm_v6(_read_public_fixture(PUBLIC_FIXTURE))
        self.assertIn("authors", result.unsupported_features)
        self.assertIn("crdt_groups", result.unsupported_features)

    def test_public_layers_fixture_decodes_strokes_and_marks_layers(self):
        result = parse_rm_v6(_read_public_fixture(PUBLIC_LAYER_FIXTURE))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.line_count, 2)
        self.assertIn("layers", result.unsupported_features)
        self.assertGreaterEqual(len(result.document.strokes), 2)

    def test_public_text_fixture_is_not_silently_rendered_as_ink(self):
        result = parse_rm_v6(_read_public_fixture(PUBLIC_TEXT_FIXTURE))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.status, "rm_v6_structure_ok_no_lines")
        self.assertEqual(result.line_count, 0)
        self.assertEqual(result.document.strokes, ())
        self.assertIn("text_document", result.unsupported_features)

    def test_public_line_version_two_fixture_decodes_multiple_strokes(self):
        result = parse_rm_v6(_read_public_fixture(PUBLIC_V2_FIXTURE))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.line_count, 10)
        self.assertTrue(all(stroke.points for stroke in result.document.strokes))

    def test_line_point_version_two_is_supported(self):
        result = parse_rm_v6(_minimal_v6_line(2))
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.line_count, 1)
        self.assertEqual(result.document.strokes[0].points[0].pressure, 1.0)

    def test_empty_v6_page_is_valid_with_no_strokes(self):
        data = V6_PREFIX + b" " * (43 - len(V6_PREFIX))
        result = parse_rm_v6(data)
        self.assertTrue(result.ok)
        self.assertEqual(result.status, "rm_v6_structure_ok_no_lines")
        self.assertEqual(result.line_count, 0)
        self.assertEqual(result.document.strokes, ())

    def test_corrupted_payload_is_rejected(self):
        data = bytearray(_read_public_fixture(PUBLIC_FIXTURE))
        data[43] ^= 0xFF
        result = parse_rm_v6(bytes(data))
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "invalid_v6_payload")

    def test_old_version_is_rejected_by_full_parser(self):
        result = parse_rm_v6(b"reMarkable .lines file, version=5" + b" " * 20)
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "unsupported_version")

    def test_older_version_is_rejected_explicitly(self):
        result = inspect_rm_header(b"reMarkable .lines file, version=5" + b" " * 20)
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "unsupported_version")
        self.assertEqual(result.version, 5)

    def test_synthetic_fixture_parses_to_strokes_and_renders_svg(self):
        result = parse_synthetic_fixture(FIXTURE.read_bytes())
        self.assertTrue(result.ok)
        self.assertEqual(result.status, "fixture_ok")
        self.assertIsNotNone(result.document)
        self.assertEqual(len(result.document.strokes), 2)
        svg = render_svg(result.document)
        self.assertIn('data-source="synthetic_fixture"', svg)
        self.assertIn("<polyline", svg)
        self.assertIn("#20211f", svg)

    def test_invalid_fixture_returns_error_without_rendering(self):
        result = parse_synthetic_fixture(json.dumps({"format": "wrong"}).encode("utf-8"))
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "invalid_fixture")
        self.assertIsNone(result.document)

    def test_parser_has_no_third_party_imports(self):
        source = (ROOT / "rm_parser.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"^(import|from)\s+(numpy|PIL|protobuf|rmscene|remarkable)", re.MULTILINE)


if __name__ == "__main__":
    unittest.main()

