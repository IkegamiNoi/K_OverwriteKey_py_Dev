"""ダイアログの下端に置くヘルプボタン。"""

import tkinter as tk
from tkinter import ttk
from typing import Callable

from keyseq.presentation.hover_tooltip import bind_hover_tooltip
from keyseq.shared.i18n import tr


def add_help_button(
    row: tk.Misc, dialog: tk.Toplevel, target_id: str, *, tab: str = "guide",
    before_open: Callable[[], None] | None = None,
) -> ttk.Button:
    """行の左端に「?」を置き、続けて横へ伸びる空きを 1 つ置く。

    後から pack したボタンは右寄せになる。row は横幅いっぱいに置くこと（fill="x" / sticky="ew"）。
    """
    if before_open is not None:
        dialog._keyseq_help_before_open = before_open

    def open_help() -> None:
        if before_open is not None:
            before_open()
        controller = getattr(dialog.nametowidget("."), "help", None)
        if controller is not None:
            controller.open_for_dialog(dialog, tab, target_id)

    button = ttk.Button(row, text="?", width=1, command=open_help)
    button.pack(side="left")
    ttk.Frame(row).pack(side="left", fill="x", expand=True)
    bind_hover_tooltip(button, lambda: tr("help.button.tooltip"), lambda: True)
    return button


def run_before_open(dialog: tk.Misc) -> None:
    """ダイアログに登録されたヘルプ前処理を実行する。"""
    before_open = getattr(dialog, "_keyseq_help_before_open", None)
    if before_open is not None:
        before_open()
