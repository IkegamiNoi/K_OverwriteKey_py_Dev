from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from keyseq.presentation import message_box as messagebox
from typing import TYPE_CHECKING

from keyseq.domain.config import normalize_key_name
from keyseq.domain.key_hold import is_modifier_key
from keyseq.presentation.capture_field_clipboard import block_clipboard_events, unblock_clipboard_events
from keyseq.presentation.controllers.button_width import apply_fixed_button_width
from keyseq.presentation.fixed_hint import FixedHint
from keyseq.presentation.dialogs.escape_close import bind_escape_close
from keyseq.presentation.hook_button_texts import (
    capture_active_text,
    capture_idle_text,
    capture_texts,
    unknown_capture_key_hint_text,
)
from keyseq.presentation.key_capture_ime import begin_key_capture, end_key_capture
from keyseq.presentation.modal import grab_modal
from keyseq.presentation.help.help_button import add_help_button
from keyseq.presentation.help.help_targets import TRIGGER
from keyseq.presentation.tk_keys import (
    is_unresolved_capture_key,
    resolve_input_key_name,
)
from keyseq.shared.i18n import tr

if TYPE_CHECKING:
    from keyseq.presentation.app import App


class TriggerDialog(tk.Toplevel):
    """トリガーキー + ラベル を入力するダイアログ（追加/変更で共通）"""
    def __init__(self, parent: App, title: str, initial_key: str = "", initial_label: str = ""):
        super().__init__(parent)
        self.parent = parent
        self.title(title)
        self.resizable(False, False)
        self.result = None
        self._capturing = False
        
        # 編集中の誤爆防止
        self.parent.hook.suspend_hook_for_dialog(self)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)
        frm.grid_columnconfigure(1, weight=1)

        ttk.Label(frm, text=tr("trigger_dialog.trigger")).grid(row=0, column=0, sticky="w")
        self.key_var = tk.StringVar(value=initial_key or "")
        self.key_entry = ttk.Entry(frm, textvariable=self.key_var, width=28)
        self.key_entry.grid(row=0, column=1, sticky="we", padx=(8, 0))
        self.capture_btn = ttk.Button(frm, text=capture_idle_text(), command=self._toggle_capture)
        apply_fixed_button_width(self.capture_btn, capture_texts())
        self.capture_btn.grid(row=0, column=2, sticky="w", padx=(8, 0))

        ttk.Label(frm, text=tr("action_dialog.label.label")).grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.label_var = tk.StringVar(value=initial_label or "")
        self.label_entry = ttk.Entry(frm, textvariable=self.label_var, width=42)
        self.label_entry.grid(row=1, column=1, columnspan=2, sticky="we", padx=(8, 0), pady=(10, 0))

        self.hint = FixedHint(
            frm, texts=[
                tr("trigger_dialog.hint"), tr("trigger_dialog.capture_hint"),
                unknown_capture_key_hint_text(),
            ],
        )
        self.hint.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(14, 0))
        add_help_button(btns, self, TRIGGER, before_open=self._stop_capture)
        ttk.Button(btns, text="OK", command=self._ok).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text=tr("common.cancel"), command=self.destroy).pack(side="left")

        bind_escape_close(self, is_busy=lambda: getattr(self, "_capturing", False), stop=self._stop_capture)
        grab_modal(self, parent, focus=self.key_entry)

    def _ok(self):
        key = normalize_key_name(self.key_var.get())
        label = (self.label_var.get() or "").strip()
        if not key:
            messagebox.showerror(tr("action_dialog.error.input_title"), tr("trigger_dialog.input_error.required"))
            return
        self.result = {"key": key, "label": label}
        self.destroy()
        
    def destroy(self):
        self._stop_capture()
        super().destroy()

    def _toggle_capture(self):
        if self._capturing:
            self._stop_capture()
        else:
            self._start_capture()

    def _start_capture(self):
        # 単キーの取得（F1等）を想定。Escでキャンセル。
        begin_key_capture(self, self, self._record_key)
        self._capturing = True
        self.capture_btn.configure(text=capture_active_text())
        self.hint.show(tr("trigger_dialog.capture_hint"))
        block_clipboard_events(self.key_entry)
        self.key_entry.focus_set()
        # ダイアログ全体で拾う（Entryにフォーカスが無くてもOK）
        self.bind("<KeyPress>", self._on_capture_keypress, add="+")

    def _stop_capture(self):
        if not getattr(self, "_capturing", False):
            return
        self._capturing = False
        unblock_clipboard_events(self.key_entry)
        end_key_capture(self)
        self.capture_btn.configure(text=capture_idle_text())
        self.hint.show(tr("trigger_dialog.hint"))
        try:
            self.unbind("<KeyPress>")
        except Exception:
            pass

    def _on_capture_keypress(self, event):
        if not self._capturing:
            return
        k = resolve_input_key_name(
            event,
            getattr(getattr(self.parent, "layout", None), "resolve_key_name_from_scan_code", None),
        )
        if is_unresolved_capture_key(k):
            self.hint.show(unknown_capture_key_hint_text())
            return "break"
        return self._record_key(k)

    def _record_key(self, k: str) -> str | None:
        if not self._capturing:
            return None
        # 修飾キー単体は無視する。
        if is_modifier_key(k):
            return "break"
        # 取得して終了
        self.key_var.set(k)
        self.key_entry.icursor(tk.END)
        self._stop_capture()
        return "break"
