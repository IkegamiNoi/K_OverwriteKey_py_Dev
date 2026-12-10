"""Import and export flow coverage for OS adaptation."""

import copy
from contextlib import ExitStack
import json
import os
import tempfile
import tkinter
import unittest
from unittest.mock import patch

from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation.controllers.config_io import keymap_set_io as keymap_set_io_module
from keyseq.shared.i18n import fix_language, tr

fix_language("en")


class ImportOsAdaptationFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._load_startup_patch = patch.object(app_module.ConfigService, "load_startup", return_value={})
        cls._makedirs_patch = patch.object(app_module.os, "makedirs")
        cls._load_startup_patch.start()
        cls._makedirs_patch.start()
        try:
            cls.app = app_module.App()
            cls.app.update_idletasks()
        finally:
            cls._makedirs_patch.stop()
            cls._load_startup_patch.stop()

    @classmethod
    def tearDownClass(cls):
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        parent_patch = patch.object(message_box_module, "_default_parent", return_value=None)
        parent_patch.start()
        self.addCleanup(parent_patch.stop)
        self.app.data = self._runtime("windows", include_source=True)
        self.app.keymap_set_path = ""
        self.app.dirty_tracker.is_dirty = False
        self.app.dirty_tracker.config_dirty = False
        self.app.dirty_tracker.set_trigger_set_source_path("")
        self.app.dirty_tracker.trigger_set_imported = False
        self.app.dirty_tracker.trigger_set_dirty = False

    def _runtime(self, mapping_key="windows", *, include_source=True):
        data = {
            "keymaps": [{
                "id": "map-id",
                "label": "Main",
                "mappings": {mapping_key: "ctrl"},
                "triggers": [],
            }],
            "keymap_switch_keys": {},
        }
        if include_source:
            data["source_os"] = "windows"
        return data

    def _write_runtime(self, folder, *, mapping_key="windows", include_source=True):
        path = os.path.join(folder, "import.json")
        with open(path, "w", encoding="utf-8") as stream:
            json.dump(self._runtime(mapping_key, include_source=include_source), stream)
        return path

    def _run_import(self, path, answer, *, current_os="macos"):
        refresh_patches = (
            patch.object(self.app, "_sync_control_vars_from_data"),
            patch.object(self.app.state, "reset_indices"),
            patch.object(self.app.trigger_panel, "refresh_triggers"),
            patch.object(self.app.trigger_panel, "refresh_actions"),
        )
        with ExitStack() as stack:
            stack.enter_context(patch.object(keymap_set_io_module, "current_os_name", return_value=current_os))
            confirm = stack.enter_context(
                patch.object(keymap_set_io_module, "confirm_adaptation", return_value=answer)
            )
            stack.enter_context(patch.object(
                keymap_set_io_module.KeymapSetIo, "confirm_save_if_dirty", return_value=True
            ))
            stack.enter_context(patch.object(tkinter.filedialog, "askopenfilename", return_value=path))
            showinfo = stack.enter_context(patch.object(tkinter.messagebox, "showinfo"))
            stack.enter_context(patch.object(
                tkinter.messagebox, "showerror", side_effect=AssertionError("Unexpected import error dialog")
            ))
            stack.enter_context(patch.object(
                self.app.config_service, "apply_global_defaults", side_effect=lambda data, **_kwargs: data
            ))
            stack.enter_context(patch.object(self.app.keymap_set_io, "apply_loaded_data_to_ui"))
            flash = stack.enter_context(patch.object(self.app, "_set_flash_message"))
            for refresh_patch in refresh_patches:
                stack.enter_context(refresh_patch)
            self.app.keymap_set_io.import_config()
        return confirm, showinfo, flash

    def test_yes_adapts_import_and_adds_report_to_success_message(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_runtime(folder)
            confirm, showinfo, _flash = self._run_import(path, True)

        confirm.assert_called_once()
        showinfo.assert_called_once()
        keymap = self.app.data["keymaps"][0]
        self.assertEqual(keymap["mappings"], {"command": "ctrl"})
        self.assertNotIn("source_os", self.app.data)
        self.assertIn(tr("config_io.import_os.counts", keys=1, paths=0), showinfo.call_args.args[1])

    def test_no_keeps_imported_key_names_and_uses_existing_success_message(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_runtime(folder)
            confirm, showinfo, _flash = self._run_import(path, False)

        confirm.assert_called_once()
        showinfo.assert_called_once()
        self.assertEqual(self.app.data["keymaps"][0]["mappings"], {"windows": "ctrl"})
        self.assertNotIn("source_os", self.app.data)
        self.assertNotIn(tr("config_io.import_os.counts", keys=1, paths=0), showinfo.call_args.args[1])
        self.assertEqual(
            showinfo.call_args.args[1],
            tr("config_io.keymap_set.imported_info", path=path),
        )

    def test_cancel_leaves_runtime_and_dirty_state_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_runtime(folder)
            original_data = self.app.data
            original_value = copy.deepcopy(self.app.data)
            self.app.dirty_tracker.is_dirty = True
            self.app.dirty_tracker.config_dirty = True
            clear_patch = patch.object(
                self.app.config_service,
                "clear_individual_hotkey_presets",
                wraps=self.app.config_service.clear_individual_hotkey_presets,
            )
            with clear_patch as clear_presets:
                confirm, showinfo, flash = self._run_import(path, None)

        confirm.assert_called_once()
        self.assertIs(self.app.data, original_data)
        self.assertEqual(self.app.data, original_value)
        self.assertTrue(self.app.dirty_tracker.is_dirty)
        self.assertTrue(self.app.dirty_tracker.config_dirty)
        clear_presets.assert_not_called()
        showinfo.assert_not_called()
        flash.assert_not_called()

    def test_missing_source_and_foreign_names_do_not_prompt(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_runtime(folder, mapping_key="ctrl", include_source=False)
            with patch.object(
                keymap_set_io_module, "current_os_name", return_value="macos"
            ), patch.object(
                keymap_set_io_module, "confirm_adaptation"
            ) as confirm, patch.object(
                keymap_set_io_module.KeymapSetIo, "confirm_save_if_dirty", return_value=True
            ), patch.object(
                tkinter.filedialog, "askopenfilename", return_value=path
            ), patch.object(
                tkinter.messagebox, "showinfo"
            ) as showinfo, patch.object(
                tkinter.messagebox, "showerror", side_effect=AssertionError("Unexpected import error dialog")
            ), patch.object(
                self.app.config_service, "apply_global_defaults", side_effect=lambda data, **_kwargs: data
            ), patch.object(
                self.app.keymap_set_io, "apply_loaded_data_to_ui"
            ), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                self.app, "_sync_control_vars_from_data"
            ), patch.object(
                self.app.state, "reset_indices"
            ), patch.object(
                self.app.trigger_panel, "refresh_triggers"
            ), patch.object(
                self.app.trigger_panel, "refresh_actions"
            ):
                self.app.keymap_set_io.import_config()

        confirm.assert_not_called()
        showinfo.assert_called_once()

    def test_export_writes_current_os_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "export.json")
            with patch.object(
                keymap_set_io_module, "current_os_name", return_value="macos"
            ), patch.object(
                keymap_set_io_module.destination_kind_confirm, "confirm_save_destination", return_value=True
            ), patch.object(
                tkinter.filedialog, "asksaveasfilename", return_value=path
            ), patch.object(
                self.app, "suggest_export_dialog_dir", return_value=folder
            ), patch.object(
                self.app, "suggest_export_filename", return_value="export.json"
            ), patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(
                self.app, "_set_flash_message"
            ):
                self.app.keymap_set_io.export_config()

            with open(path, "r", encoding="utf-8") as stream:
                exported = json.load(stream)

        self.assertEqual(exported["source_os"], "macos")

    def test_adaptation_error_keeps_runtime_and_uses_existing_error_dialog(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self._write_runtime(folder)
            original_data = self.app.data
            original_value = copy.deepcopy(self.app.data)
            refresh_patches = (
                patch.object(self.app, "_sync_control_vars_from_data"),
                patch.object(self.app.state, "reset_indices"),
                patch.object(self.app.trigger_panel, "refresh_triggers"),
                patch.object(self.app.trigger_panel, "refresh_actions"),
            )
            with ExitStack() as stack:
                stack.enter_context(patch.object(keymap_set_io_module, "current_os_name", return_value="macos"))
                stack.enter_context(patch.object(keymap_set_io_module, "confirm_adaptation", return_value=True))
                stack.enter_context(patch.object(
                    keymap_set_io_module.KeymapSetIo, "confirm_save_if_dirty", return_value=True
                ))
                stack.enter_context(patch.object(tkinter.filedialog, "askopenfilename", return_value=path))
                showerror = stack.enter_context(patch.object(tkinter.messagebox, "showerror"))
                showinfo = stack.enter_context(patch.object(tkinter.messagebox, "showinfo"))
                flash = stack.enter_context(patch.object(self.app, "_set_flash_message"))
                stack.enter_context(patch.object(
                    self.app.config_service, "adapt_import_data", side_effect=ValueError("adaptation failed")
                ))
                for refresh_patch in refresh_patches:
                    stack.enter_context(refresh_patch)
                self.app.keymap_set_io.import_config()

        showerror.assert_called_once_with(
            tr("config_io.keymap_set.import_failed_title"), "adaptation failed"
        )
        showinfo.assert_not_called()
        self.assertIs(self.app.data, original_data)
        self.assertEqual(self.app.data, original_value)
        self.assertEqual(flash.call_args.kwargs, {"auto_clear": False})

    def test_load_error_keeps_runtime_and_uses_existing_error_dialog(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "invalid.json")
            with open(path, "w", encoding="utf-8") as stream:
                stream.write("{")
            original_data = self.app.data
            original_value = copy.deepcopy(self.app.data)
            self.app.dirty_tracker.is_dirty = True
            self.app.dirty_tracker.config_dirty = True
            with patch.object(
                keymap_set_io_module, "current_os_name", return_value="macos"
            ), patch.object(
                keymap_set_io_module.KeymapSetIo, "confirm_save_if_dirty", return_value=True
            ), patch.object(
                tkinter.filedialog, "askopenfilename", return_value=path
            ), patch.object(
                tkinter.messagebox, "showerror"
            ) as showerror, patch.object(
                tkinter.messagebox, "showinfo"
            ) as showinfo, patch.object(
                keymap_set_io_module, "confirm_adaptation"
            ) as confirm, patch.object(
                self.app.config_service,
                "load_import_candidate",
                wraps=self.app.config_service.load_import_candidate,
            ) as load_candidate, patch.object(
                self.app.config_service,
                "clear_individual_hotkey_presets",
                wraps=self.app.config_service.clear_individual_hotkey_presets,
            ) as clear_presets, patch.object(
                self.app, "_set_flash_message"
            ) as flash:
                self.app.keymap_set_io.import_config()

        load_candidate.assert_called_once_with(path, "macos")
        confirm.assert_not_called()
        clear_presets.assert_not_called()
        showerror.assert_called_once()
        self.assertEqual(showerror.call_args.args[0], tr("config_io.keymap_set.import_failed_title"))
        showinfo.assert_not_called()
        self.assertIs(self.app.data, original_data)
        self.assertEqual(self.app.data, original_value)
        self.assertTrue(self.app.dirty_tracker.is_dirty)
        self.assertTrue(self.app.dirty_tracker.config_dirty)
        self.assertEqual(flash.call_args.kwargs, {"auto_clear": False})


if __name__ == "__main__":
    unittest.main()
