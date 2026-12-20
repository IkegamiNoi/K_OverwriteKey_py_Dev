from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from keyseq.domain.default_profile import WINDOWS_DEFAULT_PROFILE

from keyseq.infrastructure.os_backend.contracts import Capabilities, OsBackend
from keyseq.infrastructure.os_backend.contracts import InstanceLock
from keyseq.infrastructure.os_backend.windows.instance_lock import acquire_instance_lock
from keyseq.infrastructure.os_backend import app_relaunch
from keyseq.infrastructure.os_backend.windows import ime_control, own_ime_status, tk_key_translator, win32_window
from keyseq.infrastructure.os_backend.windows.keyboard_backend import WindowsKeyboardBackend
from keyseq.infrastructure.os_backend.windows.mouse_backend import WindowsMouseBackend

if TYPE_CHECKING:
    import tkinter

_logger = logging.getLogger(__name__)


class WindowsImeBackend:
    def finish_own_open_switch(self) -> None:
        pass

    def disable_for_text(self) -> object | None:
        return ime_control.disable_for_text()

    def restore_after_text(self, reservation: object | None, character_count: int) -> None:
        ime_control.restore_after_text(reservation, character_count)

    def restore_ime_now(self) -> None:
        ime_control.restore_ime_now()

    def get_own_open_status(self, window) -> bool | None:
        try:
            return own_ime_status.get_open_status(int(window.winfo_id()))
        except Exception:
            _logger.warning("Could not get IME status for the application window", exc_info=True)
            return None

    def set_own_open_status(self, window, is_open: bool) -> bool:
        try:
            return own_ime_status.set_open_status(int(window.winfo_id()), is_open)
        except Exception:
            _logger.warning("Could not set IME status for the application window", exc_info=True)
            return False


class WindowsWindowBackend:
    def bring_app_to_front(self) -> bool:
        return True

    def releases_topmost_during_modal(self) -> bool:
        return False

    def detaches_deep_transients_during_minimize(self) -> bool:
        return True

    def hands_grab_to_active_child_window(self) -> bool:
        return False

    def install_minimize_preparation(self, window: tkinter.Misc) -> bool:
        return True

    def disable_minimize_button(self, window: tkinter.Misc) -> bool:
        return True

    def order_out(self, window: tkinter.Misc) -> bool:
        return True

    def is_own_process_foreground(self) -> bool:
        return win32_window.is_own_process_foreground()

    def foreground_own_window(self) -> object | None:
        return win32_window.foreground_own_window()

    def window_handle(self, window: tkinter.Misc) -> object:
        return int(window.wm_frame(), 16)

    def place_window_below(self, window: tkinter.Misc, above: object) -> bool:
        return win32_window.place_window_below(int(window.wm_frame(), 16), above)

    def list_monitor_rects(self) -> list[tuple[tuple[int, int, int, int], bool]]:
        return win32_window.list_monitor_rects()

    def make_click_through_overlay(self, window: tkinter.Misc, transparent_color: str) -> bool:
        try:
            window.attributes("-transparentcolor", transparent_color)
            window.update_idletasks()
            return win32_window.make_click_through_overlay(window.winfo_id())
        except tkinter.TclError:
            return False

    def is_mouse_button_down(self) -> bool:
        return win32_window.is_mouse_button_down()

    def is_shift_down(self) -> bool:
        return win32_window.is_shift_down()

    def is_ctrl_alt_win_down(self) -> bool:
        return win32_window.is_ctrl_alt_win_down()


class WindowsTkKeyTranslator:
    def input_key_name(self, keysym: str) -> str | None:
        return tk_key_translator.input_key_name(keysym)

    def numpad_name(self, keycode: object, state: object) -> str:
        return tk_key_translator.numpad_name_from_tk_event(keycode, state)

    def vk_to_scan_code(self, vk: int) -> int | None:
        return win32_window.vk_to_scan_code(vk)

    def vk_to_char(self, vk: int) -> str:
        return win32_window.vk_to_char(vk)

    def modifier_name(self, keysym: str, *, sided: bool) -> str | None:
        return tk_key_translator.modifier_name(keysym, sided=sided)


class WindowsAppIdentity:
    def acquire_instance_lock(self, lock_path: Path) -> InstanceLock:
        return acquire_instance_lock(lock_path)

    def apply_process_identity(self, app_id: str) -> bool:
        return win32_window.set_app_user_model_id(app_id)

    def relaunch(self, startup_cwd: str) -> OSError | None:
        return app_relaunch.relaunch_app(startup_cwd)

    def app_data_root(self, dev_root: Path) -> Path:
        return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else dev_root


def create_backend() -> OsBackend:
    return OsBackend(
        Capabilities(True, True, True, True), WindowsImeBackend(),
        WindowsWindowBackend(), WindowsTkKeyTranslator(), WindowsAppIdentity(),
        WindowsKeyboardBackend(), WindowsMouseBackend(),
        default_profile=WINDOWS_DEFAULT_PROFILE,
        queued_hook_dispatch=False,
        platform_key="win32",
    )
