"""Aqua のモーダル・終了フローに合わせて元の Menu の項目を更新する。"""

import logging
import tkinter as tk

from keyseq.presentation.help import help_button
from keyseq.presentation import modal, tk_platform


def help_allowed_during_modal(app) -> bool:
    if (not modal.is_modal_active() or modal.message_box_open()
            or app.quit_flow.in_progress):
        return False
    inner = modal.innermost_modal()
    return inner is not None and modal.front_modal() is inner


def apply_menu_item_state(app) -> None:
    if not tk_platform.is_aqua(app):
        return
    menubar = getattr(app, "menubar", None)
    quit_flow = getattr(app, "quit_flow", None)
    if menubar is None or quit_flow is None:
        return
    restricted = modal.is_modal_active() or quit_flow.in_progress
    help_allowed = help_allowed_during_modal(app) if restricted else False
    try:
        end = menubar.index("end")
        for i in range(end + 1 if end is not None else 0):
            if menubar.type(i) == "cascade":
                submenu = menubar.nametowidget(menubar.entrycget(i, "menu"))
                _apply_submenu(submenu, app.menu_exempt_items, restricted, help_allowed)
    except tk.TclError:
        pass  # 終了中に Menu が破棄されていてもよい。


def _apply_submenu(menu: tk.Menu, exemptions: dict[str, tuple[tuple[tk.Menu, str], ...]],
                   restricted: bool, help_allowed: bool) -> None:
    try:
        end = menu.index("end")
        for i in range(end + 1 if end is not None else 0):
            kind = menu.type(i)
            if kind in ("separator", "tearoff"):
                continue
            label = menu.entrycget(i, "label")
            quit_item = any(owner is menu and text == label
                            for owner, text in exemptions["quit"])
            help_item = any(owner is menu and text == label
                            for owner, text in exemptions["help"])
            enabled = not restricted or quit_item or (help_item and help_allowed)
            menu.entryconfigure(i, state="normal" if enabled else "disabled")
            if kind == "cascade":
                submenu = menu.nametowidget(menu.entrycget(i, "menu"))
                _apply_submenu(submenu, exemptions, restricted, help_allowed)
    except tk.TclError:
        pass  # 破棄済みの下位 Menu は更新しない。


def open_help_during_modal(app, tab: str) -> None:
    if (modal.message_box_open() or modal.app_minimized()
            or app.quit_flow.in_progress):
        return
    inner = modal.innermost_modal()
    if inner is not None and modal.front_modal() is not inner:
        return
    if inner is not None:
        try:
            help_button.run_before_open(inner)
        except Exception:
            logging.getLogger(__name__).exception("Help before-open callback failed")
    app.help.open(tab)
