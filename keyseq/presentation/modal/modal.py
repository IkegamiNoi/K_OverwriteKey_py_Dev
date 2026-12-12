"""モーダルウィンドウの grab 取得と破棄時の復元。"""

import tkinter as tk
import logging
from collections.abc import Callable

from keyseq.infrastructure.os_backend import get_backend
from keyseq.presentation import window_menubar

from . import state


def app_minimized() -> bool:
    return state._app_minimized


def set_modal_presence_listener(callback: Callable[[], None] | None) -> None:
    state._modal_presence_listener = callback


def set_modal_front_listener(callback: Callable[[], None] | None) -> None:
    state._modal_front_listener = callback


def _notify_modal_front_changed() -> None:
    if state._modal_front_listener is None:
        return
    try:
        state._modal_front_listener()
    except Exception:
        logging.getLogger(__name__).exception("Could not notify modal front listener")


def front_modal() -> tk.Toplevel | None:
    for window in reversed(state._active_modals):
        try:
            if window.winfo_exists() and state._modal_help_follow.get(window, True):
                return window
        except tk.TclError:
            continue
    return None


def last_input(window: tk.Misc) -> tk.Misc | None:
    target = state._modal_last_inputs.get(window)
    try:
        return target if target is not None and target.winfo_exists() else None
    except tk.TclError:
        return None


def window_alive(window: tk.Misc | None) -> bool:
    """破棄中の Tk も含め、窓の存在を安全に確認する。"""
    try:
        return window is not None and bool(window.winfo_exists())
    except Exception:
        return False


def mark_closed_unchosen(window: tk.Misc) -> None:
    """利用者が選ばずに閉じる窓を記録する。"""
    if window in state._closed_unchosen:
        return
    state._closed_unchosen.add(window)
    if window not in state._active_modals:
        def clear_mark(event: tk.Event) -> None:
            if event.widget is window:
                state._closed_unchosen.discard(window)

        window.bind("<Destroy>", clear_mark, add="+")


def closed_unchosen(window: tk.Misc) -> bool:
    return window in state._closed_unchosen


def clear_closed_unchosen(window: tk.Misc) -> None:
    state._closed_unchosen.discard(window)


def innermost_modal() -> tk.Toplevel | None:
    for window in reversed(state._active_modals):
        try:
            if window.winfo_exists():
                return window
        except tk.TclError:
            continue
    return None


def _close_allowed(window: tk.Misc) -> bool:
    if state._message_boxes > 0:
        return False
    innermost = innermost_modal()
    return innermost is None or innermost is window


def present_innermost() -> None:
    if state._message_boxes > 0:
        return
    window = innermost_modal()
    try:
        if window is not None and window.winfo_viewable():
            window.lift()
            target = last_input(window)
            (window if target is None else target).focus_force()
    except tk.TclError:
        pass


def protect_close(window: tk.Toplevel, handler: Callable[[], None], *, owner: tk.Misc) -> None:
    """台帳の外の窓の閉じる操作を、持ち主の閉じられる条件で保護する。"""
    def close() -> None:
        if _close_allowed(owner):
            handler()
        else:
            present_innermost()

    window.protocol("WM_DELETE_WINDOW", close)


def _protect_modal_close(window: tk.Toplevel) -> None:
    if window in state._original_close_commands:
        return
    command = window.protocol("WM_DELETE_WINDOW")
    state._original_close_commands[window] = command

    def close() -> None:
        if not _close_allowed(window):
            present_innermost()
            return
        close_with_original(window)

    window.protocol("WM_DELETE_WINDOW", close)


def close_with_original(window: tk.Misc) -> None:
    """閉じる操作の保護を通さず、記録した元の閉じ方を呼ぶ。"""
    command = state._original_close_commands.get(window)
    try:
        if not command:
            window.destroy()
        elif isinstance(command, str):
            window.tk.call(command)
        else:
            command()
    except tk.TclError:
        pass


def _remember_modal_input(
    window: tk.Toplevel, focus: tk.Misc | None, help_follow: bool
) -> None:
    state._modal_help_follow[window] = help_follow
    state._modal_last_inputs[window] = window if focus is None else focus

    def remember(event: tk.Event) -> None:
        if window not in state._modal_last_inputs or event.widget is window:
            return
        try:
            if event.widget.winfo_toplevel() is window:
                state._modal_last_inputs[window] = event.widget
        except tk.TclError:
            # 破棄中の部品は最後の入力先にしない。
            pass

    window.bind("<FocusIn>", remember, add="+")


def mark_grab_delegate(window: tk.Toplevel) -> None:
    window._keyseq_grab_delegate = True


def resolve_grab_holder(holder: tk.Misc | None) -> tk.Misc | None:
    try:
        while holder is not None and getattr(holder, "_keyseq_grab_delegate", False) is True:
            holder = getattr(holder, "master", None)
            if holder is not None and not holder.winfo_exists():
                return None
    except tk.TclError:
        return None
    return holder


def is_modal_active() -> bool:
    return bool(state._active_modals) or state._message_boxes > 0


def message_box_open() -> bool:
    return state._message_boxes > 0


def enter_message_box() -> None:
    was_active = is_modal_active()
    state._message_boxes += 1
    if was_active != is_modal_active():
        _notify_modal_presence_changed()


def leave_message_box() -> None:
    was_active = is_modal_active()
    state._message_boxes = max(0, state._message_boxes - 1)
    if was_active != is_modal_active():
        _notify_modal_presence_changed()


def file_dialog_open() -> bool:
    return state._file_dialogs > 0


def enter_file_dialog() -> None:
    state._file_dialogs += 1


def leave_file_dialog() -> None:
    state._file_dialogs = max(0, state._file_dialogs - 1)


def _notify_modal_presence_changed() -> None:
    if state._modal_presence_listener is None:
        return
    try:
        state._modal_presence_listener()
    except Exception:
        logging.getLogger(__name__).exception("Could not notify modal presence listener")


def _apply_initial_focus(window: tk.Toplevel, focus: tk.Misc | None) -> None:
    target = window if focus is None else focus
    try:
        target.focus_set()
    except tk.TclError:
        # 破棄中の窓では TclError になるため、終了を妨げない。
        pass


def _regrab(window: tk.Misc) -> None:
    """記録した種類で grab を取り直し、グローバル取得失敗時はローカルへ戻す。"""
    if window in state._global_grab_windows:
        try:
            window.grab_set_global()
            return
        except tk.TclError:
            logging.getLogger(__name__).warning(
                "Could not acquire global grab; falling back to local grab", exc_info=True,
            )
    window.grab_set()


def grab_modal(
    window: tk.Toplevel,
    parent: tk.Misc | None = None,
    *,
    focus: tk.Misc | None = None,
    help_follow: bool = True,
    global_grab: bool = False,
) -> None:
    """window をモーダル化し、破棄されたら直前の grab 保持者へ戻す。

    初期化の最後に呼び、grab 取得後に初期化処理を残さないこと。
    初期フォーカスもここで設定する（省略時は窓自身）。
    global_grab は macOS の子の窓への入力用。Windows では呼び出し側が偽を渡す。
    grab_modal の後で WM_DELETE_WINDOW を登録し直さない（保護が外れる）。
    本関数の呼び出しより前で例外が出た場合、子はまだ grab を取得しておらず、
    親が grab を保持したまま残る。
    """

    def current_holder() -> tk.Misc | None:
        try:
            return window.grab_current()
        except (tk.TclError, KeyError):
            # 終了中や tkinter 管理外の保持者は解決できないため、保持者なしと扱う。
            return None

    previous = resolve_grab_holder(current_holder())
    if previous is window or state._custody_window is window:
        # 二重呼び出しでは最初の保持者と破棄ハンドラを維持する（預かり中の窓も同じ扱い）。
        return
    window_menubar.attach(window)
    _protect_modal_close(window)
    if previous is None and state._custody_window is not None:
        previous = state._custody_window
        state._custody_window = None
    if parent is not None:
        window.transient(parent)
    get_backend().window.disable_minimize_button(window)
    if global_grab:
        state._global_grab_windows.append(window)
    _regrab(window)
    _apply_initial_focus(window, focus)
    was_active = is_modal_active()
    state._active_modals.append(window)
    _remember_modal_input(window, focus, help_follow)
    if was_active != is_modal_active():
        _notify_modal_presence_changed()
    _notify_modal_front_changed()
    if state._app_minimized:
        state._opened_while_minimized.append(window)
    restored = False

    def restore_grab(event: tk.Event) -> None:
        nonlocal restored
        if event.widget is not window or restored:
            return
        restored = True
        state._original_close_commands.pop(window, None)
        state._closed_unchosen.discard(window)
        state._detached_transients.pop(window, None)
        if window in state._global_grab_windows:
            state._global_grab_windows.remove(window)
        held_in_custody = state._custody_window is window
        if held_in_custody:
            try:
                state._custody_window = previous if previous is not None and previous.winfo_exists() else None
            except tk.TclError:
                state._custody_window = None
        for index, opened in enumerate(state._opened_while_minimized):
            if opened is window:
                del state._opened_while_minimized[index]
                break
        for index, hidden in enumerate(state._hidden_by_minimize):
            if hidden is window:
                del state._hidden_by_minimize[index]
                break
        was_active = is_modal_active()
        for index, active_modal in enumerate(state._active_modals):
            if active_modal is window:
                del state._active_modals[index]
                break
        state._modal_help_follow.pop(window, None)
        state._modal_last_inputs.pop(window, None)
        if was_active != is_modal_active():
            _notify_modal_presence_changed()
        try:
            if previous is None:
                return
            current = current_holder()
            if current is not None and current is not window:
                return
            try:
                if previous.winfo_exists() and previous.winfo_viewable():
                    _regrab(previous)
                    return
            except tk.TclError:
                # アプリ終了中や確認後の破棄・非表示化では復元できないため終了を妨げない。
                pass

            if state._app_minimized and state._custody_window is None and not held_in_custody:
                state._custody_window = previous
        finally:
            _notify_modal_front_changed()

    window.bind("<Destroy>", restore_grab, "+")
