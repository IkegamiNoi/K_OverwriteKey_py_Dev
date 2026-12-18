from __future__ import annotations

from tkinter import ttk


def show_in_grid(widget: ttk.Widget, visible: bool) -> None:
    if visible:
        widget.grid()
    else:
        widget.grid_remove()
