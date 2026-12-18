"""ライセンス本文を表示する非モーダル窓と管理役。"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from keyseq.presentation import window_menubar
from keyseq.presentation.help.third_party import load_license_text, load_third_party
from keyseq.presentation.pane_width_rules import SASH_WIDTH
from keyseq.shared.i18n import tr


class _LicenseWindow(tk.Toplevel):
    def __init__(
        self, parent: tk.Misc, title_key: str,
        size: tuple[int, int], minimum: tuple[int, int],
    ) -> None:
        super().__init__(parent)
        self.title(tr(title_key))
        window_menubar.attach(self)
        width = min(size[0], self.winfo_screenwidth())
        height = min(size[1], self.winfo_screenheight())
        self.geometry(f"{width}x{height}")
        self.minsize(*minimum)
        self._build_text()
        self.bind("<Escape>", lambda _event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _build_text(self) -> None:
        raise NotImplementedError

    def apply_topmost(self, value: bool) -> None:
        self.attributes("-topmost", value)


class AppLicenseWindow(_LicenseWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "help.license.app_title", (720, 560), (420, 300))

    def _build_text(self) -> None:
        frame = ttk.Frame(self, padding=8)
        frame.pack(fill="both", expand=True)
        self.text = tk.Text(frame, wrap="word", font="TkDefaultFont")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        self.text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.text.insert("1.0", self._content())
        self.text.configure(state="disabled")

    @staticmethod
    def _content() -> str:
        lines = [
            tr("help.license.header"),
            "",
            load_license_text() or tr("help.license.read_error"),
        ]
        return "\n".join(lines)


class ThirdPartyLicenseWindow(_LicenseWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "help.license.third_party_title", (960, 600), (600, 360))

    def _build_text(self) -> None:
        self._notices, error = load_third_party()
        self.panes = tk.PanedWindow(
            self, orient="horizontal", borderwidth=0,
            sashwidth=SASH_WIDTH, sashpad=0, showhandle=False, sashrelief="flat",
        )
        background = ttk.Style(self).lookup(".", "background")
        if background:
            self.panes.configure(background=background)
        self.panes.pack(fill="both", expand=True, padx=8, pady=8)
        listing = ttk.Frame(self.panes)
        content = ttk.Frame(self.panes)
        self.panes.add(listing, minsize=200, width=320, stretch="never")
        self.panes.add(content, minsize=300, stretch="always")
        self._build_list(listing)
        self._build_content(content)
        self.on_font_changed()
        if error:
            self._set_text(tr("help.license.third_party_list_error", error=error))
        else:
            for index, notice in enumerate(self._notices):
                self.tree.insert("", "end", iid=str(index), values=(
                    notice.entry.name, notice.entry.version,
                ))
            if self._notices:
                self.tree.selection_set("0")
                self.tree.focus("0")
                self._on_select()

    def _build_list(self, parent: ttk.Frame) -> None:
        self.tree = ttk.Treeview(
            parent, columns=("name", "version"), show="headings",
            selectmode="browse", style="License.Treeview",
        )
        self.tree.heading("name", text=tr("help.license.column_name"))
        self.tree.heading("version", text=tr("help.license.column_version"))
        self.tree.column("name", minwidth=80, stretch=True)
        self.tree.column("version", stretch=False)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<<Copy>>", lambda _event: "break")
        self.tree.bind("<Button-1>", self._block_separator_resize)
        self.tree.bind("<Double-Button-1>", self._block_separator_resize)

    def _block_separator_resize(self, event: tk.Event) -> str | None:
        if self.tree.identify_region(event.x, event.y) == "separator":
            return "break"
        return None

    def _build_content(self, parent: ttk.Frame) -> None:
        self.text = tk.Text(parent, wrap="word", font="TkDefaultFont", state="disabled")
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)

    def _set_text(self, content: str) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)

    def _on_select(self, _event: tk.Event | None = None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        notice = self._notices[int(selected[0])]
        self._set_text("\n".join((
            f"{notice.entry.name} {notice.entry.version}", notice.entry.license, "",
            notice.text if notice.text is not None else tr(
                "help.license.third_party_text_error", error=notice.error,
            ),
        )))

    def focus_list(self) -> None:
        self.tree.focus_set()

    def on_font_changed(self) -> None:
        default_font = tkfont.nametofont("TkDefaultFont", root=self)
        style = ttk.Style(self)
        style.configure(
            "License.Treeview", font=default_font,
            rowheight=default_font.metrics("linespace") + 6,
        )
        style.configure("License.Treeview.Heading", font=default_font)
        labels = [tr("help.license.column_version")]
        labels.extend(notice.entry.version for notice in self._notices)
        self.tree.column(
            "version", width=max(default_font.measure(label) for label in labels) + 16,
        )


class LicenseWindowController:
    def __init__(
        self, app: tk.Misc,
        window_class: type[AppLicenseWindow] | type[ThirdPartyLicenseWindow],
    ) -> None:
        self.app = app
        self._window_class = window_class
        self._window: AppLicenseWindow | ThirdPartyLicenseWindow | None = None

    @property
    def window(self) -> AppLicenseWindow | ThirdPartyLicenseWindow | None:
        return self._window

    def open(self) -> AppLicenseWindow | ThirdPartyLicenseWindow:
        if self._window is None:
            self._window = self._window_class(self.app)
            self._window.bind("<Destroy>", self._on_destroy, add="+")
        else:
            if self._window.wm_state() in ("iconic", "withdrawn"):
                self._window.deiconify()
            self._window.lift()
            self._window.focus_set()
        if hasattr(self._window, "focus_list"):
            self._window.focus_list()
        self.apply_topmost()
        return self._window

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()

    def apply_topmost(self) -> None:
        if self._window is not None:
            self._window.apply_topmost(self.app.effective_always_on_top())

    def on_font_changed(self) -> None:
        if self._window is not None and hasattr(self._window, "on_font_changed"):
            self._window.on_font_changed()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self._window:
            self._window = None
