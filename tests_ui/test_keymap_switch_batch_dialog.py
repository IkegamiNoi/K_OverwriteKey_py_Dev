"""KeymapSwitchBatchDialog の入力・キャンセル動作を固定する。"""

from types import SimpleNamespace
from tkinter import font as tkfont, ttk
import unittest
from unittest.mock import patch

from keyseq.presentation import app as app_module
from keyseq.presentation.button_width_rules import fixed_button_width_chars
from keyseq.presentation.controllers.config_io.startup_io import StartupIo
from keyseq.presentation.dialogs.keymap_switch_batch_dialog import KeymapSwitchBatchDialog
from keyseq.presentation.hook_button_texts import capture_texts
from keyseq.shared.i18n import fix_language
from tests_ui.capture_tracker_stub import use_stub_capture_tracker

fix_language("ja")
use_stub_capture_tracker()


class KeymapSwitchBatchDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(StartupIo, "load_startup_and_config"):
            cls.app = app_module.App()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def setUp(self):
        self.app.update()
        self.dialogs = []

    def tearDown(self):
        for dialog in self.dialogs:
            if dialog.winfo_exists():
                dialog.destroy()
        self.app.update()

    def _dialog(self, rows, validate=None):
        dialog = KeymapSwitchBatchDialog(
            self.app,
            "切替キー設定",
            rows,
            validate or (lambda _values: None),
        )
        self.dialogs.append(dialog)
        return dialog

    def test_single_row_hides_kind_and_name_header(self):
        for kind in ("既存", "新規"):
            with self.subTest(kind=kind):
                dialog = self._dialog([(kind, "新しいキーマップ", "", "")])

                self.assertEqual(len(dialog.key_vars), 1)
                self.assertEqual(len(dialog.label_vars), 1)
                labels = [
                    str(child.cget("text"))
                    for child in dialog._row_frames[0].winfo_children()
                    if isinstance(child, ttk.Label)
                ]
                self.assertNotIn(kind, labels)
                self.assertNotIn("新しいキーマップ", labels)
                dialog.destroy()

    def test_each_row_can_capture_key_without_clear_button_and_width_stays_fixed(self):
        dialog = self._dialog([
            ("既存", "Main", "Main", "f8"),
            ("新規", "Other", "Other", ""),
        ])

        self.assertFalse(hasattr(dialog, "clear_buttons"))
        self.assertFalse(hasattr(dialog, "_clear_key"))
        for row in dialog._row_frames:
            button_labels = [
                str(child.cget("text"))
                for child in row.winfo_children()
                if isinstance(child, ttk.Button)
            ]
            self.assertNotIn("クリア", button_labels)

        widths = []
        for button in dialog.capture_buttons:
            font_spec = ttk.Style(button).lookup("TButton", "font")
            font = tkfont.Font(root=button, font=font_spec or "TkDefaultFont")
            expected = fixed_button_width_chars(
                [font.measure(text) for text in capture_texts()], font.measure("0")
            )
            width = int(button.cget("width"))
            self.assertEqual(width, expected)
            widths.append(width)

        dialog._start_capture(0)
        self.assertEqual(int(dialog.capture_buttons[0].cget("width")), widths[0])
        dialog._on_capture_keypress(SimpleNamespace(keysym="F8"))
        self.assertEqual(dialog.key_vars[0].get(), "f8")
        dialog._start_capture(1)
        self.assertEqual(int(dialog.capture_buttons[1].cget("width")), widths[1])
        dialog._on_capture_keypress(SimpleNamespace(keysym="F9"))

        self.assertEqual(dialog.key_vars[1].get(), "f9")
        self.assertFalse(dialog._capturing)
        self.assertEqual(
            [int(button.cget("width")) for button in dialog.capture_buttons], widths
        )

    def test_capture_keeps_extended_end_as_main_keyboard_key(self):
        dialog = self._dialog([("新規", "Other", "", "")])
        dialog._start_capture(0)

        tk_keys = SimpleNamespace(
            numpad_name=lambda keycode, state: "",
            input_key_name=lambda keysym: None,
            vk_to_scan_code=lambda keycode: 0x4F,
            vk_to_char=lambda keycode: "",
            modifier_name=lambda keysym, *, sided: None,
        )
        with patch("keyseq.presentation.tk_keys.get_backend",
                   return_value=SimpleNamespace(tk_keys=tk_keys)):
            dialog._on_capture_keypress(SimpleNamespace(
                keysym="End", keycode=35, state=0x40000,
            ))

        self.assertEqual(dialog.key_vars[0].get(), "end")
        self.assertFalse(dialog._capturing)

    def test_validation_error_keeps_dialog_open_and_focuses_row(self):
        dialog = self._dialog(
            [("既存", "Main", "Main", "f8"), ("新規", "Other", "Other", "f9")],
            validate=lambda _values: (1, "切替キーが重複しています"),
        )

        # アプリにフォーカスが無い環境では Tk が焦点を記録しないため、エラーの行の欄へ focus_set したことで確かめる
        with patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.messagebox.showerror") as showerror,                 patch.object(dialog.key_entries[1], "focus_set") as focus_set:
            dialog._ok()
            self.app.update_idletasks()

        showerror.assert_called_once_with("設定できません", "切替キーが重複しています", parent=dialog)
        self.assertTrue(dialog.winfo_exists())
        focus_set.assert_called_once_with()
        self.assertIsNone(dialog.result)

    def test_ok_normalizes_keys_trims_labels_and_closes(self):
        seen = []
        dialog = self._dialog(
            [("新規", "New", "", "")],
            validate=lambda values: seen.append(values) or None,
        )
        dialog.key_vars[0].set(" F10 ")
        dialog.label_vars[0].set("  Main map  ")

        dialog._ok()

        expected = [{"key": "f10", "label": "Main map"}]
        self.assertEqual(seen, [expected])
        self.assertEqual(dialog.result, expected)
        self.assertFalse(dialog.winfo_exists())

    def test_cancel_button_and_escape_leave_none_result(self):
        by_button = self._dialog([("新規", "One", "", "")])
        by_button._cancel()
        self.assertIsNone(by_button.result)

        by_escape = self._dialog([("新規", "Two", "", "")])
        by_escape._on_escape()
        self.assertIsNone(by_escape.result)
        self.assertFalse(by_escape.winfo_exists())

    def test_escape_during_capture_stops_capture_without_closing(self):
        dialog = self._dialog([("新規", "One", "", "")])
        dialog._start_capture(0)

        dialog._on_escape()

        self.assertFalse(dialog._capturing)
        self.assertTrue(dialog.winfo_exists())
        self.assertIsNone(dialog.result)

        # 押しっぱなしによる自動反復では閉じず、キーを離した後の Escape で閉じる。
        dialog._on_escape()
        self.assertTrue(dialog.winfo_exists())
        dialog._on_escape_release()
        dialog._on_escape()
        self.assertFalse(dialog.winfo_exists())

    def test_window_close_protocol_cancels(self):
        dialog = self._dialog([("新規", "One", "", "")])
        close_command = dialog.protocol("WM_DELETE_WINDOW")

        self.assertTrue(close_command)
        dialog.tk.call(close_command)

        self.assertIsNone(dialog.result)
        self.assertFalse(dialog.winfo_exists())

    def test_six_rows_use_scrollable_body_with_height_limit(self):
        dialog = self._dialog([
            ("貼り付け", f"Map {index}", f"Map {index}", "")
            for index in range(6)
        ])
        self.app.update_idletasks()

        self.assertIsNotNone(dialog._canvas)
        self.assertEqual(int(dialog._canvas.cget("height")), dialog._SCROLL_HEIGHT)
        self.assertGreater(dialog._rows_frame.winfo_reqheight(), dialog._canvas.winfo_height())

    def test_grid_checkbox_is_rendered_only_on_configured_rows_and_added_to_result(self):
        dialog = KeymapSwitchBatchDialog(
            self.app,
            "切替キー設定",
            [("既存", "Existing", "", ""), ("新規", "New", "", "")],
            lambda _values: None,
            grid_option_rows=(1,),
        )
        self.dialogs.append(dialog)

        def has_grid_checkbox(index):
            return any(isinstance(child, ttk.Checkbutton) and child.cget("text") == "カーソルグリッドを使う"
                       for child in _descendants(dialog._row_frames[index]))

        self.assertFalse(has_grid_checkbox(0))
        self.assertTrue(has_grid_checkbox(1))
        dialog.grid_vars[1].set(True)
        dialog._ok()
        self.assertEqual(dialog.result, [
            {"key": "", "label": ""},
            {"key": "", "label": "", "grid_enabled": True},
        ])

    def test_single_row_grid_option_renders_checkbox(self):
        dialog = KeymapSwitchBatchDialog(
            self.app,
            "切替キー設定",
            [("新規", "New", "", "")],
            lambda _values: None,
            grid_option_rows=(0,),
        )
        self.dialogs.append(dialog)
        self.assertTrue(any(isinstance(child, ttk.Checkbutton) and child.cget("text") == "カーソルグリッドを使う"
                            for child in _descendants(dialog._row_frames[0])))

    def test_grid_editor_button_is_only_added_with_context(self):
        rows = [("新規", "New", "", "")]
        plain = self._dialog(rows)
        self.assertEqual(plain.grid_editor_buttons, {})
        dialog = KeymapSwitchBatchDialog(self.app, "切替キー設定", rows, lambda _values: None,
                                         grid_option_rows=(0,), grid_editor_context=lambda: ([], "", set()))
        self.dialogs.append(dialog)
        self.assertEqual(set(dialog.grid_editor_buttons), {0})
        self.assertTrue(any(child is dialog.grid_editor_buttons[0] for child in _descendants(dialog._row_frames[0])))

    def test_grid_draft_is_added_even_when_grid_is_disabled(self):
        dialog = KeymapSwitchBatchDialog(self.app, "切替キー設定", [("新規", "New", "", "")],
                                         lambda _values: None, grid_option_rows=(0,))
        self.dialogs.append(dialog)
        dialog._grid_drafts[0] = {"monitors": {"m": {}}, "sub": {}}
        dialog._ok()
        self.assertEqual(dialog.result[0]["grid"], {"monitors": {"m": {}}, "sub": {}})
        self.assertFalse(dialog.result[0]["grid_enabled"])

    def test_grid_editor_reserves_context_and_all_current_switch_keys_and_reuses_draft(self):
        rows = [("新規", "A", "", "f1"), ("新規", "B", "", "f2")]
        context = lambda: ([object()], "monitor", {"f3"})
        dialog = KeymapSwitchBatchDialog(self.app, "切替キー設定", rows, lambda _values: None,
                                         grid_option_rows=(0, 1), grid_editor_context=context)
        self.dialogs.append(dialog)
        result = {"monitors": {}, "sub": {}}
        opened = []
        class Editor:
            def __init__(self, _parent, **kwargs):
                self.kwargs = kwargs
                opened.append(self)
                self.result = result
            def wait_window(self): pass
        with patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.GridEditorWindow", Editor):
            dialog._edit_grid(0)
            self.assertEqual(dialog._grid_drafts[0], result)
            opened[0].result = None
            dialog._edit_grid(0)
        self.assertEqual(opened[0].kwargs["reserved"], {"f1", "f2", "f3"})
        self.assertEqual(opened[1].kwargs["grid"], result)
        self.assertEqual(dialog._grid_drafts[0], result)

    def test_empty_monitor_list_reports_error_without_opening_editor(self):
        dialog = KeymapSwitchBatchDialog(self.app, "切替キー設定", [("新規", "A", "", "")],
                                         lambda _values: None, grid_option_rows=(0,),
                                         grid_editor_context=lambda: ([], "", set()))
        self.dialogs.append(dialog)
        with patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.messagebox.showerror") as error, \
             patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.GridEditorWindow") as editor:
            dialog._edit_grid(0)
        error.assert_called_once()
        editor.assert_not_called()

    def test_destroyed_while_editor_waits_does_not_focus_or_save_draft(self):
        dialog = KeymapSwitchBatchDialog(self.app, "切替キー設定", [("新規", "A", "", "")],
                                         lambda _values: None, grid_option_rows=(0,),
                                         grid_editor_context=lambda: ([object()], "m", set()))
        self.dialogs.append(dialog)
        class Editor:
            result = {"shape": 1}
            def __init__(self, *_args, **_kwargs): pass
            def wait_window(self): pass
        with patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.GridEditorWindow", Editor), \
             patch("keyseq.presentation.dialogs.keymap_switch_batch_dialog.modal.window_alive", return_value=False), \
             patch.object(dialog.grid_editor_buttons[0], "focus_force") as focus:
            dialog._edit_grid(0)
        focus.assert_not_called()
        self.assertEqual(dialog._grid_drafts, {})


def _descendants(widget):
    children = widget.winfo_children()
    return children + [descendant for child in children for descendant in _descendants(child)]
