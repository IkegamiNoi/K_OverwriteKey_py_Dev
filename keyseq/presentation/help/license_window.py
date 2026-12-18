"""ライセンス本文を表示する非モーダル窓と管理役。"""

import tkinter as tk
from tkinter import ttk

from keyseq.presentation import window_menubar
from keyseq.presentation.help.third_party import load_license_text, load_third_party
from keyseq.shared.i18n import tr


class _LicenseWindow(tk.Toplevel):
    def __init__(self, parent: tk.Misc, title_key: str) -> None:
        super().__init__(parent)
        self.title(tr(title_key))
        window_menubar.attach(self)
        width = min(720, self.winfo_screenwidth())
        height = min(560, self.winfo_screenheight())
        self.geometry(f"{width}x{height}")
        self.minsize(420, 300)
        self._build_text()
        self.bind("<Escape>", lambda _event: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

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

    def apply_topmost(self, value: bool) -> None:
        self.attributes("-topmost", value)


class AppLicenseWindow(_LicenseWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "help.license.app_title")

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
        super().__init__(parent, "help.license.third_party_title")

    @staticmethod
    def _content() -> str:
        lines = []
        notices, error = load_third_party()
        if error:
            lines.append(tr("help.license.third_party_list_error", error=error))
        else:
            lines.append(tr("help.license.third_party_list_title"))
            lines.extend(
                f"{notice.entry.name} {notice.entry.version} — {notice.entry.license}"
                for notice in notices
            )
            for notice in notices:
                lines.extend(("", f"{notice.entry.name} {notice.entry.version}"))
                lines.append(
                    notice.text if notice.text is not None
                    else tr("help.license.third_party_text_error", error=notice.error)
                )
        return "\n".join(lines)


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
            if self._window.state() != "normal":
                self._window.deiconify()
            self._window.lift()
            self._window.focus_set()
        self.apply_topmost()
        return self._window

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()

    def apply_topmost(self) -> None:
        if self._window is not None:
            self._window.apply_topmost(self.app.effective_always_on_top())

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self._window:
            self._window = None
