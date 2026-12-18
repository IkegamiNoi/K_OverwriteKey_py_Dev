"""system / counter の入力 UI と編集モードの振る舞いを検証する。"""
import unittest
from tkinter import filedialog
from unittest.mock import patch

from keyseq.presentation.app import App
from keyseq.presentation import message_box as messagebox
from keyseq.presentation.dialogs.action_dialog import ActionDialog
from keyseq.shared.i18n import fix_language
from tests_ui.capture_tracker_stub import use_stub_capture_tracker

fix_language("ja")
use_stub_capture_tracker()


class ActionDialogControlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.app.update()
        cls.app.destroy()

    def setUp(self) -> None:
        self.app.update()
        self.app._dialog_result = None
        patcher = patch.object(messagebox, "showerror")
        self.showerror = patcher.start()
        self.addCleanup(patcher.stop)
        self.showerror.reset_mock()
        for name in ("start", "stop"):
            patcher = patch.object(self.app.hook_coordinator, name)
            patcher.start()
            self.addCleanup(patcher.stop)

    def cleanup_window(self, dialog: ActionDialog) -> None:
        if dialog.winfo_exists():
            dialog.grab_release()
            dialog.destroy()
        self.app.update()

    def make_dialog(self, mode: str = "add", initial: dict | None = None, *,
                    call_candidates: list[tuple[str, str]] | None = None,
                    call_check=None, control_target_check=None, counter_starts=None) -> ActionDialog:
        dialog = ActionDialog(
            self.app, title="アクション", initial=initial, mode=mode,
            counter_names=["alpha", "beta"], config_root=self.app.config_root,
            counter_starts=counter_starts,
            call_candidates=call_candidates, call_check=call_check,
            control_target_check=control_target_check,
        )
        self.addCleanup(self.cleanup_window, dialog)
        return dialog

    def test_action_type_shows_only_its_value_and_capture_controls(self) -> None:
        dialog = self.make_dialog()
        cases = (
            ("hotkey", True, True),
            ("text", True, False),
            ("mouse_click", False, False),
            ("system", False, False),
            ("counter_group", False, False),
        )
        value_widgets = (dialog.value_label, dialog.value_entry)
        hotkey_widgets = (
            dialog.capture_btn, dialog.capture_hint,
            dialog.presets_frame, dialog.preset_edit_btn,
        )
        for action_type, show_value, show_hotkey in cases:
            with self.subTest(action_type=action_type):
                dialog.type_var.set(action_type)
                dialog._sync_capture_ui()
                self.app.update()
                for widget in value_widgets:
                    self.assertEqual(bool(widget.winfo_ismapped()), show_value)
                for widget in hotkey_widgets:
                    self.assertEqual(bool(widget.winfo_ismapped()), show_hotkey)

    def test_preset_edit_uses_pack_and_non_hotkey_initial_type_opens(self) -> None:
        dialog = self.make_dialog()
        self.assertEqual(dialog.preset_edit_btn.winfo_manager(), "pack")
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        self.assertEqual(dialog.preset_edit_btn.winfo_manager(), "")
        self.assertEqual(dialog.help_button.winfo_manager(), "pack")
        dialog.type_var.set("hotkey")
        dialog._sync_capture_ui()
        self.assertEqual(dialog.preset_edit_btn.winfo_manager(), "pack")
        self.assertIs(dialog.preset_edit_btn.master, dialog.help_button.master)
        self.assertLess(
            dialog.preset_edit_btn.master.pack_slaves().index(dialog.preset_edit_btn),
            dialog.preset_edit_btn.master.pack_slaves().index(dialog.help_button),
        )
        dialog.type_var.set("text")
        dialog._sync_capture_ui()
        self.assertEqual(dialog.preset_edit_btn.winfo_manager(), "")
        self.assertEqual(dialog.help_button.winfo_manager(), "pack")

        initial_text = self.make_dialog(initial={"type": "text", "value": "hello"})
        self.assertEqual(initial_text.preset_edit_btn.winfo_manager(), "")

    def test_hotkey_controls_return_normal_after_switching_away_and_back(self) -> None:
        dialog = self.make_dialog()
        for action_type in ("system", "hotkey"):
            dialog.type_var.set(action_type)
            dialog._sync_capture_ui()
        self.assertEqual(str(dialog.value_entry.cget("state")), "normal")
        self.assertEqual(str(dialog.capture_btn.cget("state")), "normal")
        self.assertEqual(str(dialog.preset_edit_btn.cget("state")), "normal")
        for button in dialog.preset_buttons:
            self.assertEqual(str(button.cget("state")), "normal")

    def test_append_to_end_is_on_type_row_only_in_add_mode(self) -> None:
        dialog = self.make_dialog()
        self.assertEqual(dialog.append_to_end_check.grid_info()["row"], 0)
        self.assertEqual(dialog.append_to_end_check.grid_info()["column"], 3)
        self.assertEqual(dialog.append_to_end_check.grid_info()["sticky"], "e")
        for mode in ("edit", "edit_loop", None):
            with self.subTest(mode=mode):
                other = self.make_dialog(mode=mode)
                self.assertFalse(hasattr(other, "append_to_end_check"))

    def test_focus_moves_to_type_combo_when_value_entry_is_hidden(self) -> None:
        dialog = self.make_dialog()
        dialog.value_entry.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), dialog.value_entry)
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        self.assertIs(self.app.focus_get(), dialog.type_combo)

    def test_focus_moves_when_hidden_widget_is_only_last_focus(self) -> None:
        # アプリが非アクティブで focus_get() が None でも、復元先が隠れる欄なら種別へ移す
        dialog = self.make_dialog()
        dialog.value_entry.focus_set()
        self.app.update()
        with patch.object(dialog, "focus_get", return_value=None):
            dialog.type_var.set("system")
            dialog._sync_capture_ui()
        self.app.update()
        self.assertIs(dialog.focus_lastfor(), dialog.type_combo)

    def test_type_change_stops_recording(self) -> None:
        dialog = self.make_dialog()
        dialog._start_recording()
        self.assertTrue(dialog._recording)
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        self.app.update()
        self.assertFalse(dialog._recording)
        self.assertEqual(str(dialog.capture_btn.cget("text")), "キー入力で記録")
        self.assertFalse(dialog.capture_btn.winfo_ismapped())

    def test_reselecting_hotkey_keeps_recording_label(self) -> None:
        dialog = self.make_dialog()
        dialog._start_recording()
        dialog.type_var.set("hotkey")
        dialog._sync_capture_ui()
        self.app.update()
        self.assertTrue(dialog._recording)
        self.assertEqual(str(dialog.capture_btn.cget("text")), "記録停止")

    def test_hotkey_controls_are_shown_again_after_switching_away_and_back(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        dialog.type_var.set("hotkey")
        dialog._sync_capture_ui()
        self.app.update()
        visible_widgets = (
            dialog.value_label,
            dialog.value_entry,
            dialog.capture_btn,
            dialog.capture_hint,
            dialog.presets_frame,
            dialog.preset_edit_btn,
        )
        for widget in visible_widgets:
            with self.subTest(widget=widget):
                self.assertTrue(widget.winfo_ismapped())

    def test_focus_moves_to_type_combo_when_capture_button_is_hidden(self) -> None:
        dialog = self.make_dialog()
        dialog.capture_btn.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), dialog.capture_btn)
        dialog.type_var.set("text")
        dialog._sync_capture_ui()
        self.assertIs(self.app.focus_get(), dialog.type_combo)

    def test_system_loop_keeps_count_when_infinite(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("system")
        dialog.control_fields.system_op_var.set("ループ")
        dialog.control_fields.loop_count_var.set("4")
        dialog.control_fields.loop_infinite_var.set(True)
        dialog.control_fields.sync_system()
        self.assertEqual(str(dialog.control_fields.loop_count_entry.cget("state")), "disabled")
        dialog.action_label_var.set("outer")
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "loop_start", "count": 4,
            "infinite": True, "label": "outer",
        })

    def test_infinite_loop_does_not_reject_invalid_disabled_count(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("system")
        dialog.control_fields.system_op_var.set("ループ")
        dialog.control_fields.loop_count_var.set("invalid")
        dialog.control_fields.loop_infinite_var.set(True)
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "loop_start", "count": 1,
            "infinite": True, "label": "",
        })
        self.showerror.assert_not_called()

    def test_system_counter_operations(self) -> None:
        for display, op in (("増やす", "counter_inc"), ("リセット", "counter_reset")):
            dialog = self.make_dialog()
            dialog.type_var.set("counter_group")
            fields = dialog.counter_fields
            fields.operation_var.set(display)
            fields.counter_var.set("alpha")
            dialog.action_label_var.set("counter")
            dialog.on_ok()
            expected = {
                "type": "system", "op": op, "counter": "alpha", "label": "counter",
            }
            if op == "counter_inc":
                expected["amount"] = 1
            self.assertEqual(self.app._dialog_result, expected)

    def test_system_wait_back_and_rewind(self) -> None:
        for display, op, fields in (
            ("待機", "wait", {"ms": 25, "label": "pause"}),
            ("戻す", "back", {"label": "back"}),
            ("先頭へ", "rewind", {"label": "rewind"}),
        ):
            dialog = self.make_dialog()
            dialog.type_var.set("system")
            dialog.control_fields.system_op_var.set(display)
            dialog.control_fields.wait_ms_var.set("25")
            dialog.action_label_var.set(fields["label"])
            dialog.on_ok()
            self.assertEqual(self.app._dialog_result, {"type": "system", "op": op, **fields})

    def test_system_stop_hides_fields_and_loads_for_edit(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("system")
        dialog.control_fields.system_op_var.set("停止")
        dialog.control_fields.sync_system()
        for widget in (
            dialog.control_fields.loop_count_label,
            dialog.control_fields.loop_count_entry,
            dialog.control_fields.loop_infinite_check,
            dialog.control_fields.wait_label,
            dialog.control_fields.wait_entry,
        ):
            self.assertEqual(widget.winfo_manager(), "")

        dialog.action_label_var.set("stop here")
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "stop", "label": "stop here",
        })

        edit_dialog = self.make_dialog(mode="edit", initial={"type": "system", "op": "stop"})
        self.assertEqual(edit_dialog.control_fields.system_op_var.get(), "停止")

    def test_call_shows_only_readonly_target_dropdown_with_formatted_candidates(self) -> None:
        dialog = self.make_dialog(call_candidates=[("f5", "Macro"), ("f6", "")])
        fields = dialog.control_fields
        dialog.type_var.set("system")
        fields.system_op_var.set("呼び出し")
        fields.sync_system()

        self.assertEqual(fields.call_target_combo.cget("values"), ("f5: Macro", "f6"))
        self.assertEqual(str(fields.call_target_combo.cget("state")), "readonly")
        self.assertNotEqual(fields.call_target_combo.winfo_manager(), "")
        self.assertEqual(fields.call_all_check.cget("text"), "呼び出し先を一括で実行する（停止の行は読み飛ばす）")
        self.assertNotEqual(fields.call_all_check.winfo_manager(), "")
        self.assertFalse(fields.call_all_var.get())
        for widget in (
            fields.loop_count_label, fields.loop_count_entry, fields.loop_infinite_check,
            fields.wait_label, fields.wait_entry,
        ):
            self.assertEqual(widget.winfo_manager(), "")

    def test_call_result_uses_target_key_and_unselected_target_keeps_dialog_open(self) -> None:
        dialog = self.make_dialog(call_candidates=[("f5", "Macro")])
        dialog.type_var.set("system")
        fields = dialog.control_fields
        fields.system_op_var.set("呼び出し")
        fields.call_target_var.set("f5: Macro")
        dialog.action_label_var.set("invoke")
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "call", "target": "f5", "label": "invoke",
        })

        invalid = self.make_dialog(call_candidates=[("f5", "Macro")])
        invalid.type_var.set("system")
        invalid.control_fields.system_op_var.set("呼び出し")
        invalid.on_ok()
        self.assertTrue(invalid.winfo_exists())
        self.assertEqual(self.showerror.call_args.args, ("入力エラー", "呼び出し先を選択してください"))

    def test_call_check_rejects_without_closing_and_accepts_none(self) -> None:
        rejected = self.make_dialog(
            call_candidates=[("f5", "Macro")],
            call_check=lambda _target: "呼び出しが循環します",
        )
        rejected.type_var.set("system")
        rejected.control_fields.system_op_var.set("呼び出し")
        rejected.control_fields.call_target_var.set("f5: Macro")
        rejected.on_ok()
        self.assertTrue(rejected.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "呼び出しが循環します")

        accepted = self.make_dialog(
            call_candidates=[("f5", "Macro")], call_check=lambda _target: None,
        )
        accepted.type_var.set("system")
        accepted.control_fields.system_op_var.set("呼び出し")
        accepted.control_fields.call_target_var.set("f5: Macro")
        accepted.on_ok()
        self.assertFalse(accepted.winfo_exists())
        self.assertEqual(self.app._dialog_result["target"], "f5")

    def test_call_edit_selects_existing_and_rejects_missing_target(self) -> None:
        existing = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "f5"},
            call_candidates=[("f5", "Macro"), ("f6", "")],
        )
        self.assertEqual(existing.control_fields.call_target_var.get(), "f5: Macro")

        missing = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "f5"},
            call_candidates=[("f6", "")], call_check=lambda _target: None,
        )
        self.assertEqual(missing.control_fields.call_target_combo.cget("values"),
                         ("f5（参照先なし）", "f6"))
        self.assertEqual(missing.control_fields.call_target_var.get(), "f5（参照先なし）")
        missing.type_var.set("system")
        missing.on_ok()
        self.assertTrue(missing.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "呼び出し先のトリガーがありません(f5)")

    def test_call_missing_target_display_uses_actual_key(self) -> None:
        # 参照先なしの表示は実際のキーから作る（例示の f5 を固定で出さない）。
        missing = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "z9"},
            call_candidates=[("f6", "")], call_check=lambda _target: None,
        )
        self.assertEqual(missing.control_fields.call_target_var.get(), "z9（参照先なし）")
        missing.type_var.set("system")
        missing.on_ok()
        self.assertTrue(missing.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "呼び出し先のトリガーがありません(z9)")

    def test_call_missing_target_uses_call_check_message(self) -> None:
        checked = []
        missing = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "z9"},
            call_candidates=[("f6", "")],
            call_check=lambda target: checked.append(target) or "自分自身は呼び出せません",
        )
        missing.type_var.set("system")
        missing.on_ok()

        self.assertEqual(checked, ["z9"])
        self.assertEqual(self.showerror.call_args.args[1], "自分自身は呼び出せません")
        self.assertTrue(missing.winfo_exists())

    def test_back_and_rewind_share_optional_control_target_dropdown(self) -> None:
        for operation, op in (("戻す", "back"), ("先頭へ", "rewind")):
            dialog = self.make_dialog(
                mode="edit", initial={"type": "system", "op": op, "target": "F5"},
                call_candidates=[("f5", "Macro")],
            )
            dialog.type_var.set("system")
            fields = dialog.control_fields
            fields.system_op_var.set(operation)
            fields.sync_system()
            self.assertTrue(fields.control_target_var.get())
            fields.control_target_var.set(False)
            fields.sync_system()

            self.assertTrue(fields.control_target_check.winfo_manager())
            self.assertEqual(fields.call_target_label.cget("text"), "対象のトリガー")
            self.assertEqual(str(fields.call_target_combo.cget("state")), "disabled")
            self.assertTrue(fields.call_target_combo.winfo_manager())
            self.assertFalse(fields.call_note_label.winfo_manager())
            self.assertFalse(fields.call_all_check.winfo_manager())

            fields.control_target_var.set(True)
            fields.sync_system()
            self.assertEqual(str(fields.call_target_combo.cget("state")), "readonly")
            fields.control_target_var.set(False)
            dialog.action_label_var.set("control")
            dialog.on_ok()
            self.assertEqual(self.app._dialog_result, {
                "type": "system", "op": op, "label": "control",
            })

            selected = self.make_dialog(call_candidates=[("f5", "Macro")])
            selected.type_var.set("system")
            selected.control_fields.system_op_var.set(operation)
            selected.control_fields.control_target_var.set(True)
            selected.control_fields.call_target_var.set("f5: Macro")
            selected.on_ok()
            self.assertEqual(self.app._dialog_result, {
                "type": "system", "op": op, "target": "f5", "label": "",
            })

    def test_control_target_validation_and_missing_target_keep_dialog_open(self) -> None:
        unselected = self.make_dialog(call_candidates=[("f5", "Macro")])
        unselected.type_var.set("system")
        unselected.control_fields.system_op_var.set("戻す")
        unselected.control_fields.control_target_var.set(True)
        unselected.on_ok()
        self.assertTrue(unselected.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "対象のトリガーを選択してください")

        rejected = self.make_dialog(
            call_candidates=[("f5", "Macro")],
            control_target_check=lambda _target: "自分自身は指定できません",
        )
        rejected.type_var.set("system")
        rejected.control_fields.system_op_var.set("先頭へ")
        rejected.control_fields.control_target_var.set(True)
        rejected.control_fields.call_target_var.set("f5: Macro")
        rejected.on_ok()
        self.assertTrue(rejected.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "自分自身は指定できません")

        missing = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "back", "target": "F5"},
            call_candidates=[("f6", "Other")],
            control_target_check=lambda target: f"対象のトリガーがありません({target})",
        )
        self.assertTrue(missing.control_fields.control_target_var.get())
        self.assertEqual(missing.control_fields.call_target_var.get(), "f5（参照先なし）")
        missing.on_ok()
        self.assertTrue(missing.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "対象のトリガーがありません(f5)")

        fallback = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "back", "target": "z9"},
            call_candidates=[("f6", "Other")],
        )
        fallback.on_ok()
        self.assertTrue(fallback.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "対象のトリガーがありません(z9)")

    def test_control_target_load_and_operation_switch_preserve_shared_selection(self) -> None:
        selected = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "rewind", "target": "F5"},
            call_candidates=[("f5", "Macro")],
        )
        fields = selected.control_fields
        self.assertTrue(fields.control_target_var.get())
        self.assertEqual(fields.call_target_var.get(), "f5: Macro")

        fields.system_op_var.set("呼び出し")
        fields.sync_system()
        self.assertFalse(fields.control_target_check.winfo_manager())
        self.assertEqual(fields.call_target_label.cget("text"), "呼び出し先")
        self.assertEqual(str(fields.call_target_combo.cget("state")), "readonly")
        self.assertEqual(fields.call_target_var.get(), "f5: Macro")
        self.assertTrue(fields.control_target_var.get())

        fields.system_op_var.set("戻す")
        fields.sync_system()
        self.assertEqual(fields.call_target_var.get(), "f5: Macro")
        self.assertEqual(str(fields.call_target_combo.cget("state")), "readonly")

        unassigned = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "back"},
            call_candidates=[("f5", "Macro")],
        )
        self.assertFalse(unassigned.control_fields.control_target_var.get())

    def test_call_note_about_interval_is_shown_only_for_call(self) -> None:
        dialog = self.make_dialog(call_candidates=[("f6", "")])
        dialog.type_var.set("system")
        fields = dialog.control_fields
        fields.system_op_var.set("呼び出し")
        fields.sync_system()
        self.assertTrue(fields.call_note_label.winfo_manager())
        self.assertIn("間隔(ms)", fields.call_note_label.cget("text"))
        fields.system_op_var.set("待機")
        fields.sync_system()
        self.assertFalse(fields.call_note_label.winfo_manager())
        self.assertFalse(fields.call_all_check.winfo_manager())

    def test_call_all_checkbox_loads_and_is_saved_only_when_enabled(self) -> None:
        dialog = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "f5", "all": True, "step": True},
            call_candidates=[("f5", "Macro")],
        )
        fields = dialog.control_fields
        self.assertTrue(fields.call_all_var.get())
        fields.call_all_var.set(False)
        fields.call_target_var.set("f5: Macro")
        dialog.type_var.set("system")
        dialog.on_ok()
        self.assertNotIn("all", self.app._dialog_result)
        self.assertNotIn("step", self.app._dialog_result)

        enabled = self.make_dialog(call_candidates=[("f5", "Macro")])
        enabled.type_var.set("system")
        enabled.control_fields.system_op_var.set("呼び出し")
        enabled.control_fields.call_target_var.set("f5: Macro")
        enabled.control_fields.call_all_var.set(True)
        enabled.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "call", "target": "f5", "all": True, "label": "",
        })

    def test_call_all_checkbox_ignores_legacy_step_only_value(self) -> None:
        dialog = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "call", "target": "f5", "step": True},
            call_candidates=[("f5", "Macro")],
        )
        self.assertFalse(dialog.control_fields.call_all_var.get())
        dialog.type_var.set("system")
        dialog.on_ok()
        self.assertNotIn("all", self.app._dialog_result)
        self.assertNotIn("step", self.app._dialog_result)

    def test_system_operation_order_remains_unchanged_around_call(self) -> None:
        values = list(self.make_dialog().control_fields.system_op_combo.cget("values"))
        self.assertEqual(values, ["ループ", "待機", "停止", "呼び出し", "戻す", "先頭へ"])
        self.assertNotIn("増やす", values)
        self.assertLess(values.index("停止"), values.index("呼び出し"))
        self.assertLess(values.index("呼び出し"), values.index("戻す"))

    def test_file_line_mappings_and_config_relative_path(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        fields = dialog.counter_fields
        fields.operation_var.set("ファイルの行")
        fields.file_path_var.set("C:/config/lines.txt")
        fields.counter_var.set("beta")
        fields.encoding_var.set("Shift_JIS")
        fields.out_of_range_var.set("折り返し")
        dialog.action_label_var.set("line")
        with patch.object(self.app.config_service, "to_config_relative_or_absolute", return_value="lines.txt") as convert:
            dialog.on_ok()
        convert.assert_called_once_with("C:/config/lines.txt", self.app.config_root)
        self.assertEqual(self.app._dialog_result, {
            "type": "file_line", "path": "lines.txt", "counter": "beta",
            "encoding": "shift_jis", "out_of_range": "wrap", "label": "line",
        })

    def test_file_line_default_encoding_and_range_policy(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("counter_group")
        fields = dialog.counter_fields
        fields.operation_var.set("ファイルの行")
        fields.file_path_var.set("lines.txt")
        fields.counter_var.set("line_number")
        with patch.object(self.app.config_service, "to_config_relative_or_absolute", return_value="lines.txt"):
            dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "file_line", "path": "lines.txt", "counter": "line_number",
            "encoding": "utf-8", "out_of_range": "error", "label": "",
        })

    def test_file_line_empty_policy_loads_display_name_and_preserves_value(self) -> None:
        initial = {
            "type": "file_line", "path": "lines.txt", "counter": "beta",
            "encoding": "utf-8", "out_of_range": "empty", "label": "line",
        }
        dialog = self.make_dialog(mode="edit", initial=initial)
        self.assertEqual(dialog.counter_fields.out_of_range_var.get(), "何も送らない")
        with patch.object(self.app.config_service, "to_config_relative_or_absolute", return_value="lines.txt"):
            dialog.on_ok()
        self.assertEqual(self.app._dialog_result, initial)

    def test_file_browse_uses_parent_dialog(self) -> None:
        dialog = self.make_dialog()
        with patch.object(filedialog, "askopenfilename", return_value="picked.txt") as browse:
            dialog.counter_fields.browse_file()
        browse.assert_called_once_with(parent=dialog)
        self.assertEqual(dialog.counter_fields.file_path_var.get(), "picked.txt")

    def test_validation_errors_keep_dialog_open(self) -> None:
        cases = (
            ("system", "ループ", "0", "", ""),
            ("system", "ループ", "invalid", "", ""),
            ("system", "待機", "1.5", "", ""),
            ("counter_group", "増やす", "", "", ""),
            ("counter_group", "ファイルの行", "", "", "named"),
            ("counter_group", "ファイルの行", "", "lines.txt", ""),
        )
        for kind, operation, value, path, counter in cases:
            dialog = self.make_dialog()
            dialog.type_var.set(kind)
            if kind == "system":
                dialog.control_fields.system_op_var.set(operation)
                if operation == "ループ":
                    dialog.control_fields.loop_count_var.set(value)
                elif operation == "待機":
                    dialog.control_fields.wait_ms_var.set(value)
            elif kind == "counter_group":
                dialog.counter_fields.operation_var.set(operation)
                dialog.counter_fields.file_path_var.set(path)
                dialog.counter_fields.counter_var.set(counter)
            dialog.on_ok()
            self.assertTrue(dialog.winfo_exists())
        self.assertEqual(self.showerror.call_count, len(cases))

    def test_add_only_append_checkbox_defaults_on(self) -> None:
        add_dialog = self.make_dialog("add")
        self.assertTrue(add_dialog.append_to_end_var.get())
        self.assertTrue(add_dialog.append_to_end)
        add_dialog.append_to_end_var.set(False)
        add_dialog.type_var.set("system")
        add_dialog.control_fields.system_op_var.set("戻す")
        add_dialog.on_ok()
        self.assertFalse(add_dialog.append_to_end)
        edit_dialog = self.make_dialog("edit", {"type": "text", "value": "hello"})
        self.assertFalse(hasattr(edit_dialog, "append_to_end_var"))

    def test_append_choice_applies_to_existing_action_types(self) -> None:
        dialog = self.make_dialog("add")
        dialog.type_var.set("text")
        dialog.value_var.set("hello")
        dialog.append_to_end_var.set(False)
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "text", "value": "hello", "label": "",
        })
        self.assertFalse(dialog.append_to_end)

    def test_edit_excludes_loop_and_loop_edit_is_fixed(self) -> None:
        edit = self.make_dialog("edit", {"type": "system", "op": "wait", "ms": 20})
        self.assertNotIn("ループ", edit.control_fields.system_op_combo.cget("values"))
        loop = self.make_dialog("edit_loop", {
            "type": "system", "op": "loop_start", "count": 3, "infinite": False, "label": "L",
        })
        self.assertEqual(str(loop.type_combo.cget("state")), "disabled")
        self.assertEqual(str(loop.control_fields.system_op_combo.cget("state")), "disabled")
        loop.control_fields.loop_count_var.set("5")
        loop.control_fields.system_op_var.set("戻す")
        loop.on_ok()
        self.assertEqual(self.app._dialog_result, {
            "type": "system", "op": "loop_start", "count": 5, "infinite": False, "label": "L",
        })

    def test_counter_amount_and_start_visibility_follow_operation(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        fields = dialog.counter_fields
        self.app.update()
        self.assertEqual(fields.amount_var.get(), "1")
        self.assertEqual(fields.start_var.get(), "0")
        for operation in fields.operation_combo.cget("values"):
            with self.subTest(operation=operation):
                fields.operation_var.set(operation)
                fields.sync_operation()
                self.app.update()
                visible = operation == "増やす"
                for widget in (fields.amount_label, fields.amount_entry, fields.start_label, fields.start_entry):
                    self.assertEqual(bool(widget.winfo_ismapped()), visible)

    def test_counter_name_changes_reload_start_for_selection_and_typing(self) -> None:
        starts = {"alpha": 8, "beta": -3}
        dialog = self.make_dialog(
            mode="edit", initial={"type": "system", "op": "counter_inc", "counter": "alpha"},
            counter_starts=starts,
        )
        fields = dialog.counter_fields
        self.assertEqual(fields.start_var.get(), "8")
        fields.start_var.set("99")
        fields.counter_combo.current(1)
        self.assertEqual(fields.start_var.get(), "-3")
        fields.counter_combo.delete(0, "end")
        self.assertEqual(fields.start_var.get(), "0")
        fields.counter_combo.insert(0, "alpha")
        self.assertEqual(fields.start_var.get(), "8")
        fields.counter_var.set("unknown")
        self.assertEqual(fields.start_var.get(), "0")
        self.assertEqual(starts, {"alpha": 8, "beta": -3})

    def test_counter_load_keeps_invalid_amount_and_rejects_ok(self) -> None:
        dialog = self.make_dialog(mode="edit", initial={
            "type": "system", "op": "counter_inc", "counter": "alpha", "amount": "broken",
        })
        fields = dialog.counter_fields
        self.assertEqual(fields.amount_var.get(), "broken")
        dialog.on_ok()
        self.assertTrue(dialog.winfo_exists())
        self.assertIsNone(self.app._dialog_result)
        self.assertIsNone(fields.counter_start_result)
        self.assertEqual(self.showerror.call_args.args[1], "増やす量は整数で入力してください。")

    def test_counter_invalid_start_rejects_ok(self) -> None:
        dialog = self.make_dialog(mode="edit", initial={
            "type": "system", "op": "counter_inc", "counter": "alpha", "amount": -2,
        })
        fields = dialog.counter_fields
        self.assertEqual(fields.amount_var.get(), "-2")
        fields.start_var.set("1.5")
        dialog.on_ok()
        self.assertTrue(dialog.winfo_exists())
        self.assertIsNone(self.app._dialog_result)
        self.assertIsNone(fields.counter_start_result)
        self.assertEqual(self.showerror.call_args.args[1], "開始値は整数で入力してください。")

    def test_counter_zero_and_negative_values_return_amount_and_separate_start(self) -> None:
        for amount, start in ((0, -4), (-2, 0)):
            with self.subTest(amount=amount, start=start):
                dialog = self.make_dialog(counter_starts={"alpha": 7})
                dialog.type_var.set("counter_group")
                fields = dialog.counter_fields
                fields.counter_var.set("alpha")
                fields.start_var.set("99")
                fields.counter_var.set(" beta ")
                fields.amount_var.set(f" {amount} ")
                fields.start_var.set(f" {start} ")
                dialog.action_label_var.set("counter")
                dialog.on_ok()
                self.assertEqual(self.app._dialog_result, {
                    "type": "system", "op": "counter_inc", "counter": "beta",
                    "amount": amount, "label": "counter",
                })
                self.assertEqual(fields.counter_start_result, ("beta", start))
                self.assertEqual(self.app._dialog_counter_start, ("beta", start))

    def test_other_action_types_and_cancel_do_not_return_counter_start(self) -> None:
        for action_type, operation in (("counter_group", "リセット"), ("text", None)):
            with self.subTest(action_type=action_type):
                dialog = self.make_dialog()
                fields = dialog.counter_fields
                fields.counter_var.set("alpha")
                fields.start_var.set("15")
                fields.build_result("")
                self.assertEqual(fields.counter_start_result, ("alpha", 15))
                dialog.type_var.set(action_type)
                if operation:
                    fields.operation_var.set(operation)
                dialog.value_var.set("text")
                dialog.on_ok()
                self.assertIsNone(fields.counter_start_result)
                self.assertIsNone(self.app._dialog_counter_start)
        self.app._dialog_counter_start = ("old", 99)
        cancelled = self.make_dialog()
        cancelled.counter_fields.start_var.set("42")
        cancelled.destroy()
        self.assertIsNone(self.app._dialog_counter_start)

    def test_file_line_and_counter_text_choices_validate_and_build_results(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("counter_group")
        fields = dialog.counter_fields
        self.assertTrue(fields.counter_combo.winfo_manager())
        self.assertIs(dialog._initial_focus_widget(), dialog.type_combo)
        dialog.on_ok()
        self.assertTrue(dialog.winfo_exists())
        self.assertEqual(self.showerror.call_args.args[1], "カウンター名を入力してください。")
        fields.operation_var.set("値を入力")
        fields.counter_var.set(" beta ")
        dialog.action_label_var.set("value")
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, {"type": "counter_text", "counter": "beta", "label": "value"})
        self.assertIsNone(self.app._dialog_counter_start)

    def test_counter_type_and_system_operation_candidates_by_mode(self) -> None:
        add = self.make_dialog(mode="add")
        edit = self.make_dialog(mode="edit")
        remap = self.make_dialog(mode=None)
        for dialog in (add, edit):
            type_values = list(dialog.type_combo.cget("values"))
            expected = [dialog._type_labels[code] for code in (
                "hotkey", "text", "mouse_click", "mouse_scroll", "key_hold", "system", "counter_group",
            )]
            self.assertEqual(type_values, expected)
            control_values = list(dialog.control_fields.system_op_combo.cget("values"))
            self.assertEqual(control_values, [
                "ループ", "待機", "停止", "呼び出し", "戻す", "先頭へ",
            ] if dialog.mode == "add" else ["待機", "停止", "呼び出し", "戻す", "先頭へ"])
        self.assertEqual(list(remap.type_combo.cget("values")), [
            remap._type_labels[code] for code in ("hotkey", "text", "mouse_click", "mouse_scroll", "key_hold")
        ])

    def test_counter_operations_keep_existing_saved_dict_shapes(self) -> None:
        cases = (
            ("増やす", {"type": "system", "op": "counter_inc", "counter": "alpha", "amount": 3, "label": "L"}, ("alpha", 6)),
            ("リセット", {"type": "system", "op": "counter_reset", "counter": "alpha", "label": "L"}, None),
            ("値を入力", {"type": "counter_text", "counter": "alpha", "label": "L"}, None),
            ("ファイルの行", {"type": "file_line", "path": "rows.txt", "counter": "alpha", "encoding": "shift_jis", "out_of_range": "wrap", "label": "L"}, None),
        )
        for operation, expected, start_result in cases:
            with self.subTest(operation=operation):
                dialog = self.make_dialog(counter_starts={"alpha": 6})
                dialog.type_var.set("counter_group")
                fields = dialog.counter_fields
                fields.operation_var.set(operation)
                fields.counter_var.set("alpha")
                if operation == "増やす":
                    fields.amount_var.set("3")
                    fields.start_var.set("6")
                elif operation == "ファイルの行":
                    fields.file_path_var.set("rows.txt")
                    fields.encoding_var.set("Shift_JIS")
                    fields.out_of_range_var.set("折り返し")
                dialog.action_label_var.set("L")
                if operation == "ファイルの行":
                    with patch.object(self.app.config_service, "to_config_relative_or_absolute", return_value="rows.txt"):
                        dialog.on_ok()
                else:
                    dialog.on_ok()
                self.assertEqual(self.app._dialog_result, expected)
                self.assertEqual(fields.counter_start_result, start_result)

    def test_existing_counter_rows_restore_shared_fields_and_operation(self) -> None:
        cases = (
            ({"type": "system", "op": "counter_inc", "counter": "alpha", "amount": 4}, "増やす", "alpha", "4"),
            ({"type": "system", "op": "counter_reset", "counter": "beta"}, "リセット", "beta", "1"),
            ({"type": "counter_text", "counter": "alpha"}, "値を入力", "alpha", "1"),
            ({"type": "file_line", "path": "rows.txt", "counter": "beta", "encoding": "shift_jis", "out_of_range": "wrap"}, "ファイルの行", "beta", "1"),
        )
        for mode in ("edit", None):
            for initial, operation, counter, amount in cases:
                with self.subTest(mode=mode, initial=initial):
                    dialog = self.make_dialog(mode=mode, initial=initial)
                    self.assertEqual(dialog.type_var.get(), dialog._type_labels["counter_group"])
                    fields = dialog.counter_fields
                    self.assertEqual(fields.operation_var.get(), operation)
                    self.assertEqual(fields.counter_var.get(), counter)
                    self.assertEqual(fields.amount_var.get(), amount)
                    if initial["type"] == "file_line":
                        self.assertEqual(fields.file_path_var.get(), "rows.txt")
                        self.assertEqual(fields.encoding_var.get(), "Shift_JIS")
                        self.assertEqual(fields.out_of_range_var.get(), "折り返し")

    def test_unknown_counter_saved_types_are_preserved_verbatim(self) -> None:
        for saved_type in ("counter", "counter_group"):
            with self.subTest(saved_type=saved_type):
                original = {"type": saved_type, "op": "legacy", "counter": "alpha", "extra": 4}
                dialog = self.make_dialog(mode="edit", initial=original)
                dialog.on_ok()
                self.assertEqual(self.app._dialog_result, original)

    def test_operation_round_trips_preserve_values_and_counter_start_behavior(self) -> None:
        dialog = self.make_dialog(counter_starts={"alpha": 8, "beta": -3})
        fields = dialog.counter_fields
        dialog.type_var.set("counter_group")
        fields.counter_var.set("alpha")
        fields.start_var.set("12")
        fields.amount_var.set("7")
        fields.file_path_var.set("kept.txt")
        fields.encoding_var.set("Shift_JIS")
        fields.out_of_range_var.set("折り返し")
        fields.operation_var.set("ファイルの行")
        fields.sync_operation()
        self.assertEqual(fields.counter_var.get(), "alpha")
        self.assertEqual(fields.start_var.get(), "12")
        self.assertEqual(fields.file_path_var.get(), "kept.txt")
        self.assertEqual(fields.encoding_var.get(), "Shift_JIS")
        self.assertEqual(fields.out_of_range_var.get(), "折り返し")
        fields.operation_var.set("増やす")
        fields.sync_operation()
        self.assertEqual(fields.amount_var.get(), "7")
        self.assertEqual(fields.start_var.get(), "12")
        fields.operation_var.set("リセット")
        fields.sync_operation()
        fields.operation_var.set("増やす")
        fields.sync_operation()
        self.assertEqual(fields.start_var.get(), "12")
        fields.counter_var.set("beta")
        self.assertEqual(fields.start_var.get(), "-3")
        fields.start_var.set("23")
        fields.counter_var.set("beta")
        self.assertEqual(fields.start_var.get(), "23")
        fields.operation_var.set("ファイルの行")
        fields.sync_operation()
        fields.file_path_var.set("rows.txt")
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        dialog.type_var.set("hotkey")
        dialog._sync_capture_ui()
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        self.assertEqual(fields.operation_var.get(), "ファイルの行")
        self.assertEqual(fields.file_path_var.get(), "rows.txt")
        self.assertEqual(fields.amount_var.get(), "7")
        self.assertEqual(fields.encoding_var.get(), "Shift_JIS")
        self.assertEqual(fields.out_of_range_var.get(), "折り返し")
        for operation in ("リセット", "値を入力", "ファイルの行"):
            with self.subTest(operation=operation):
                fields.operation_var.set(operation)
                fields.sync_operation()
                self.assertEqual(fields.counter_var.get(), "beta")
                fields.counter_var.set("alpha")
                self.assertEqual(fields.start_var.get(), "8")
                fields.start_var.set("31")
                fields.counter_var.set("beta")
                self.assertEqual(fields.start_var.get(), "-3")
                fields.start_var.set("23")
                fields.operation_var.set("増やす")
                fields.sync_operation()
                self.assertEqual(fields.start_var.get(), "23")
                self.assertEqual(fields.amount_var.get(), "7")
                self.assertEqual(fields.file_path_var.get(), "rows.txt")
                self.assertEqual(fields.encoding_var.get(), "Shift_JIS")
                self.assertEqual(fields.out_of_range_var.get(), "折り返し")

    def test_switching_to_counter_and_back_preserves_control_operation(self) -> None:
        original = {"type": "system", "op": "call", "target": "f5", "label": "invoke"}
        dialog = self.make_dialog(mode="edit", initial=original, call_candidates=[("f5", "Macro")])
        self.assertEqual(dialog.control_fields.system_op_var.get(), "呼び出し")
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        self.assertEqual(dialog.control_fields.system_op_var.get(), "呼び出し")
        dialog.on_ok()
        self.assertEqual(self.app._dialog_result, original)

    def test_control_operation_defaults_and_unknown_operation_fallback(self) -> None:
        add = self.make_dialog(mode="add")
        self.assertEqual(add.control_fields.system_op_var.get(), "ループ")
        edit = self.make_dialog(mode="edit")
        self.assertEqual(edit.control_fields.system_op_var.get(), "待機")
        unknown = self.make_dialog(mode="edit", initial={"type": "system", "op": "future_op"})
        self.assertEqual(unknown.control_fields.system_op_var.get(), "待機")
        unknown.on_ok()
        self.assertEqual(self.app._dialog_result["op"], "wait")

    def test_operation_and_type_switches_move_focus_out_of_hidden_fields(self) -> None:
        dialog = self.make_dialog()
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        fields = dialog.counter_fields
        fields.operation_var.set("増やす")
        fields.sync_operation()
        self.app.update()
        fields.start_entry.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), fields.start_entry)
        fields.operation_var.set("ファイルの行")
        fields.sync_operation()
        self.assertIs(self.app.focus_get(), fields.operation_combo)
        fields.file_path_entry.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), fields.file_path_entry)
        with patch.object(fields.frame, "focus_get", return_value=None):
            fields.operation_var.set("増やす")
            fields.sync_operation()
        self.app.update()
        self.assertIs(fields.frame.focus_lastfor(), fields.operation_combo)
        fields.amount_entry.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), fields.amount_entry)
        fields.operation_var.set("増やす")
        fields.sync_operation()
        self.assertIs(self.app.focus_get(), fields.amount_entry)
        fields.counter_combo.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), fields.counter_combo)
        dialog.type_var.set("text")
        dialog._sync_capture_ui()
        self.assertIs(self.app.focus_get(), dialog.type_combo)
        dialog.type_var.set("system")
        dialog._sync_capture_ui()
        dialog.control_fields.system_op_var.set("待機")
        dialog.control_fields.sync_system()
        self.app.update()
        dialog.control_fields.wait_entry.focus_set()
        self.app.update()
        self.assertIs(self.app.focus_get(), dialog.control_fields.wait_entry)
        dialog.type_var.set("counter_group")
        dialog._sync_capture_ui()
        self.assertIs(self.app.focus_get(), dialog.type_combo)


if __name__ == "__main__":
    unittest.main()
