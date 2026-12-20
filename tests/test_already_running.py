import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from keyseq.presentation.already_running import show_already_running
from keyseq.shared.i18n import fix_language, reset_for_tests, tr_in

fix_language("ja")


class AlreadyRunningTest(unittest.TestCase):
    def setUp(self):
        reset_for_tests()
        self.addCleanup(fix_language, "ja")

    def _snapshot(self, root):
        return {
            str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
            if path.is_file() else None
            for path in root.rglob("*")
        }

    def test_startup_language_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config"
            config.mkdir()
            startup = config / "config.json"
            startup.write_text(json.dumps({"ui_language": "de"}), encoding="utf-8")
            before = self._snapshot(root)
            with patch("keyseq.presentation.already_running.messagebox.showinfo") as notice:
                show_already_running(config)
            notice.assert_called_once_with(
                tr_in("de", "app.already_running.title"), tr_in("de", "app.already_running.body"),
            )
            self.assertEqual(self._snapshot(root), before)

    def test_empty_root_defaults_to_english_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("keyseq.presentation.already_running.messagebox.showinfo") as notice:
                show_already_running(root / "config")
            notice.assert_called_once_with(
                tr_in("en", "app.already_running.title"), tr_in("en", "app.already_running.body"),
            )
            self.assertEqual(self._snapshot(root), {})

    def test_legacy_startup_and_read_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            legacy = root / "settings"
            legacy.mkdir()
            startup = legacy / "startup.json"
            startup.write_text(json.dumps({"ui_language": "ja"}), encoding="utf-8")
            with patch("keyseq.presentation.already_running.messagebox.showinfo") as notice:
                before = self._snapshot(root)
                show_already_running(root / "config")
                notice.assert_called_once_with(
                    tr_in("ja", "app.already_running.title"), tr_in("ja", "app.already_running.body"),
                )
                self.assertEqual(self._snapshot(root), before)
                notice.reset_mock()
                startup.write_text("{", encoding="utf-8")
                before = self._snapshot(root)
                show_already_running(root / "config")
                notice.assert_called_once_with(
                    tr_in("en", "app.already_running.title"), tr_in("en", "app.already_running.body"),
                )
                self.assertEqual(self._snapshot(root), before)
