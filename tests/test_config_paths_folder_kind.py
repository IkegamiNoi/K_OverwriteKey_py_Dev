import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.config_paths import (
    ConfigPaths, SaveDestinationKind, FOLDER_KIND_KEYMAP_SET, FOLDER_KIND_KEYMAP,
    FOLDER_KIND_TRIGGER_SET, FOLDER_KIND_SEQUENCE, FOLDER_KIND_PROFILE_PRESET,
    FOLDER_KIND_SHARED_PRESET, FOLDER_KIND_KEYLAYOUT, FOLDER_KIND_EXPORT,
    needs_kind_confirmation,
)


class ConfigPathsFolderKindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = self.tmp.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        os.makedirs(self.user_root)
        self.paths = ConfigPaths(base_dir=self.base_dir, config_root=self.config_root,
                                 user_root=self.user_root, config_service=ConfigService(JsonRepository()))

    def tearDown(self):
        self.tmp.cleanup()

    def classify(self, folder, **kwargs):
        os.makedirs(folder, exist_ok=True)
        return self.paths.classify_save_destination(os.path.join(folder, "a.json"), **kwargs)

    def test_seven_default_folders(self):
        expected = ((self.paths.preferred_keymap_sets_dir(), FOLDER_KIND_KEYMAP_SET),
                    (self.paths.preferred_keymaps_dir(), FOLDER_KIND_KEYMAP),
                    (self.paths.preferred_trigger_sets_dir(), FOLDER_KIND_TRIGGER_SET),
                    (self.paths.preferred_sequences_dir(), FOLDER_KIND_SEQUENCE),
                    (os.path.join(self.user_root, "hotkey_presets"), FOLDER_KIND_PROFILE_PRESET),
                    (os.path.join(self.user_root, "hotkey_presets", "global"), FOLDER_KIND_SHARED_PRESET),
                    (os.path.join(self.user_root, "keylayout"), FOLDER_KIND_KEYLAYOUT))
        for folder, kind in expected:
            with self.subTest(kind=kind):
                result = self.classify(folder)
                self.assertEqual(result.kinds, (kind,))
                self.assertFalse(result.app_folder)

    def test_nested_and_arbitrary_folders_are_unclassified(self):
        self.assertEqual(self.paths.classify_save_destination("").kinds, ())
        nested = self.classify(os.path.join(self.paths.preferred_keymaps_dir(), "sub"))
        arbitrary = self.classify(os.path.join(self.base_dir, "other"))
        self.assertEqual(nested.kinds, ())
        self.assertFalse(nested.app_folder)
        self.assertEqual(arbitrary.kinds, ())
        self.assertFalse(arbitrary.app_folder)

    def test_base_set_sibling_folders(self):
        base = os.path.join(self.base_dir, "X", "set.json")
        for dirname, kind in (("keymaps", FOLDER_KIND_KEYMAP), ("trigger_sets", FOLDER_KIND_TRIGGER_SET), ("sequences", FOLDER_KIND_SEQUENCE)):
            folder = os.path.join(os.path.dirname(base), dirname)
            self.assertEqual(self.classify(folder, base_keymap_set_path=base).kinds, (kind,))
            self.assertEqual(self.classify(folder).kinds, ())

    def test_app_and_legacy_folders(self):
        quarantine = os.path.join(self.config_root, "quarantine")
        for folder in (self.config_root, self.user_root, quarantine, os.path.join(quarantine, "id"), os.path.join(quarantine, "id", "sub")):
            self.assertTrue(self.classify(folder).app_folder)
        legacy = self.classify(self.paths.legacy_settings_dir())
        self.assertFalse(legacy.app_folder)
        self.assertTrue(self.classify(self.paths.legacy_settings_dir(), include_legacy_settings=True).app_folder)

    def test_startup_file_new_and_legacy(self):
        os.makedirs(self.config_root, exist_ok=True)
        startup = self.paths.preferred_startup_path()
        open(startup, "w").close()
        self.assertTrue(self.paths.classify_save_destination(startup).startup_file)
        self.assertFalse(self.paths.classify_save_destination(os.path.join(self.config_root, "other.json")).startup_file)
        os.unlink(startup)
        legacy = os.path.join(self.paths.legacy_settings_dir(), "startup.json")
        os.makedirs(os.path.dirname(legacy), exist_ok=True)
        open(legacy, "w").close()
        self.assertTrue(self.paths.classify_save_destination(legacy).startup_file)

    def test_legacy_keylayout_resolution(self):
        legacy = os.path.join(self.base_dir, "keylayout")
        os.makedirs(legacy)
        self.assertEqual(self.classify(legacy).kinds, (FOLDER_KIND_KEYLAYOUT,))
        # user/keylayout を作ると resolve_keylayout_dir が新しい位置へ切り替わるため、作らずに判定する。
        unused = os.path.join(self.user_root, "keylayout", "a.json")
        self.assertEqual(self.paths.classify_save_destination(unused).kinds, ())

    def test_symlink_collects_both_kinds(self):
        target = self.paths.preferred_sequences_dir()
        os.makedirs(target)
        link = self.paths.preferred_keymaps_dir()
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlink unavailable: {exc}")
        self.assertEqual(set(self.classify(link).kinds), {FOLDER_KIND_KEYMAP, FOLDER_KIND_SEQUENCE})

    def test_case_insensitive_filesystem(self):
        folder = self.paths.preferred_keymaps_dir()
        os.makedirs(folder)
        altered = os.path.join(self.user_root, "KEYMAPS")
        if not os.path.exists(altered):
            self.skipTest("filesystem distinguishes case")
        self.assertIn(FOLDER_KIND_KEYMAP, self.classify(altered).kinds)

    def test_confirmation_rules(self):
        self.assertTrue(needs_kind_confirmation(SaveDestinationKind(True, (), False), FOLDER_KIND_KEYMAP))
        self.assertFalse(needs_kind_confirmation(SaveDestinationKind(False, (), False), FOLDER_KIND_KEYMAP))
        self.assertFalse(needs_kind_confirmation(SaveDestinationKind(False, (FOLDER_KIND_KEYMAP,), False), FOLDER_KIND_KEYMAP))
        self.assertTrue(needs_kind_confirmation(SaveDestinationKind(False, (FOLDER_KIND_KEYMAP,), False), FOLDER_KIND_SEQUENCE))
        self.assertTrue(needs_kind_confirmation(SaveDestinationKind(False, (FOLDER_KIND_KEYMAP,), False), FOLDER_KIND_EXPORT))

    def test_quarantine_symlink_parent_is_app_folder(self):
        quarantine_id = os.path.join(self.config_root, "quarantine", "id")
        os.makedirs(quarantine_id)
        link = os.path.join(self.base_dir, "quarantine_link")
        try:
            os.symlink(quarantine_id, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlink unavailable: {exc}")
        self.assertTrue(self.paths.classify_save_destination(os.path.join(link, "a.json")).app_folder)


if __name__ == "__main__":
    unittest.main()
