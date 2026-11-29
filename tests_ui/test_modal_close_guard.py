"""実 Tk でモーダル窓の WM_DELETE_WINDOW 保護を固定する。"""

import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation import modal


class ModalCloseGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.root.update()
        cls.root.destroy()

    def setUp(self):
        for name, value in (
            ("_active_modals", []),
            ("_opened_while_minimized", []),
            ("_custody_window", None),
            ("_app_minimized", False),
            ("_hidden_by_minimize", []),
            ("_detached_transients", {}),
            ("_modal_presence_listener", None),
            ("_modal_front_listener", None),
            ("_modal_help_follow", {}),
            ("_modal_last_inputs", {}),
            ("_message_boxes", 0),
            ("_original_close_commands", {}),
        ):
            self._patch(modal.state, name, value)
        backend = Mock()
        self._patch(modal.modal, "get_backend", return_value=Mock(window=backend))
        self.root.deiconify()
        self.root.update()
        self.root.grab_release()

    def _patch(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        mocked = patcher.start()
        self.addCleanup(patcher.stop)
        return mocked

    @staticmethod
    def _cleanup_window(window):
        try:
            if window.winfo_exists():
                window.grab_release()
                window.destroy()
        except tk.TclError:
            pass

    def _window(self, parent=None):
        window = tk.Toplevel(self.root if parent is None else parent)
        self.addCleanup(self._cleanup_window, window)
        window.update_idletasks()
        self.assertTrue(window.winfo_exists())
        return window

    def _modal(self, window, *, help_follow=True):
        modal.grab_modal(window, self.root, help_follow=help_follow)
        self.root.update_idletasks()
        return window

    @staticmethod
    def _invoke_close(window):
        command = window.protocol("WM_DELETE_WINDOW")
        if command:
            window.tk.call(command)

    def test_nested_close_only_allows_innermost_modal(self):
        outer = self._modal(self._window(), help_follow=False)
        inner = self._modal(self._window(), help_follow=False)

        self._invoke_close(outer)
        self.assertTrue(outer.winfo_exists())
        self.assertTrue(inner.winfo_exists())

        self._invoke_close(inner)
        self.assertTrue(outer.winfo_exists())
        self.assertFalse(inner.winfo_exists())

    def test_hidden_innermost_modal_is_still_allowed_to_close(self):
        outer = self._modal(self._window(), help_follow=False)
        inner = self._modal(self._window(), help_follow=False)
        inner.withdraw()

        self._invoke_close(inner)

        self.assertTrue(outer.winfo_exists())
        self.assertFalse(inner.winfo_exists())

    def test_default_destroy_command_is_wrapped_and_called_once_when_allowed(self):
        original_destroy = tk.Toplevel.destroy
        with patch.object(
            tk.Toplevel, "destroy", autospec=True, side_effect=original_destroy,
        ) as destroy:
            window = self._window()
            # Toplevel の初期 WM_DELETE_WINDOW は Tk の destroy コマンド。
            original = window.protocol("WM_DELETE_WINDOW")
            self.assertTrue(original)
            self._modal(window)
            wrapped = window.protocol("WM_DELETE_WINDOW")
            self.assertEqual(modal.state._original_close_commands[window], original)
            destroy.reset_mock()

            self._invoke_close(window)

            self.assertFalse(window.winfo_exists())
            self.assertEqual(destroy.call_count, 1)
            self.assertNotIn(window, modal.state._original_close_commands)
            self.assertNotEqual(wrapped, original)

    def test_custom_close_command_registered_before_grab_is_called_once(self):
        window = self._window()
        calls = []
        window.protocol("WM_DELETE_WINDOW", lambda: calls.append("closed"))
        original = window.protocol("WM_DELETE_WINDOW")
        self.assertTrue(original)
        self._modal(window)
        wrapped = window.protocol("WM_DELETE_WINDOW")
        inner = self._modal(self._window())

        self._invoke_close(window)

        self.assertEqual(calls, [])
        self.assertTrue(window.winfo_exists())

        inner.destroy()
        modal.grab_modal(window, self.root)
        self.assertEqual(window.protocol("WM_DELETE_WINDOW"), wrapped)
        self.assertEqual(modal.state._original_close_commands[window], original)
        self._invoke_close(window)
        self.assertEqual(calls, ["closed"])

    def test_message_box_blocks_innermost_close_until_left(self):
        outer = self._modal(self._window())
        window = self._modal(self._window())
        lift = self._patch(window, "lift")
        focus_force = self._patch(window, "focus_force")
        self._invoke_close(outer)
        lift.assert_called_once_with()
        focus_force.assert_called_once_with()
        lift.reset_mock()
        focus_force.reset_mock()

        modal.enter_message_box()
        try:
            self._invoke_close(window)
            self.assertTrue(window.winfo_exists())
            lift.assert_not_called()
            focus_force.assert_not_called()
        finally:
            modal.leave_message_box()

        self._invoke_close(window)
        self.assertFalse(window.winfo_exists())

    def test_blocked_close_lifts_and_focuses_last_input_when_innermost_is_viewable(self):
        outer = self._modal(self._window())
        inner = self._modal(self._window())
        focus_target = tk.Entry(inner)
        focus_target.pack()
        lift = self._patch(inner, "lift")
        focus_force = self._patch(focus_target, "focus_force")
        self._patch(modal.modal, "last_input", return_value=focus_target)

        self._invoke_close(outer)

        lift.assert_called_once_with()
        focus_force.assert_called_once_with()
        self.assertTrue(outer.winfo_exists())
        self.assertTrue(inner.winfo_exists())

    def test_blocked_close_focuses_innermost_when_last_input_is_unavailable(self):
        outer = self._modal(self._window())
        inner = self._modal(self._window())
        lift = self._patch(inner, "lift")
        focus_force = self._patch(inner, "focus_force")
        self._patch(modal.modal, "last_input", return_value=None)

        self._invoke_close(outer)

        lift.assert_called_once_with()
        focus_force.assert_called_once_with()
        self.assertTrue(inner.winfo_exists())

    def test_blocked_close_does_not_raise_hidden_innermost(self):
        outer = self._modal(self._window())
        inner = self._modal(self._window())
        lift = self._patch(inner, "lift")
        focus_force = self._patch(inner, "focus_force")

        self._invoke_close(outer)
        lift.assert_called_once_with()
        focus_force.assert_called_once_with()
        lift.reset_mock()
        focus_force.reset_mock()
        inner.withdraw()

        self._invoke_close(outer)

        lift.assert_not_called()
        focus_force.assert_not_called()
        self.assertTrue(outer.winfo_exists())
        self.assertTrue(inner.winfo_exists())

    def test_protect_close_calls_handler_only_when_owner_is_innermost(self):
        owner = self._modal(self._window())
        child_owner = self._modal(self._window())
        protected = self._window()
        handler = Mock()
        modal.protect_close(protected, handler, owner=owner)

        self._invoke_close(protected)

        handler.assert_not_called()
        self.assertTrue(protected.winfo_exists())
        self.assertTrue(child_owner.winfo_exists())

        child_owner.destroy()
        modal.grab_modal(owner, self.root)
        self._invoke_close(protected)

        handler.assert_called_once_with()
        self.assertTrue(protected.winfo_exists())

    def test_empty_modal_ledger_allows_wrapped_handler(self):
        window = self._window()
        calls = []
        window.protocol("WM_DELETE_WINDOW", lambda: calls.append("closed"))
        self._modal(window)
        modal.state._active_modals.clear()
        self.assertEqual(modal.state._active_modals, [])

        self._invoke_close(window)

        self.assertEqual(calls, ["closed"])

    def test_close_allowed_skips_destroyed_and_tcl_error_tail_entries(self):
        outer = self._modal(self._window(), help_follow=False)
        inner = self._modal(self._window(), help_follow=False)
        destroyed = self._window()
        destroyed.destroy()

        class TclErrorWindow:
            def winfo_exists(self):
                raise tk.TclError("destroyed")

        modal.state._active_modals.extend((destroyed, TclErrorWindow()))

        self.assertFalse(modal.modal._close_allowed(outer))
        self.assertTrue(modal.modal._close_allowed(inner))

    def test_destroy_cleans_detached_window_and_replaces_custody_with_live_previous(self):
        previous = self._window()
        previous.grab_set()
        window = self._modal(self._window())
        modal.state._custody_window = window
        modal.state._detached_transients[window] = str(previous)

        window.destroy()

        self.assertIs(modal.state._custody_window, previous)
        self.assertNotIn(window, modal.state._detached_transients)

    def test_destroy_clears_custody_when_previous_window_is_dead(self):
        previous = self._window()
        previous.grab_set()
        window = self._modal(self._window())
        modal.state._custody_window = window
        modal.state._detached_transients[window] = str(previous)
        modal.state._app_minimized = True
        previous.destroy()

        window.destroy()

        self.assertIsNone(modal.state._custody_window)
        self.assertNotIn(window, modal.state._detached_transients)

    def test_window_alive_handles_live_dead_none_and_tcl_error(self):
        alive = self._window()
        dead = self._window()
        dead.destroy()

        class TclErrorWindow:
            def winfo_exists(self):
                raise tk.TclError("destroyed")

        class OtherErrorWindow:
            def winfo_exists(self):
                raise RuntimeError("unavailable")

        self.assertTrue(modal.window_alive(alive))
        self.assertFalse(modal.window_alive(dead))
        self.assertFalse(modal.window_alive(None))
        self.assertFalse(modal.window_alive(TclErrorWindow()))
        self.assertFalse(modal.window_alive(OtherErrorWindow()))

    def test_registering_protocol_after_grab_replaces_close_guard(self):
        outer = self._modal(self._window())
        inner = self._modal(self._window())
        outer.protocol("WM_DELETE_WINDOW", outer.destroy)

        self._invoke_close(outer)

        self.assertFalse(outer.winfo_exists())
        self.assertTrue(inner.winfo_exists())

    def test_protecting_same_window_twice_preserves_original_close_command(self):
        window = self._window()
        calls = []
        window.protocol("WM_DELETE_WINDOW", lambda: calls.append("closed"))
        original = window.protocol("WM_DELETE_WINDOW")

        modal.modal._protect_modal_close(window)
        modal.modal._protect_modal_close(window)

        self.assertEqual(modal.state._original_close_commands[window], original)
        self._invoke_close(window)
        self.assertEqual(calls, ["closed"])


if __name__ == "__main__":
    unittest.main()


class ClosedUnchosenMarkerTest(unittest.TestCase):
    """閉じる前の印を実窓で確認し、破棄後に残らないことを固定する。"""

    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.root.update()
        cls.root.destroy()

    def setUp(self):
        for name, value in (
            ("_active_modals", []),
            ("_opened_while_minimized", []),
            ("_custody_window", None),
            ("_app_minimized", False),
            ("_hidden_by_minimize", []),
            ("_detached_transients", {}),
            ("_modal_presence_listener", None),
            ("_modal_front_listener", None),
            ("_modal_help_follow", {}),
            ("_modal_last_inputs", {}),
            ("_message_boxes", 0),
            ("_original_close_commands", {}),
        ):
            patcher = patch.object(modal.state, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.root.deiconify()
        self.root.update()
        self.root.grab_release()

    @staticmethod
    def _cleanup_window(window):
        try:
            if window.winfo_exists():
                window.grab_release()
                window.destroy()
        except tk.TclError:
            pass

    def _window(self):
        window = tk.Toplevel(self.root)
        self.addCleanup(self._cleanup_window, window)
        window.update_idletasks()
        return window

    def test_marker_reports_state_and_clears_after_modal_destroy(self):
        window = self._window()
        modal.grab_modal(window, self.root, help_follow=False)

        self.assertFalse(modal.closed_unchosen(window))
        modal.mark_closed_unchosen(window)
        self.assertTrue(modal.closed_unchosen(window))

        window.destroy()

        self.assertFalse(modal.closed_unchosen(window))

    def test_marker_clears_after_untracked_window_destroy(self):
        window = self._window()
        self.assertNotIn(window, modal.state._active_modals)

        modal.mark_closed_unchosen(window)
        self.assertTrue(modal.closed_unchosen(window))

        window.destroy()

        self.assertFalse(modal.closed_unchosen(window))
