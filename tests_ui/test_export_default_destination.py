import os
import tempfile
import types
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from tkinter import filedialog

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.app import App
from keyseq.presentation.config_paths import ConfigPaths, FOLDER_KIND_EXPORT, FOLDER_KIND_KEYMAP
from keyseq.presentation.controllers.config_io import choice_dialog, destination_kind_confirm
from keyseq.presentation.controllers.config_io import keymap_set_io as keymap_set_io_module
from keyseq.presentation.controllers.config_io.keymap_file_io import KeymapFileIo
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


class ExportDefaultDestinationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base_dir = temporary.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        self.service = ConfigService(JsonRepository())
        self.service.ensure_split_config_dirs(self.config_root)
        self.paths = ConfigPaths(
            base_dir=self.base_dir, config_root=self.config_root,
            user_root=self.user_root, config_service=self.service,
        )
        self.exports = os.path.join(self.user_root, "exports")
        self.app = types.SimpleNamespace(
            paths=self.paths, keymap_set_path="", config_root=self.config_root,
            user_root=self.user_root, base_dir=self.base_dir,
            config_service=self.service, data=self.service.new_base_data(),
            _set_flash_message=Mock(),
        )
        self.app.suggest_export_dialog_dir = types.MethodType(App.suggest_export_dialog_dir, self.app)
        self.app.suggest_export_filename = types.MethodType(App.suggest_export_filename, self.app)
        self.io = KeymapSetIo(self.app)
        self.now = datetime(2026, 12, 6, 15, 30)

    def test_export_dialog_initial_values_for_saved_and_unsaved_sets(self):
        for current, expected in (
            (self.paths.preferred_keymap_set_path(), "default_export_20261206_1530.json"),
            ("", "keymap_set_export_20261206_1530.json"),
        ):
            self.app.keymap_set_path = current
            with self.subTest(current=current), \
                    patch.object(keymap_set_io_module, "_now", return_value=self.now) as now, \
                    patch.object(filedialog, "asksaveasfilename", return_value="") as dialog:
                self.io.export_config()
            now.assert_called_once_with()
            dialog.assert_called_once()
            self.assertEqual(dialog.call_args.kwargs["initialdir"], self.exports)
            self.assertEqual(dialog.call_args.kwargs["initialfile"], expected)

    def test_export_to_exports_writes_without_kind_confirmation(self):
        path = os.path.join(self.exports, "x.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=path) as dialog, \
                patch.object(choice_dialog, "ask_choice") as ask, \
                patch.object(keymap_set_io_module.messagebox, "showinfo") as info, \
                patch.object(keymap_set_io_module, "current_os_name", return_value="macos"), \
                patch.object(self.service, "export_runtime_data", wraps=self.service.export_runtime_data) as export:
            self.io.export_config()
        dialog.assert_called_once()
        export.assert_called_once_with(path, self.app.data, source_os="macos")
        ask.assert_not_called()
        info.assert_called_once()
        self.assertTrue(os.path.isfile(path))
        self.assertIn("keymaps", self.service.repository.load_json(path))

    def test_keymap_save_as_to_exports_confirms_with_export_label(self):
        path = os.path.join(self.exports, "x.json")
        keymap = {"id": "map-1", "label": "Example"}
        self.app.io_dialogs = types.SimpleNamespace(ask_link_label_to_filename=Mock(return_value=False))
        io = KeymapFileIo(self.app)
        with patch.object(io, "selected_keymap_for_io", return_value=(0, keymap)), \
                patch.object(filedialog, "asksaveasfilename", return_value=path) as dialog, \
                patch.object(choice_dialog, "ask_choice", return_value="save") as ask, \
                patch.object(io, "save_keymap_to_path", return_value=True) as save:
            self.assertTrue(io.save_selected_keymap_as())
        dialog.assert_called_once()
        ask.assert_called_once()
        save.assert_called_once_with(0, keymap, path)
        self.assertEqual(
            ask.call_args.kwargs["message"],
            tr(
                "config_io.destination_kind.kind_folder", folder=self.exports,
                kinds=destination_kind_confirm.folder_kind_label(FOLDER_KIND_EXPORT),
                saving=destination_kind_confirm.folder_kind_label(FOLDER_KIND_KEYMAP),
            ),
        )
        self.assertIn("Export", ask.call_args.kwargs["message"])


if __name__ == "__main__":
    unittest.main()
