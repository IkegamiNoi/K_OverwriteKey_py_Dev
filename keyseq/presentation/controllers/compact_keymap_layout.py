"""簡易表示のキーマップ一覧の高さと境界のドラッグを管理する。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from keyseq.presentation.compact_keymap_view import (
    COMPACT_KEYMAP_VIEW_KEY, fit_keymap_list_height, parse_compact_keymap_view,
)

if TYPE_CHECKING:
    import tkinter as tk
    from keyseq.presentation.app import App


class CompactKeymapLayout:
    def __init__(self, app: App):
        self.app = app
        self.desired_height: int | None = parse_compact_keymap_view(
            app._startup_settings.get(COMPACT_KEYMAP_VIEW_KEY),
        )
        self._press_y: int | None = None
        self._press_height = 0
        self._last_window_height: int | None = None

    @property
    def frame(self):
        return self.app.compact_view.keymap_frame

    def install(self) -> None:
        self.app.bind("<Configure>", self._on_configure, add="+")

    def default_height(self) -> int:
        return self.frame.keymap_listbox.winfo_reqheight()

    def minimum_height(self) -> int:
        listing = self.frame.keymap_listbox
        chrome = 2 * sum(
            listing.winfo_pixels(str(listing.cget(option)))
            for option in ("borderwidth", "highlightthickness")
        )
        rows = max(1, int(listing.cget("height")))
        row_height = (listing.winfo_reqheight() - chrome) // rows
        return 2 * row_height + chrome

    def is_open(self) -> bool:
        return self.app._compact_mode and self.app.compact_header.open["keymap"]

    def _fit(self, desired: int) -> int:
        minimum = self.minimum_height()
        maximum = minimum + max(
            0, self.app.winfo_height() - self.app.compact_window.minimum_height,
        )
        return fit_keymap_list_height(desired, minimum, maximum)

    def apply(self) -> None:
        if not self.is_open() or self._press_y is not None:
            return
        height = self._fit(self.desired_height or self.default_height())
        self.frame.list_area.configure(height=height)

    def extra_height(self) -> int:
        if not self.is_open():
            return 0
        area = self.frame.list_area
        # 簡易表示へ入るときは、最小高さの測定後にビューを pack する。
        height = area.winfo_height() if area.winfo_ismapped() else area.winfo_reqheight()
        return max(0, height - self.minimum_height())

    def _on_configure(self, event: tk.Event) -> None:
        if event.widget is not self.app or not self.app._compact_mode:
            return
        if event.height == self._last_window_height:
            return
        self._last_window_height = event.height
        self.apply()

    def on_sash_press(self, event: tk.Event) -> None:
        if not self.is_open():
            return
        self._press_y = event.y_root
        self._press_height = self.frame.list_area.winfo_height()

    def on_sash_drag(self, event: tk.Event) -> None:
        if self._press_y is None or not self.is_open():
            return
        height = self._fit(self._press_height + event.y_root - self._press_y)
        self.frame.list_area.configure(height=height)

    def on_sash_release(self, _event: tk.Event) -> None:
        if self._press_y is None:
            return
        if not self.is_open():
            self._press_y = None
            return
        self.app.update_idletasks()
        height = self.frame.list_area.winfo_height()
        self._press_y = None
        if height != self._press_height:
            self.desired_height = height
            self.app.startup_io.write_startup({
                COMPACT_KEYMAP_VIEW_KEY: {"height": height},
            })
