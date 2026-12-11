import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class OfflineDemoTests(unittest.TestCase):
    def test_build_embeds_only_public_mock_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "OfflineDemoData.h"
            environment = dict(os.environ, KI_NOTEBOOK_TEST_PAGE="unused.rm", KI_NOTEBOOK_MODE="openai")
            subprocess.run(
                [sys.executable, "-B", str(ROOT / "tools/generate_offline_demo.py"), str(output)],
                env=environment,
                check=True,
                timeout=15,
            )
            samples = {
                name: json.loads(value)
                for name, value in re.findall(
                    r'char (\w+)\[\] = R"rmjson\((.*)\)rmjson";', output.read_text(encoding="ascii")
                )
            }
        self.assertEqual(set(samples), {"below", "side", "continuation", "empty", "failure"})
        for name, layout in (("below", "append_below"), ("side", "side"), ("continuation", "continuation")):
            with self.subTest(layout=layout):
                result = samples[name]
                self.assertEqual(result["status"], "mock_response_ready")
                self.assertEqual(result["line_count"], 1)
                self.assertEqual(result["svg_bytes"], 0)
                answer = result["backend_response"]
                self.assertEqual(answer["layout_hint"], layout)
                self.assertEqual(answer["mode"], "mock")
                self.assertIn("Keine OCR-", answer["answer_markdown"])
        self.assertEqual(samples["empty"]["status"], "no_supported_lines")
        self.assertEqual(samples["empty"]["line_count"], 0)
        self.assertEqual(samples["failure"]["status"], "simulated_timeout")
        self.assertIsNone(samples["failure"]["backend_response"])
