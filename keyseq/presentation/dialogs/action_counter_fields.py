from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Mapping

from keyseq.domain.sequence_control import (
    ACTION_TYPE_COUNTER_TEXT,
    ACTION_TYPE_FILE_LINE,
    ACTION_TYPE_SYSTEM,
    DEFAULT_ENCODING,
    DEFAULT_OUT_OF_RANGE,
    ENCODING_SHIFT_JIS,
    ENCODING_UTF_8,
    OP_COUNTER_INC,
    OP_COUNTER_RESET,
    OUT_OF_RANGE_EMPTY,
    OUT_OF_RANGE_ERROR,
    OUT_OF_RANGE_WRAP,
)
from keyseq.presentation import file_dialog
from keyseq.presentation import message_box as messagebox
from keyseq.presentation.controllers.button_width import apply_combobox_width
from keyseq.presentation.dialogs.grid_visibility import show_in_grid
from keyseq.shared.i18n import tr


def _counter_labels() -> dict[str, str]:
    return {
        OP_COUNTER_INC: tr("action_dialog.counter.op.counter_inc"),
        OP_COUNTER_RESET: tr("action_dialog.counter.op.counter_reset"),
        ACTION_TYPE_COUNTER_TEXT: tr("action_dialog.counter.op.counter_text"),
        ACTION_TYPE_FILE_LINE: tr("action_dialog.counter.op.file_line"),
    }


def _out_of_range_labels() -> dict[str, str]:
    return {
        OUT_OF_RANGE_ERROR: tr("action_dialog.file_line.out_of_range.error"),
        OUT_OF_RANGE_EMPTY: tr("action_dialog.file_line.out_of_range.empty"),
        OUT_OF_RANGE_WRAP: tr("action_dialog.file_line.out_of_range.wrap"),
    }


ENCODINGS = {"UTF-8": ENCODING_UTF_8, "Shift_JIS": ENCODING_SHIFT_JIS}


def is_counter_action(action: Mapping[str, Any]) -> bool:
    action_type = action.get("type", "")
    op = str(action.get("op", "")).strip().lower()
    return action_type in (ACTION_TYPE_FILE_LINE, ACTION_TYPE_COUNTER_TEXT) or (
        action_type == ACTION_TYPE_SYSTEM and op in (OP_COUNTER_INC, OP_COUNTER_RESET)
    )


class ActionCounterFields:
    """Build and validate the counter operations shown in ActionDialog."""

    def __init__(self, parent: tk.Misc, *, counter_names: list[str], config_root: str,
                 config_service: Any, counter_starts: Mapping[str, int] | None = None) -> None:
        self.parent = parent
        self.counter_names = list(counter_names)
        self.config_root = config_root
        self.config_service = config_service
        self.counter_starts = dict(counter_starts or {})
        self.counter_start_result: tuple[str, int] | None = None
        self._operation_labels_by_code = _counter_labels()
        self._operation_codes_by_label = {value: key for key, value in self._operation_labels_by_code.items()}
        self._out_of_range_labels_by_value = _out_of_range_labels()
        self._out_of_range_values_by_label = {
            value: key for key, value in self._out_of_range_labels_by_value.items()
        }
        self.frame = ttk.LabelFrame(parent, text=tr("action_dialog.counter.title"), padding=8)
        self.frame.grid_columnconfigure(1, weight=1)

        self._build_operation_row()
        self._build_counter_rows()
        self._build_file_rows()
        self.sync_operation()

    def _build_operation_row(self) -> None:
        operation_labels = list(self._operation_codes_by_label)
        self.operation_var = tk.StringVar(value=operation_labels[0])
        ttk.Label(self.frame, text=tr("config_io.child_save.column.action")).grid(row=0, column=0, sticky="w")
        self.operation_combo = ttk.Combobox(
            self.frame, textvariable=self.operation_var, values=operation_labels,
            state="readonly", width=20,
        )
        apply_combobox_width(self.operation_combo, operation_labels, minimum=20)
        self.operation_combo.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.operation_combo.bind("<<ComboboxSelected>>", lambda _event: self.sync_operation())

    def _build_counter_rows(self) -> None:
        self.counter_var = tk.StringVar(value="")
        self._last_counter_name = ""
        ttk.Label(self.frame, text=tr("action_dialog.counter_name")).grid(
            row=1, column=0, sticky="w", pady=(6, 0),
        )
        self.counter_combo = ttk.Combobox(
            self.frame, textvariable=self.counter_var, values=self.counter_names,
            state="normal", width=24,
        )
        self.counter_combo.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=(6, 0))
        self.counter_var.trace_add("write", self._sync_counter_start)

        self.amount_var = tk.StringVar(value="1")
        self.amount_label = ttk.Label(self.frame, text=tr("action_dialog.counter_amount"))
        self.amount_label.grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.amount_entry = ttk.Entry(self.frame, textvariable=self.amount_var, width=12)
        self.amount_entry.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(6, 0))
        self.start_var = tk.StringVar(value="0")
        self.start_label = ttk.Label(self.frame, text=tr("action_dialog.counter_start"))
        self.start_label.grid(row=3, column=0, sticky="w", pady=(6, 0))
        self.start_entry = ttk.Entry(self.frame, textvariable=self.start_var, width=12)
        self.start_entry.grid(row=3, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

    def _build_file_rows(self) -> None:
        self.file_path_var = tk.StringVar(value="")
        self.file_path_label = ttk.Label(self.frame, text=tr("view.file.title"))
        self.file_path_label.grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.file_path_entry = ttk.Entry(self.frame, textvariable=self.file_path_var, width=34)
        self.file_path_entry.grid(row=4, column=1, sticky="we", padx=(8, 0), pady=(6, 0))
        self.browse_button = ttk.Button(
            self.frame, text=tr("action_dialog.file_line.browse"), command=self.browse_file,
        )
        self.browse_button.grid(row=4, column=2, padx=(8, 0), pady=(6, 0))

        self.encoding_var = tk.StringVar(value="UTF-8")
        self.encoding_label = ttk.Label(self.frame, text=tr("action_dialog.file_line.encoding"))
        self.encoding_label.grid(row=5, column=0, sticky="w", pady=(6, 0))
        self.encoding_combo = ttk.Combobox(
            self.frame, textvariable=self.encoding_var, values=list(ENCODINGS),
            state="readonly", width=18,
        )
        self.encoding_combo.grid(row=5, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

        self.out_of_range_var = tk.StringVar(value=self._out_of_range_labels_by_value[OUT_OF_RANGE_ERROR])
        self.out_of_range_label = ttk.Label(self.frame, text=tr("action_dialog.file_line.out_of_range_label"))
        self.out_of_range_label.grid(row=6, column=0, sticky="w", pady=(6, 0))
        range_labels = list(self._out_of_range_values_by_label)
        self.out_of_range_combo = ttk.Combobox(
            self.frame, textvariable=self.out_of_range_var, values=range_labels,
            state="readonly", width=18,
        )
        apply_combobox_width(self.out_of_range_combo, range_labels, minimum=18)
        self.out_of_range_combo.grid(row=6, column=1, sticky="w", padx=(8, 0), pady=(6, 0))

    def _sync_counter_start(self, *_args) -> None:
        name = self.counter_var.get().strip()
        if name == self._last_counter_name:
            return
        self._last_counter_name = name
        self.start_var.set(str(self.counter_starts.get(name, 0)))

    def _operation_code(self) -> str:
        return self._operation_codes_by_label.get(self.operation_var.get(), OP_COUNTER_INC)

    def sync_operation(self) -> None:
        operation = self._operation_code()
        show_in_grid(self.amount_label, operation == OP_COUNTER_INC)
        show_in_grid(self.amount_entry, operation == OP_COUNTER_INC)
        show_in_grid(self.start_label, operation == OP_COUNTER_INC)
        show_in_grid(self.start_entry, operation == OP_COUNTER_INC)
        file_line = operation == ACTION_TYPE_FILE_LINE
        file_widgets = (
            self.file_path_label, self.file_path_entry, self.browse_button,
            self.encoding_label, self.encoding_combo,
            self.out_of_range_label, self.out_of_range_combo,
        )
        for widget in file_widgets:
            show_in_grid(widget, file_line)
        amount_widgets = (self.amount_entry, self.start_entry)
        hidden_widgets = []
        if operation != OP_COUNTER_INC:
            hidden_widgets.extend(amount_widgets)
        if not file_line:
            hidden_widgets.extend(file_widgets)
        try:
            focus_candidates = (self.frame.focus_get(), self.frame.focus_lastfor())
        except (tk.TclError, KeyError):
            focus_candidates = ()
        if any(widget in hidden_widgets for widget in focus_candidates):
            self.operation_combo.focus_set()

    def load(self, action: dict[str, Any]) -> None:
        action_type = str(action.get("type", "")).strip().lower()
        op = str(action.get("op", "")).strip().lower()
        if action_type == ACTION_TYPE_SYSTEM and op in (OP_COUNTER_INC, OP_COUNTER_RESET):
            operation = op
        elif action_type in (ACTION_TYPE_COUNTER_TEXT, ACTION_TYPE_FILE_LINE):
            operation = action_type
        else:
            return
        self.operation_var.set(self._operation_labels_by_code[operation])
        self.counter_var.set(str(action.get("counter", "")))
        if operation == OP_COUNTER_INC:
            self.amount_var.set(str(action.get("amount", 1)))
        if operation == ACTION_TYPE_FILE_LINE:
            self.file_path_var.set(str(action.get("path", "")))
            encoding = str(action.get("encoding", DEFAULT_ENCODING)).strip().lower()
            self.encoding_var.set(next((label for label, value in ENCODINGS.items() if value == encoding), "UTF-8"))
            out_of_range = str(action.get("out_of_range", DEFAULT_OUT_OF_RANGE)).strip().lower()
            self.out_of_range_var.set(self._out_of_range_labels_by_value.get(
                out_of_range, self._out_of_range_labels_by_value[OUT_OF_RANGE_ERROR],
            ))
        self.sync_operation()

    def build_result(self, label: str) -> dict[str, Any] | None:
        self.counter_start_result = None
        operation = self._operation_codes_by_label.get(self.operation_var.get())
        if operation is None:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.operation_invalid"))
            return None
        counter = self.counter_var.get().strip()
        if operation == ACTION_TYPE_FILE_LINE and not self.file_path_var.get().strip():
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.file_required"))
            return None
        if not counter:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.counter_required"))
            return None
        if operation == OP_COUNTER_INC:
            try:
                amount = int(self.amount_var.get().strip())
            except (TypeError, ValueError):
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.amount_integer"))
                return None
            try:
                start = int(self.start_var.get().strip())
            except (TypeError, ValueError):
                messagebox.showerror(tr("action_dialog.error.input_title"), tr("action_dialog.error.start_integer"))
                return None
            self.counter_start_result = (counter, start)
            return {"type": ACTION_TYPE_SYSTEM, "op": OP_COUNTER_INC, "counter": counter, "amount": amount, "label": label}
        if operation == OP_COUNTER_RESET:
            return {"type": ACTION_TYPE_SYSTEM, "op": OP_COUNTER_RESET, "counter": counter, "label": label}
        if operation == ACTION_TYPE_COUNTER_TEXT:
            return {"type": ACTION_TYPE_COUNTER_TEXT, "counter": counter, "label": label}
        path = self.file_path_var.get().strip()
        stored_path = self.config_service.to_config_relative_or_absolute(path, self.config_root)
        return {
            "type": ACTION_TYPE_FILE_LINE, "path": stored_path, "counter": counter,
            "encoding": ENCODINGS.get(self.encoding_var.get(), DEFAULT_ENCODING),
            "out_of_range": self._out_of_range_values_by_label.get(self.out_of_range_var.get(), DEFAULT_OUT_OF_RANGE),
            "label": label,
        }

    def browse_file(self) -> None:
        selected = file_dialog.askopenfilename(parent=self.parent.winfo_toplevel())
        if selected:
            self.file_path_var.set(selected)
