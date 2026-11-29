"""グリッド編集の操作パネルへのポインタ出入りで入力先を移す。"""

import tkinter as tk

from keyseq.presentation import modal


def install_pointer_focus(
    editor: tk.Toplevel, panel: tk.Toplevel, *, interval_ms: int = 50
) -> None:
    """最内側の編集窓でだけ位置を監視し、破棄されたら予約を止める。"""
    was_inside = False

    def check_pointer() -> None:
        nonlocal was_inside
        try:
            if not editor.winfo_exists():
                return
            if (
                modal.is_own_process_foreground()
                and not modal.app_minimized()
                and editor.winfo_viewable()
                and panel.winfo_viewable()
                and modal.innermost_modal() is editor
                and not modal.message_box_open()
            ):
                x, y = editor.winfo_pointerxy()
                left, top = panel.winfo_rootx(), panel.winfo_rooty()
                inside = (left <= x < left + panel.winfo_width()
                          and top <= y < top + panel.winfo_height())
                if inside != was_inside:
                    (panel if inside else editor.canvas).focus_force()
                    was_inside = inside
            editor.after(interval_ms, check_pointer)
        except tk.TclError:
            # 破棄中の窓では次の監視を予約しない。
            return

    try:
        editor.after(interval_ms, check_pointer)
    except tk.TclError:
        # 初回予約時に破棄されていても終了を妨げない。
        pass
