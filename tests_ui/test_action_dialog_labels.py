"""Localized choices keep action and mouse button storage codes unchanged."""

import tkinter as tk
import unittest
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.hotkey_service import HotkeyService
from keyseq.domain.config import format_action_list_item
from keyseq.presentation.dialogs.action_dialog import ActionDialog
from keyseq.shared.i18n import fix_language, tr_in


class ActionDialogLabelsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = tk.Tk()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.root.destroy()

    def setUp(self) -> None:
        fix_language("ja")
        self.root.hook = SimpleNamespace(suspend_hook_for_dialog=Mock())
        self.root.config_service = Mock()
        self.root.data = {"hotkey_presets": []}
        self.root.input_gateway = SimpleNamespace(
            validate_key_name=Mock(), accepts_key_name=Mock(return_value=True),
        )
        self.root.validate_hotkey = HotkeyService(
            validate_key_name=self.root.input_gateway.validate_key_name
        ).validate
        self.root._dialog_result = None
        self.dialogs = []
        self.addCleanup(self.cleanup_windows)

    def cleanup_windows(self) -> None:
        for dialog in self.dialogs:
            if dialog.winfo_exists():
                dialog.grab_release()
                dialog.destroy()
        self.root.update()

    def make_dialog(self, initial=None, mode="edit") -> ActionDialog:
        dialog = ActionDialog(self.root, "Action", initial=initial, mode=mode)
        self.dialogs.append(dialog)
        return dialog

    def language(self, lang):
        if lang == "ja":
            return nullcontext()
        return patch("keyseq.presentation.dialogs.action_dialog.tr",
                     side_effect=lambda key, **params: tr_in("en", key, **params))

    def test_hotkey_capture_collects_mac_modifiers_in_order(self) -> None:
        dialog = self.make_dialog({"type": "hotkey", "value": ""})
        dialog._recording = True
        with patch("keyseq.presentation.dialogs.action_dialog.resolve_modified_char_key_name", return_value=""), patch(
            "keyseq.presentation.dialogs.action_dialog.normalize_tk_key_event",
            side_effect=["command", "shift", "option", "ctrl", "esc"],
        ), patch.object(dialog, "_stop_recording") as stop:
            for _ in range(4):
                self.assertEqual(dialog._on_key_press(SimpleNamespace()), "break")
                stop.assert_not_called()
            dialog._on_key_press(SimpleNamespace())
        self.assertEqual(dialog.value_var.get(), "ctrl+option+shift+command+esc")
        stop.assert_called_once()

    def test_windows_hotkey_preview_order_is_unchanged(self) -> None:
        dialog = self.make_dialog({"type": "hotkey", "value": ""})
        dialog._mods_down = {"windows", "shift", "alt", "ctrl"}
        dialog._last_nonmod = "esc"
        dialog._update_hotkey_preview()
        self.assertEqual(dialog.value_var.get(), "ctrl+alt+shift+windows+esc")

    def test_type_choices_and_initial_actions_show_labels(self) -> None:
        codes = ("hotkey", "text", "mouse_click", "mouse_scroll", "key_hold", "system", "counter_group")
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), self.language(lang):
                expected = [tr_in(lang, f"action.type.{code}") for code in codes]
                for code, label in zip(codes[:-1], expected[:-1]):
                    dialog = self.make_dialog({"type": code, "value": "a"})
                    self.assertEqual(list(dialog.type_combo.cget("values")), expected)
                    self.assertEqual(dialog.type_var.get(), label)
                    self.assertEqual(dialog._action_type(), code)
                for initial in (
                    {"type": "file_line", "counter": "alpha", "path": "lines.txt"},
                    {"type": "counter_text", "counter": "alpha"},
                    {"type": "system", "op": "counter_inc", "counter": "alpha"},
                    {"type": "system", "op": "counter_reset", "counter": "alpha"},
                ):
                    dialog = self.make_dialog(initial)
                    self.assertEqual(dialog.type_var.get(), expected[-1])
                    self.assertEqual(dialog._action_type(), "counter_group")
                loop = self.make_dialog(mode="edit_loop")
                self.assertEqual(loop.type_var.get(), tr_in(lang, "action.type.system"))
                self.assertEqual(str(loop.type_combo.cget("state")), "disabled")

    def test_selecting_type_saves_internal_code(self) -> None:
        for lang in ("ja", "en"):
            for code in ("hotkey", "text", "mouse_scroll", "key_hold", "system", "counter_group"):
                with self.subTest(lang=lang, code=code), self.language(lang):
                    dialog = self.make_dialog()
                    dialog.type_var.set(tr_in(lang, f"action.type.{code}"))
                    dialog._sync_capture_ui()
                    dialog.value_var.set("a")
                    dialog.key_hold_fields.key_var.set("a")
                    dialog.mouse_scroll_fields.amount_notch_var.set("1")
                    fields = dialog.counter_fields if code == "counter_group" else dialog.control_fields
                    stored_type = "system" if code == "counter_group" else code
                    with patch.object(fields, "build_result", return_value={"type": stored_type}) as build:
                        dialog.on_ok()
                    self.assertEqual(self.root._dialog_result["type"], stored_type)
                    if code == "system":
                        build.assert_called_once_with(code, "")
                    elif code == "counter_group":
                        build.assert_called_once_with("")

    def test_unknown_type_is_displayed_and_saved_unchanged(self) -> None:
        for lang in ("ja", "en"):
            for initial in ({"type": "Future_TYPE", "value": "data", "label": "memo", "extra": 42},
                            {"type": " future_type ", "extra": 42},
                            {"type": tr_in(lang, "action.type.text"), "extra": 42}):
                with self.subTest(lang=lang, initial=initial), self.language(lang):
                    dialog = self.make_dialog(initial)
                    self.assertEqual(dialog.type_var.get(), initial["type"])
                    dialog.on_ok()
                    self.assertEqual(self.root._dialog_result, initial)

    def test_mouse_choices_initial_values_and_saved_codes(self) -> None:
        for lang in ("ja", "en"):
            for code in ("left", "right", "middle"):
                with self.subTest(lang=lang, code=code), self.language(lang):
                    initial = {"type": "mouse_click", "x": 10, "y": 20, "button": code, "clicks": 2, "label": ""}
                    dialog = self.make_dialog(initial)
                    labels = [tr_in(lang, f"action_dialog.key_hold.button.{button}")
                              for button in ("left", "right", "middle")]
                    self.assertEqual(list(dialog.mouse_btn_combo.cget("values")), labels)
                    self.assertEqual(dialog.mouse_btn_var.get(), tr_in(lang, f"action_dialog.key_hold.button.{code}"))
                    selected = "middle" if code != "middle" else "left"
                    dialog.mouse_btn_var.set(tr_in(lang, f"action_dialog.key_hold.button.{selected}"))
                    dialog.on_ok()
                    self.assertEqual(self.root._dialog_result, dict(initial, button=selected))

    def test_selecting_a_label_replaces_a_colliding_unknown_type(self) -> None:
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), self.language(lang):
                label = tr_in(lang, "action.type.text")
                dialog = self.make_dialog({"type": label})
                dialog.type_var.set(label)
                dialog._on_type_selected(None)
                dialog.value_var.set("data")
                dialog.on_ok()
                self.assertEqual(self.root._dialog_result,
                                 {"type": "text", "value": "data", "label": ""})

    def test_mouse_list_labels_and_unknown_button(self) -> None:
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), patch("keyseq.domain.config.tr", side_effect=lambda key: tr_in(lang, key)):
                for code in ("left", "right", "middle", "future"):
                    label = tr_in(lang, f"domain.config.mouse_button.{code}") if code != "future" else code
                    action = {"type": "mouse_click", "x": 10, "y": 20, "button": code}
                    self.assertEqual(format_action_list_item(0, action),
                                     f"01. [click] (10, 20) {label} x1")
                    action.update(drag=True, to_x=30, to_y=40)
                    self.assertEqual(format_action_list_item(0, action),
                                     f"01. [click] (10, 20)→(30, 40) {label} 1000px/s")

    def test_unknown_type_unchanged_fields_preserve_original_dict(self) -> None:
        cases = (
            {"type": "future_type", "value": 5, "label": "  memo  ", "extra": [1]},
            {"type": "future_type", "value": None, "label": ""},
            {"type": "future_type", "value": 0},
            {"type": "future_type", "label": " x "},
        )
        for lang in ("ja", "en"):
            for initial in cases:
                with self.subTest(lang=lang, initial=initial), self.language(lang):
                    dialog = self.make_dialog(initial)
                    dialog.on_ok()
                    self.assertEqual(self.root._dialog_result, initial)

    def test_unknown_type_label_edit_preserves_original_value(self) -> None:
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), self.language(lang):
                initial = {"type": "future_type", "value": 5, "label": "  memo  "}
                dialog = self.make_dialog(initial)
                dialog.action_label_var.set("  new  ")
                dialog.on_ok()
                self.assertEqual(self.root._dialog_result,
                                 {"type": "future_type", "value": 5, "label": "new"})

    def test_unknown_type_value_edit_preserves_original_label(self) -> None:
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), self.language(lang):
                initial = {"type": "future_type", "value": 5, "label": "  memo  "}
                dialog = self.make_dialog(initial)
                dialog.value_var.set("abc")
                dialog.on_ok()
                self.assertEqual(self.root._dialog_result,
                                 {"type": "future_type", "value": "abc", "label": "  memo  "})

    def test_unknown_type_empty_value_changed_and_restored_does_not_add_key(self) -> None:
        for lang in ("ja", "en"):
            with self.subTest(lang=lang), self.language(lang):
                initial = {"type": "future_type"}
                dialog = self.make_dialog(initial)
                dialog.value_var.set("a")
                dialog.value_var.set("")
                dialog.on_ok()
                self.assertEqual(self.root._dialog_result, initial)
                self.assertNotIn("value", self.root._dialog_result)
