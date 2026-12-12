import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHELL = shutil.which(os.environ.get("REMARKABLE_TEST_SH", "sh"))


@unittest.skipUnless(SHELL, "POSIX shell required for launcher tests")
class SidecarLauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.launcher = self.root / "start-ki-notizbuch.sh"
        shutil.copyfile(ROOT / "device" / self.launcher.name, self.launcher)
        self.note = self.root / "fixture-note.rm"
        self.note.write_bytes(b"synthetic note")
        self.state = self.root / "active"
        self.state.touch()
        self.log = self.root / "calls"

        self.fixture_executable(
            "systemctl",
            r'''printf '%s\n' "$*" >> "$CALLS"
case "$*" in
    'is-active --quiet xochitl') test -f "$ACTIVE" ;;
    'stop xochitl') rm -f "$ACTIVE"; test "${FAIL_STOP:-0}" = 0 ;;
    'start xochitl') test "${FAIL_START:-0}" = 0 && touch "$ACTIVE" ;;
    *) exit 99 ;;
esac
''',
        )
        self.app = self.fixture_executable(
            "remarkable_ai_notebook",
            r'''printf '%s\n' "app $KI_NOTEBOOK_SIDECAR $QT_QUICK_BACKEND $*" >> "$CALLS"
printf '%s\n' "${QT_QPA_EVDEV_TOUCHSCREEN_PARAMETERS-unset}" > "$TOUCH_OPTIONS"
printf '%s\n' "${QT_QPA_GENERIC_PLUGINS-unset}" > "$GENERIC_PLUGINS"
printf '%s\n' "${QT_LOGGING_RULES-unset}" > "$LOGGING_RULES"
while [ "${HOLD_APP:-0}" = 1 ]; do sleep 0.1; done
exit "${APP_STATUS:-0}"
''',
        )
        self.environment = dict(
            os.environ,
            PATH=str(self.root) + os.pathsep + os.environ["PATH"],
            TMPDIR=str(self.root),
            CALLS=str(self.log),
            ACTIVE=str(self.state),
            TOUCH_OPTIONS=str(self.root / "touch-options"),
            GENERIC_PLUGINS=str(self.root / "generic-plugins"),
            LOGGING_RULES=str(self.root / "logging-rules"),
        )
        for option in (
            "QT_QPA_EVDEV_TOUCHSCREEN_PARAMETERS", "QT_QPA_GENERIC_PLUGINS", "QT_LOGGING_RULES",
            "KI_NOTEBOOK_EVDEV_TABLET", "KI_NOTEBOOK_EVDEV_TABLET_DEVICE", "KI_NOTEBOOK_INPUT_DIAGNOSTICS",
        ):
            self.environment.pop(option, None)

    def fixture_executable(self, name, body):
        path = self.root / name
        path.write_bytes(("#!/bin/sh\n" + body).encode("ascii"))
        path.chmod(0o700)
        return path

    def launch(self, **environment):
        return subprocess.run(
            [SHELL, str(self.launcher)],
            env=dict(self.environment, **environment),
            capture_output=True,
            timeout=10,
        )

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_return_and_app_failure_both_restore_service(self):
        for status in ("0", "7"):
            with self.subTest(status=status):
                result = self.launch(APP_STATUS=status)
                self.assertEqual(result.returncode, int(status), result.stderr)
                self.assertEqual(self.calls()[-5:], [
                    "is-active --quiet xochitl", "stop xochitl", "app 1 epaper -platform epaper",
                    "start xochitl", "is-active --quiet xochitl",
                ])
                self.assertTrue(self.state.exists())
                self.assertFalse((self.root / "ki-notizbuch-sidecar.lock").exists())
                self.assertEqual(self.note.read_bytes(), b"synthetic note")
                self.assertEqual((self.root / "touch-options").read_text().strip(), "unset")
                self.assertEqual((self.root / "generic-plugins").read_text().strip(), "unset")
                self.assertEqual((self.root / "logging-rules").read_text().strip(), "unset")

    def test_optional_tablet_plugin_leaves_device_selection_to_qt(self):
        result = self.launch(KI_NOTEBOOK_EVDEV_TABLET="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("app 1 epaper -platform epaper", self.calls())
        self.assertEqual((self.root / "generic-plugins").read_text().strip(), "evdevtablet")
        self.assertEqual((self.root / "logging-rules").read_text().strip(), "unset")
        self.assertTrue(self.state.exists())

    def test_explicit_node_must_be_named_and_readable_before_stopping_xochitl(self):
        for node in ("/dev/null", "/dev/input/event1:rotate=180", "/dev/input/event999999999"):
            with self.subTest(node=node):
                result = self.launch(KI_NOTEBOOK_EVDEV_TABLET="1", KI_NOTEBOOK_EVDEV_TABLET_DEVICE=node)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(self.calls(), [])
                self.assertTrue(self.state.exists())

    def test_input_logging_requires_opt_in_and_keeps_existing_rules(self):
        result = self.launch(KI_NOTEBOOK_INPUT_DIAGNOSTICS="1", QT_LOGGING_RULES="qt.example=false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "logging-rules").read_text().splitlines(), [
            "qt.example=false", "qt.qpa.input=true", "qt.qpa.input.*=true",
        ])
        self.assertEqual((self.root / "generic-plugins").read_text().strip(), "unset")

    def test_missing_program_and_duplicate_session_leave_service_alone(self):
        lock = self.root / "ki-notizbuch-sidecar.lock"
        lock.mkdir()
        self.assertNotEqual(self.launch().returncode, 0)
        self.assertTrue(lock.is_dir())
        lock.rmdir()
        self.app.unlink()
        self.assertNotEqual(self.launch().returncode, 0)
        self.assertEqual(self.calls(), [])
        self.assertTrue(self.state.exists())

    def test_inactive_service_is_not_stopped_or_started(self):
        self.state.unlink()
        self.assertNotEqual(self.launch().returncode, 0)
        self.assertEqual(self.calls(), ["is-active --quiet xochitl"])

    def test_failed_stop_attempts_recovery(self):
        self.assertNotEqual(self.launch(FAIL_STOP="1").returncode, 0)
        self.assertTrue(self.state.exists())
        self.assertFalse(any(call.startswith("app ") for call in self.calls()))

    def test_failed_restore_reports_manual_recovery(self):
        result = self.launch(FAIL_START="1")
        self.assertEqual(result.returncode, 70)
        self.assertIn(b"Manuell wieder starten", result.stderr)

    @unittest.skipIf(os.name == "nt", "POSIX signal semantics required")
    def test_termination_restores_service(self):
        with subprocess.Popen(
            [SHELL, str(self.launcher)],
            env=dict(self.environment, HOLD_APP="1"),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as process:
            try:
                deadline = time.monotonic() + 4
                while not any(call.startswith("app ") for call in self.calls()):
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(0.02)
                process.send_signal(signal.SIGTERM)
                self.assertEqual(process.wait(timeout=4), 143)
                self.assertTrue(self.state.exists())
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=4)
