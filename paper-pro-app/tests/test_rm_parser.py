import json
import pathlib
import re
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rm_parser import inspect_rm_header, parse_synthetic_fixture, render_svg  # noqa: E402


FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "synthetic_strokes.json"
V6_PREFIX = b"reMarkable .lines file, version=6"


class RmParserProofOfConceptTests(unittest.TestCase):
    def test_public_v6_header_is_recognized_but_payload_is_not_overclaimed(self):
        result = inspect_rm_header(V6_PREFIX + b" " * (43 - len(V6_PREFIX)) + b"synthetic-payload")
        self.assertFalse(result.ok)
        self.assertEqual(result.status, "v6_payload_not_implemented")
        self.assertEqual(result.version, 6)
        self.assertIsNone(result.document)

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
        self.assertIn('data-source="synthetic-stroke-fixture-v1"', svg)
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

