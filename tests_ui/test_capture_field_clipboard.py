import tkinter as tk
import sys
import unittest
from tkinter import ttk
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.presentation import app as app_module
from keyseq.presentation import key_capture_ime
from keyseq.presentation.capture_field_clipboard import (
    CAPTURE_CLIPBOARD_TAG,
    CLIPBOARD_EVENTS,
    block_clipboard_events,
    unblock_clipboard_events,
)
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from keyseq.presentation.controllers.config_io.startup_io import StartupIo
from keyseq.presentation.dialogs.action_dialog import ActionDialog
from keyseq.presentation.dialogs.trigger_dialog import TriggerDialog
from keyseq.shared.i18n import fix_language
from tests_ui.escape_delivery import acquire_focus

fix_language("ja")


def _maps_command_v_to_paste(widget):
    """⌘（macOS の Tk では Mod1 / Command）または Ctrl + V が <<Paste>> に割り当てられているか。"""
    modifiers = ("mod1", "command") if sys.platform == "darwin" else ("control",)
    return any(
        any(m in str(sequence).lower() for m in modifiers) and "key-v" in str(sequence).lower()
        for sequence in widget.event_info("<<Paste>>")
    )


class ClipboardRecordingMixin:
    """標準処理を記録用 proc に替え、実クリップボードを保護する。"""

    def _install_clipboard_recorders(self):
        self.root.tk.call("set", "::kc_calls", ())
        for name in ("Paste", "Cut", "Copy"):
            command = f"::ttk::entry::{name}"
            self.root.tk.call("rename", command, f"::ttk::entry::__orig_{name}")
            self.root.tk.call("proc", command, "w", f"lappend ::kc_calls {name}")

    def _restore_clipboard_commands(self):
        for name in ("Paste", "Cut", "Copy"):
            command = f"::ttk::entry::{name}"
            self.root.tk.call("rename", command, "")
            self.root.tk.call("rename", f"::ttk::entry::__orig_{name}", command)
        self.root.tk.call("unset", "::kc_calls")

    def _assert_clipboard_calls(self, entry, expected, events=CLIPBOARD_EVENTS):
        self.root.update()
        self.root.tk.call("set", "::kc_calls", ())
        for event in events:
            entry.event_generate(event)
            self.root.update()
        calls = self.root.tk.splitlist(self.root.tk.call("set", "::kc_calls"))
        self.assertEqual(calls, expected)


class CaptureFieldClipboardUiTest(ClipboardRecordingMixin, unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.entry = ttk.Entry(self.root)
        self.entry.pack()
        self._install_clipboard_recorders()

    def tearDown(self):
        try:
            self._restore_clipboard_commands()
        finally:
            self.root.destroy()

    def test_guard_tag_copies_class_bindings_except_clipboard_events(self):
        class_name = self.entry.winfo_class()
        block_clipboard_events(self.entry)
        guard_tag = f"{CAPTURE_CLIPBOARD_TAG}{class_name}"
        expected = set(self.entry.bind_class(class_name)) - set(CLIPBOARD_EVENTS)
        self.assertEqual(set(self.entry.bind_class(guard_tag)), expected)
        for sequence in expected:
            self.assertEqual(
                self.entry.bind_class(guard_tag, sequence),
                self.entry.bind_class(class_name, sequence),
            )

    def test_guard_blocks_all_events_and_restores_original_bindtags(self):
        original_tags = self.entry.bindtags()
        self._assert_clipboard_calls(self.entry, ("Paste", "Cut", "Copy"))
        block_clipboard_events(self.entry)
        guarded_tags = self.entry.bindtags()
        guard_tag = f"{CAPTURE_CLIPBOARD_TAG}{self.entry.winfo_class()}"
        self.assertEqual(guarded_tags, tuple(guard_tag if tag == self.entry.winfo_class() else tag for tag in original_tags))
        self._assert_clipboard_calls(self.entry, ())
        block_clipboard_events(self.entry)
        self.assertEqual(self.entry.bindtags().count(guard_tag), 1)
        self._assert_clipboard_calls(self.entry, ())
        unblock_clipboard_events(self.entry)
        unblock_clipboard_events(self.entry)
        self.assertEqual(self.entry.bindtags(), original_tags)
        self._assert_clipboard_calls(self.entry, ("Paste", "Cut", "Copy"))

    def test_physical_command_keys_reach_toplevel_without_clipboard_commands(self):
        state = 8 if sys.platform == "darwin" else 4
        if not _maps_command_v_to_paste(self.entry):
            self.skipTest("Tk does not map the command modifier + V to <<Paste>>")
        seen = []
        self.root.bind("<KeyPress>", lambda event: seen.append(event.keysym), add="+")
        block_clipboard_events(self.entry)
        self.entry.focus_force()
        self.root.update()
        for key in ("v", "c", "x"):
            seen.clear()
            self.root.tk.call("set", "::kc_calls", ())
            self.entry.event_generate("<KeyPress>", keysym=key, state=state, when="now")
            self.root.update()
            self.assertIn(key, seen)
            self.assertEqual(self.root.tk.splitlist(self.root.tk.call("set", "::kc_calls")), ())

    def test_destroyed_widget_and_none_are_safe(self):
        self.entry.destroy()
        block_clipboard_events(self.entry)
        unblock_clipboard_events(self.entry)
        block_clipboard_events(None)
        unblock_clipboard_events(None)


class CaptureFieldClipboardEntriesUiTest(ClipboardRecordingMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._io_patchers = [
            patch.object(StartupIo, "load_startup_and_config"),
            patch.object(StartupIo, "write_startup"),
            patch.object(KeymapSetIo, "save_keymap_set"),
            patch.object(KeymapSetIo, "save_keymap_set_to"),
        ]
        for patcher in cls._io_patchers:
            patcher.start()

    @classmethod
    def tearDownClass(cls):
        for patcher in reversed(cls._io_patchers):
            patcher.stop()

    def setUp(self):
        tracker = key_capture_ime.KeyCaptureImeTracker(
            get_open=lambda _hwnd: False,
            set_open=lambda _hwnd, _value: True,
        )
        self._tracker_patcher = patch.object(key_capture_ime, "_default_tracker", tracker)
        self._tracker_patcher.start()
        self.root = self.app = app_module.App()
        self._install_clipboard_recorders()

    def tearDown(self):
        try:
            self._restore_clipboard_commands()
        finally:
            try:
                self.app.destroy()
            finally:
                self._tracker_patcher.stop()

    @staticmethod
    def _key(keysym):
        return SimpleNamespace(keysym=keysym, keycode=0, state=0)

    def _assert_paste(self, entry, blocked=False):
        self._assert_clipboard_calls(
            entry, () if blocked else ("Paste",), events=("<<Paste>>",),
        )

    def test_single_key_capture_restores_paste_on_cancel_and_success(self):
        controller = self.app.stop_key_capture
        entry = controller._entry
        self._assert_paste(entry)
        controller.start()
        self._assert_paste(entry, blocked=True)
        controller.stop(cancel=True)
        self._assert_paste(entry)
        with patch.object(controller, "_apply_key", return_value=True) as apply_key:
            controller.start()
            self._assert_paste(entry, blocked=True)
            self.assertEqual(controller.on_keypress(self._key("a")), "break")
            apply_key.assert_called_once_with("a")
        self.assertFalse(controller.capturing)
        self._assert_paste(entry)

    def test_single_key_capture_unblocks_the_entry_used_at_start(self):
        controller = self.app.stop_key_capture
        original_entry = controller._entry
        replacement = ttk.Entry(self.app)
        replacement.pack()
        self._assert_paste(original_entry)
        self._assert_paste(replacement)
        controller.start()
        self._assert_paste(original_entry, blocked=True)
        controller.register_widgets(replacement, controller._capture_btn, controller._clear_btn)
        controller.stop(cancel=True)
        self._assert_paste(original_entry)
        self._assert_paste(replacement)
        controller.start()
        self._assert_paste(replacement, blocked=True)
        controller.stop(cancel=True)
        self._assert_paste(replacement)

    def test_trigger_capture_restores_paste_on_success_and_button(self):
        dialog = TriggerDialog(self.app, "Trigger")
        self._assert_paste(dialog.key_entry)
        dialog._start_capture()
        self._assert_paste(dialog.key_entry, blocked=True)
        self.assertEqual(dialog._on_capture_keypress(self._key("a")), "break")
        self.assertFalse(dialog._capturing)
        self._assert_paste(dialog.key_entry)
        dialog._start_capture()
        self._assert_paste(dialog.key_entry, blocked=True)
        dialog._toggle_capture()
        self._assert_paste(dialog.key_entry)

    def test_hotkey_capture_restores_paste_and_preserves_recorded_value(self):
        dialog = ActionDialog(self.app, "Action")
        self._assert_paste(dialog.value_entry)
        dialog._start_recording()
        self._assert_paste(dialog.value_entry, blocked=True)
        self.assertEqual(dialog._on_key_press(self._key("a")), "break")
        self.assertEqual(dialog.value_var.get(), "a")
        self.assertFalse(dialog._recording)
        self._assert_paste(dialog.value_entry)
        dialog._start_recording()
        self._assert_paste(dialog.value_entry, blocked=True)
        dialog._stop_recording()
        self._assert_paste(dialog.value_entry)

    def test_key_hold_capture_restores_paste_on_success_and_stop(self):
        dialog = ActionDialog(self.app, "Action")
        dialog.type_var.set("key_hold")
        dialog._sync_capture_ui()
        fields = dialog.key_hold_fields
        self._assert_paste(fields.key_entry)
        fields.start_recording()
        self._assert_paste(fields.key_entry, blocked=True)
        self.assertEqual(fields._on_key_press(self._key("a")), "break")
        self.assertFalse(fields.recording)
        self._assert_paste(fields.key_entry)
        fields.start_recording()
        self._assert_paste(fields.key_entry, blocked=True)
        fields.stop_recording()
        self._assert_paste(fields.key_entry)

    def test_hotkey_physical_command_v_is_recorded_without_paste(self):
        state = 8 if sys.platform == "darwin" else 4
        if not _maps_command_v_to_paste(self.app):
            self.skipTest("Tk does not map the command modifier + V to <<Paste>>")
        dialog = ActionDialog(self.app, "Action")
        dialog.deiconify()
        acquire_focus(self.app, dialog)
        dialog._start_recording()
        dialog.value_entry.focus_force()
        self.app.update()
        self.app.tk.call("set", "::kc_calls", ())
        modifier_keysym = "Meta_L" if sys.platform == "darwin" else "Control_L"
        dialog.value_entry.event_generate("<KeyPress>", keysym=modifier_keysym, when="now")
        dialog.value_entry.event_generate("<KeyPress>", keysym="v", state=state, when="now")
        self.app.update()
        self.assertEqual(self.app.tk.splitlist(self.app.tk.call("set", "::kc_calls")), ())
        self.assertFalse(dialog._recording)
        self.assertTrue(dialog.value_var.get().endswith("+v"), dialog.value_var.get())
        self._assert_paste(dialog.value_entry)
