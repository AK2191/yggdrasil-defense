import base64
import os
import pathlib
import re
import tempfile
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

    def test_device_source_scans_metadata_only_and_does_not_read_xochitl(self):
        source = (SOURCE / "PageSource.cpp").read_text(encoding="utf-8")
        self.assertIn("device_root_missing", source)
        self.assertIn("device_no_page_candidates", source)
        self.assertIn("newest_page_candidate", source)
        self.assertIn("QDirIterator", source)
        self.assertIn("QFileInfo", source)
        self.assertNotRegex(source, r"QFile::open|readAll\(|QFile::read")

    def test_newest_candidate_fixture_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            older = root / "nested" / "older.rm"
            newest = root / "nested" / "newest.rm"
            ignored = root / "not-a-page.txt"
            older.parent.mkdir()
            older.write_bytes(b"old")
            newest.write_bytes(b"newest")
            ignored.write_bytes(b"ignore")
            os.utime(older, (1000, 1000))
            os.utime(newest, (2000, 2000))

            candidates = sorted(
                root.rglob("*.rm"),
                key=lambda path: (path.stat().st_mtime, str(path)),
            )

            self.assertEqual(candidates[-1], newest)
            self.assertEqual(candidates[-1].stat().st_size, 6)
            self.assertIn("newest_page_candidate", (SOURCE / "PageSource.cpp").read_text(encoding="utf-8"))

    def test_controller_exposes_source_switch_and_capture_status(self):
        header = (SOURCE / "AppController.h").read_text(encoding="utf-8")
        qml = (ROOT / "qml/Main.qml").read_text(encoding="utf-8")
        for token in ("pageSourceMode", "pageCaptureStatus", "useMockPageSource", "useDevicePageSource"):
            self.assertIn(token, header)
            self.assertIn(token, qml)


if __name__ == "__main__":
    unittest.main()

