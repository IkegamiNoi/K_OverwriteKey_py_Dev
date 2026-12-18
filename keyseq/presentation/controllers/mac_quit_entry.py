"""Route Aqua's native Quit command through the app quit flow."""

import logging
from collections.abc import Callable

from keyseq.presentation import modal
from keyseq.presentation import key_capture_ime
from keyseq.presentation.tk_platform import is_aqua


def make_mac_quit_handler(app, entry: Callable[..., None]) -> Callable[..., None]:
    def handler(*_args) -> None:
        try:
            if not modal.window_alive(app):
                return
            if (app.quit_flow.in_progress or app._closing
                    or modal.message_box_open() or modal.file_dialog_open()
                    or key_capture_ime.capture_accepts_command()):
                return
            entry()
        except Exception:
            logging.getLogger(__name__).exception("Native macOS Quit handler failed")

    return handler


def install_mac_quit_entry(app) -> None:
    if not is_aqua(app):
        return
    entry = app.menu_commands.defer_quit(app.quit_flow.request_quit)
    app.tk.createcommand("::tk::mac::Quit", make_mac_quit_handler(app, entry))
