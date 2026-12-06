import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.config_paths import (
    ConfigPaths,
    FOLDER_KIND_EXPORT,
    FOLDER_KIND_KEYMAP,
    FOLDER_KIND_KEYMAP_SET,
    FOLDER_KIND_KEYLAYOUT,
    FOLDER_KIND_PROFILE_PRESET,
    FOLDER_KIND_SEQUENCE,
    FOLDER_KIND_SHARED_PRESET,
    FOLDER_KIND_TRIGGER_SET,
    needs_kind_confirmation,
)


class ExportDefaultDestinationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base_dir = temporary.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        os.makedirs(self.user_root)
        self.service = ConfigService(JsonRepository())
        self.paths = ConfigPaths(
            base_dir=self.base_dir, config_root=self.config_root,
            user_root=self.user_root, config_service=self.service,
        )
        self.exports = os.path.join(self.user_root, "exports")
        self.now = datetime(2026, 12, 6, 15, 30)

    def _symlink(self, target, link, *, directory=False):
        try:
            os.symlink(target, link, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlink unavailable: {exc}")

    def test_exports_is_export_kind_and_only_export_needs_no_confirmation(self):
        os.makedirs(self.exports)
        self.assertEqual(self.paths.preferred_exports_dir(), self.exports)
        result = self.paths.classify_save_destination(os.path.join(self.exports, "x.json"))
        self.assertEqual(result.kinds, (FOLDER_KIND_EXPORT,))
        self.assertFalse(result.app_folder)
        self.assertFalse(result.startup_file)
        self.assertFalse(needs_kind_confirmation(result, FOLDER_KIND_EXPORT))
        for kind in (
            FOLDER_KIND_KEYMAP_SET, FOLDER_KIND_KEYMAP, FOLDER_KIND_TRIGGER_SET,
            FOLDER_KIND_SEQUENCE, FOLDER_KIND_PROFILE_PRESET,
            FOLDER_KIND_SHARED_PRESET, FOLDER_KIND_KEYLAYOUT,
        ):
            with self.subTest(kind=kind):
                self.assertTrue(needs_kind_confirmation(result, kind))

    def test_startup_symlink_target_in_exports_still_confirms_export(self):
        os.makedirs(self.exports)
        target = os.path.join(self.exports, "startup.json")
        Path(target).write_text("{}", encoding="utf-8")
        self._symlink(target, self.paths.preferred_startup_path())
        result = self.paths.classify_save_destination(target)
        self.assertEqual(result.kinds, (FOLDER_KIND_EXPORT,))
        self.assertFalse(result.app_folder)
        self.assertTrue(result.startup_file)
        self.assertTrue(needs_kind_confirmation(result, FOLDER_KIND_EXPORT))

    def test_exports_link_into_quarantine_is_app_folder(self):
        target = os.path.join(self.config_root, "quarantine", "unit")
        os.makedirs(target)
        self._symlink(target, self.exports, directory=True)
        result = self.paths.classify_save_destination(os.path.join(self.exports, "x.json"))
        self.assertEqual(result.kinds, (FOLDER_KIND_EXPORT,))
        self.assertTrue(result.app_folder)
        self.assertTrue(needs_kind_confirmation(result, FOLDER_KIND_EXPORT))

    def test_exports_link_to_keymaps_collects_both_kinds(self):
        target = self.paths.preferred_keymaps_dir()
        os.makedirs(target)
        self._symlink(target, self.exports, directory=True)
        result = self.paths.classify_save_destination(os.path.join(self.exports, "x.json"))
        self.assertEqual(set(result.kinds), {FOLDER_KIND_KEYMAP, FOLDER_KIND_EXPORT})
        self.assertFalse(result.app_folder)
        self.assertFalse(needs_kind_confirmation(result, FOLDER_KIND_EXPORT))
        self.assertFalse(needs_kind_confirmation(result, FOLDER_KIND_KEYMAP))
        self.assertTrue(needs_kind_confirmation(result, FOLDER_KIND_SEQUENCE))

    def test_export_filename_uses_saved_stem_or_unsaved_fallback(self):
        for current, expected in (
            (self.paths.preferred_keymap_set_path(), "default_export_20261206_1530.json"),
            ("", "keymap_set_export_20261206_1530.json"),
        ):
            with self.subTest(current=current):
                self.assertEqual(self.paths.suggest_export_filename(current, self.now), expected)

    def test_export_filename_truncates_stem_and_can_be_written(self):
        current = os.path.join(self.base_dir, "a" * 100 + "b" * 50 + ".json")
        filename = self.paths.suggest_export_filename(current, self.now)
        self.assertEqual(filename, "a" * 100 + "_export_20261206_1530.json")
        self.service.ensure_split_config_dirs(self.config_root)
        path = os.path.join(self.exports, filename)
        self.service.export_runtime_data(path, self.service.new_base_data())
        self.assertTrue(os.path.isfile(path))
        self.assertIn("keymaps", self.service.repository.load_json(path))

    def test_dialog_dir_prefers_exports_then_user_then_base(self):
        self.assertEqual(self.paths.suggest_export_dialog_dir(), self.user_root)
        os.makedirs(self.exports)
        self.assertEqual(self.paths.suggest_export_dialog_dir(), self.exports)
        os.rmdir(self.exports)
        Path(self.exports).write_text("keep", encoding="utf-8")
        self.assertEqual(self.paths.suggest_export_dialog_dir(), self.user_root)
        os.unlink(self.exports)
        os.rmdir(self.user_root)
        self.assertEqual(self.paths.suggest_export_dialog_dir(), self.base_dir)

    def test_exports_file_is_preserved_and_other_directories_are_created(self):
        Path(self.exports).write_bytes(b"keep exports file")
        with self.assertLogs("keyseq.application.config_service", level="WARNING") as logs:
            self.service.ensure_split_config_dirs(self.config_root)
        self.assertEqual(Path(self.exports).read_bytes(), b"keep exports file")
        self.assertEqual(self.paths.suggest_export_dialog_dir(), self.user_root)
        for relative in (
            "keymap_sets", "keymaps", "trigger_sets", "hotkey_presets",
            os.path.join("hotkey_presets", "global"), "sequences",
        ):
            with self.subTest(relative=relative):
                self.assertTrue(os.path.isdir(os.path.join(self.user_root, relative)))
        self.assertEqual(len(logs.records), 1)
        self.assertIn(self.exports, logs.records[0].getMessage())
        self.assertTrue(any(isinstance(arg, OSError) for arg in logs.records[0].args))

    def test_other_directory_errors_still_propagate(self):
        Path(self.paths.preferred_keymaps_dir()).write_text("keep", encoding="utf-8")
        with self.assertRaises(OSError):
            self.service.ensure_split_config_dirs(self.config_root)


if __name__ == "__main__":
    unittest.main()
