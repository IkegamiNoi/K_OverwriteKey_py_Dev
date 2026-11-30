"""Aqua の付属窓で App のメニューを共有する。"""

import tkinter as tk

from keyseq.presentation import tk_platform


_menu: tk.Menu | None = None
_windows: list[tk.Toplevel] = []


def register(menu: tk.Menu) -> None:
    global _menu
    previous = _menu
    if previous is menu:
        return
    _menu = menu
    if previous is not None:
        try:
            # 選択中のメニュー項目の複製を壊さないよう、付け直しを遅らせる。
            menu.after(0, _reattach)
        except tk.TclError:
            # 終了中・破棄済みの Menu では予約できない。
            pass


def attach(window: tk.Toplevel) -> None:
    try:
        if not tk_platform.is_aqua(window) or _menu is None:
            return
        if not _menu.winfo_exists() or window.overrideredirect():
            return
        window.config(menu=_menu)
        if window in _windows:
            return

        def forget(event: tk.Event) -> None:
            if event.widget is window and window in _windows:
                _windows.remove(window)

        window.bind("<Destroy>", forget, add="+")
        _windows.append(window)
    except tk.TclError:
        # 終了中・破棄中の窓や Menu は付けられない。
        pass


def _reattach() -> None:
    for window in list(_windows):
        try:
            exists = window.winfo_exists()
        except tk.TclError:
            exists = False
        if not exists:
            _windows.remove(window)
            continue
        # 予約後に再登録された場合も、実行時点の Menu を使う。
        attach(window)
