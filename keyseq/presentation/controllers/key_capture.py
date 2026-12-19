from __future__ import annotations

import tkinter as tk
from keyseq.presentation import message_box as messagebox

from keyseq.shared.i18n import tr

from keyseq.domain.config import HOOK_STOP_KEY, HOOK_TOGGLE_KEY
from keyseq.domain.key_hold import is_modifier_key
from keyseq.presentation.capture_field_clipboard import block_clipboard_events, unblock_clipboard_events
from keyseq.presentation.controllers.button_width import apply_fixed_button_width
from keyseq.presentation.hook_button_texts import (
    capture_active_text, capture_idle_text,
)
from keyseq.presentation.key_capture_ime import begin_key_capture, end_key_capture
from keyseq.presentation.tk_keys import (
    is_unresolved_capture_key,
    resolve_input_key_name,
)


class SingleKeyCaptureController:
    """「単キーを 1 つキャプチャして data に書く」処理の共通実装。

    キャプチャ中はフックを一時停止する（App.suspend_hook_for_dialog / resume_hook_after_dialog）。
    """

    def __init__(
        self,
        app,
        *,
        data_key: str,            # HOOK_STOP_KEY / HOOK_TOGGLE_KEY
        var: tk.StringVar,
        label: str,               # "停止トリガー" / "一時停止/再開キー"
        single_key_example: str,  # "f12" / "f11"
        conflict_checks,          # list[tuple[Callable[[App, str], bool], str]]
    ) -> None:
        self._app = app
        self._data_key = data_key
        self._var = var
        self._entry = None
        self._clipboard_blocked_entry = None
        self._capture_btn = None
        self._clear_btn = None
        self._label = label
        self._single_key_example = single_key_example
        self._conflict_checks = conflict_checks
        self.capturing = False

    def register_widgets(self, entry, capture_btn, clear_btn) -> None:
        self._entry = entry
        self._capture_btn = capture_btn
        self._clear_btn = clear_btn
        self.apply_fixed_button_width()

    def apply_fixed_button_width(self) -> None:
        if self._capture_btn is not None:
            texts = (capture_idle_text(), capture_active_text())
            apply_fixed_button_width(self._capture_btn, texts)

    def toggle(self) -> None:
        if self.capturing:
            self.stop(cancel=True)
        else:
            self.start()

    def start(self) -> None:
        """キャプチャ開始（キャプチャ中はフックを一時停止）"""
        begin_key_capture(self, self._app, self._record_key)
        self.capturing = True
        if self._capture_btn is not None:
            self._capture_btn.configure(text=capture_active_text())
        if self._clear_btn is not None:
            self._clear_btn.configure(state="disabled")

        # キャプチャ中なのでフックを一時停止（開始中なら止まる / 終了時に元に戻る）
        try:
            self._app.hook.suspend_hook_for_dialog()
        except Exception:
            end_key_capture(self)
            self.capturing = False
            if self._capture_btn is not None:
                self._capture_btn.configure(text=capture_idle_text())
            if self._clear_btn is not None:
                self._clear_btn.configure(state="normal")
            raise

        # フォーカスは表示欄に（入力はしないが、キーを拾いやすくする）
        unblock_clipboard_events(self._clipboard_blocked_entry)
        self._clipboard_blocked_entry = self._entry
        block_clipboard_events(self._clipboard_blocked_entry)
        if self._entry is not None:
            self._entry.focus_set()

        # ルートで拾う
        self._app.bind("<KeyPress>", self.on_keypress, add="+")

    def stop(self, cancel: bool = False) -> None:
        if not self.capturing:
            return
        self.capturing = False
        unblock_clipboard_events(self._clipboard_blocked_entry)
        self._clipboard_blocked_entry = None
        end_key_capture(self)
        try:
            self._app.unbind("<KeyPress>")
        except Exception:
            pass

        if self._capture_btn is not None:
            self._capture_btn.configure(text=capture_idle_text())
        if self._clear_btn is not None:
            self._clear_btn.configure(state="normal")

        # 一時停止していたフックを元に戻す
        self._app.hook.resume_hook_after_dialog()

        if cancel:
            return

    def clear(self) -> None:
        """未設定（空）に戻す"""
        if self.capturing:
            self.stop(cancel=True)

        old = str(self._app.data.get(self._data_key, ""))
        self._apply_key("", mark_dirty=bool(old))

    def _apply_key(self, key: str, *, mark_dirty: bool = True) -> bool:
        """所有者に応じて hook キーを確定する（確定できたら True）。"""
        if self._app.data.get("hook_keys_individual"):
            self._app.data[self._data_key] = key
            self._var.set(key)
            if mark_dirty:
                self._app.dirty_tracker.set_dirty(True)
            return True

        snapshot = self._app.dirty_tracker.capture_dirty_snapshot()
        try:
            stop_key = key if self._data_key == HOOK_STOP_KEY else self._app.data.get(HOOK_STOP_KEY, "")
            toggle_key = key if self._data_key == HOOK_TOGGLE_KEY else self._app.data.get(HOOK_TOGGLE_KEY, "")
            if not self._app.startup_io.write_global_hook_keys(stop_key=stop_key, toggle_key=toggle_key):
                return False
            self._app.data[self._data_key] = key
            self._var.set(key)
            return True
        finally:
            self._app.dirty_tracker.restore_dirty_snapshot(snapshot)

    def on_keypress(self, event):
        """単キーのキャプチャ確定処理"""
        if not self.capturing:
            return

        key = resolve_input_key_name(event, self._app)

        if is_unresolved_capture_key(key):
            return "break"

        return self._record_key(key)

    def _record_key(self, key: str) -> str | None:
        if not self.capturing:
            return None
        # Esc はキャンセル
        if key == "esc":
            self.stop(cancel=True)
            return "break"

        try:
            if not self._app.input_gateway.accepts_key_name(key):
                raise ValueError(key)
        except Exception as e:
            messagebox.showerror(
                tr("capture.error.title"), tr("capture.error.unknown_key", key=key, error=e),
            )
            return "break"

        # 修飾キー単体は無視
        if is_modifier_key(key):
            return "break"

        # 単キーのみ。"+" 1 文字は "+" のキーそのもの。
        if "+" in key and key != "+":
            label = self._label
            example = self._single_key_example
            messagebox.showerror(
                tr("capture.error.title"),
                tr("capture.error.single_key_only", label=label, example=example),
            )
            return "break"

        # 各種重複禁止（キャプチャ確定時にチェック）
        for check_fn, other_name in self._conflict_checks:
            if check_fn(self._app, key):
                label = self._label
                messagebox.showerror(
                    tr("capture.error.title"),
                    tr("capture.error.conflict", label=label, other_name=other_name, key=key),
                )
                return "break"

        # 妥当性チェック
        try:
            self._app.input_gateway.validate_key_name(key)
        except Exception as e:
            messagebox.showerror(
                tr("capture.error.title"), tr("capture.error.unknown_key", key=key, error=e),
            )
            return "break"

        # 重複OKならそのまま適用（保存→表示更新）
        if not self._apply_key(key):
            self.stop(cancel=True)
            return "break"

        # キャプチャ終了（この時点で resume により、元がONなら start_hook が呼ばれる）
        self.stop(cancel=False)
        return "break"
