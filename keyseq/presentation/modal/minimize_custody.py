"""最小化中の grab の預かりと復元。"""

import tkinter as tk

from keyseq.infrastructure.os_backend import get_backend

from . import state
from .modal import _regrab, resolve_grab_holder


def is_app_foreground(app: tk.Misc) -> bool:
    """OS の前面窓が App のメイン窓である場合だけ真を返す。"""
    try:
        backend = get_backend().window
        foreground = backend.foreground_own_window()
        return foreground is not None and foreground == backend.window_handle(app)
    except (AttributeError, OSError, tk.TclError, ValueError):
        # 取得不能（非 Windows を含む）ならフォーカスを強制しない。
        return False


def is_own_process_foreground() -> bool:
    """OS の前面窓がこのプロセスの窓である場合だけ真を返す。"""
    try:
        return get_backend().window.foreground_own_window() is not None
    except (AttributeError, OSError, tk.TclError, ValueError):
        # 取得不能ならフォーカスを強制しない。
        return False


def _restore_modal_focus(app: tk.Misc) -> None:
    """表示中の台帳内 grab 保持者へ最後のフォーカスを戻す。"""
    try:
        window = resolve_grab_holder(app.grab_current())
        if not any(active is window for active in state._active_modals):
            return
        if any(opened is window for opened in state._opened_while_minimized):
            return
        if not window.winfo_exists() or not window.winfo_viewable():
            return
        target = window.focus_lastfor() or window
        target.focus_set()
        if app.focus_get() is None and is_app_foreground(app):
            target.focus_force()
    except (tk.TclError, KeyError):
        # 破棄中や tkinter 管理外の名前解決失敗は復元を妨げない。
        pass
    finally:
        state._opened_while_minimized.clear()


def _belongs_to_app(app: tk.Misc, window: tk.Misc) -> bool:
    try:
        parent = str(window.wm_transient())
        for _ in range(32):
            if not parent:
                return False
            if parent == str(app):
                return True
            parent = str(app.nametowidget(parent).wm_transient())
    except (tk.TclError, KeyError):
        return False
    return False


def _transient_depth(app: tk.Misc, window: tk.Misc) -> int | None:
    try:
        parent = str(window.wm_transient())
        for depth in range(1, 33):
            if not parent:
                return None
            if parent == str(app):
                return depth
            parent = str(app.nametowidget(parent).wm_transient())
    except (tk.TclError, KeyError):
        return None
    return None


def _deferred_check(app: tk.Misc) -> None:
    state._minimize_check_id = None
    if not state._app_minimized or app.wm_state() != "iconic":
        return
    if state._custody_window is not None:
        return
    backend = get_backend().window
    if backend.detaches_deep_transients_during_minimize():
        _detach_deep_transients(app)
    hidden_windows: list[tk.Toplevel] = []
    for window in reversed(tuple(state._active_modals)):
        try:
            if not window.winfo_exists() or not _belongs_to_app(app, window):
                continue
            if window.winfo_viewable():
                window.withdraw()
                get_backend().window.order_out(window)
                hidden_windows.append(window)
            else:
                get_backend().window.order_out(window)
        except tk.TclError:
            continue
    state._hidden_by_minimize.extend(reversed(hidden_windows))
    # 切り離した深い窓と隠した窓を、開いた順（表示し直す順）に並べる。
    opened_order = {id(window): index for index, window in enumerate(state._active_modals)}
    state._hidden_by_minimize.sort(key=lambda window: opened_order.get(id(window), len(opened_order)))
    try:
        current = app.grab_current()
        holder = resolve_grab_holder(current)
    except (tk.TclError, KeyError):
        return
    if holder is None:
        return
    try:
        if not holder.winfo_exists() or holder.winfo_viewable():
            return
        if current is not None and current is not holder:
            # 代わりの持ち主（ヘルプ）の grab は、預かると決まったときだけ外す。
            current.grab_release()
        holder.grab_release()
    except tk.TclError:
        return
    state._custody_window = holder


def _detach_deep_transients(app: tk.Misc) -> None:
    candidates = []
    for window in tuple(state._active_modals):
        if window in state._detached_transients:
            candidates.append((window, None, True))
        else:
            try:
                parent_name = str(window.wm_transient())
            except tk.TclError:
                continue
            depth = _transient_depth(app, window)
            candidates.append((window, parent_name, depth is not None and depth >= 3))
    for window, parent_name, should_detach in candidates:
        if not should_detach:
            continue
        try:
            if not window.winfo_exists():
                continue
            if parent_name is not None:
                state._detached_transients[window] = parent_name
                window.wm_transient("")
            window.withdraw()
            if window not in state._hidden_by_minimize:
                state._hidden_by_minimize.append(window)
        except tk.TclError:
            state._detached_transients.pop(window, None)


def _take_custody(app: tk.Misc, event: tk.Event) -> None:
    if event.widget is not app:
        return
    state._app_minimized = True
    if state._restore_check_id is not None:
        try:
            app.after_cancel(state._restore_check_id)
        except tk.TclError:
            pass
        state._restore_check_id = None
    if state._reattach_transients_id is not None:
        try:
            app.after_cancel(state._reattach_transients_id)
        except tk.TclError:
            pass
        state._reattach_transients_id = None
    if state._minimize_check_id is None:
        state._minimize_check_id = app.after(0, lambda: _deferred_check(app))


def _return_custody(app: tk.Misc, event: tk.Event) -> None:
    if event.widget is not app:
        return
    state._app_minimized = False
    if state._minimize_check_id is not None:
        try:
            app.after_cancel(state._minimize_check_id)
        except tk.TclError:
            pass
        state._minimize_check_id = None
    if state._restore_check_id is None:
        state._restore_check_id = app.after(0, lambda: _deferred_return(app))


def _deferred_return(app: tk.Misc) -> None:
    state._restore_check_id = None
    if state._app_minimized or app.wm_state() == "iconic":
        return
    shown = []
    for window in tuple(state._hidden_by_minimize):
        try:
            if window.winfo_exists():
                window.deiconify()
                shown.append(window)
        except tk.TclError:
            continue
    state._hidden_by_minimize.clear()
    _return_grab(app, shown=tuple(shown))
    if state._detached_transients:
        if state._reattach_transients_id is not None:
            try:
                app.after_cancel(state._reattach_transients_id)
            except tk.TclError:
                pass
        state._reattach_transients_id = app.after(state._REATTACH_DELAY_MS, lambda: _reattach_transients(app))


def _reattach_transients(app: tk.Misc) -> None:
    state._reattach_transients_id = None
    if state._app_minimized or app.wm_state() == "iconic":
        return
    for window, parent_name in tuple(state._detached_transients.items()):
        try:
            if not window.winfo_exists():
                state._detached_transients.pop(window, None)
                continue
            parent = app.nametowidget(parent_name)
            if not parent.winfo_exists():
                state._detached_transients.pop(window, None)
                continue
            window.wm_transient(parent)
            if window.wm_state() == "withdrawn":
                window.deiconify()
            state._detached_transients.pop(window, None)
        except (tk.TclError, KeyError):
            state._detached_transients.pop(window, None)


def install_minimize_grab_custody(app: tk.Misc) -> None:
    """App の最小化中だけ非表示の保持者から grab を預かる。"""
    get_backend().window.install_minimize_preparation(app)
    app.bind("<Unmap>", lambda event: _take_custody(app, event), add="+")
    app.bind("<Map>", lambda event: _return_custody(app, event), add="+")


def _return_grab(app: tk.Misc, shown: tuple[tk.Misc, ...] = ()) -> None:
    try:
        if state._custody_window is None:
            return
        recorded = state._custody_window
        state._custody_window = None
        try:
            current = app.grab_current()
        except (tk.TclError, KeyError):
            return
        if current is not None:
            return
        for candidate in (recorded, *reversed(state._active_modals)):
            try:
                if not candidate.winfo_exists():
                    continue
                if not any(candidate is window for window in shown) and not candidate.winfo_viewable():
                    continue
            except tk.TclError:
                continue
            try:
                _regrab(candidate)
            except tk.TclError:
                pass
            return
    finally:
        app.after_idle(_restore_modal_focus, app)


