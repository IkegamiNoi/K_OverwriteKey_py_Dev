"""App runtime replacements keep config.json environment settings authoritative."""

import copy
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.application.config_service import ConfigService, contracts
from keyseq.application.save_plan import SavePlan
from keyseq.presentation import app as app_module
from keyseq.presentation.controllers.config_io import keymap_set_io, startup_io
from keyseq.shared.i18n import fix_language

fix_language("ja")


class EnvironmentSettingsApplyUiTest(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        # App の生成や終了処理が実 config/ を変更しないよう保存系を遮断する。
        self.stack.enter_context(patch.object(app_module.JsonRepository, "save_json"))
        self.stack.enter_context(patch.object(ConfigService, "ensure_split_config_dirs"))
        self.stack.enter_context(patch.object(app_module, "install_bundled_layouts"))
        self.stack.enter_context(patch.object(app_module, "load_startup_settings", return_value={}))
        self.stack.enter_context(patch.object(
            ConfigService, "load_keymap_set_history",
            return_value=({"recent": [], "categories": []}, contracts.HISTORY_OK),
        ))
        self.stack.enter_context(patch.object(ConfigService, "save_keymap_set_history"))
        self.showerror = self.stack.enter_context(patch.object(keymap_set_io.messagebox, "showerror"))
        self.addCleanup(self.showerror.assert_not_called)
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.app = app_module.App()
        self.addCleanup(self._destroy_app)
        self.app.update_idletasks()
        self.app.config_root = self.temporary.name
        self.app.user_root = str(Path(self.temporary.name) / "user")
        self.app._startup_settings = self._settings()
        self.expected = self._settings()
        self.app.replace_runtime_data(self.app.config_service.new_base_data())
        self.app._sync_control_vars_from_data()

    def _destroy_app(self):
        if self.app.winfo_exists():
            self.app.update()
            self.app.destroy()

    @staticmethod
    def _settings():
        return {
            "keyboard_layout": "us_tkl",
            "external_keyboard_layouts": [{"path": "user/keylayout/custom.json"}],
            "keyboard_show_physical_key_labels": True,
            "debug_jis_special_key_events": True,
            "select_before_run": True,
        }

    def _conflicting_runtime(self):
        data = self.app.config_service.new_base_data()
        data.update({
            "keyboard_layout": "jis",
            "external_keyboard_layouts": [{"path": "other.json"}],
            "keyboard_show_physical_key_labels": False,
            "debug_jis_special_key_events": False,
            "select_before_run": False,
        })
        return data

    def _assert_environment_applied(self):
        for key, value in self.expected.items():
            self.assertEqual(self.app.data[key], value, key)
        self.assertEqual(self.app.ui_vars.select_before_run_var.get(), self.expected["select_before_run"])
        self.assertEqual(
            self.app.ui_vars.keyboard_show_physical_key_labels_var.get(),
            self.expected["keyboard_show_physical_key_labels"],
        )

    def test_initial_runtime_is_environment_applied_before_ui_vars(self):
        settings = self._settings()
        with patch.object(app_module, "load_startup_settings", return_value=settings), \
                patch.object(startup_io.StartupIo, "load_startup_and_config"):
            app = app_module.App()
        try:
            app.update_idletasks()
            for key, value in settings.items():
                self.assertEqual(app.data[key], value, key)
            self.assertTrue(app.ui_vars.select_before_run_var.get())
            self.assertTrue(app.ui_vars.keyboard_show_physical_key_labels_var.get())
        finally:
            app.update()
            app.destroy()

    def test_new_data_uses_startup_environment_settings(self):
        self.app.keymap_set_io.start_empty()
        self._assert_environment_applied()

    def test_new_config_uses_startup_environment_settings(self):
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True):
            self.app.keymap_set_io.new_config()
        self._assert_environment_applied()

    def test_restore_default_uses_startup_environment_settings(self):
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), \
                patch.object(keymap_set_io.messagebox, "askyesno", return_value=True):
            self.app.keymap_set_io.restore_default()
        self._assert_environment_applied()

    def test_import_uses_startup_environment_settings(self):
        source = Path(self.temporary.name) / "import.json"
        source.write_text("{}", encoding="utf-8")
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), \
                patch.object(keymap_set_io.filedialog, "askopenfilename", return_value=str(source)), \
                patch.object(
                    self.app.config_service, "load_import_candidate",
                    return_value=SimpleNamespace(data=self._conflicting_runtime(), decision=None),
                ), \
                patch.object(keymap_set_io.messagebox, "showinfo"):
            self.app.keymap_set_io.import_config()
        self._assert_environment_applied()

    def test_keymap_set_load_uses_startup_environment_settings(self):
        path = str(Path(self.temporary.name) / "set.json")
        path_obj = Path(path)
        file_data = self._conflicting_runtime()
        file_data["keymaps"] = []
        path_obj.write_text(json.dumps(file_data), encoding="utf-8")
        with patch.object(keymap_set_io.messagebox, "showinfo"), \
                patch.object(self.app.keymap_set_history_io, "record", return_value=(True, "")):
            result = self.app.keymap_set_io.load_keymap_set_path(path)
        self.assertTrue(path_obj.is_file())
        self.assertEqual(result, "ok")
        self._assert_environment_applied()

    def test_startup_keymap_selection_keeps_settings_when_startup_write_fails(self):
        path = str(Path(self.temporary.name) / "startup-set.json")

        def fail_write(payload):
            # 書き込み失敗の通知中にも新 runtime は環境設定を持つ。
            for key, value in self.expected.items():
                self.assertEqual(self.app.data[key], value, key)
            self.assertEqual(payload, {"keymap_set_path": "user/keymap_sets/startup-set.json"})
            return False

        with patch.object(self.app.paths, "to_config_relative_or_absolute", return_value="user/keymap_sets/startup-set.json"), \
                patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), \
                patch.object(keymap_set_io.filedialog, "askopenfilename", return_value=path), \
                patch.object(
                    self.app.config_service, "load_runtime_data_from_keymap_set_path",
                    return_value=self._conflicting_runtime(),
                ) as load, \
                patch.object(self.app.startup_io, "write_startup", side_effect=fail_write) as write, \
                patch.object(self.app.keymap_set_history_io, "record", return_value=(True, "")), \
                patch.object(keymap_set_io.messagebox, "showinfo"):
            self.app.keymap_set_io.set_startup_keymap_set()
        load.assert_called_once()
        write.assert_called_once()
        self._assert_environment_applied()

    def test_startup_keymap_selection_success_keeps_environment_settings(self):
        path = str(Path(self.temporary.name) / "startup-set.json")
        with patch.object(self.app.paths, "to_config_relative_or_absolute", return_value="startup-set.json"), \
                patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), \
                patch.object(keymap_set_io.filedialog, "askopenfilename", return_value=path), \
                patch.object(
                    self.app.config_service, "load_runtime_data_from_keymap_set_path",
                    return_value=self._conflicting_runtime(),
                ) as load, \
                patch.object(self.app.startup_io, "write_startup", return_value=True) as write, \
                patch.object(self.app.keymap_set_history_io, "record", return_value=(True, "")), \
                patch.object(keymap_set_io.messagebox, "showinfo"):
            self.app.keymap_set_io.set_startup_keymap_set()
        load.assert_called_once()
        write.assert_called_once()
        self._assert_environment_applied()

    def test_startup_load_uses_environment_settings_after_loading_keymap_set(self):
        path = str(Path(self.temporary.name) / "startup-set.json")
        self.app._startup_settings["keymap_set_path"] = "startup-set.json"
        with patch.object(self.app.paths, "resolve_keymap_set_path", return_value=path), \
                patch.object(startup_io.os.path, "exists", return_value=True), patch.object(
            self.app.config_service, "load_runtime_data_from_keymap_set_path",
            return_value=self._conflicting_runtime(),
        ) as load:
            self.app.startup_io.load_startup_and_config()
        load.assert_called_once()
        self._assert_environment_applied()

    def test_startup_missing_keymap_set_falls_back_to_empty_with_environment(self):
        self.app._startup_settings["keymap_set_path"] = "missing.json"
        with patch.object(self.app.paths, "resolve_keymap_set_path", return_value="missing.json"), \
                patch.object(startup_io.os.path, "exists", return_value=False), \
                patch.object(self.app.config_service, "new_empty_data", wraps=self.app.config_service.new_empty_data) as empty:
            self.app.startup_io.load_startup_and_config()
        empty.assert_called_once()
        self._assert_environment_applied()

    def _prepare_save(self, path, startup_payload=None):
        io = self.app.keymap_set_io
        self.stack.enter_context(patch.object(
            self.app.paths, "normalize_keymap_set_save_path", return_value=path,
        ))
        self.stack.enter_context(patch.object(self.app.paths, "is_within_config_root", return_value=True))
        self.stack.enter_context(patch.object(keymap_set_io, "decide_save_location"))
        keymap_set_io.decide_save_location.return_value = SimpleNamespace(
            split_base_dir="", relocate=False, record="",
        )
        self.stack.enter_context(patch.object(
            io._child_save, "_collect_child_save_plan",
            return_value=(SavePlan(), "", False),
        ))
        self.stack.enter_context(patch.object(io, "_skipped_dirty_children", return_value=([], [], [])))
        self.stack.enter_context(patch.object(io, "_clear_saved_child_dirty_flags"))
        self.stack.enter_context(patch.object(
            self.app.config_service, "relocate_individual_hotkey_presets", return_value="",
        ))
        saved = self._conflicting_runtime()
        payload = copy.deepcopy(startup_payload or self.app._startup_settings)
        save = self.stack.enter_context(patch.object(
            self.app.config_service, "save_runtime_data", return_value=(saved, payload),
        ))
        return save

    def test_save_keeps_environment_settings_and_ui_values(self):
        self.app.keymap_set_path = str(Path(self.temporary.name) / "existing.json")
        path = self.app.keymap_set_path
        save = self._prepare_save(path)
        self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
            path, flash_message="saved", show_success_dialog=False,
        ))
        save.assert_called_once()
        self._assert_environment_applied()

    def test_save_applies_returned_startup_payload_before_replacing_runtime(self):
        path = str(Path(self.temporary.name) / "existing.json")
        updated = self._settings()
        updated.update({
            "keyboard_layout": "jis",
            "external_keyboard_layouts": [{"path": "user/keylayout/jis.json"}],
            "keyboard_show_physical_key_labels": False,
            "debug_jis_special_key_events": False,
            "select_before_run": False,
        })
        save = self._prepare_save(path, startup_payload=updated)
        self.app.keymap_set_path = path
        self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
            path, flash_message="saved", show_success_dialog=False,
        ))
        save.assert_called_once()
        for key, value in updated.items():
            self.assertEqual(self.app._startup_settings[key], value, key)
            self.assertEqual(self.app.data[key], value, key)
        self.assertTrue(self.app.ui_vars.select_before_run_var.get())
        self.assertTrue(self.app.ui_vars.keyboard_show_physical_key_labels_var.get())

    def test_save_as_keeps_environment_settings_and_ui_values(self):
        path = str(Path(self.temporary.name) / "new-set.json")
        save = self._prepare_save(path)
        with patch.object(keymap_set_io.filedialog, "asksaveasfilename", return_value=path), \
                patch.object(keymap_set_io.destination_kind_confirm, "confirm_save_destination", return_value=True):
            self.assertTrue(self.app.keymap_set_io.save_as(show_success_dialog=False))
        save.assert_called_once()
        self._assert_environment_applied()
