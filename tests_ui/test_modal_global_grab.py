"""グローバル grab の取得・復元・破棄を検査する。"""

import tkinter as tk
import unittest
from unittest.mock import patch

from keyseq.presentation import modal


class ModalGlobalGrabTest(unittest.TestCase):
    def setUp(self) -> None:
        for name, value in (
            ("_active_modals", []), ("_global_grab_windows", []),
            ("_opened_while_minimized", []), ("_hidden_by_minimize", []),
            ("_custody_window", None), ("_app_minimized", False),
            ("_message_boxes", 0), ("_modal_presence_listener", None),
            ("_modal_front_listener", None), ("_modal_help_follow", {}),
            ("_modal_last_inputs", {}), ("_original_close_commands", {}),
            ("_closed_unchosen", set()), ("_detached_transients", {}),
        ):
            patcher = patch.object(modal.state, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            raise unittest.SkipTest(f"Tk display is unavailable: {error}")
        self.addCleanup(self.root.destroy)
        self.root.update()

    def make_window(self) -> tk.Toplevel:
        window = tk.Toplevel(self.root)
        window.update_idletasks()
        return window

    def test_global_grab_is_reacquired_after_child_destroy(self) -> None:
        window = self.make_window()
        # 実際のグローバル grab を避け、保持者の遷移はローカル grab で再現する。
        with patch.object(window, "grab_set_global", side_effect=window.grab_set) as global_set:
            modal.grab_modal(window, global_grab=True)
            global_set.assert_called_once_with()
            self.assertIn(window, modal.state._global_grab_windows)
            child = self.make_window()
            modal.grab_modal(child)
            global_set.reset_mock()
            child.destroy()
            global_set.assert_called_once_with()
            self.assertIs(self.root.grab_current(), window)
            window.destroy()
        self.assertNotIn(window, modal.state._global_grab_windows)

    def test_local_grab_still_uses_grab_set(self) -> None:
        window = self.make_window()
        with patch.object(window, "grab_set", wraps=window.grab_set) as local_set, \
                patch.object(window, "grab_set_global") as global_set:
            modal.grab_modal(window, global_grab=False)
            local_set.assert_called_once_with()
            global_set.assert_not_called()
            self.assertNotIn(window, modal.state._global_grab_windows)

    def test_global_failure_logs_once_and_falls_back_to_local(self) -> None:
        window = self.make_window()
        with patch.object(window, "grab_set_global", side_effect=tk.TclError("unavailable")) as global_set, \
                patch.object(window, "grab_set", wraps=window.grab_set) as local_set, \
                self.assertLogs("keyseq.presentation.modal.modal", level="WARNING") as logs:
            modal.grab_modal(window, global_grab=True)
        global_set.assert_called_once_with()
        local_set.assert_called_once_with()
        self.assertEqual(len(logs.records), 1)
        self.assertIs(self.root.grab_current(), window)
        window.destroy()
        self.assertNotIn(window, modal.state._global_grab_windows)

    def test_custody_returns_global_grab(self) -> None:
        window = self.make_window()
        with patch.object(window, "grab_set_global", side_effect=window.grab_set) as global_set:
            modal.grab_modal(window, global_grab=True)
            window.grab_release()
            modal.state._custody_window = window
            global_set.reset_mock()
            with patch.object(self.root, "after_idle") as after_idle:
                modal.minimize_custody._return_grab(self.root, shown=(window,))
            global_set.assert_called_once_with()
            after_idle.assert_called_once_with(
                modal.minimize_custody._restore_modal_focus, self.root,
            )
            self.assertIs(self.root.grab_current(), window)
            self.assertIsNone(modal.state._custody_window)

    def test_regrab_failure_during_restore_also_falls_back(self) -> None:
        window = self.make_window()
        with patch.object(window, "grab_set_global", side_effect=window.grab_set):
            modal.grab_modal(window, global_grab=True)
        child = self.make_window()
        modal.grab_modal(child)
        with patch.object(window, "grab_set_global", side_effect=tk.TclError("unavailable")) as global_set, \
                patch.object(window, "grab_set", wraps=window.grab_set) as local_set, \
                self.assertLogs("keyseq.presentation.modal.modal", level="WARNING") as logs:
            child.destroy()
        global_set.assert_called_once_with()
        local_set.assert_called_once_with()
        self.assertEqual(len(logs.records), 1)
        self.assertIs(self.root.grab_current(), window)
