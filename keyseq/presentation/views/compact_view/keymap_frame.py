from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from keyseq.presentation.tk_platform import primary_modifier
from keyseq.shared.i18n import tr

if TYPE_CHECKING:
    from keyseq.presentation.app import App


class CompactKeymapFrame(ttk.LabelFrame):
    def __init__(self, parent, app: App):
        super().__init__(parent, padding=(10, 6))
        self.heading = ttk.Label(
            self, text=tr("view.compact_keymap.heading_open"), anchor="w",
            cursor="hand2", style="TLabelframe.Label",
        )
        self.configure(labelwidget=self.heading)
        self.list_area = ttk.Frame(self)
        self.list_area.pack_propagate(False)
        self.list_area.pack(fill="x")
        self.keymap_listbox = tk.Listbox(
            self.list_area, height=4, exportselection=False, selectmode="browse",
        )
        self.keymap_listbox.bind(
            "<<ListboxSelect>>", app.keymap_panel.on_compact_keymap_list_select,
        )
        self.keymap_listbox.bind(
            "<ButtonRelease-1>",
            lambda _event: self.keymap_listbox.after_idle(
                app.keymap_panel.sync_compact_keymap_active_row,
            ),
            add="+",
        )
        self._bind_disabled_operations(primary_modifier(app))
        scrollbar = ttk.Scrollbar(self.list_area, orient="vertical", command=self.keymap_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.keymap_listbox.pack(side="left", fill="both", expand=True)
        self.keymap_listbox.configure(yscrollcommand=scrollbar.set)
        self.list_area.configure(height=self.keymap_listbox.winfo_reqheight())
        # トリガー一覧の境界（trigger_box の PanedWindow のつまみ）と同じ見た目の帯。
        self.sash = tk.Frame(
            self, height=4, background="#E8E8E8", borderwidth=0,
            highlightthickness=0, cursor="sb_v_double_arrow",
        )
        self.sash.pack(fill="x")
        self.sash.bind("<Button-1>", app.compact_keymap_layout.on_sash_press)
        self.sash.bind("<B1-Motion>", app.compact_keymap_layout.on_sash_drag)
        self.sash.bind("<ButtonRelease-1>", app.compact_keymap_layout.on_sash_release)

    def _bind_disabled_operations(self, modifier: str) -> None:
        for sequence in (
            "<B1-Motion>", "<B1-Leave>", "<Shift-Button-1>", "<Control-Button-1>",
            "<Double-Button-1>", "<Delete>",
            f"<{modifier}-c>", f"<{modifier}-C>",
            f"<{modifier}-v>", f"<{modifier}-V>",
        ):
            self.keymap_listbox.bind(sequence, lambda _event: "break")
