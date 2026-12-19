from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from keyseq.presentation import message_box as messagebox
from typing import TYPE_CHECKING, Callable, Mapping

from keyseq.domain.config import DEFAULT_DRAG_SPEED_PX_PER_SEC
from keyseq.domain.key_hold import is_modifier_key, parse_key_hold
from keyseq.domain.mouse_scroll import parse_mouse_scroll
from keyseq.infrastructure.os_backend import get_backend
from keyseq.presentation.capture_field_clipboard import block_clipboard_events, unblock_clipboard_events
from keyseq.presentation.controllers.button_width import apply_combobox_width, apply_fixed_button_width
from keyseq.presentation.dialogs.escape_close import bind_escape_close
from keyseq.presentation.dialogs.action_control_fields import ActionControlFields
from keyseq.presentation.dialogs.action_counter_fields import ActionCounterFields, is_counter_action
from keyseq.presentation.dialogs.grid_visibility import show_in_grid
from keyseq.presentation.dialogs.action_key_hold_fields import ActionKeyHoldFields
from keyseq.presentation.dialogs.action_mouse_scroll_fields import ActionMouseScrollFields
from keyseq.presentation.dialogs.coordinate_capture_hint import coordinate_capture_hint
from keyseq.presentation.fixed_hint import FixedHint
from keyseq.presentation.dialogs.preset_manager import PresetManagerDialog
from keyseq.presentation.modal import grab_modal
from keyseq.presentation import modal
from keyseq.presentation.help.help_button import add_help_button
from keyseq.presentation.help.help_targets import SEQUENCE
from keyseq.presentation.key_capture_ime import begin_key_capture, end_key_capture
from keyseq.presentation.tk_keys import is_unresolved_capture_key, normalize_tk_key_event, resolve_modified_char_key_name
from keyseq.shared.i18n import tr

if TYPE_CHECKING:
    from keyseq.presentation.app import App

SAVED_ACTION_TYPES = ("hotkey", "text", "mouse_click", "mouse_scroll", "key_hold", "system")


class ActionDialog(tk.Toplevel):
    def __init__(self, parent: App, title: str, initial: dict | None = None, *, mode: str | None = None,
                 counter_names: list[str] | None = None, config_root: str = "",
                 counter_starts: Mapping[str, int] | None = None,
                 call_candidates: list[tuple[str, str]] | None = None,
                 call_check: Callable[[str], str | None] | None = None,
                 control_target_check: Callable[[str], str | None] | None = None):
        super().__init__(parent)
        self.parent = parent
        self.parent._dialog_counter_start = None
        self.mode = mode
        self._initial_action = dict(initial or {})
        self._unknown_type: str | None = None
        self._initial_value_text = ""
        self._initial_label_text = ""
        self.append_to_end = True
        self.title(title)
        self.resizable(False, False)

        # ダイアログ中のキー操作がフックで実行されないように一時停止
        self.parent.hook.suspend_hook_for_dialog(self)

        # hotkey 記録用
        self._recording = False
        self._mods_down = set()   # 記録中に押されている修飾キー
        self._last_nonmod = None  # 直近の非修飾キー

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)
        # 4列に拡張（値＋ラベルを同じ行に置くため）
        frm.grid_columnconfigure(1, weight=1)
        frm.grid_columnconfigure(3, weight=1)

        ttk.Label(frm, text=tr("action_dialog.type.label")).grid(row=0, column=0, sticky="w")
        self._type_labels = {
            code: tr(f"action.type.{code}")
            for code in (*SAVED_ACTION_TYPES, "counter_group")
        }
        self._type_codes = {label: code for code, label in self._type_labels.items()}
        type_codes = ["hotkey", "text", "mouse_click", "mouse_scroll", "key_hold"] + ([] if mode is None else ["system", "counter_group"])
        self.type_var = tk.StringVar(value=self._type_labels["hotkey"])
        self.type_combo = ttk.Combobox(frm, textvariable=self.type_var, values=[self._type_labels[code] for code in type_codes], state="readonly", width=18)
        apply_combobox_width(self.type_combo, [self._type_labels[code] for code in type_codes], minimum=18)
        self.type_combo.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.type_combo.bind("<<ComboboxSelected>>", self._on_type_selected)

        self.value_label = ttk.Label(frm, text=tr("action_dialog.value.label"))
        self.value_label.grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.value_var = tk.StringVar(value="")
        self.value_entry = ttk.Entry(frm, textvariable=self.value_var, width=42)
        self.value_entry.grid(row=1, column=1, columnspan=3, sticky="we", padx=(8, 0), pady=(10, 0))

        # hotkey のときだけ「記録」UIを出す
        self.capture_btn = ttk.Button(frm, text=tr("hook_button.capture_idle"), command=self._toggle_recording)
        apply_fixed_button_width(self.capture_btn, [tr("hook_button.capture_idle"), tr("action_dialog.capture.stop")])
        self.capture_btn.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(8, 0))
        # ヒントはボタンの右側に置く（行を空けてラベル欄を下へ移すため）
        self.capture_hint = ttk.Label(frm, text=tr("action_dialog.capture.hint"))
        self.capture_hint.grid(row=2, column=2, columnspan=2, sticky="w", padx=(12, 0), pady=(8, 0))

        # シーケンス用ラベル（任意）：キー入力で記録ボタンの1行下へ移動
        ttk.Label(frm, text=tr("action_dialog.label.label")).grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.action_label_var = tk.StringVar(value="")
        self.action_label_entry = ttk.Entry(frm, textvariable=self.action_label_var, width=42)
        self.action_label_entry.grid(row=3, column=1, columnspan=3, sticky="we", padx=(8, 0), pady=(6, 0))
        
        # OSショートカット用プリセット（JSONから生成 / hotkeyのときのみ有効）
        self.presets_frame = ttk.LabelFrame(frm, text=tr("action_dialog.presets.title"), padding=8)
        self.presets_frame.grid(row=5, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.presets_frame.grid_columnconfigure(0, weight=1)
        self.presets_frame.grid_columnconfigure(1, weight=1)
        self.presets_frame.grid_columnconfigure(2, weight=1)
        self.presets_frame.grid_columnconfigure(3, weight=1)

        self.preset_buttons = []
        self._rebuild_preset_buttons()

        btns = ttk.Frame(frm)
        btns.grid(row=9, column=0, columnspan=4, sticky="ew", pady=(14, 0))
        self.preset_edit_btn = ttk.Button(btns, text=tr("menu.settings.preset_edit"), command=self._open_preset_manager)
        self.help_button = add_help_button(
            btns, self, SEQUENCE, before_open=self._stop_recording
        )
        self.preset_edit_btn.pack(side="left", before=self.help_button)
        ttk.Button(btns, text=tr("common.ok"), command=self.on_ok).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text=tr("common.cancel"), command=self.destroy).pack(side="left", padx=(0, 8))

        # mouse_click 用UI（座標/ボタン/回数）
        self.mouse_frame = ttk.LabelFrame(frm, text=tr("action_dialog.mouse.title"), padding=8)
        self.mouse_frame.grid(row=6, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.mouse_frame.grid_columnconfigure(1, weight=1)

        self.mouse_x_label = ttk.Label(self.mouse_frame, text=tr("action_dialog.mouse.axis_x"))
        self.mouse_x_label.grid(row=0, column=0, sticky="w")
        self.mouse_x_var = tk.StringVar(value="")
        ttk.Entry(self.mouse_frame, textvariable=self.mouse_x_var, width=10).grid(row=0, column=1, sticky="w", padx=(8, 0))

        self.mouse_y_label = ttk.Label(self.mouse_frame, text=tr("action_dialog.mouse.axis_y"))
        self.mouse_y_label.grid(row=0, column=2, sticky="w", padx=(16, 0))
        self.mouse_y_var = tk.StringVar(value="")
        ttk.Entry(self.mouse_frame, textvariable=self.mouse_y_var, width=10).grid(row=0, column=3, sticky="w", padx=(8, 0))

        ttk.Label(self.mouse_frame, text=tr("action_dialog.button")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self._mouse_button_labels = {
            code: tr(f"action_dialog.key_hold.button.{code}")
            for code in ("left", "right", "middle")
        }
        self._mouse_button_codes = {label: code for code, label in self._mouse_button_labels.items()}
        self.mouse_btn_var = tk.StringVar(value=self._mouse_button_labels["left"])
        self.mouse_btn_combo = ttk.Combobox(self.mouse_frame, textvariable=self.mouse_btn_var, values=list(self._mouse_button_labels.values()), state="readonly", width=10)
        apply_combobox_width(self.mouse_btn_combo, list(self._mouse_button_labels.values()), minimum=10)
        self.mouse_btn_combo.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(8, 0))

        ttk.Label(self.mouse_frame, text=tr("action_dialog.count")).grid(row=1, column=2, sticky="w", padx=(16, 0), pady=(8, 0))
        self.mouse_clicks_var = tk.StringVar(value="1")
        self.mouse_clicks_entry = ttk.Entry(self.mouse_frame, textvariable=self.mouse_clicks_var, width=10)
        self.mouse_clicks_entry.grid(row=1, column=3, sticky="w", padx=(8, 0), pady=(8, 0))

        self.mouse_capture_btn = ttk.Button(self.mouse_frame, text=tr("action_dialog.mouse.capture_click_position"), command=lambda: self._capture_mouse_position(self.mouse_x_var, self.mouse_y_var, self.mouse_capture_btn, self.mouse_hint))
        self.mouse_capture_btn.grid(row=2, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.mouse_hint = coordinate_capture_hint(self.mouse_frame)
        self.mouse_hint.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self._build_drag_ui()

        self.key_hold_fields = ActionKeyHoldFields(
            frm,
            capture_mouse_position=self._capture_mouse_position,
        )
        self.key_hold_fields.frame.grid(row=8, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.key_hold_fields.frame.grid_remove()

        self.mouse_scroll_fields = ActionMouseScrollFields(
            frm, capture_mouse_position=self._capture_mouse_position,
        )
        self.mouse_scroll_fields.frame.grid(row=7, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.mouse_scroll_fields.frame.grid_remove()

        self.control_fields = ActionControlFields(
            frm, mode=mode,
            call_candidates=call_candidates, call_check=call_check,
            control_target_check=control_target_check,
        )
        self.counter_fields = ActionCounterFields(
            frm, counter_names=counter_names or [], config_root=config_root,
            config_service=parent.config_service, counter_starts=counter_starts,
        )
        self.control_fields.system_frame.grid(row=4, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.counter_fields.frame.grid(row=4, column=0, columnspan=4, sticky="we", pady=(10, 0))
        self.control_fields.system_frame.grid_remove()
        self.counter_fields.frame.grid_remove()
        if mode == "add":
            self.append_to_end_var = tk.BooleanVar(value=True)
            self.append_to_end_check = ttk.Checkbutton(
                frm, text=tr("action_dialog.append_to_end"), variable=self.append_to_end_var,
            )
            self.append_to_end_check.grid(row=0, column=3, sticky="e")

        if mode == "edit_loop":
            self.type_var.set(self._type_labels["system"])
            self.type_combo.configure(state="disabled")
            self.control_fields.system_op_var.set(tr("action_dialog.system.op.loop_start"))
            self.control_fields.system_op_combo.configure(state="disabled")

        if initial:
            initial_type = "system" if mode == "edit_loop" else (initial.get("type") or "hotkey")
            if mode != "edit_loop" and is_counter_action(initial):
                initial_type = "counter_group"
            elif initial_type not in SAVED_ACTION_TYPES:
                # Recognize storage types separately from the UI choices.
                self._unknown_type = initial_type
            self.type_var.set(initial_type if self._unknown_type is not None else self._type_labels[initial_type])
            self.value_var.set(initial.get("value") or "")
            self.action_label_var.set(initial.get("label") or "")
            self._initial_value_text = self.value_var.get()
            self._initial_label_text = self.action_label_var.get()
            self.control_fields.load(initial)
            self.counter_fields.load(initial)
            # mouse_click の初期値
            if (initial.get("type") or "").strip().lower() == "mouse_click":
                if "x" in initial: self.mouse_x_var.set(str(initial.get("x")))
                if "y" in initial: self.mouse_y_var.set(str(initial.get("y")))
                if "button" in initial:
                    button = str(initial["button"])
                    self.mouse_btn_var.set(self._mouse_button_labels.get(button, button))
                if "clicks" in initial: self.mouse_clicks_var.set(str(initial.get("clicks")))
                if bool(initial.get("drag")):
                    self.mouse_drag_var.set(True)
                    self.mouse_to_x_var.set(str(initial.get("to_x", "")))
                    self.mouse_to_y_var.set(str(initial.get("to_y", "")))
                    self.mouse_drag_speed_var.set(str(initial.get("drag_speed", DEFAULT_DRAG_SPEED_PX_PER_SEC)))
            if (initial.get("type") or "").strip().lower() == "key_hold":
                self.key_hold_fields.load(initial)
            if (initial.get("type") or "").strip().lower() == "mouse_scroll":
                self.mouse_scroll_fields.load(initial)

        self._mouse_capture_active = False
        self._sync_capture_ui()
        bind_escape_close(self, is_busy=lambda: self._recording or self.key_hold_fields.recording, stop=self._stop_recording)
        grab_modal(self, parent, focus=self._initial_focus_widget())

    def _action_type(self) -> str:
        value = self.type_var.get()
        if value == self._unknown_type:
            return value
        return self._type_codes.get(value, value)

    def _on_type_selected(self, _event) -> None:
        self._unknown_type = None
        self._sync_capture_ui()

    def on_ok(self):
        self.counter_fields.counter_start_result = None
        t = self._action_type()
        v = self.value_var.get()
        label = (self.action_label_var.get() or "").strip()
        if self._unknown_type is None and t in ("system", "counter_group"):
            result = (self.counter_fields.build_result(label) if t == "counter_group"
                      else self.control_fields.build_result(t, label))
            if result is None: return
            self.parent._dialog_result = result
            self.parent._dialog_counter_start = self.counter_fields.counter_start_result
            if self.mode == "add": self.append_to_end = bool(self.append_to_end_var.get())
            self.destroy()
            return
        if t not in ("hotkey", "text", "mouse_click", "mouse_scroll", "key_hold"):
            if t == self._initial_action.get("type"):
                result = dict(self._initial_action)
                if self.value_var.get() != self._initial_value_text and ("value" in result or v):
                    result["value"] = v
                if self.action_label_var.get() != self._initial_label_text and ("label" in result or label):
                    result["label"] = label
                self.parent._dialog_result = result
                if self.mode == "add": self.append_to_end = bool(self.append_to_end_var.get())
                self.destroy()
                return
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.invalid_type"))
            return
        if t in ("hotkey", "text"):
            if not v:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.value_required"))
                return
            if t == "hotkey":
                for key in v.split("+"):
                    if not self.parent.input_gateway.accepts_key_name(key):
                        messagebox.showerror(
                            tr("action_dialog.error.input_title"),
                            tr("capture.error.unknown_key", key=key, error=ValueError(key)),
                        )
                        return
                err_msg, normalized = self.parent.validate_hotkey(v)
                if err_msg:
                    messagebox.showerror(tr("action_dialog.error.input_title"), err_msg)
                    return
                v = normalized
            self.parent._dialog_result = {"type": t, "value": v, "label": label}
        elif t == "mouse_click":
            # mouse_click
            sx = self.mouse_x_var.get().strip()
            sy = self.mouse_y_var.get().strip()
            if not sx or not sy:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.mouse_coordinates_required"))
                return
            try:
                x = int(sx); y = int(sy)
            except Exception:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.mouse_coordinates_integer"))
                return
            button_label = self.mouse_btn_var.get() or "left"
            btn = self._mouse_button_codes.get(button_label, button_label).strip().lower()
            clicks_s = (self.mouse_clicks_var.get() or "1").strip()
            try:
                clicks = int(clicks_s)
            except Exception:
                clicks = 1
            if clicks < 1:
                clicks = 1
            if btn not in ("left", "right", "middle"):
                btn = "left"
            action = {"type": "mouse_click", "x": x, "y": y, "button": btn, "clicks": clicks, "label": label}
            if self.mouse_drag_var.get():
                drag_fields = self._get_drag_fields()
                if drag_fields is None:
                    return
                action.update(drag_fields)
            self.parent._dialog_result = action
        elif t == "mouse_scroll":
            fields = self.mouse_scroll_fields
            if not fields.unit_var.get():
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.scroll_unit_required"))
                return
            if fields.coordinates_var.get() and (not fields.x_var.get().strip() or not fields.y_var.get().strip()):
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.coordinates_both_required"))
                return
            parsed = parse_mouse_scroll(fields.build_action(label))
            if isinstance(parsed, str):
                messagebox.showerror(tr("action_dialog.error.input_title"), parsed)
                return
            action = {
                "type": "mouse_scroll", "direction": parsed.direction,
                "unit": parsed.unit, "amount": parsed.amount, "label": label,
            }
            if parsed.position is not None:
                action["x"], action["y"] = parsed.position
            self.parent._dialog_result = action
        else:
            action = self.key_hold_fields.build_action(label)
            if self.key_hold_fields.target_kind() == "mouse_button" and self.key_hold_fields.coordinates_var.get():
                if not action.get("x") or not action.get("y"):
                    messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.coordinates_both_required"))
                    return
            parsed = parse_key_hold(action)
            if isinstance(parsed, str):
                messagebox.showerror(tr("action_dialog.error.input_title"), parsed)
                return
            if parsed.key is not None:
                try:
                    self.parent.input_gateway.validate_key_name(parsed.key)
                except Exception as exc:
                    messagebox.showerror(
                        tr("action_dialog.error.input_title"),
                        tr("action_dialog.error.key_name_invalid", error=exc),
                    )
                    return
                action = {"type": "key_hold", "edge": parsed.edge, "value": parsed.key, "label": label}
                if parsed.edge == "down":
                    action["repeat"] = self.key_hold_fields.repeat_var.get()
            else:
                action = {"type": "key_hold", "edge": parsed.edge, "button": parsed.button, "label": label}
                if parsed.position is not None:
                    action["x"], action["y"] = parsed.position
            self.parent._dialog_result = action
        if self.mode == "add": self.append_to_end = bool(self.append_to_end_var.get())
        self.destroy()

    def _build_drag_ui(self) -> None:
        self.mouse_drag_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.mouse_frame, text=tr("action_dialog.mouse.drag"), variable=self.mouse_drag_var, command=self._sync_drag_ui).grid(row=4, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.mouse_to_x_var = tk.StringVar(value="")
        self.mouse_to_y_var = tk.StringVar(value="")
        self.mouse_drag_speed_var = tk.StringVar(value=str(DEFAULT_DRAG_SPEED_PX_PER_SEC))
        self._drag_widgets: list[ttk.Widget] = []
        for text, variable, row, column in (
            (tr("action_dialog.mouse.release_axis_x"), self.mouse_to_x_var, 5, 0),
            (tr("action_dialog.mouse.release_axis_y"), self.mouse_to_y_var, 5, 2),
            (tr("action_dialog.mouse.drag_speed"), self.mouse_drag_speed_var, 8, 0),
        ):
            label = ttk.Label(self.mouse_frame, text=text)
            label.grid(row=row, column=column, sticky="w", pady=(8, 0))
            entry = ttk.Entry(self.mouse_frame, textvariable=variable, width=10)
            entry.grid(row=row, column=column + 1, sticky="w", padx=(8, 0), pady=(8, 0))
            self._drag_widgets.extend((label, entry))
        self.mouse_to_capture_btn = ttk.Button(self.mouse_frame, text=tr("action_dialog.mouse.capture_release_position"), command=lambda: self._capture_mouse_position(self.mouse_to_x_var, self.mouse_to_y_var, self.mouse_to_capture_btn, self.mouse_to_hint))
        self.mouse_to_capture_btn.grid(row=6, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self.mouse_to_hint = coordinate_capture_hint(self.mouse_frame)
        self.mouse_to_hint.grid(row=7, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self._drag_widgets.extend((self.mouse_to_capture_btn, self.mouse_to_hint))
        self._sync_drag_ui()

    def _sync_drag_ui(self) -> None:
        dragging = self.mouse_drag_var.get()
        for widget in self._drag_widgets:
            if dragging:
                widget.grid()
            else:
                widget.grid_remove()
        self.mouse_x_label.configure(text=tr("action_dialog.mouse.drag_axis_x") if dragging else tr("action_dialog.mouse.axis_x"))
        self.mouse_y_label.configure(text=tr("action_dialog.mouse.drag_axis_y") if dragging else tr("action_dialog.mouse.axis_y"))
        self.mouse_clicks_entry.configure(state="disabled" if dragging else "normal")

    def _get_drag_fields(self) -> dict[str, int | bool] | None:
        sx = self.mouse_to_x_var.get().strip()
        sy = self.mouse_to_y_var.get().strip()
        if not sx or not sy:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.mouse_release_coordinates_required"))
            return None
        try:
            to_x, to_y = int(sx), int(sy)
        except ValueError:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.mouse_release_coordinates_integer"))
            return None
        try:
            speed = int(self.mouse_drag_speed_var.get().strip())
        except ValueError:
            speed = DEFAULT_DRAG_SPEED_PX_PER_SEC
        if speed <= 0:
            speed = DEFAULT_DRAG_SPEED_PX_PER_SEC
        return {"drag": True, "to_x": to_x, "to_y": to_y, "drag_speed": speed, "clicks": 1}

    def _set_mouse_capture_state(self, state: str) -> None:
        self._mouse_capture_active = state == "disabled"
        self.mouse_capture_btn.configure(state=state)
        self.mouse_to_capture_btn.configure(state=state)
        self.key_hold_fields.capture_button.configure(state=state)
        self.mouse_scroll_fields.sync_coordinates(state)

    def _capture_mouse_position(self, x_var: tk.StringVar, y_var: tk.StringVar,
                                button_widget: ttk.Button, hint_widget: FixedHint) -> None:
        """次の1クリックで画面座標を取得して X/Y に反映"""
        # 誤爆を避ける：ボタン連打防止
        if button_widget.instate(["disabled"]):
            return
        self._set_mouse_capture_state("disabled")
        hint_widget.show(tr("action_dialog.mouse.capture_in_progress"))

        def on_capture(x: float, y: float) -> None:
            # 1回目の押下で確定
            try:
                self.after(0, lambda: x_var.set(str(int(x))))
                self.after(0, lambda: y_var.set(str(int(y))))
                captured_x, captured_y = int(x), int(y)
                self.after(0, lambda: hint_widget.show(
                    tr("action_dialog.mouse.capture_completed", x=captured_x, y=captured_y)
                ))
            finally:
                self.after(0, lambda: self._set_mouse_capture_state("normal"))

        get_backend().mouse.capture_next_click(on_capture)

    def _toggle_recording(self):
        t = self._action_type()
        if t != "hotkey":
            return
        if self._recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _start_recording(self):
        self._recording = True
        begin_key_capture(
            self, self, self._record_nonmod_key, accepts_command=True
        )
        self._mods_down.clear()
        self._last_nonmod = None
        self.capture_btn.configure(text=tr("action_dialog.capture.stop"))
        # 記録モード中は Entry にフォーカスしておく（表示を分かりやすく）
        block_clipboard_events(self.value_entry)
        self.value_entry.focus_set()
        # キーイベントは dialog 全体で拾う（Entry 以外をクリックしても記録できる）
        self.bind("<KeyPress>", self._on_key_press, add="+")
        self.bind("<KeyRelease>", self._on_key_release, add="+")

    def _stop_recording(self):
        fields = getattr(self, "key_hold_fields", None)
        if fields is not None:
            fields.stop_recording()
        if not getattr(self, "_recording", False):
            return
        self._recording = False
        unblock_clipboard_events(self.value_entry)
        end_key_capture(self)
        self.capture_btn.configure(text=tr("hook_button.capture_idle"))
        try:
            self.unbind("<KeyPress>")
            self.unbind("<KeyRelease>")
        except Exception:
            pass

    def _on_key_press(self, event):
        if not self._recording:
            return
        layout = getattr(self.parent, "layout", None)
        key = resolve_modified_char_key_name(
            event, getattr(layout, "resolve_key_name_from_scan_code", None)
        )
        if not key:
            key = normalize_tk_key_event(event)
        if is_unresolved_capture_key(key):
            return "break"
        if is_modifier_key(key):
            self._mods_down.add(key)
            # 修飾キーだけでは確定しない
            self._update_hotkey_preview()
            return "break"

        self._record_nonmod_key(key)
        return "break"

    def _record_nonmod_key(self, key: str) -> None:
        if not self._recording:
            return
        # 非修飾キー：ここで確定（ctrl+tab など）
        self._last_nonmod = key
        self._update_hotkey_preview(finalize=True)
        # 1回の組み合わせを取ったら自動で記録を止める（好みで外せる）
        self._stop_recording()

    def _on_key_release(self, event):
        if not self._recording:
            return
        key = normalize_tk_key_event(event)
        if key in self._mods_down:
            self._mods_down.discard(key)
            self._update_hotkey_preview()
            return "break"

    def _update_hotkey_preview(self, finalize: bool = False):
        # 表示順を固定（keyboard の表記に寄せる）
        order = ["ctrl", "alt", "option", "shift", "windows", "command"]
        mods = [m for m in order if m in self._mods_down]
        parts = mods[:]
        if self._last_nonmod:
            parts.append(self._last_nonmod)
        if not parts:
            return
        self.value_var.set("+".join(parts))
        if finalize:
            self.value_entry.icursor(tk.END)

    def destroy(self):
        # 記録中のバインドを剥がす
        self._stop_recording()
        super().destroy()

    def _sync_capture_ui(self):
        t = self._action_type()
        if hasattr(self, "control_fields"):
            self.control_fields.system_frame.grid() if t == "system" else self.control_fields.system_frame.grid_remove()
            self.counter_fields.frame.grid() if t == "counter_group" and self._unknown_type is None else self.counter_fields.frame.grid_remove()
            if t in ("system", "counter_group"): self.mouse_frame.grid_remove()
            self.control_fields.sync_system()
        hidden_focus = self._focus_is_hidden_for_type(t)
        self._sync_type_visibility(t)
        self._sync_hotkey_controls(t == "hotkey")
        self._sync_mouse_visibility(t)
        self.key_hold_fields.frame.grid() if t == "key_hold" else self.key_hold_fields.frame.grid_remove()
        self.mouse_scroll_fields.frame.grid() if t == "mouse_scroll" else self.mouse_scroll_fields.frame.grid_remove()
        self.mouse_scroll_fields.sync_coordinates("disabled" if self._mouse_capture_active else None)
        if t != "key_hold":
            self.key_hold_fields.stop_recording()
        if hidden_focus:
            self.type_combo.focus_set()

    def _sync_type_visibility(self, action_type: str) -> None:
        show_value = action_type in ("hotkey", "text")
        show_hotkey = action_type == "hotkey"
        show_in_grid(self.value_label, show_value)
        show_in_grid(self.value_entry, show_value)
        show_in_grid(self.capture_btn, show_hotkey)
        show_in_grid(self.capture_hint, show_hotkey)
        show_in_grid(self.presets_frame, show_hotkey)
        if show_hotkey:
            self.preset_edit_btn.pack(side="left", before=self.help_button)
        else:
            self.preset_edit_btn.pack_forget()

    def _sync_hotkey_controls(self, is_hotkey: bool) -> None:
        if not is_hotkey:
            self._stop_recording()
        self.value_entry.configure(state="normal")
        self.capture_btn.configure(state="normal")
        self.capture_hint.configure(text=tr("action_dialog.capture.hint"))
        for button in getattr(self, "preset_buttons", []):
            button.configure(state="normal")
        self.preset_edit_btn.configure(state="normal")

    def _sync_mouse_visibility(self, action_type: str) -> None:
        if hasattr(self, "mouse_frame"):
            if action_type == "mouse_click":
                self.mouse_frame.grid()  # 表示
                self._sync_drag_ui()
            else:
                self.mouse_frame.grid_remove()  # 非表示

    def _focus_is_hidden_for_type(self, action_type: str) -> bool:
        # 非アクティブ中は focus_get() が None になるため、復元先（focus_lastfor）も見る
        try:
            candidates = (self.focus_get(), self.focus_lastfor())
        except (tk.TclError, KeyError):
            # tkinter 管理外のウィジェット（ポップダウン等）は判定対象外
            return False
        hidden_widgets = []
        for code, frame in (
            ("system", self.control_fields.system_frame),
            ("counter_group", self.counter_fields.frame),
        ):
            if action_type != code or (code == "counter_group" and self._unknown_type is not None):
                hidden_widgets.extend(frame.winfo_children())
        if action_type not in ("hotkey", "text"):
            hidden_widgets.extend((self.value_label, self.value_entry))
        if action_type != "hotkey":
            hidden_widgets.extend((self.capture_btn, self.capture_hint, self.presets_frame,
                                   self.preset_edit_btn, *self.preset_buttons))
        if action_type != "key_hold":
            fields = self.key_hold_fields
            hidden_widgets.extend((
                fields.edge_combo, fields.target_combo, fields.key_entry,
                fields.record_button, fields.button_combo, fields.capture_button,
            ))
        if action_type != "mouse_scroll":
            fields = self.mouse_scroll_fields
            hidden_widgets.extend((
                fields.direction_combo, fields.notch_radio, fields.delta_radio,
                fields.amount_notch_entry, fields.amount_delta_entry,
                fields.coordinates_check, fields.x_entry, fields.y_entry,
                fields.capture_button,
            ))
        return any(focused is widget for focused in candidates for widget in hidden_widgets)

    def _initial_focus_widget(self) -> tk.Misc:
        if self.mode == "edit_loop":
            if self.control_fields.loop_infinite_var.get():
                return self.control_fields.loop_infinite_check
            return self.control_fields.loop_count_entry
        if self._action_type() in ("hotkey", "text"):
            return self.value_entry
        if self._action_type() == "key_hold":
            return self.key_hold_fields.key_entry
        return self.type_combo

    def _apply_preset(self, hotkey: str):
        """プリセットボタンで hotkey を値欄にセット"""
        self.value_var.set(hotkey)
        self.value_entry.focus_set()
        self.value_entry.icursor(tk.END)

    def _rebuild_preset_buttons(self):
        """親の data['hotkey_presets'] からプリセットボタンを作り直す"""
        # 既存を破棄
        for b in getattr(self, "preset_buttons", []):
            try:
                b.destroy()
            except Exception:
                pass
        self.preset_buttons = []

        presets = self.parent.data.get("hotkey_presets", [])
        if not isinstance(presets, list):
            presets = []

        # 4列で並べる
        cols = 4
        r = 0
        c = 0
        for p in presets:
            label = str(p.get("label", "")).strip()
            value = str(p.get("value", "")).strip()
            if not label or not value:
                continue
            b = ttk.Button(self.presets_frame, text=label, command=lambda hk=value: self._apply_preset(hk))
            b.grid(row=r, column=c, padx=4, pady=4, sticky="we")
            self.preset_buttons.append(b)
            c += 1
            if c >= cols:
                c = 0
                r += 1

    def _open_preset_manager(self):
        """プリセット編集ダイアログを開き、戻ったらボタンを再生成"""
        self._stop_recording()
        PresetManagerDialog(self.parent, title=tr("app.preset.title"), transient_parent=self).wait_window()
        if not modal.window_alive(self):
            return
        self._rebuild_preset_buttons()
