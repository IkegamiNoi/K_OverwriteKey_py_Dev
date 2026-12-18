"""FixedHint dimensions, dialog capture hints and translated combo widths."""
import subprocess
import sys
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from tkinter import font as tkfont, ttk

from keyseq.presentation.dialogs.action_dialog import ActionDialog
from keyseq.presentation.fixed_hint import FixedHint
from keyseq.presentation.dialogs.keymap_edit_dialog import KeymapEditDialog
from keyseq.presentation.dialogs.keymap_switch_batch_dialog import KeymapSwitchBatchDialog
from keyseq.presentation.dialogs.trigger_dialog import TriggerDialog
from keyseq.presentation.hook_button_texts import unknown_capture_key_hint_text
from keyseq.shared.i18n import fix_language, tr
from tests_ui.capture_tracker_stub import use_stub_capture_tracker

use_stub_capture_tracker()


class FixedHintUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        fix_language("ja")
        self.root.hook = SimpleNamespace(suspend_hook_for_dialog=Mock())
        self.root.config_service = Mock()
        self.root.data = {"hotkey_presets": []}
        self.root.input_gateway = SimpleNamespace(accepts_key_name=lambda _key: True)
        self.root._dialog_result = None
        self.dialogs = []
        self.widgets = []
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for widget in reversed(self.widgets + self.dialogs):
            try:
                if widget.winfo_exists():
                    widget.grab_release()
                    widget.destroy()
            except tk.TclError:
                pass
        self.root.update_idletasks()
        fix_language("ja")

    def _size(self, widget):
        widget.update_idletasks()
        return widget.winfo_reqwidth(), widget.winfo_reqheight()

    def test_fixed_hint_keeps_dimensions_for_candidates_and_restores_grid(self):
        texts = ("短い", "長めの説明文です。", "改行を含む説明です。\n2行目もあります。")
        hint = FixedHint(self.root, texts=texts, wrap_chars=16)
        self.widgets.append(hint)
        hint.grid()
        expected = self._size(hint)
        for text in texts:
            with self.subTest(text=text):
                hint.show(text)
                self.assertEqual(self._size(hint), expected)
                self.assertEqual(hint.cget("text"), text)

        hint.grid_remove()
        hint.show(texts[-1])
        self.assertEqual(hint.winfo_manager(), "")
        hint.grid()
        self.assertEqual(hint.winfo_manager(), "grid")
        self.assertEqual(self._size(hint), expected)

    def test_unregistered_long_hint_grows_and_does_not_shrink(self):
        hint = FixedHint(self.root, texts=("短い案内", "既知の案内"), wrap_chars=12)
        self.widgets.append(hint)
        original = self._size(hint)
        unknown = "未登録の説明文" * 18
        hint.show(unknown)
        expanded = self._size(hint)
        self.assertEqual(expanded[0], original[0])
        self.assertGreater(expanded[1], original[1])
        self.assertEqual(hint.cget("text"), unknown)
        hint.show("短い案内")
        self.assertEqual(self._size(hint), expanded)

    def _new_dialog(self, dialog):
        self.dialogs.append(dialog)
        dialog.update_idletasks()
        return dialog

    def test_capture_dialogs_keep_requested_size_in_ja_en_de(self):
        modules = (
            "keyseq.presentation.dialogs.trigger_dialog",
            "keyseq.presentation.dialogs.keymap_edit_dialog",
            "keyseq.presentation.dialogs.keymap_switch_batch_dialog",
        )
        with patch(f"{modules[0]}.begin_key_capture"), patch(f"{modules[0]}.end_key_capture"), \
             patch(f"{modules[1]}.begin_key_capture"), patch(f"{modules[1]}.end_key_capture"), \
             patch(f"{modules[2]}.begin_key_capture"), patch(f"{modules[2]}.end_key_capture"):
            for language in ("ja", "en", "de"):
                fix_language(language)
                constructors = (
                    lambda: TriggerDialog(self.root, "Trigger"),
                    lambda: KeymapEditDialog(self.root, "Keymap"),
                    lambda: KeymapSwitchBatchDialog(
                        self.root, "Batch", [("id", "Map", "", "")], lambda _rows: None,
                    ),
                )
                for constructor in constructors:
                    dialog = self._new_dialog(constructor())
                    expected = self._size(dialog)
                    if isinstance(dialog, KeymapSwitchBatchDialog):
                        dialog._start_capture(0)
                        self.assertEqual(dialog.hint.cget("text"), tr("keymap_switch_batch.capture_hint"))
                        self.assertEqual(self._size(dialog), expected)
                        dialog._on_capture_keypress(SimpleNamespace(keysym="??", keycode=0, state=0))
                        self.assertEqual(dialog.hint.cget("text"), unknown_capture_key_hint_text())
                        self.assertEqual(self._size(dialog), expected)
                        dialog._on_capture_keypress(SimpleNamespace(keysym="a", keycode=0, state=0))
                        hint_key = "keymap_switch_batch.hint"
                    else:
                        dialog._start_capture()
                        hint_key = "trigger_dialog.capture_hint" if isinstance(dialog, TriggerDialog) else "keymap_edit.capture_hint"
                        self.assertEqual(dialog.hint.cget("text"), tr(hint_key))
                        self.assertEqual(self._size(dialog), expected)
                        dialog._on_capture_keypress(SimpleNamespace(keysym="??", keycode=0, state=0))
                        self.assertEqual(dialog.hint.cget("text"), unknown_capture_key_hint_text())
                        self.assertEqual(self._size(dialog), expected)
                        dialog._on_capture_keypress(SimpleNamespace(keysym="a", keycode=0, state=0))
                        hint_key = "trigger_dialog.hint" if isinstance(dialog, TriggerDialog) else "keymap_edit.hint"
                    self.assertEqual(self._size(dialog), expected, (language, type(dialog).__name__))
                    self.assertEqual(dialog.hint.cget("text"), tr(hint_key))
                    self.assertFalse(dialog._capturing)

    def test_action_dialog_hint_states_keep_size_in_ja_en_de(self):
        import keyseq.presentation.dialogs.action_dialog as action_dialog_module

        class FakeMouse:
            callback = None

            def capture_next_click(self, callback):
                self.callback = callback

        mouse = FakeMouse()
        backend = SimpleNamespace(mouse=mouse)
        fake_gateway = SimpleNamespace(
            accepts_key_name=lambda _key: True,
            validate_key_name=lambda _key: None,
        )
        self.root.input_gateway = fake_gateway
        with patch.object(action_dialog_module, "get_backend", return_value=backend), \
             patch.object(action_dialog_module, "begin_key_capture"), \
             patch.object(action_dialog_module, "end_key_capture"), \
             patch("keyseq.presentation.dialogs.action_key_hold_fields.begin_key_capture"), \
             patch("keyseq.presentation.dialogs.action_key_hold_fields.end_key_capture"):
            for language in ("ja", "en", "de"):
                fix_language(language)
                cases = (
                    ("mouse_click", "mouse_hint"),
                    ("mouse_click", "mouse_to_hint"),
                    ("mouse_scroll", "capture_hint"),
                    ("key_hold", "capture_hint"),
                )
                for action_type, hint_name in cases:
                    dialog = self._new_dialog(ActionDialog(
                        self.root, "Action", initial={"type": action_type, "drag": hint_name == "mouse_to_hint"}, mode="edit",
                    ))
                    if action_type == "key_hold":
                        fields = dialog.key_hold_fields
                        key_recording_size = self._size(dialog)
                        fields.start_recording()
                        self.assertEqual(self._size(dialog), key_recording_size)
                        fields._on_key_press(SimpleNamespace(keysym="??", keycode=0, state=0))
                        self.assertEqual(fields.key_hint.cget("text"), unknown_capture_key_hint_text())
                        self.assertEqual(self._size(dialog), key_recording_size)
                        fields._on_key_press(SimpleNamespace(keysym="a", keycode=0, state=0))
                        self.assertEqual(fields.key_hint.cget("text"), tr("action_dialog.key_hold.record_hint"))
                        self.assertEqual(self._size(dialog), key_recording_size)
                        fields.target_var.set(tr("action_dialog.key_hold.target.mouse_button"))
                        fields.sync_target()
                        fields.coordinates_var.set(True)
                        fields.sync_coordinates()
                        hint = fields.capture_hint
                    elif action_type == "mouse_scroll":
                        fields = dialog.mouse_scroll_fields
                        fields.coordinates_var.set(True)
                        fields.sync_coordinates()
                        hint = fields.capture_hint
                    else:
                        hint = getattr(dialog, hint_name)
                    expected = self._size(dialog)
                    button = (
                        fields.capture_button if action_type in ("key_hold", "mouse_scroll")
                        else dialog.mouse_to_capture_btn if hint_name == "mouse_to_hint"
                        else dialog.mouse_capture_btn
                    )
                    button.invoke()
                    self.assertEqual(
                        hint.cget("text"), tr("action_dialog.mouse.capture_in_progress"),
                    )
                    self.assertEqual(self._size(dialog), expected)
                    mouse.callback(12345, 67890)
                    dialog.update()
                    self.assertEqual(self._size(dialog), expected, (language, action_type, hint_name))
                    self.assertIn("12345", hint.cget("text"))

    def test_target_combobox_values_fit_the_measured_character_width(self):
        import keyseq.presentation.dialogs.action_dialog as action_dialog_module

        self.root.input_gateway = SimpleNamespace(accepts_key_name=lambda _key: True)
        widgets = (
            ("type", lambda dialog: dialog.type_combo),
            ("mouse_btn", lambda dialog: dialog.mouse_btn_combo),
            ("direction", lambda dialog: dialog.mouse_scroll_fields.direction_combo),
            ("edge", lambda dialog: dialog.key_hold_fields.edge_combo),
            ("target", lambda dialog: dialog.key_hold_fields.target_combo),
            ("button", lambda dialog: dialog.key_hold_fields.button_combo),
            ("system_op", lambda dialog: dialog.control_fields.system_op_combo),
            ("counter_op", lambda dialog: dialog.counter_fields.operation_combo),
            ("out_of_range", lambda dialog: dialog.counter_fields.out_of_range_combo),
        )
        with patch.object(action_dialog_module, "get_backend", return_value=SimpleNamespace(mouse=SimpleNamespace())):
            for language in ("ja", "en", "de"):
                fix_language(language)
                dialog = self._new_dialog(ActionDialog(self.root, "Action", mode="add"))
                for name, getter in widgets:
                    combo = getter(dialog)
                    font_spec = combo.cget("font") or ttk.Style(combo).lookup("TCombobox", "font")
                    font = tkfont.Font(root=combo, font=font_spec or "TkDefaultFont")
                    available = int(combo.cget("width")) * font.measure("0")
                    for value in combo.cget("values"):
                        with self.subTest(language=language, combo=name, value=value):
                            self.assertLessEqual(font.measure(value), available)

    def test_record_buttons_keep_their_width_while_recording_in_all_languages(self):
        import keyseq.presentation.dialogs.action_dialog as action_dialog_module

        self.root.input_gateway = SimpleNamespace(accepts_key_name=lambda _key: True)
        with patch.object(action_dialog_module, "begin_key_capture"), \
             patch.object(action_dialog_module, "end_key_capture"), \
             patch("keyseq.presentation.dialogs.action_key_hold_fields.begin_key_capture"), \
             patch("keyseq.presentation.dialogs.action_key_hold_fields.end_key_capture"):
            for language in ("ja", "en", "de"):
                fix_language(language)
                dialog = self._new_dialog(ActionDialog(self.root, "Action"))
                action_button_width = int(dialog.capture_btn.cget("width"))
                key_button_width = int(dialog.key_hold_fields.record_button.cget("width"))
                action_button_reqwidth = self._size(dialog.capture_btn)[0]
                key_button_reqwidth = self._size(dialog.key_hold_fields.record_button)[0]
                self.assertGreater(action_button_width, 0)
                self.assertGreater(key_button_width, 0)
                dialog._start_recording()
                dialog.key_hold_fields.start_recording()
                self.assertEqual(int(dialog.capture_btn.cget("width")), action_button_width)
                self.assertEqual(dialog.capture_btn.winfo_reqwidth(), action_button_reqwidth)
                self.assertEqual(
                    int(dialog.key_hold_fields.record_button.cget("width")), key_button_width,
                )
                self.assertEqual(
                    dialog.key_hold_fields.record_button.winfo_reqwidth(), key_button_reqwidth,
                )
                dialog._stop_recording()
                dialog.key_hold_fields.stop_recording()
                self.assertEqual(dialog.capture_btn.winfo_reqwidth(), action_button_reqwidth)
                self.assertEqual(dialog.key_hold_fields.record_button.winfo_reqwidth(), key_button_reqwidth)

    def test_show_does_not_resize_the_window_even_for_a_moment(self):
        window = tk.Toplevel(self.root)
        self.widgets.append(window)
        window.resizable(False, False)
        texts = ("短い", "長い説明の文です。" * 12)
        hint = FixedHint(window, texts=texts, wrap_chars=16)
        hint.pack()
        window.update()
        heights = {window.winfo_height()}
        window.bind("<Configure>", lambda event: heights.add(event.height) if event.widget is window else None)
        for text in (texts[1], texts[0], texts[1]):
            hint.show(text)
            window.update()
        self.assertEqual(len(heights), 1, heights)

    def test_grid_editor_panel_can_be_imported_first(self):
        # dialogs と screen_grid の import が循環すると、読み込む順番によって落ちる。
        result = subprocess.run(
            [sys.executable, "-c", "import keyseq.presentation.screen_grid.grid_editor_panel"],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_key_hold_fields_stay_packed_to_the_left(self):
        for language in ("ja", "en", "de"):
            fix_language(language)
            dialog = self._new_dialog(ActionDialog(
                self.root, "Action", initial={"type": "key_hold", "button": "left", "x": 1, "y": 2}, mode="add",
            ))
            fields = dialog.key_hold_fields
            # 対象がマウスボタンのときは隠れているキーの枠も、測るために出す。
            fields.key_frame.grid()
            dialog.update_idletasks()
            for frame, columns in (
                (fields.key_frame, 3), (fields.button_frame, 2), (fields.coordinates_frame, 4),
            ):
                for column in range(columns):
                    needed = 0
                    for widget in frame.grid_slaves(column=column):
                        info = widget.grid_info()
                        if int(info["columnspan"]) == 1:
                            padx = info["padx"]
                            padding = sum(padx) if isinstance(padx, tuple) else padx * 2
                            needed = max(needed, widget.winfo_reqwidth() + padding)
                    with self.subTest(language=language, frame=str(frame), column=column):
                        self.assertEqual(frame.grid_bbox(column, 0)[2], needed)


if __name__ == "__main__":
    unittest.main()
