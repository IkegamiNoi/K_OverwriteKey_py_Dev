from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from keyseq.shared.i18n import tr
from typing import TYPE_CHECKING

from keyseq.presentation.listbox_range_drag import bind_listbox_range_drag
from keyseq.presentation.pane_width_rules import DEFAULT_LIST_CHARS
from keyseq.presentation.tk_platform import primary_modifier
from keyseq.presentation.views.full_view.scroll_area import VerticalScrollArea


if TYPE_CHECKING:
    from keyseq.presentation.app import App


class FullTriggerBox(ttk.LabelFrame):
    def __init__(self, parent, app: App):
        super().__init__(parent, text=tr("view.trigger_list.title_edit"), padding=10)
        self.scroll_area = VerticalScrollArea(self)
        self.scroll_area.pack(fill="both", expand=True)

        # トリガー一覧（スクロール）
        tl_frame = ttk.Frame(self.scroll_area.content)
        tl_frame.pack(side="top", fill="both", expand=True)
        # 既定12行の半分をフル表示の最小高さの基準にする（表示行数は伸びた分で決まる）。
        self.trigger_list = tk.Listbox(tl_frame, height=6, width=DEFAULT_LIST_CHARS, exportselection=False)
        sb = ttk.Scrollbar(tl_frame, orient="vertical", command=self.trigger_list.yview)
        sb.pack(side="right", fill="y")
        self.trigger_list.pack(side="left", fill="both", expand=True)
        self.trigger_list.configure(yscrollcommand=sb.set)
        self.trigger_list.bind("<<ListboxSelect>>", app.trigger_panel.on_trigger_list_select)
        self.trigger_list.bind("<KeyRelease>", app.trigger_panel.on_trigger_list_focus_index_change)
        self.trigger_list.bind("<Double-Button-1>", app.trigger_panel.on_trigger_double_click)
        modifier = primary_modifier(app)
        self.trigger_list.bind(f"<{modifier}-c>", app.trigger_panel.copy_triggers)
        self.trigger_list.bind(f"<{modifier}-C>", app.trigger_panel.copy_triggers)
        self.trigger_list.bind(f"<{modifier}-v>", app.trigger_panel.paste_triggers)
        self.trigger_list.bind(f"<{modifier}-V>", app.trigger_panel.paste_triggers)
        self.trigger_range_drag = bind_listbox_range_drag(
            self.trigger_list,
            on_move=app.trigger_panel.on_trigger_list_move,
            on_commit=app.trigger_panel.on_trigger_list_mouse_release,
        )
        app.trigger_panel.register_trigger_list(self.trigger_list)

        tbtns = ttk.Frame(self.scroll_area.content)
        tbtns.pack(fill="x", pady=(6, 0))
        ttk.Button(tbtns, text=tr("common.add"), command=app.trigger_panel.add_trigger).pack(fill="x", pady=(0, 3))
        ttk.Button(tbtns, text=tr("view.trigger_list.edit"), command=app.trigger_panel.rename_trigger).pack(fill="x", pady=3)
        ttk.Button(tbtns, text=tr("common.delete"), command=app.trigger_panel.delete_trigger).pack(fill="x", pady=3)
        ttk.Separator(tbtns).pack(fill="x", pady=6)
        ttk.Button(tbtns, text=tr("common.save"), command=app.trigger_set_io.save_trigger_set_file).pack(fill="x", pady=3)
        ttk.Button(tbtns, text=tr("common.save_as"), command=app.trigger_set_io.save_trigger_set_file_as).pack(fill="x", pady=3)
        ttk.Button(tbtns, text=tr("common.load"), command=app.trigger_set_io.load_trigger_set_file).pack(fill="x", pady=3)

        self.suppress_chk = ttk.Checkbutton(
            self.scroll_area.content,
            text=tr("view.trigger_list.suppress_trigger_keys"),
            variable=app.ui_vars.suppress_var,
            command=app.trigger_panel.update_suppress,
        )
        self.suppress_chk.pack(anchor="w", pady=(6, 0))
        self.scroll_area.bind_wheel(skip=(self.trigger_list, sb))
