import os
import tempfile
import tkinter
import types
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation import app as app_module
from keyseq.presentation import config_paths
from keyseq.presentation.controllers.config_io import choice_dialog, destination_kind_confirm
from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import keymap_set_io as keymap_set_io_module
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from tkinter import filedialog
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


class DestinationKindConfirmTest(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.app.paths.classify_save_destination.return_value = config_paths.SaveDestinationKind(
            app_folder=False, kinds=(config_paths.FOLDER_KIND_KEYMAP,), startup_file=False
        )

    def test_cancel_and_save_choices(self):
        with patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.assertFalse(destination_kind_confirm.confirm_save_destination(self.app, "x.json", config_paths.FOLDER_KIND_KEYMAP_SET))
            ask.assert_called_once()
        with patch.object(choice_dialog, "ask_choice", return_value="save"):
            self.assertTrue(destination_kind_confirm.confirm_save_destination(self.app, "x.json", config_paths.FOLDER_KIND_KEYMAP_SET))

    def test_same_kind_does_not_ask(self):
        with patch.object(choice_dialog, "ask_choice") as ask:
            self.assertTrue(destination_kind_confirm.confirm_save_destination(self.app, "x.json", config_paths.FOLDER_KIND_KEYMAP))
            ask.assert_not_called()

    def test_arbitrary_folder_does_not_ask(self):
        self.app.paths.classify_save_destination.return_value = config_paths.SaveDestinationKind(False, (), False)
        with patch.object(choice_dialog, "ask_choice") as ask:
            self.assertTrue(destination_kind_confirm.confirm_save_destination(self.app, "x.json", config_paths.FOLDER_KIND_KEYMAP_SET))
            ask.assert_not_called()

    def test_message_includes_startup_warning(self):
        result = config_paths.SaveDestinationKind(False, (config_paths.FOLDER_KIND_KEYMAP,), True)
        self.assertIn(tr("config_io.destination_kind.startup_file"), destination_kind_confirm._message("x.json", result, config_paths.FOLDER_KIND_EXPORT))

    def test_app_folder_message(self):
        result = config_paths.SaveDestinationKind(True, (), False)
        folder = os.path.dirname(os.path.abspath("x.json"))
        saving = destination_kind_confirm.folder_kind_label(config_paths.FOLDER_KIND_EXPORT)
        self.assertEqual(
            tr("config_io.destination_kind.app_folder", folder=folder, saving=saving),
            destination_kind_confirm._message("x.json", result, config_paths.FOLDER_KIND_EXPORT),
        )

    def test_all_kind_labels_resolve_in_japanese_and_english(self):
        try:
            for language in ("ja", "en"):
                fix_language(language)
                for kind, key in destination_kind_confirm.FOLDER_KIND_LABEL_KEYS.items():
                    with self.subTest(language=language, kind=kind):
                        self.assertEqual(destination_kind_confirm.folder_kind_label(kind), tr(key))
        finally:
            fix_language("ja")

    def test_kind_names_join_using_localized_separator(self):
        result = config_paths.SaveDestinationKind(False, (config_paths.FOLDER_KIND_KEYMAP, config_paths.FOLDER_KIND_SEQUENCE), False)
        message = destination_kind_confirm._message("x.json", result, config_paths.FOLDER_KIND_EXPORT)
        self.assertIn(tr("config_io.destination_kind.kind_separator").join(destination_kind_confirm.folder_kind_label(k) for k in result.kinds), message)


class KeymapSetIoDestinationKindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = self.tmp.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        for name in ("keymap_sets", "keymaps"):
            os.makedirs(os.path.join(self.user_root, name))
        self.other = os.path.join(self.base_dir, "other")
        os.makedirs(self.other)
        service = ConfigService(JsonRepository())
        paths = ConfigPaths(
            base_dir=self.base_dir, config_root=self.config_root,
            user_root=self.user_root, config_service=service,
        )
        self.app = types.SimpleNamespace(
            paths=paths, keymap_set_path="", config_root=self.config_root, user_root=self.user_root,
            base_dir=self.base_dir, data={}, config_service=Mock(), dirty_tracker=Mock(),
            _set_flash_message=Mock(),
            suggest_keymap_set_dialog_path=lambda: "",
            suggest_keymap_set_dialog_dir=lambda: self.config_root,
            suggest_export_dialog_dir=paths.suggest_export_dialog_dir,
            suggest_export_filename=lambda now: paths.suggest_export_filename(self.app.keymap_set_path, now),
        )
        self.io = KeymapSetIo(self.app)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_as_other_kind_folder_cancel_skips_save(self):
        path = os.path.join(self.user_root, "keymaps", "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask, \
                patch.object(self.io, "save_keymap_set_to") as save:
            self.assertFalse(self.io.save_as())
        ask.assert_called_once()
        save.assert_not_called()

    def test_save_as_other_kind_folder_save_continues(self):
        path = os.path.join(self.user_root, "keymaps", "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="save"), \
                patch.object(self.io, "save_keymap_set_to", return_value=True) as save:
            self.assertTrue(self.io.save_as())
        save.assert_called_once()

    def test_save_as_same_kind_or_arbitrary_folder_does_not_ask(self):
        for path in (os.path.join(self.user_root, "keymap_sets", "x.json"), os.path.join(self.other, "x.json")):
            with self.subTest(path=path), \
                    patch.object(filedialog, "asksaveasfilename", return_value=path), \
                    patch.object(choice_dialog, "ask_choice") as ask, \
                    patch.object(self.io, "save_keymap_set_to", return_value=True) as save:
                self.assertTrue(self.io.save_as())
                ask.assert_not_called()
                save.assert_called_once()

    def test_save_as_cancel_does_not_ask_save_location(self):
        path = os.path.join(self.user_root, "keymaps", "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel"), \
                patch.object(self.io, "ask_save_location") as ask_location:
            self.assertFalse(self.io.save_as())
        ask_location.assert_not_called()

    def test_confirm_save_if_dirty_cancelled_by_destination_confirm(self):
        self.app.dirty_tracker.has_unsaved_changes.return_value = True
        self.app.dirty_tracker.has_unsaved_changes.reset_mock()
        path = os.path.join(self.user_root, "keymaps", "x.json")
        with patch.object(keymap_set_io_module.messagebox, "askyesnocancel", return_value=True), \
                patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel"):
            self.assertFalse(self.io.confirm_save_if_dirty("x"))

    def test_export_other_kind_folder_cancel_skips_export(self):
        path = os.path.join(self.user_root, "keymaps", "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel"):
            self.io.export_config()
        self.app.config_service.export_runtime_data.assert_not_called()

        path = os.path.join(self.other, "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice") as ask, \
                patch.object(keymap_set_io_module.messagebox, "showinfo"):
            self.io.export_config()
        ask.assert_not_called()
        self.app.config_service.export_runtime_data.assert_called_once()

    def test_export_startup_file_message(self):
        path = os.path.join(self.config_root, "config.json")
        os.makedirs(self.config_root, exist_ok=True)
        with open(path, "w", encoding="utf-8") as startup_file:
            startup_file.write("{}")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.io.export_config()
        self.assertIn(tr("config_io.destination_kind.startup_file"), ask.call_args.kwargs["message"])

    def test_export_legacy_startup_file_message(self):
        path = os.path.join(self.base_dir, "settings", "startup.json")
        os.makedirs(os.path.dirname(path))
        with open(path, "w", encoding="utf-8") as startup_file:
            startup_file.write("{}")
        with patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.io.export_config()
        ask.assert_called_once()
        self.assertIn(tr("config_io.destination_kind.startup_file"), ask.call_args.kwargs["message"])
