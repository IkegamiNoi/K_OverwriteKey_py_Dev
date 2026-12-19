from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from keyseq.presentation import file_dialog
from typing import TYPE_CHECKING

from keyseq.presentation.modal import grab_modal
from keyseq.presentation.help.help_button import add_help_button
from keyseq.presentation.help.help_targets import CLEANUP
from keyseq.shared.i18n import tr

if TYPE_CHECKING:
    from keyseq.presentation.app import App


class OrphanSweepDialog(tk.Toplevel):
    def __init__(self, parent: App, *, scan_dirs: tuple[str, ...], initial_dir: str):
        super().__init__(parent)
        self.parent = parent
        self.parent.hook.suspend_hook_for_dialog(self)
        self.result: bool = False
        self.scan_dirs: tuple[str, ...] = scan_dirs
        self._initial_dir = initial_dir
        self.title(tr("orphan_sweep.title"))
        self.resizable(False, False)
        self._build_widgets()
        self.bind("<Escape>", lambda _event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        grab_modal(self, parent)

    def _build_widgets(self) -> None:
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text=tr("orphan_sweep.dialog.intro")).pack(anchor="w")
        list_frame = ttk.Frame(frm)
        list_frame.pack(fill="both", expand=True, pady=(10, 0))
        self.listbox = tk.Listbox(list_frame, height=8, width=60, exportselection=False)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y")
        self.listbox.configure(yscrollcommand=scrollbar.set)
        for directory in self.scan_dirs:
            self.listbox.insert(tk.END, directory)
        edits = ttk.Frame(frm)
        edits.pack(anchor="e", pady=(8, 0))
        ttk.Button(edits, text=tr("common.add"), command=self._add).pack(side="left", padx=(0, 8))
        ttk.Button(edits, text=tr("common.delete"), command=self._remove).pack(side="left")
        actions = ttk.Frame(frm)
        actions.pack(fill="x", pady=(14, 0))
        add_help_button(actions, self, CLEANUP)
        ttk.Button(actions, text=tr("orphan_sweep.dialog.run"), command=self._run).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text=tr("common.close"), command=self.destroy).pack(side="left")

    def _add(self) -> None:
        directory = file_dialog.askdirectory(parent=self, initialdir=self._initial_dir)
        if directory and directory not in self.listbox.get(0, tk.END):
            self.listbox.insert(tk.END, directory)
            self.scan_dirs = tuple(self.listbox.get(0, tk.END))

    def _remove(self) -> None:
        for index in reversed(self.listbox.curselection()):
            self.listbox.delete(index)
        self.scan_dirs = tuple(self.listbox.get(0, tk.END))

    def _run(self) -> None:
        self.result = True
        self.destroy()

    def destroy(self) -> None:
        listbox = getattr(self, "listbox", None)
        if listbox is not None:
            self.scan_dirs = tuple(listbox.get(0, tk.END))
        super().destroy()
