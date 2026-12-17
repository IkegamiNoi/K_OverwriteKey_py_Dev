"""Command keys handled specially while the screen grid editor is open."""
from __future__ import annotations

import time
from typing import Callable


_MODIFIER_KEYSYMS = frozenset({
    "meta_l", "meta_r", "command_l", "command_r", "super_l", "super_r",
    "shift_l", "shift_r", "control_l", "control_r", "alt_l", "alt_r",
    "option_l", "option_r",
})
_SHIFT = 0x1
_CONTROL = 0x4
_OPTION = 0x10


class GridEditorCommandKeys:
    """Consume Command key events and discard repeats after Command is released."""

    def __init__(self, editor, panel, *, repeat_delay_ms: Callable[[], int],
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._editor = editor
        self._repeat_delay_ms = repeat_delay_ms
        self._clock = clock
        self._last_keycode: int | None = None
        self._last_at: float | None = None
        for widget in (editor, panel):
            widget.bind("<Command-KeyPress>", self.on_command_key)
            widget.bind("<Command-Escape>", self.on_command_escape)

    def on_command_key(self, event) -> str:
        keysym = str(getattr(event, "keysym", "")).lower()
        keycode = getattr(event, "keycode", None)
        if keysym not in _MODIFIER_KEYSYMS and keycode is not None:
            self._last_keycode = keycode
            self._last_at = self._clock()
        state = getattr(event, "state", 0)
        if keysym == "q" and not state & (_SHIFT | _CONTROL | _OPTION):
            self._editor.tk.call("::tk::mac::Quit")
        return "break"

    def on_command_escape(self, event) -> str:
        return self.on_command_key(event)

    def is_leftover_repeat(self, event) -> bool:
        keycode = getattr(event, "keycode", None)
        if keycode is None:
            return False
        now = self._clock()
        if keycode != self._last_keycode or self._last_at is None:
            self._last_keycode = None
            self._last_at = None
            return False
        if now - self._last_at > (self._repeat_delay_ms() + 200) / 1000:
            self._last_keycode = None
            self._last_at = None
            return False
        self._last_at = now
        return True
