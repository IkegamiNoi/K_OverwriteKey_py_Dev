"""環境設定の保存順序・失敗時の UI 復元。実 config の I/O は遮断する。"""
import copy
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

from keyseq.shared.i18n import fix_language

fix_language("ja")

from keyseq.application.config_service import ConfigService, contracts
from keyseq.presentation import app as app_module
from keyseq.presentation import startup_settings as startup_settings_module
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers import layout_controller
from keyseq.presentation.controllers.config_io import startup_io, keymap_set_io
from keyseq.presentation.keyboard_layouts import DEFAULT_LAYOUT_ID
from keyseq.presentation.views.menu_bar import _toggle_physical_labels
from keyseq.presentation.views.menu_command_queue import MenuCommandQueue


_SAVE_JSON = app_module.JsonRepository.save_json


class EnvironmentSettingsWriteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        stack.enter_context(patch.object(app_module.JsonRepository, "save_json"))
        stack.enter_context(patch.object(ConfigService, "ensure_split_config_dirs"))
        stack.enter_context(patch.object(app_module, "install_bundled_layouts"))
        stack.enter_context(patch.object(ConfigService, "load_keymap_set_history",
                                        return_value=({"recent": [], "categories": []}, contracts.HISTORY_OK)))
        stack.enter_context(patch.object(ConfigService, "save_keymap_set_history",
                                        side_effect=AssertionError("unpatched history save")))
        stack.enter_context(patch.object(startup_settings_module, "load_startup_settings", return_value={}))
        stack.enter_context(patch.object(startup_io.StartupIo, "load_startup_and_config"))
        cls.app = app_module.App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        app = self.app
        app.update()
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(app, "config_root", str(self.root)))
        self.stack.enter_context(patch.object(app, "paths", ConfigPaths(
            base_dir=str(self.root), config_root=str(self.root),
            user_root=str(self.root / "user"), config_service=app.config_service,
        )))
        self.error = self.stack.enter_context(patch.object(startup_io.messagebox, "showerror"))
        self.stack.enter_context(patch.object(layout_controller.messagebox, "showinfo"))
        self.stack.enter_context(patch.object(layout_controller.messagebox, "askyesno", return_value=True))
        self.stack.enter_context(patch.object(app.hook, "suspend_hook_for_dialog"))
        self.stack.enter_context(patch.object(app.hook, "resume_hook_after_dialog"))
        self.stack.enter_context(patch.object(app.keymap_set_history_io, "record", return_value=(True, "")))
        self.stack.enter_context(patch.object(keymap_set_io.messagebox, "showwarning"))
        self.layout_path = self.root / "external.json"
        self.layout_path.write_text(json.dumps({
            "layout_id": "environment_test", "display_name": "Environment Test",
            "keys": [{"id": "a", "label": "A", "x": 0, "y": 0, "w": 1, "h": 1}],
        }), encoding="utf-8")
        self.keymap_path = self.root / "set.json"
        self.keymap_path.write_text("{}", encoding="utf-8")
        app.keymap_set_path = str(self.keymap_path)
        app._startup_settings = {"keyboard_layout": DEFAULT_LAYOUT_ID}
        app.replace_runtime_data(app.config_service.new_empty_data())
        app._sync_control_vars_from_data()
        app.dirty_tracker.clear_individual_dirty_flags()
        app.dirty_tracker.set_dirty(False)
        self.save_set = self.stack.enter_context(patch.object(app.keymap_set_io, "save_keymap_set"))
        self.save_set()
        self.save_set.assert_called_once_with()
        self.save_set.reset_mock()
        self.dirty = self.stack.enter_context(patch.object(
            app.dirty_tracker, "set_dirty", wraps=app.dirty_tracker.set_dirty,
        ))
        self.dirty(False)
        self.dirty.assert_called_once_with(False)
        self.dirty.reset_mock()
        self.write = self.stack.enter_context(patch.object(
            app.config_service.repository, "save_json", side_effect=self._save_json,
        ))
        self.refresh = self.stack.enter_context(patch.object(
            app.layout, "_refresh_lists_after_layout_change",
            wraps=app.layout._refresh_lists_after_layout_change,
        ))

    def _save_json(self, path, payload):
        self.assertTrue(Path(path).is_relative_to(self.root))
        _SAVE_JSON(self.app.config_service.repository, path, payload)

    def _assert_only_config_saved(self, expected):
        self.write.assert_called_once()
        self.assertEqual(Path(self.write.call_args.args[0]), self.root / "config.json")
        payload = json.loads((self.root / "config.json").read_text(encoding="utf-8"))
        for key, value in expected.items():
            self.assertEqual(payload[key], value)
            self.assertEqual(self.app._startup_settings[key], value)
            self.assertEqual(self.app.data[key], value)
        self.assertEqual(self.keymap_path.read_text(encoding="utf-8"), "{}")
        self.save_set.assert_not_called()
        self.dirty.assert_not_called()
        self.assertFalse(self.app.dirty_tracker.is_dirty)

    def _register_external(self, *, selected=False):
        self.app._startup_settings["external_keyboard_layouts"] = [{"path": "external.json"}]
        if selected:
            self.app._startup_settings["keyboard_layout"] = "environment_test"
        self.app.config_service.apply_environment_settings(
            self.app.data, self.app._startup_settings, config_root=self.app.config_root,
        )
        self.app.layout.reload_keyboard_layouts(refresh_window=False)

    def _select(self):
        self.app.ui_vars.keyboard_layout_var.set("Environment Test")
        return self.app.layout.on_keyboard_layout_selected()

    def _add(self):
        with patch.object(layout_controller.file_dialog, "askopenfilename", return_value=str(self.layout_path)):
            self.app.layout.add_external_keyboard_layout()

    def _delete(self):
        with patch.object(layout_controller, "LayoutDeleteDialog", return_value=Mock(result="environment_test")):
            self.app.layout.delete_keyboard_layout()

    def test_layout_selection_saves_config_before_applying(self):
        self._register_external()
        old_layout = self.app.layout.get_current_keyboard_layout()
        original_save = self.app.config_service.save_startup

        def save(path, payload):
            self.assertIs(self.app.layout.get_current_keyboard_layout(), old_layout)
            self.assertEqual(self.app.data["keyboard_layout"], DEFAULT_LAYOUT_ID)
            original_save(path, payload)

        with patch.object(self.app.config_service, "save_startup", side_effect=save):
            self.assertTrue(self._select())
        self._assert_only_config_saved({"keyboard_layout": "environment_test"})
        self.assertEqual(self.app.layout.keyboard_layout_id, "environment_test")
        self.refresh.assert_called_once_with()

    def test_add_saves_registration_and_refreshes_only_after_success(self):
        self._add()
        self._assert_only_config_saved({"external_keyboard_layouts": [{"path": "external.json"}]})
        self.assertIn("environment_test", self.app.layout._keyboard_layout_entries)
        self.refresh.assert_called_once_with()

    def test_delete_selected_layout_saves_fallback_and_registration_in_one_write(self):
        self._register_external(selected=True)
        self._delete()
        self._assert_only_config_saved({"keyboard_layout": DEFAULT_LAYOUT_ID, "external_keyboard_layouts": []})
        self.assertEqual(self.app.layout.keyboard_layout_id, DEFAULT_LAYOUT_ID)
        self.assertNotIn("environment_test", self.app.layout._keyboard_layout_entries)
        self.refresh.assert_called_once_with()

    def test_physical_labels_save_config_and_update_checkbox(self):
        self.assertTrue(self.app.layout.persist_keyboard_show_physical_key_labels(True))
        self._assert_only_config_saved({"keyboard_show_physical_key_labels": True})
        self.assertTrue(self.app.ui_vars.keyboard_show_physical_key_labels_var.get())

    def test_select_before_run_saves_config_without_dirty(self):
        self.app.ui_vars.select_before_run_var.set(True)
        self.app.toggle_select_before_run()
        self._assert_only_config_saved({"select_before_run": True})

    def test_save_failures_preserve_runtime_layout_registrations_and_restore_widgets(self):
        for operation in ("select", "add", "delete", "physical", "select_before_run"):
            with self.subTest(operation=operation):
                self.app._startup_settings = {"keyboard_layout": DEFAULT_LAYOUT_ID}
                self.app.replace_runtime_data(self.app.config_service.new_empty_data())
                if operation in ("select", "delete"):
                    self._register_external(selected=operation == "delete")
                self.app._sync_control_vars_from_data()
                old_runtime = copy.deepcopy(self.app.data)
                old_startup = copy.deepcopy(self.app._startup_settings)
                old_layout = self.app.layout.get_current_keyboard_layout()
                old_id = self.app.layout.keyboard_layout_id
                old_entries = self.app.layout._keyboard_layout_entries
                old_display = self.app.ui_vars.keyboard_layout_var.get()
                self.error.reset_mock()

                def unchanged(*args):
                    self.assertEqual(self.app.data, old_runtime)
                    self.assertEqual(self.app._startup_settings, old_startup)
                    self.assertIs(self.app.layout.get_current_keyboard_layout(), old_layout)

                self.error.side_effect = unchanged
                with patch.object(self.app.config_service, "save_startup", side_effect=OSError("full")) as save:
                    if operation == "select":
                        self.assertFalse(self._select())
                    elif operation == "add":
                        self._add()
                    elif operation == "delete":
                        self._delete()
                    elif operation == "physical":
                        self.app.ui_vars.keyboard_show_physical_key_labels_var.set(True)
                        self.assertFalse(self.app.layout.persist_keyboard_show_physical_key_labels(True))
                    else:
                        self.app.ui_vars.select_before_run_var.set(True)
                        self.app.toggle_select_before_run()
                save.assert_called_once()
                self.error.assert_called_once()
                unchanged()
                self.assertEqual(self.app.layout.keyboard_layout_id, old_id)
                self.assertIs(self.app.layout._keyboard_layout_entries, old_entries)
                self.assertEqual(self.app.ui_vars.keyboard_layout_var.get(), old_display)
                for combo in self.app.layout._layout_combos:
                    self.assertEqual(combo.get(), old_display)
                self.assertFalse(self.app.ui_vars.keyboard_show_physical_key_labels_var.get())
                self.assertFalse(self.app.ui_vars.select_before_run_var.get())
                self.assertFalse((self.root / "config.json").exists())
                self.save_set.assert_not_called()
                self.dirty.assert_not_called()

    def test_queued_load_cannot_replace_captured_physical_label_value(self):
        queue = MenuCommandQueue(self.app)
        self.addCleanup(queue.cancel_all)
        with patch.object(self.app, "menu_commands", queue), \
                patch("keyseq.presentation.views.menu_command_queue.is_aqua", return_value=True):
            queue.defer(lambda: self.assertEqual(
                self.app.keymap_set_io.load_keymap_set_path(str(self.keymap_path)), "ok",
            ))()
            self.app.ui_vars.keyboard_show_physical_key_labels_var.set(True)
            _toggle_physical_labels(self.app)
            self.assertEqual(len(queue.commands), 2)
            queue.commands.popleft()()
            self.assertFalse(self.app.ui_vars.keyboard_show_physical_key_labels_var.get())
            self.write.reset_mock()
            self.dirty.reset_mock()
            queue.commands.popleft()()
        self._assert_only_config_saved({"keyboard_show_physical_key_labels": True})
        self.assertTrue(self.app.ui_vars.keyboard_show_physical_key_labels_var.get())

    def test_selecting_runtime_fallback_replaces_unregistered_saved_layout(self):
        self.app._startup_settings["keyboard_layout"] = "missing_layout"
        self.app.replace_runtime_data(self.app.config_service.new_empty_data())
        self.app._sync_control_vars_from_data()
        self.assertEqual(self.app.layout.keyboard_layout_id, DEFAULT_LAYOUT_ID)
        self.assertTrue(self.app.layout.on_keyboard_layout_selected())
        self._assert_only_config_saved({"keyboard_layout": DEFAULT_LAYOUT_ID})

    def test_deleting_unselected_layout_writes_only_registrations(self):
        self._register_external()
        with patch.object(self.app.startup_io, "write_startup", wraps=self.app.startup_io.write_startup) as write:
            self._delete()
        write.assert_called_once_with({"external_keyboard_layouts": []})
        self._assert_only_config_saved({"external_keyboard_layouts": []})
        self.assertEqual(self.app.layout.keyboard_layout_id, DEFAULT_LAYOUT_ID)
