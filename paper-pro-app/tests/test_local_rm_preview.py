import base64
import importlib.util
import os
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / "tools" / "render_rm_preview.py"
SPEC = importlib.util.spec_from_file_location("render_rm_preview", TOOL_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class LocalRmPreviewTests(unittest.TestCase):
    def test_missing_input_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = pathlib.Path(temporary) / "preview.svg"
            result = MODULE.render_local_rm_preview(
                pathlib.Path(temporary) / "missing.rm",
                output,
            )
            self.assertFalse(result.ok)
            self.assertEqual(result.status, "input_missing")
            self.assertFalse(output.exists())

    def test_invalid_input_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            input_path = root / "invalid.rm"
            output = root / "preview.svg"
            input_path.write_bytes(b"not a remarkable page")
            result = MODULE.render_local_rm_preview(input_path, output)
            self.assertFalse(result.ok)
            self.assertEqual(result.status, "parse_failed")
            self.assertFalse(output.exists())

    def test_public_layer_fixture_creates_only_local_svg(self):
        encoded = (ROOT / "tests" / "fixtures" / "public_layers.rm.b64").read_text(encoding="ascii")
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            input_path = root / "public.rm"
            output = root / "preview.svg"
            input_path.write_bytes(base64.b64decode("".join(encoded.split()), validate=True))
            result = MODULE.render_local_rm_preview(input_path, output)
            self.assertTrue(result.ok, result.message)
            self.assertEqual(result.line_count, 2)
            svg = output.read_text(encoding="utf-8")
            self.assertTrue(svg.startswith("<svg "))
            self.assertEqual(svg.count("<polyline"), 2)

    @unittest.skipUnless(os.environ.get("KI_NOTEBOOK_TEST_PAGE"), "opt-in real Paper-Pro test page not configured")
    def test_opt_in_real_paper_pro_page(self):
        configured = pathlib.Path(os.environ["KI_NOTEBOOK_TEST_PAGE"])
        with tempfile.TemporaryDirectory() as temporary:
            output = pathlib.Path(temporary) / "paper-pro-preview.svg"
            result = MODULE.render_local_rm_preview(configured, output)
            self.assertTrue(result.ok, result.message)
            self.assertEqual(result.status, "rm_v6_lines_ok")
            self.assertEqual(result.line_count, 3)
            self.assertEqual(output.read_text(encoding="utf-8").count("<polyline"), 3)


if __name__ == "__main__":
    unittest.main()

