"""App を組み立てず、実 Tk の入れ子待ちと終了の段を確認する。"""

import time
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.presentation import modal
from keyseq.presentation.controllers.quit_flow_controller import QuitFlowController
from keyseq.presentation.views.menu_command_queue import MenuCommandQueue


class QuitFlowTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        for name, value in (
            ("_active_modals", []), ("_opened_while_minimized", []),
            ("_custody_window", None), ("_app_minimized", False),
            ("_hidden_by_minimize", []), ("_detached_transients", {}),
            ("_modal_presence_listener", None), ("_modal_front_listener", None),
            ("_modal_help_follow", {}), ("_modal_last_inputs", {}),
            ("_message_boxes", 0), ("_original_close_commands", {}),
            ("_closed_unchosen", set()),
        ):
            self._patch(modal.state, name, value)
        self._patch(modal.modal, "get_backend", return_value=Mock(window=Mock()))
        self.app = SimpleNamespace(
            after=self.root.after, winfo_exists=self.root.winfo_exists,
            _closing=False, menu_commands=Mock(), hook=Mock(),
            # App の state は AppState（呼べない）。窓の状態は wm_state で見る。
            state=object(), wm_state=Mock(return_value="normal"),
            deiconify=Mock(), on_close=Mock(),
        )
        self.flow = QuitFlowController(self.app)
        self.events = []
        self.root.update()

    def tearDown(self):
        self.root.destroy()

    def _patch(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def _window(self, name, handler=None):
        window = tk.Toplevel(self.root)

        def close():
            self.events.append((name, modal.closed_unchosen(window)))
            if handler is None:
                window.destroy()
            else:
                handler(window)

        window.protocol("WM_DELETE_WINDOW", close)
        window.update_idletasks()
        modal.grab_modal(window, self.root, help_follow=False)
        return window

    def _pump_until(self, predicate):
        deadline = time.monotonic() + 2
        while not predicate() and time.monotonic() < deadline:
            self.root.update()
        self.assertTrue(predicate())

    def test_nonmodal_calls_on_close_immediately(self):
        self.flow.request_quit()
        self.app.on_close.assert_called_once_with()

    def test_nested_windows_close_once_in_order_before_confirmation(self):
        outer = self._window("outer")
        inner = self._window("inner")
        def confirmed_close():
            self.assertIsNone(modal.innermost_modal())
            # 終了が確定した場面（_closing のまま戻る = 中止しない）にする。
            self.app._closing = True

        self.app.on_close.side_effect = confirmed_close
        self.flow.request_quit()
        self.assertTrue(modal.window_alive(inner))
        self._pump_until(lambda: self.app.on_close.called)
        self.assertEqual(self.events, [("inner", True), ("outer", True)])
        self.assertFalse(modal.window_alive(outer))
        self.assertFalse(modal.window_alive(inner))
        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.hold.assert_called_once_with()
        self.app.menu_commands.discard_quit.assert_called_once_with()
        self.app.hook.hold_for_quit.assert_called_once_with()

    def test_cancel_releases_hold_without_reopening_windows(self):
        window = self._window("dialog")
        self.flow.request_quit()
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.app.on_close.assert_called_once_with()
        self.app.hook.release_for_quit.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()
        self.assertFalse(modal.window_alive(window))

    def test_refusal_aborts_without_calling_original_twice(self):
        window = self._window("refuse", lambda window: None)
        present = self._patch(modal, "present_innermost")
        self.flow.request_quit()
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.root.update()
        self.assertEqual(self.events, [("refuse", True)])
        self.assertTrue(modal.window_alive(window))
        self.app.hook.release_for_quit.assert_called_once_with()
        present.assert_called_once_with()
        self.app.on_close.assert_not_called()
        window.destroy()
        self.flow.request_quit()
        self.app.on_close.assert_called_once_with()

    def _nested_wait(self, destroy_outer):
        def close_outer(window):
            child = self._window("child")
            # 万一観測が止まってもテストをハングさせない。
            watchdog = self.root.after(1000, child.destroy)
            window.wait_window(child)
            self.root.after_cancel(watchdog)
            if destroy_outer:
                window.destroy()

        outer = self._window("outer", close_outer)
        self.flow.request_quit()
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.assertEqual(self.events, [("outer", True), ("child", True)])
        self.assertEqual(modal.window_alive(outer), not destroy_outer)
        self.app.hook.release_for_quit.assert_called_once_with()
        return outer

    def test_original_waiting_for_child_proceeds_after_child_is_closed(self):
        self._nested_wait(True)
        self.app.on_close.assert_called_once_with()

    def test_original_still_alive_after_child_closes_aborts(self):
        outer = self._nested_wait(False)
        self.app.on_close.assert_not_called()
        outer.destroy()
        self.flow.request_quit()
        self.app.on_close.assert_called_once_with()

    def test_message_box_rejects_request_then_allows_request(self):
        window = self._window("dialog")
        modal.enter_message_box()
        self.flow.request_quit()
        self.root.update()
        self.assertTrue(modal.window_alive(window))
        self.app.menu_commands.hold.assert_not_called()
        modal.leave_message_box()
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.menu_commands.hold.assert_called_once_with()

    def test_message_box_during_flow_pauses_until_left(self):
        window = self._window("dialog")
        self.flow.request_quit()
        modal.enter_message_box()
        self.root.update()
        self.app.menu_commands.hold.assert_called_once_with()
        self.assertTrue(modal.window_alive(window))
        self.app.on_close.assert_not_called()
        modal.leave_message_box()
        self._pump_until(lambda: self.app.on_close.called)
        self.assertEqual(self.events, [("dialog", True)])

    def test_duplicate_pending_and_active_requests_are_ignored(self):
        window = self._window("dialog")
        self.app.hook.hold_for_quit.side_effect = self.flow.request_quit
        self.flow.request_quit()
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.hold.assert_called_once_with()
        self.assertFalse(modal.window_alive(window))

    def test_closing_rejects_request_until_cleared(self):
        window = self._window("dialog")
        self.app._closing = True
        self.flow.request_quit()
        self.root.update()
        self.app.menu_commands.hold.assert_not_called()
        self.assertTrue(modal.window_alive(window))
        self.app._closing = False
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.menu_commands.hold.assert_called_once_with()

    def test_iconic_restore_occurs_after_ledger_empty_before_confirmation(self):
        self._window("dialog")
        self.app.wm_state.return_value = "iconic"

        def restore():
            self.assertIsNone(modal.innermost_modal())
            self.events.append("restore")
            self.app.wm_state.return_value = "normal"

        self.app.deiconify.side_effect = restore
        self.app.on_close.side_effect = lambda: self.events.append("confirm")
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.assertEqual(self.events, [("dialog", True), "restore", "confirm"])
        self.app.deiconify.assert_called_once_with()

    def test_stage_exception_is_logged_and_aborts(self):
        self._window("dialog")
        self.app.hook.hold_for_quit.side_effect = RuntimeError("hold failed")
        with self.assertLogs("keyseq.presentation.controllers.quit_flow_controller", level="ERROR"):
            self.flow.request_quit()
            self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.app.hook.release_for_quit.assert_called_once_with()

    def test_destroyed_app_stops_scheduled_stages(self):
        self._window("dialog")
        self.flow.request_quit()
        self.app.winfo_exists = Mock(return_value=False)
        self.root.update()
        self.app.menu_commands.hold.assert_not_called()
        self.app.winfo_exists = self.root.winfo_exists
        self.flow._prepare()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.menu_commands.hold.assert_called_once_with()

    def test_confirmed_shutdown_does_not_release_or_resume(self):
        self._window("dialog")

        def shutdown():
            self.app._closing = True
            self.app.winfo_exists = Mock(return_value=False)

        self.app.on_close.side_effect = shutdown
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.hook.hold_for_quit.assert_called_once_with()
        self.app.menu_commands.hold.assert_called_once_with()
        self.app.hook.release_for_quit.assert_not_called()
        self.app.menu_commands.resume.assert_not_called()
        self.app.winfo_exists = self.root.winfo_exists
        self.app._closing = False
        self.app.on_close.side_effect = None
        self._window("cancel")
        self.flow.request_quit()
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.app.hook.release_for_quit.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()

    def test_message_box_during_observation_waits_for_answer_processing(self):
        observed_alive = []

        def close(window):
            modal.enter_message_box()
            self.root.after(0, lambda: observed_alive.append(modal.window_alive(window)))

            def answer():
                modal.leave_message_box()
                window.destroy()

            self.root.after(10, answer)

        self._window("dialog", close)
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)
        self.assertEqual(observed_alive, [True])
        self.assertEqual(self.events, [("dialog", True)])
        self.app.on_close.assert_called_once_with()

    def test_abort_discards_quit_before_resuming_menu_commands(self):
        self._window("refuse", lambda window: None)
        self.flow.request_quit()
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        calls = self.app.menu_commands.mock_calls
        discard_index = calls.index(unittest.mock.call.discard_quit())
        resume_index = calls.index(unittest.mock.call.resume())
        self.assertLess(discard_index, resume_index)

    def test_on_close_exception_logs_and_aborts(self):
        self._window("dialog")
        self.app.on_close.side_effect = RuntimeError("close failed")
        with self.assertLogs(
            "keyseq.presentation.controllers.quit_flow_controller", level="ERROR",
        ) as logs:
            self.flow.request_quit()
            self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.app.hook.release_for_quit.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()
        self.assertIn("close failed", "\n".join(logs.output))

    def test_modal_opened_during_restore_closes_before_confirmation(self):
        self._window("initial")
        self.app.wm_state.return_value = "iconic"

        def restore_and_open_modal():
            self.app.wm_state.return_value = "normal"
            self._window("late")

        def confirm():
            self.assertIsNone(modal.innermost_modal())
            self.events.append("confirm")

        self.app.deiconify.side_effect = restore_and_open_modal
        self.app.on_close.side_effect = confirm
        self.flow.request_quit()

        self._pump_until(lambda: self.app.on_close.called)

        self.assertEqual(self.events, [("initial", True), ("late", True), "confirm"])
        self.app.on_close.assert_called_once_with()

    def test_confirmation_waits_for_message_box_to_close(self):
        self._window("initial")
        self.app.wm_state.return_value = "iconic"

        def restore_and_open_message_box():
            self.app.wm_state.return_value = "normal"
            modal.enter_message_box()
            self.root.after(30, modal.leave_message_box)

        def confirm():
            self.assertFalse(modal.message_box_open())

        self.app.deiconify.side_effect = restore_and_open_message_box
        self.app.on_close.side_effect = confirm
        self.flow.request_quit()

        self._pump_until(lambda: self.app.on_close.called)

        self.app.on_close.assert_called_once_with()
        self.assertFalse(modal.message_box_open())

    def test_returning_close_closes_new_child_then_aborts_if_target_survives(self):
        def open_child_without_waiting(parent):
            self._window("child")

        outer = self._window("outer", open_child_without_waiting)
        self.flow.request_quit()

        self._pump_until(lambda: self.app.menu_commands.resume.called)

        self.assertEqual(self.events, [("outer", True), ("child", True)])
        self.assertTrue(modal.window_alive(outer))
        self.app.on_close.assert_not_called()
        self.app.hook.release_for_quit.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()

    def test_returning_close_proceeds_when_child_close_destroys_target(self):
        def open_child_without_waiting(parent):
            def close_child(child):
                child.destroy()
                parent.destroy()

            self._window("child", close_child)

        outer = self._window("outer", open_child_without_waiting)

        def confirm_shutdown():
            self.app._closing = True

        self.app.on_close.side_effect = confirm_shutdown
        self.flow.request_quit()

        self._pump_until(lambda: self.app.on_close.called)

        self.assertEqual(self.events, [("outer", True), ("child", True)])
        self.assertFalse(modal.window_alive(outer))
        self.app.on_close.assert_called_once_with()
        self.app.hook.release_for_quit.assert_not_called()
        self.app.menu_commands.hold.assert_called_once_with()
        self.app.menu_commands.resume.assert_not_called()

    def test_abort_clears_closed_unchosen_marker_from_refused_window(self):
        window = self._window("refuse", lambda refused: None)
        self.flow.request_quit()

        self._pump_until(lambda: self.app.menu_commands.resume.called)

        self.assertEqual(self.events, [("refuse", True)])
        self.assertTrue(modal.window_alive(window))
        self.assertFalse(modal.closed_unchosen(window))
        self.app.on_close.assert_not_called()

    def test_confirmation_waits_for_minimized_marker_to_clear(self):
        self._window("dialog")
        self._patch(modal.state, "_app_minimized", True)
        self.flow.request_quit()
        # 印が立っている間は確認へ進まない（台帳が空になってからも待つ）。
        self._pump_for(0.3)
        self.assertIsNone(modal.innermost_modal())
        self.app.on_close.assert_not_called()
        modal.state._app_minimized = False
        self._pump_until(lambda: self.app.on_close.called)
        self.app.on_close.assert_called_once_with()

    def test_confirmation_proceeds_after_restore_timeout(self):
        from keyseq.presentation.controllers import quit_flow_controller

        self._window("dialog")
        self.app.wm_state.return_value = "iconic"
        self._patch(quit_flow_controller, "_RESTORE_TIMEOUT_SECONDS", 0.5)
        self.flow.request_quit()
        # 打ち切りの前は待ち、戻らないままでも打ち切りの後に確認へ進む。
        self._pump_for(0.2)
        self.app.on_close.assert_not_called()
        self._pump_until(lambda: self.app.on_close.called)
        self.app.on_close.assert_called_once_with()

    def _pump_for(self, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.root.update()

    def test_nonmodal_iconic_runs_restore_flow_before_on_close(self):
        self.app.wm_state.return_value = "iconic"

        def restore():
            self.app.wm_state.return_value = "normal"

        self.app.deiconify.side_effect = restore
        self.flow.request_quit()

        self.app.on_close.assert_not_called()
        self._pump_until(lambda: self.app.on_close.called)

        self.app.deiconify.assert_called_once_with()
        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.hold.assert_called_once_with()
        self.app.hook.hold_for_quit.assert_called_once_with()

    def test_nonmodal_wm_state_tcl_error_calls_on_close_immediately(self):
        self.app.wm_state.side_effect = tk.TclError("window unavailable")

        self.flow.request_quit()

        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.hold.assert_not_called()
        self.app.hook.hold_for_quit.assert_not_called()

    def test_aqua_modal_closing_rejection_is_not_retried_later(self):
        queue = MenuCommandQueue(self.root)
        self.app._closing = True
        with patch("keyseq.presentation.views.menu_command_queue.is_aqua", return_value=True), patch(
            "keyseq.presentation.views.menu_command_queue.modal.is_modal_active", return_value=True,
        ):
            queue.defer_quit(self.flow.request_quit)()
            self.assertFalse(queue.commands)
            self.app._closing = False
            self.root.update()

        self.app.hook.hold_for_quit.assert_not_called()

    def test_state_changed_notifies_on_acceptance_and_abort(self):
        self._window("dialog")
        states = []

        def changed():
            states.append(self.flow.in_progress)

        self.flow = QuitFlowController(self.app, on_state_changed=changed)
        self.assertFalse(self.flow.in_progress)
        self.flow.request_quit()
        self.assertEqual(states, [True])
        self.assertTrue(self.flow.in_progress)
        self._pump_until(lambda: len(states) == 2)
        self.assertEqual(states, [True, False])
        self.assertFalse(self.flow.in_progress)
        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()

    def test_in_progress_remains_true_during_active_flow(self):
        self._window("dialog")
        active_states = []
        self.app.hook.hold_for_quit.side_effect = lambda: active_states.append(self.flow.in_progress)
        self.flow.request_quit()
        self.assertTrue(self.flow.in_progress)
        self._pump_until(lambda: self.app.menu_commands.resume.called)
        self.assertEqual(active_states, [True])
        self.assertFalse(self.flow.in_progress)

    def test_state_changed_exception_is_logged_without_stopping_flow(self):
        self._window("dialog")
        changed = Mock(side_effect=RuntimeError("notification failed"))
        self.flow = QuitFlowController(self.app, on_state_changed=changed)
        with self.assertLogs(
            "keyseq.presentation.controllers.quit_flow_controller", level="ERROR",
        ) as logs:
            self.flow.request_quit()
            self.assertTrue(self.flow.in_progress)
            self._pump_until(lambda: changed.call_count == 2)
        self.assertEqual(changed.call_count, 2)
        self.assertEqual(len(logs.output), 2)
        self.assertIn("notification failed", "\n".join(logs.output))
        self.app.on_close.assert_called_once_with()
        self.app.menu_commands.resume.assert_called_once_with()
        self.assertFalse(self.flow.in_progress)

    def test_in_progress_remains_true_inside_on_close(self):
        self._window("dialog")
        confirming_states = []

        def confirm_shutdown():
            confirming_states.append(self.flow.in_progress)
            self.app._closing = True

        self.app.on_close.side_effect = confirm_shutdown
        self.flow.request_quit()
        self._pump_until(lambda: self.app.on_close.called)

        self.app.on_close.assert_called_once_with()
        self.assertEqual(confirming_states, [True])
        self.assertFalse(self.flow.in_progress)

    def test_surviving_app_clears_in_progress_and_notifies_after_on_close(self):
        self._window("dialog")
        changed = Mock()
        self.flow = QuitFlowController(self.app, on_state_changed=changed)
        self.flow.request_quit()
        changed.assert_called_once_with()
        changed.reset_mock()

        self._pump_until(lambda: self.app.menu_commands.resume.called)

        self.app.on_close.assert_called_once_with()
        self.assertTrue(modal.window_alive(self.app))
        self.assertFalse(self.flow.in_progress)
        changed.assert_called_once_with()

    def test_on_close_exception_clears_in_progress_before_abort(self):
        self.flow._active = True
        self.app.on_close.side_effect = RuntimeError("close failed")

        with self.assertRaisesRegex(RuntimeError, "close failed"):
            self.flow._confirm()

        self.app.on_close.assert_called_once_with()
        self.assertFalse(self.flow.in_progress)


if __name__ == "__main__":
    unittest.main()
