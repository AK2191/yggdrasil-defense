import base64
import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"


class PageSourceContractTests(unittest.TestCase):
    def test_cmake_compiles_both_page_source_files(self):
        cmake = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn("src/PageSource.cpp", cmake)
        self.assertIn("src/PageSource.h", cmake)

    def test_mock_source_contains_read_only_valid_png_payload(self):
        source = (SOURCE / "PageSource.cpp").read_text(encoding="utf-8")
        match = re.search(r'QByteArrayLiteral\(\s*"([A-Za-z0-9+/=]+)"\s*\)', source)
        self.assertIsNotNone(match)
        payload = base64.b64decode(match.group(1), validate=True)
        self.assertTrue(payload.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn("originalReadOnly = true", (SOURCE / "PageSource.h").read_text(encoding="utf-8"))

    def test_device_source_is_explicitly_unavailable_and_does_not_read_xochitl(self):
        source = (SOURCE / "PageSource.cpp").read_text(encoding="utf-8")
        self.assertIn("device_page_source_unavailable", source)
        self.assertIn("Xochitl-Seiten sind proprietär", source)
        self.assertNotRegex(source, r"QFile|QDir|QFileInfo|local/share/remarkable")

    def test_controller_exposes_source_switch_and_capture_status(self):
        header = (SOURCE / "AppController.h").read_text(encoding="utf-8")
        qml = (ROOT / "qml/Main.qml").read_text(encoding="utf-8")
        for token in ("pageSourceMode", "pageCaptureStatus", "useMockPageSource", "useDevicePageSource"):
            self.assertIn(token, header)
            self.assertIn(token, qml)


if __name__ == "__main__":
    unittest.main()

