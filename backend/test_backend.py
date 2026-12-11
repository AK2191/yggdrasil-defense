import base64
import os
import unittest

import server


PNG_PLACEHOLDER = base64.b64encode(b"mock-page-image").decode("ascii")


def payload(layout="append_below"):
    return {
        "request_id": "test-request",
        "page_id": "page-12",
        "image": {"content_type": "image/png", "base64": PNG_PLACEHOLDER},
        "layout": {"preferred": layout, "continuation_allowed": True},
        "language_hint": "de",
    }


def stroke_payload(layout="append_below", line_count=2):
    return {
        "request_id": "stroke-test-request",
        "page_id": "local-approved-page",
        "source": "rm_v6_strokes",
        "stroke_model": {
            "format_version": 6,
            "block_count": 4,
            "line_count": line_count,
            "point_count": 8 if line_count else 0,
            "unsupported_features": ["layers"],
        },
        "layout": {"preferred": layout, "continuation_allowed": True},
        "language_hint": "de",
    }


class BackendPrototypeTests(unittest.TestCase):
    def tearDown(self):
        with server._response_cache_lock:
            server._response_cache.clear()

    def test_non_loopback_requires_token_and_tls_proxy(self):
        self.assertIsNotNone(server.server_security_error("0.0.0.0", None, "0"))
        self.assertIsNotNone(server.server_security_error("192.168.1.20", "session-token", "0"))
        self.assertIsNone(server.server_security_error("192.168.1.20", "session-token", "1"))
        self.assertTrue(server.request_authorised("127.0.0.1", "", ""))
        self.assertFalse(server.request_authorised("192.168.1.20", "", ""))
        self.assertFalse(server.request_authorised("192.168.1.20", "session-token", "Bearer wrong"))
        self.assertTrue(server.request_authorised("192.168.1.20", "session-token", "Bearer session-token"))

    def test_request_processing_boundary_returns_mock_schema(self):
        old_mode = os.environ.get("KI_NOTEBOOK_MODE")
        os.environ["KI_NOTEBOOK_MODE"] = "mock"
        try:
            response = server.process_payload(payload())
        finally:
            if old_mode is None:
                os.environ.pop("KI_NOTEBOOK_MODE", None)
            else:
                os.environ["KI_NOTEBOOK_MODE"] = old_mode
        self.assertEqual(response["mode"], "mock")
        self.assertIn("answer_markdown", response)
        self.assertIn("continuation_allowed", response)

    def test_mock_response_is_structured_and_does_not_need_key(self):
        old_mode = os.environ.pop("KI_NOTEBOOK_MODE", None)
        old_key = os.environ.pop("OPENAI_API_KEY", None)
        try:
            response = server.mock_response(server.validate_request(payload()))
        finally:
            if old_mode is not None:
                os.environ["KI_NOTEBOOK_MODE"] = old_mode
            if old_key is not None:
                os.environ["OPENAI_API_KEY"] = old_key
        self.assertEqual(response["mode"], "mock")
        self.assertEqual(response["layout_hint"], "append_below")
        self.assertTrue(response["answer_markdown"])
        self.assertIn("confidence", response)
        self.assertIn("uncertainties", response)

    def test_continuation_layout_is_preserved(self):
        request = server.validate_request(payload("continuation"))
        response = server.mock_response(request)
        self.assertEqual(response["layout_hint"], "continuation")
        self.assertTrue(response["continuation_allowed"])

    def test_all_layout_variants_are_returned_consistently(self):
        for layout in ("append_below", "side", "continuation"):
            response = server.process_payload(payload(layout))
            self.assertEqual(response["layout_hint"], layout)

    def test_invalid_openai_response_is_rejected(self):
        response = server.mock_response(server.validate_request(payload()))
        response["confidence"] = "certain"
        with self.assertRaisesRegex(server.NotebookError, "confidence"):
            server.validate_response(response)
        response = server.mock_response(server.validate_request(payload()))
        response["uncertainties"] = {"unexpected": "object"}
        with self.assertRaisesRegex(server.NotebookError, "uncertainties"):
            server.validate_response(response)

    def test_idempotency_replays_and_conflicts(self):
        first_payload = payload()
        raw_body = b'{"page_id":"page-12","image":{"content_type":"image/png","base64":"bW9jay1wYWdlLWltYWdl"},"layout":{"preferred":"append_below"}}'
        first = server.process_request(first_payload, raw_body, "repeat-key")
        replay = server.process_request(first_payload, raw_body, "repeat-key")
        self.assertEqual(first, replay)
        different_body = raw_body.replace(b"append_below", b"side")
        with self.assertRaisesRegex(server.NotebookError, "Idempotency-Key"):
            server.process_request(payload("side"), different_body, "repeat-key")

    def test_continuation_requires_explicit_permission(self):
        invalid = payload("continuation")
        invalid["layout"]["continuation_allowed"] = False
        with self.assertRaisesRegex(server.NotebookError, "continuation_allowed"):
            server.validate_request(invalid)

    def test_invalid_image_is_rejected(self):
        invalid = payload()
        invalid["image"]["base64"] = "not-base64"
        with self.assertRaises(server.NotebookError):
            server.validate_request(invalid)

    def test_openai_mode_requires_environment_key_without_calling_provider(self):
        old_mode = os.environ.get("KI_NOTEBOOK_MODE")
        old_key = os.environ.pop("OPENAI_API_KEY", None)
        os.environ["KI_NOTEBOOK_MODE"] = "openai"
        try:
            with self.assertRaisesRegex(server.NotebookError, "OPENAI_API_KEY"):
                server.openai_response(server.validate_request(payload()))
        finally:
            if old_mode is None:
                os.environ.pop("KI_NOTEBOOK_MODE", None)
            else:
                os.environ["KI_NOTEBOOK_MODE"] = old_mode
            if old_key is not None:
                os.environ["OPENAI_API_KEY"] = old_key

    def test_stroke_model_contract_returns_deterministic_mock_without_ocr_claim(self):
        old_mode = os.environ.pop("KI_NOTEBOOK_MODE", None)
        try:
            response = server.process_stroke_model(stroke_payload())
        finally:
            if old_mode is not None:
                os.environ["KI_NOTEBOOK_MODE"] = old_mode
        self.assertEqual(response["mode"], "mock")
        self.assertEqual(response, server.process_stroke_model(stroke_payload()))
        self.assertIn("Keine OCR-", response["answer_markdown"])

    def test_stroke_layout_variants_are_preserved(self):
        for layout in ("append_below", "side", "continuation"):
            response = server.process_stroke_model(stroke_payload(layout))
            self.assertEqual(response["layout_hint"], layout)

    def test_empty_stroke_model_is_safe_and_does_not_invent_content(self):
        response = server.process_stroke_model(stroke_payload(line_count=0))
        self.assertIn("keine unterstützten Linien", response["answer_markdown"])
        self.assertEqual(response["confidence"], "low")

    def test_invalid_stroke_schema_is_rejected(self):
        invalid = stroke_payload()
        invalid["stroke_model"]["point_count"] = "8"
        with self.assertRaisesRegex(server.NotebookError, "point_count"):
            server.validate_stroke_request(invalid)
        invalid = stroke_payload()
        invalid["source"] = "image/png"
        with self.assertRaisesRegex(server.NotebookError, "source"):
            server.validate_stroke_request(invalid)

    def test_stroke_adapter_refuses_openai_mode(self):
        old_mode = os.environ.get("KI_NOTEBOOK_MODE")
        os.environ["KI_NOTEBOOK_MODE"] = "openai"
        try:
            with self.assertRaisesRegex(server.NotebookError, "mock-only"):
                server.process_stroke_model(stroke_payload())
        finally:
            if old_mode is None:
                os.environ.pop("KI_NOTEBOOK_MODE", None)
            else:
                os.environ["KI_NOTEBOOK_MODE"] = old_mode


if __name__ == "__main__":
    unittest.main()
