"""モーダルを内側から閉じて App の終了確認へ進む。"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
import tkinter as tk

from keyseq.presentation import modal

_RESTORE_TIMEOUT_SECONDS = 2.0
_RESTORE_POLL_INTERVAL_MS = 50


@dataclass
class _CloseAttempt:
    window: tk.Misc
    calling: bool = True


class QuitFlowController:
    def __init__(self, app, on_state_changed: Callable[[], None] | None = None):
        self.app = app
        self._on_state_changed = on_state_changed
        self._pending = False
        self._active = False
        self._confirming = False
        self._generation = 0
        self._restore_deadline = 0.0
        self._attempts: list[_CloseAttempt] = []
        self._called: set[tk.Misc] = set()

    @property
    def in_progress(self) -> bool:
        return self._pending or self._active or self._confirming

    def _notify_state_changed(self) -> None:
        if self._on_state_changed is None:
            return
        try:
            self._on_state_changed()
        except Exception:
            logging.getLogger(__name__).exception("Could not notify quit flow state change")

    def request_quit(self) -> None:
        if (self._pending or self._active or self.app._closing
                or modal.message_box_open()):
            return
        if not modal.is_modal_active():
            try:
                minimized = self.app.wm_state() == "iconic"
            except tk.TclError:
                minimized = False
            if not minimized:
                self.app.on_close()
                return
        self._pending = True
        self._notify_state_changed()
        self._schedule(self._prepare)

    def _schedule(self, stage: Callable[[], None], delay: int = 0) -> None:
        if not modal.window_alive(self.app):
            return
        generation = self._generation

        def run() -> None:
            if generation != self._generation or not modal.window_alive(self.app):
                return
            try:
                stage()
            except Exception:
                logging.getLogger(__name__).exception("Quit flow failed")
                self._abort()

        self.app.after(delay, run)

    def _prepare(self) -> None:
        self._pending = False
        self._active = True
        self._attempts.clear()
        self._called.clear()
        self.app.menu_commands.hold()
        self.app.menu_commands.discard_quit()
        self.app.hook.hold_for_quit()
        self._schedule(self._close_next)

    def _close_next(self) -> None:
        if not self._active:
            return
        if modal.message_box_open():
            self._schedule(self._close_next, 100)
            return
        window = modal.innermost_modal()
        if window is None:
            self._schedule(self._restore)
        else:
            self._close_window(window)

    def _close_window(self, window: tk.Misc) -> None:
        if window in self._called:
            self._abort()
            return
        attempt = _CloseAttempt(window)
        self._attempts.append(attempt)
        self._called.add(window)
        modal.mark_closed_unchosen(window)
        self._schedule(self._observe)
        try:
            modal.close_with_original(window)
        finally:
            attempt.calling = False

    def _observe(self) -> None:
        if not self._active:
            return
        if modal.message_box_open():
            self._schedule(self._observe, 100)
            return
        attempt = self._attempts[-1]
        if attempt.calling:
            inner = modal.innermost_modal()
            if inner is not None and inner is not attempt.window and inner not in self._called:
                self._close_window(inner)
            else:
                self._schedule(self._observe, 100)
        elif modal.window_alive(attempt.window):
            inner = modal.innermost_modal()
            if inner is not None and inner is not attempt.window and inner not in self._called:
                self._close_window(inner)
            else:
                self._abort()
        else:
            self._attempts.pop()
            self._schedule(self._observe if self._attempts else self._close_next)

    def _restore(self) -> None:
        if self.app.wm_state() == "iconic":
            self.app.deiconify()
        self._restore_deadline = time.monotonic() + _RESTORE_TIMEOUT_SECONDS
        self._schedule(self._wait_restored)

    def _wait_restored(self) -> None:
        restored = self.app.wm_state() != "iconic" and not modal.app_minimized()
        if restored or time.monotonic() >= self._restore_deadline:
            self._schedule(self._confirm)
        else:
            self._schedule(self._wait_restored, _RESTORE_POLL_INTERVAL_MS)

    def _confirm(self) -> None:
        if modal.message_box_open():
            self._schedule(self._confirm, 100)
            return
        if modal.innermost_modal() is not None:
            self._schedule(self._close_next)
            return
        self._active = False
        self._confirming = True
        try:
            self.app.on_close()
        finally:
            self._confirming = False
        if modal.window_alive(self.app) and not self.app._closing:
            self._abort()

    def _abort(self) -> None:
        self._generation += 1
        self._pending = False
        self._active = False
        self._confirming = False
        self._attempts.clear()
        for window in self._called:
            if modal.window_alive(window):
                modal.clear_closed_unchosen(window)
        self._called.clear()
        try:
            self.app.hook.release_for_quit()
        finally:
            try:
                self.app.menu_commands.discard_quit()
                self.app.menu_commands.resume()
            finally:
                modal.present_innermost()
        self._notify_state_changed()
