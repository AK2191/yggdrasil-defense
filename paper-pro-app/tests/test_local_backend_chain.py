import base64
import importlib.util
import os
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = ROOT / "paper-pro-app" / "tools"
SPEC = importlib.util.spec_from_file_location("local_backend_chain", TOOLS / "local_backend_chain.py")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class LocalBackendChainTests(unittest.TestCase):
    def fixture_bytes(self, name="public_dot.stroke.rm.b64"):
        return base64.b64decode((ROOT / "paper-pro-app" / "tests" / "fixtures" / name).read_bytes())

    def write_rm(self, directory, data):
        path = pathlib.Path(directory) / "input.rm"
        path.write_bytes(data)
        return path

    def test_missing_input_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = pathlib.Path(temporary) / "missing.rm"
            output = pathlib.Path(temporary) / "result.json"
            result = MODULE.run_local_backend_chain(source, output)
            self.assertFalse(result.ok)
            self.assertEqual(result.status, "input_missing")
            self.assertFalse(output.exists())

    def test_invalid_rm_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_rm(temporary, b"not a remarkable page")
            result = MODULE.run_local_backend_chain(source, pathlib.Path(temporary) / "result.json")
            self.assertFalse(result.ok)
            self.assertEqual(result.status, "parse_failed")

    def test_public_strokes_produce_validated_mock_result_and_svg(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_rm(temporary, self.fixture_bytes())
            output = pathlib.Path(temporary) / "result.json"
            svg = pathlib.Path(temporary) / "preview.svg"
            result = MODULE.run_local_backend_chain(source, output, svg_output=svg)
            self.assertTrue(result.ok)
            self.assertEqual(result.status, "mock_response_ready")
            self.assertEqual(result.parser_status, "rm_v6_lines_ok")
            self.assertEqual(result.line_count, 1)
            self.assertEqual(result.response["mode"], "mock")
            self.assertIn("Keine OCR-", result.response["answer_markdown"])
            self.assertEqual(result.svg_bytes, svg.stat().st_size)
            self.assertIn("<polyline", svg.read_text(encoding="utf-8"))
            stored = output.read_text(encoding="utf-8")
            self.assertNotIn(str(source), stored)
            self.assertIn('"backend_response"', stored)

    def test_empty_page_returns_safe_no_lines_result(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_rm(temporary, self.fixture_bytes("public_text_multiple_lines.rm.b64"))
            result = MODULE.run_local_backend_chain(source)
            self.assertTrue(result.ok)
            self.assertEqual(result.status, "no_supported_lines")
            self.assertEqual(result.line_count, 0)
            self.assertIn("keine unterstützten Linien", result.response["answer_markdown"])

    def test_timeout_and_abort_are_visible_and_do_not_call_backend(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_rm(temporary, self.fixture_bytes())
            original = MODULE.server.process_stroke_model
            def unexpected_call(_payload):
                raise AssertionError("backend must not be called for simulation")
            MODULE.server.process_stroke_model = unexpected_call
            try:
                timeout = MODULE.run_local_backend_chain(source, simulate="timeout")
                abort = MODULE.run_local_backend_chain(source, simulate="abort")
            finally:
                MODULE.server.process_stroke_model = original
            self.assertEqual(timeout.status, "simulated_timeout")
            self.assertEqual(abort.status, "simulated_abort")

    def test_backend_schema_error_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.write_rm(temporary, self.fixture_bytes())
            original = MODULE.server.process_stroke_model
            MODULE.server.process_stroke_model = lambda _payload: (_ for _ in ()).throw(
                MODULE.server.NotebookError("invalid mock response", 502)
            )
            try:
                result = MODULE.run_local_backend_chain(source)
            finally:
                MODULE.server.process_stroke_model = original
            self.assertFalse(result.ok)
            self.assertEqual(result.status, "backend_schema_error")

    def test_opt_in_real_page_smoke_is_not_required(self):
        configured = os.environ.get("KI_NOTEBOOK_TEST_PAGE")
        if not configured:
            self.skipTest("KI_NOTEBOOK_TEST_PAGE is not configured")
        with tempfile.TemporaryDirectory() as temporary:
            result = MODULE.run_local_backend_chain(pathlib.Path(configured), pathlib.Path(temporary) / "result.json")
            self.assertTrue(result.ok)
            self.assertEqual(result.parser_status, "rm_v6_lines_ok")
            self.assertEqual(result.line_count, 3)


if __name__ == "__main__":
    unittest.main()
