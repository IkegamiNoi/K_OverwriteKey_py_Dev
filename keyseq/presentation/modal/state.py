"""モーダルと最小化の預かりで共有する状態。"""

import tkinter as tk
from collections.abc import Callable

_active_modals: list[tk.Toplevel] = []
_global_grab_windows: list[tk.Misc] = []
_opened_while_minimized: list[tk.Toplevel] = []
_custody_window: tk.Toplevel | None = None
_app_minimized: bool = False
_hidden_by_minimize: list[tk.Toplevel] = []
_minimize_check_id: str | None = None
_restore_check_id: str | None = None
_modal_presence_listener: Callable[[], None] | None = None
_modal_front_listener: Callable[[], None] | None = None
_modal_help_follow: dict[tk.Toplevel, bool] = {}
_modal_last_inputs: dict[tk.Misc, tk.Misc] = {}
_original_close_commands: dict[tk.Toplevel, str | Callable[[], None] | None] = {}
_closed_unchosen: set[tk.Misc] = set()
_message_boxes: int = 0
_file_dialogs: int = 0
_detached_transients: dict[tk.Toplevel, str] = {}
_reattach_transients_id: str | None = None
_REATTACH_DELAY_MS = 300


