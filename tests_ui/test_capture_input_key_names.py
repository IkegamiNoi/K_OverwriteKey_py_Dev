import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.application.config_service import ConfigService, contracts
from keyseq.presentation import app as app_module, key_capture_ime
from keyseq.presentation.controllers import key_capture as key_capture_module
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from keyseq.presentation.controllers.config_io.startup_io import StartupIo
from keyseq.presentation.dialogs.keymap_edit_dialog import KeymapEditDialog
from keyseq.presentation.dialogs.keymap_switch_batch_dialog import KeymapSwitchBatchDialog
from keyseq.presentation.dialogs.trigger_dialog import TriggerDialog
from keyseq.shared.i18n import fix_language
from tests_ui.hook_resume_wait import wait_for_hook_pause_count

fix_language("ja")


class CaptureInputKeyNamesUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        stack.enter_context(patch.object(app_module.JsonRepository, "save_json"))
        stack.enter_context(patch.object(ConfigService, "ensure_split_config_dirs"))
        stack.enter_context(patch.object(
            ConfigService, "load_keymap_set_history",
            return_value=({"recent": [], "categories": []}, contracts.HISTORY_OK),
        ))
        stack.enter_context(patch.object(
            ConfigService, "save_keymap_set_history",
            side_effect=AssertionError("unpatched history save"),
        ))
        for owner, name in (
            (StartupIo, "load_startup_and_config"),
            (StartupIo, "write_startup"),
            (KeymapSetIo, "save_keymap_set"),
            (KeymapSetIo, "save_keymap_set_to"),
        ):
            stack.enter_context(patch.object(owner, name))
        cls.tracker = key_capture_ime.KeyCaptureImeTracker(
            get_open=lambda _hwnd: False, set_open=lambda _hwnd, _value: True,
        )
        stack.enter_context(patch.object(key_capture_ime, "_default_tracker", cls.tracker))
        cls.app = app_module.App()
        cls.addClassCleanup(cls.app.destroy)
        cls.tracker.set_capture_hook(None)
        cls.app.update_idletasks()

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        snapshot = self.app.dirty_tracker.capture_dirty_snapshot()
        self.addCleanup(self.app.dirty_tracker.restore_dirty_snapshot, snapshot)
        tk_keys = SimpleNamespace(
            numpad_name=lambda keycode, state: "",
            modifier_name=lambda keysym, *, sided: None,
            input_key_name=lambda keysym: None,
            vk_to_scan_code=lambda keycode: 0x34,
            vk_to_char=lambda keycode: "." if keycode == 190 else "+" if keycode == 187 else "",
        )
        stack.enter_context(patch("keyseq.presentation.tk_keys.get_backend",
                                  return_value=SimpleNamespace(tk_keys=tk_keys)))
        stack.enter_context(patch.object(
            self.app.layout, "resolve_key_name_from_scan_code", return_value="",
        ))
        stack.enter_context(patch.object(
            self.app.input_gateway, "accepts_key_name", return_value=True,
        ))
        stack.enter_context(patch.object(self.app.input_gateway, "validate_key_name"))
        self.event = SimpleNamespace(keysym="period", keycode=190, state=0)

    def tearDown(self):
        wait_for_hook_pause_count(self, self.app, 0)

    def _assert_dialog_records_period(self, dialog, *, batch=False):
        try:
            if batch:
                dialog._start_capture(0)
            else:
                dialog._start_capture()
            self.assertEqual(dialog._on_capture_keypress(self.event), "break")
            var = dialog.key_vars[0] if batch else dialog.key_var
            self.assertEqual(var.get(), ".")
            self.assertFalse(dialog._capturing)
        finally:
            dialog.destroy()

    def test_stop_and_toggle_capture_record_period(self):
        for controller in (self.app.stop_key_capture, self.app.toggle_key_capture):
            with self.subTest(controller=controller._data_key):
                old_data = dict(self.app.data)
                old_value = controller._var.get()
                try:
                    self.app.data["hook_keys_individual"] = True
                    self.app.data["hook_stop_key"] = ""
                    self.app.data["hook_toggle_key"] = ""
                    controller.start()
                    self.assertEqual(controller.on_keypress(self.event), "break")
                    self.assertEqual(controller._var.get(), ".")
                    self.assertEqual(self.app.data[controller._data_key], ".")
                    self.assertFalse(controller.capturing)
                finally:
                    controller.stop(cancel=True)
                    self.app.data.clear()
                    self.app.data.update(old_data)
                    controller._var.set(old_value)

    def test_trigger_capture_records_period(self):
        self._assert_dialog_records_period(TriggerDialog(self.app, "Trigger"))

    def test_keymap_edit_capture_records_period(self):
        self._assert_dialog_records_period(KeymapEditDialog(self.app, "Edit"))

    def test_batch_capture_records_period(self):
        dialog = KeymapSwitchBatchDialog(
            self.app, "Batch", [("新規", "Map", "", "")], lambda _values: None,
        )
        self._assert_dialog_records_period(dialog, batch=True)

    def test_stop_and_toggle_capture_record_plus_without_error(self):
        event = SimpleNamespace(keysym="plus", keycode=187, state=0)
        with patch.object(key_capture_module.messagebox, "showerror") as showerror:
            for controller in (self.app.stop_key_capture, self.app.toggle_key_capture):
                with self.subTest(controller=controller._data_key):
                    old_data = dict(self.app.data)
                    old_value = controller._var.get()
                    try:
                        self.app.data["hook_keys_individual"] = True
                        self.app.data["hook_stop_key"] = ""
                        self.app.data["hook_toggle_key"] = ""
                        controller.start()
                        self.assertEqual(controller.on_keypress(event), "break")
                        self.assertEqual(controller._var.get(), "+")
                        self.assertEqual(self.app.data[controller._data_key], "+")
                        showerror.assert_not_called()
                    finally:
                        controller.stop(cancel=True)
                        self.app.data.clear()
                        self.app.data.update(old_data)
                        controller._var.set(old_value)

    def test_record_combination_is_rejected(self):
        controller = self.app.stop_key_capture
        controller.start()
        try:
            with patch.object(key_capture_module.messagebox, "showerror") as showerror:
                self.assertEqual(controller._record_key("ctrl+a"), "break")
                self.assertTrue(showerror.called)
                self.assertEqual(controller._var.get(), "")
        finally:
            controller.stop(cancel=True)


if __name__ == "__main__":
    unittest.main()
