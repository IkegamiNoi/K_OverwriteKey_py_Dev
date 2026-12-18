from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from keyseq.presentation import message_box as messagebox
from typing import Any, Callable

from keyseq.domain.config import normalize_key_name
from keyseq.domain.sequence_control import (
    ACTION_TYPE_SYSTEM,
    OP_BACK,
    OP_CALL,
    OP_LOOP_START,
    OP_REWIND,
    OP_STOP,
    OP_WAIT,
)
from keyseq.presentation.controllers.button_width import apply_combobox_width
from keyseq.shared.i18n import tr


def _system_labels() -> dict[str, str]:
    return {OP_LOOP_START: tr("action_dialog.system.op.loop_start"),
            OP_WAIT: tr("action_dialog.system.op.wait"), OP_STOP: tr("action_dialog.system.op.stop"),
            OP_CALL: tr("action_dialog.system.op.call"), OP_BACK: tr("action_dialog.system.op.back"),
            OP_REWIND: tr("action_dialog.system.op.rewind")}


class ActionControlFields:
    """Build and validate controls for system actions."""

    def __init__(self, parent: tk.Misc, *, mode: str | None,
                 call_candidates: list[tuple[str, str]] | None = None,
                 call_check: Callable[[str], str | None] | None = None,
                 control_target_check: Callable[[str], str | None] | None = None) -> None:
        self.parent = parent
        self.mode = mode
        self._system_labels_by_op = _system_labels()
        self._system_ops_by_label = {v: k for k, v in self._system_labels_by_op.items()}
        self.call_candidates = list(call_candidates or [])
        self.call_check = call_check
        self.control_target_validator = control_target_check
        self._call_candidate_by_label: dict[str, tuple[str, str]] = {}
        self._missing_call_target: str | None = None
        operation_labels = list(self._system_ops_by_label)
        if mode == "edit":
            operation_labels.remove(self._system_labels_by_op[OP_LOOP_START])
        self._operation_labels = operation_labels
        self.system_frame = ttk.LabelFrame(parent, text=tr("action_dialog.system.title"), padding=8)
        self.system_frame.grid_columnconfigure(1, weight=1)
        self._build_system_fields(operation_labels)
        self.sync_system()

    def _build_system_fields(self, operation_labels: list[str]) -> None:
        self.system_op_var = tk.StringVar(value=operation_labels[0])
        self.system_op_combo = ttk.Combobox(
            self.system_frame, textvariable=self.system_op_var,
            values=operation_labels, state="readonly", width=20,
        )
        apply_combobox_width(self.system_op_combo, operation_labels, minimum=20)
        ttk.Label(self.system_frame, text=tr("config_io.child_save.column.action")).grid(row=0, column=0, sticky="w")
        self.system_op_combo.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.system_op_combo.bind("<<ComboboxSelected>>", lambda _event: self.sync_system())

        self.loop_count_var = tk.StringVar(value="1")
        self._last_valid_loop_count = 1
        self.loop_count_var.trace_add("write", self._remember_loop_count)
        self.loop_count_label = ttk.Label(self.system_frame, text=tr("action_dialog.count"))
        self.loop_count_label.grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.loop_count_entry = ttk.Entry(self.system_frame, textvariable=self.loop_count_var, width=12)
        self.loop_count_entry.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(6, 0))
        self.loop_infinite_var = tk.BooleanVar(value=False)
        self.loop_infinite_check = ttk.Checkbutton(
            self.system_frame, text=tr("action_dialog.system.infinite"), variable=self.loop_infinite_var,
            command=self.sync_system,
        )
        self.loop_infinite_check.grid(row=1, column=2, sticky="w", padx=(8, 0), pady=(6, 0))

        self.wait_ms_var = tk.StringVar(value="1")
        self.wait_label = ttk.Label(self.system_frame, text=tr("action_dialog.system.milliseconds"))
        self.wait_label.grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.wait_entry = ttk.Entry(self.system_frame, textvariable=self.wait_ms_var, width=12)
        self.wait_entry.grid(row=3, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

        self.call_target_var = tk.StringVar(value="")
        self.call_target_label = ttk.Label(self.system_frame, text=tr("action_dialog.system.call_target"))
        self.call_target_label.grid(row=4, column=0, sticky="w", pady=(6, 0))
        call_values = []
        for key, target_label in self.call_candidates:
            display = f"{key}: {target_label}" if target_label else key
            call_values.append(display)
            self._call_candidate_by_label[display] = (key, target_label)
        self.call_target_combo = ttk.Combobox(
            self.system_frame, textvariable=self.call_target_var,
            values=call_values, state="readonly", width=32,
        )
        self.call_target_combo.grid(row=4, column=1, sticky="w", padx=(8, 0), pady=(6, 0))
        self.call_note_label = ttk.Label(
            self.system_frame, text=tr("action_dialog.system.call_note"),
        )
        self.call_note_label.grid(row=5, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.call_all_var = tk.BooleanVar(value=False)
        self.call_all_check = ttk.Checkbutton(
            self.system_frame,
            text=tr("action_dialog.system.call_all"),
            variable=self.call_all_var,
        )
        self.call_all_check.grid(row=6, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.control_target_var = tk.BooleanVar(value=False)
        self.control_target_check = ttk.Checkbutton(
            self.system_frame, text=tr("action_dialog.system.control_target_toggle"),
            variable=self.control_target_var, command=self.sync_system,
        )
        self.control_target_check.grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 0))

    def sync_system(self) -> None:
        selected = self.system_op_var.get()
        if selected not in self._operation_labels:
            self.system_op_var.set(self._operation_labels[0])
            selected = self._operation_labels[0]
        op = self._system_ops_by_label[selected]
        self._show(self.loop_count_label, op == OP_LOOP_START)
        self._show(self.loop_count_entry, op == OP_LOOP_START)
        self._show(self.loop_infinite_check, op == OP_LOOP_START)
        self.loop_count_entry.configure(
            state="disabled" if op == OP_LOOP_START and self.loop_infinite_var.get() else "normal"
        )
        self._show(self.wait_label, op == OP_WAIT)
        self._show(self.wait_entry, op == OP_WAIT)
        control_target_op = op in (OP_BACK, OP_REWIND)
        show_target = op == OP_CALL or control_target_op
        self._show(self.control_target_check, control_target_op)
        self.call_target_label.configure(text=tr("action_dialog.system.control_target") if control_target_op
                                         else tr("action_dialog.system.call_target"))
        self._show(self.call_target_label, show_target)
        self._show(self.call_target_combo, show_target)
        self.call_target_combo.configure(
            state="readonly" if op == OP_CALL or (control_target_op and self.control_target_var.get())
            else "disabled"
        )
        self._show(self.call_note_label, op == OP_CALL)
        self._show(self.call_all_check, op == OP_CALL)

    def _remember_loop_count(self, *_args) -> None:
        try:
            value = int(self.loop_count_var.get().strip())
        except (TypeError, ValueError):
            return
        if value >= 1:
            self._last_valid_loop_count = value

    @staticmethod
    def _show(widget: ttk.Widget, visible: bool) -> None:
        if visible:
            widget.grid()
        else:
            widget.grid_remove()

    def load(self, action: dict[str, Any]) -> None:
        action_type = str(action.get("type", "")).strip().lower()
        if action_type == ACTION_TYPE_SYSTEM:
            op = str(action.get("op", "")).strip().lower()
            label = self._system_labels_by_op.get(op)
            if label not in self._operation_labels:
                label = self._operation_labels[0]
            self.system_op_var.set(label)
            self.loop_count_var.set(str(action.get("count", 1)))
            self.loop_infinite_var.set(bool(action.get("infinite", False)))
            self.wait_ms_var.set(str(action.get("ms", 1)))
            self.call_all_var.set(bool(action.get("all")))
            self.control_target_var.set(op in (OP_BACK, OP_REWIND) and "target" in action)
            self.sync_system()
            if op in (OP_CALL, OP_BACK, OP_REWIND) and "target" in action:
                target = normalize_key_name(str(action.get("target", "")))
                self._select_call_target(target)

    def build_result(self, action_type: str, label: str) -> dict[str, Any] | None:
        if action_type == ACTION_TYPE_SYSTEM:
            return self._build_system_result(label)
        return None

    def _build_system_result(self, label: str) -> dict[str, Any] | None:
        op = OP_LOOP_START if self.mode == "edit_loop" else self._system_ops_by_label.get(self.system_op_var.get())
        if self.mode == "edit" and op == OP_LOOP_START:
            op = None
        if op is None:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.operation_invalid"))
            return None
        result: dict[str, Any] = {"type": ACTION_TYPE_SYSTEM, "op": op}
        if op == OP_LOOP_START:
            return self._build_loop_result(label, result)
        if op == OP_CALL:
            return self._build_call_result(label, result)
        if op in (OP_BACK, OP_REWIND) and self.control_target_var.get():
            return self._build_control_target_result(label, result)
        if op == OP_WAIT:
            try:
                milliseconds = int(self.wait_ms_var.get().strip())
            except (TypeError, ValueError):
                milliseconds = 0
            if milliseconds < 1:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.milliseconds_positive"))
                return None
            result.update({"ms": milliseconds, "label": label})
        else:
            result["label"] = label
        return result

    def _select_call_target(self, target: str) -> None:
        self._missing_call_target = None
        for display, (key, _label) in self._call_candidate_by_label.items():
            if key == target:
                self.call_target_var.set(display)
                return
        if not target:
            self.call_target_var.set("")
            return
        self._missing_call_target = target
        placeholder = self._missing_call_display()
        self.call_target_combo.configure(values=[placeholder, *self._call_candidate_by_label])
        self.call_target_var.set(placeholder)

    def _missing_call_display(self) -> str:
        return tr("action_dialog.system.missing_target", target=self._missing_call_target)

    def _build_call_result(self, label: str, result: dict[str, Any]) -> dict[str, Any] | None:
        display = self.call_target_var.get()
        candidate = self._call_candidate_by_label.get(display)
        if candidate is None:
            if self._missing_call_target and display == self._missing_call_display():
                error = self.call_check(self._missing_call_target) if self.call_check else None
                messagebox.showerror(tr("action_dialog.error.input_title"), error or
                                     tr("action_dialog.error.call_target_missing", target=self._missing_call_target))
            else:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.call_target_required"))
            return None
        target = candidate[0]
        if self.call_check is not None:
            error = self.call_check(target)
            if error:
                messagebox.showerror(tr("action_dialog.error.input_title"), error)
                return None
        result.update({"target": target, "label": label})
        if bool(self.call_all_var.get()):
            result["all"] = True
        return result

    def _build_control_target_result(
        self, label: str, result: dict[str, Any],
    ) -> dict[str, Any] | None:
        display = self.call_target_var.get()
        candidate = self._call_candidate_by_label.get(display)
        if candidate is None:
            if self._missing_call_target and display == self._missing_call_display():
                error = (self.control_target_validator(self._missing_call_target)
                         if self.control_target_validator else None)
                messagebox.showerror(tr("action_dialog.error.input_title"), error or
                                     tr("action_dialog.error.control_target_missing", target=self._missing_call_target))
            else:
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.control_target_required"))
            return None
        target = candidate[0]
        if self.control_target_validator is not None:
            error = self.control_target_validator(target)
            if error:
                messagebox.showerror(tr("action_dialog.error.input_title"), error)
                return None
        result.update({"target": target, "label": label})
        return result

    def _build_loop_result(self, label: str, result: dict[str, Any]) -> dict[str, Any] | None:
        infinite = bool(self.loop_infinite_var.get())
        try:
            count = int(self.loop_count_var.get().strip())
        except (TypeError, ValueError):
            count = 0
        if count < 1 and not infinite:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.count_positive"))
            return None
        result.update({
            "count": count if count >= 1 else self._last_valid_loop_count,
            "infinite": infinite, "label": label,
        })
        return result
