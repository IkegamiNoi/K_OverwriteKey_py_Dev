import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.presentation.controllers.hook_controller import HookController
from tests_ui.hook_resume_wait import wait_for_hook_pause_count
from keyseq.shared.i18n import fix_language

fix_language("ja")


class HookControllerTeardownTest(unittest.TestCase):
    def setUp(self):
        self.app = tk.Tk()
        self.app.report_callback_exception = Mock()
        self.addCleanup(self.app.report_callback_exception.assert_not_called)
        self.addCleanup(self.app.destroy)
        self.app.update_idletasks()
        self.hook = HookController(self.app)
        # OS フックやアプリ全体を起動せず、実際の開始・停止処理を隔離する。
        self.app.sequence_runner = Mock()
        self.app.held_inputs = SimpleNamespace(release_all=Mock(return_value=[]))
        self.app.hook_coordinator = Mock()
        self.app.input_gateway = Mock()
        self.app.key_state_manager = Mock()
        self.app.make_only_keys = Mock()
        self.app.keymap_service = Mock()
        self.app.layout = Mock()
        self.app.trigger_panel = Mock()
        self.app.data = {"triggers": []}

    def wait_pause_count(self, expected):
        wait_for_hook_pause_count(
            self, SimpleNamespace(update=self.app.update, hook=self.hook), expected,
        )

    def make_window(self):
        window = tk.Toplevel(self.app)
        self.addCleanup(self.cleanup_window, window)
        window.update_idletasks()
        self.assertTrue(window.winfo_viewable())
        return window

    def cleanup_window(self, window):
        if window.winfo_exists():
            window.destroy()
        self.app.update()

    def test_window_destroy_defers_resume_on_app(self):
        window = self.make_window()
        existing_handler = Mock()
        window.bind("<Destroy>", existing_handler)
        self.hook.hook_active = True
        with patch.object(window, "bind", wraps=window.bind) as bind:
            self.hook.suspend_hook_for_dialog(window)
        bind.assert_called_once()
        self.assertEqual(bind.call_args.args[0], "<Destroy>")
        self.assertEqual(bind.call_args.args[2], "+")
        self.app.hook_coordinator.stop.assert_called_once_with()
        with patch.object(self.app, "after", wraps=self.app.after) as after:
            window.destroy()
            after.assert_called_once_with(0, self.hook.resume_hook_after_dialog)
            existing_handler.assert_called_once()
            self.assertEqual(self.hook.get_hook_pause_count(), 1)
            self.app.hook_coordinator.start.assert_not_called()
            self.app.update_idletasks()
            self.assertEqual(self.hook.get_hook_pause_count(), 1)
            self.wait_pause_count(0)
        self.app.hook_coordinator.start.assert_called_once()
        self.assertFalse(self.hook.hook_was_active_before_dialog)

    def test_omitted_window_requires_explicit_resume(self):
        window = self.make_window()
        self.hook.hook_active = True
        with patch.object(window, "bind", wraps=window.bind) as bind:
            self.hook.suspend_hook_for_dialog()
        bind.assert_not_called()
        self.hook.suspend_hook_for_dialog()
        self.app.hook_coordinator.stop.assert_called_once_with()
        window.destroy()
        self.app.update()
        self.assertEqual(self.hook.get_hook_pause_count(), 2)
        self.hook.resume_hook_after_dialog()
        self.assertEqual(self.hook.get_hook_pause_count(), 1)
        self.app.hook_coordinator.start.assert_not_called()
        self.hook.resume_hook_after_dialog()
        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.app.hook_coordinator.start.assert_called_once()

    def test_child_destroy_does_not_schedule_resume(self):
        window = self.make_window()
        child = tk.Label(window, text="child")
        child.pack()
        window.update_idletasks()
        self.hook.suspend_hook_for_dialog(window)
        with patch.object(self.app, "after", wraps=self.app.after) as after:
            child.destroy()
            self.app.update()
            after.assert_not_called()
            self.assertEqual(self.hook.get_hook_pause_count(), 1)
            window.destroy()
            self.wait_pause_count(0)

    def test_repeated_destroy_resumes_only_once(self):
        window = self.make_window()
        other = self.make_window()
        with patch.object(window, "bind", wraps=window.bind) as bind:
            self.hook.suspend_hook_for_dialog(window)
        handler = bind.call_args.args[1]
        self.hook.suspend_hook_for_dialog(other)
        with patch.object(self.app, "after", wraps=self.app.after) as after:
            window.destroy()
            handler(Mock(widget=window))
            after.assert_called_once_with(0, self.hook.resume_hook_after_dialog)
            self.assertEqual(self.hook.get_hook_pause_count(), 2)
            self.wait_pause_count(1)
            handler(Mock(widget=window))
            self.app.update()
            self.assertEqual(after.call_count, 1)
        # 別ウィンドウ分まで過剰に decrement していないこと。
        self.assertEqual(self.hook.get_hook_pause_count(), 1)
        other.destroy()
        self.wait_pause_count(0)

    def test_shutdown_guard_blocks_start_but_preserves_resume_bookkeeping(self):
        window = self.make_window()
        self.hook.hook_active = True
        self.hook.suspend_hook_for_dialog(window)
        window.destroy()
        self.hook.begin_shutdown()
        with patch.object(self.hook, "validate_hook_configuration") as validate:
            self.wait_pause_count(0)
            self.assertFalse(self.hook.hook_was_active_before_dialog)
            # 同期解除も、元の active 状態からの停止を再現して確認する。
            self.hook.hook_active = True
            self.hook.suspend_hook_for_dialog()
            self.hook.resume_hook_after_dialog()
            self.assertEqual(self.hook.get_hook_pause_count(), 0)
            self.assertFalse(self.hook.hook_was_active_before_dialog)
            self.hook.start_hook()
            validate.assert_not_called()
        self.app.hook_coordinator.start.assert_not_called()
        self.assertFalse(self.hook.hook_active)

    def test_quit_hold_refuses_start_and_releases_one_suspension(self):
        with patch.object(self.hook, "suspend_hook_for_dialog") as suspend, patch.object(
            self.hook, "resume_hook_after_dialog",
        ) as resume, patch.object(self.hook, "validate_hook_configuration") as validate:
            self.hook.hold_for_quit()
            self.hook.hold_for_quit()
            self.hook.start_hook()
            validate.assert_not_called()
            suspend.assert_called_once_with()

            self.hook.release_for_quit()
            self.hook.release_for_quit()
            resume.assert_called_once_with()
            self.hook.start_hook()
            validate.assert_called_once_with()

    def test_release_for_quit_without_hold_does_nothing(self):
        with patch.object(
            self.hook, "resume_hook_after_dialog", wraps=self.hook.resume_hook_after_dialog,
        ) as resume:
            self.hook.release_for_quit()
            resume.assert_not_called()
            self.assertEqual(self.hook.get_hook_pause_count(), 0)

            self.hook.hold_for_quit()
            self.hook.release_for_quit()
            resume.assert_called_once_with()
            self.assertEqual(self.hook.get_hook_pause_count(), 0)

    def test_release_for_quit_removes_only_its_suspension(self):
        self.hook.hold_for_quit()
        self.hook.hold_for_quit()
        self.hook.suspend_hook_for_dialog()
        self.assertEqual(self.hook.get_hook_pause_count(), 2)

        self.hook.release_for_quit()
        self.hook.release_for_quit()
        self.assertEqual(self.hook.get_hook_pause_count(), 1)

        self.hook.resume_hook_after_dialog()
        self.assertEqual(self.hook.get_hook_pause_count(), 0)

    def test_quit_hold_failure_holds_nothing(self):
        self.hook.hook_active = True
        with patch.object(self.hook, "stop_hook", side_effect=RuntimeError("stop failed")) as stop:
            with self.assertRaisesRegex(RuntimeError, "stop failed"):
                self.hook.hold_for_quit()
            stop.assert_called_once()
            self.assertEqual(self.hook.get_hook_pause_count(), 0)
            self.assertFalse(self.hook._hold_start_for_quit)

        with patch.object(self.hook, "start_hook") as start:
            self.hook.release_for_quit()
        start.assert_not_called()
        self.assertEqual(self.hook.get_hook_pause_count(), 0)

    def test_suspended_inactive_hook_disables_button_and_refuses_start(self):
        hook_button = Mock()
        trigger_button = Mock()
        self.hook.register_hook_buttons(hook_button, trigger_button)

        self.hook.suspend_hook_for_dialog()
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "disabled")
        with patch.object(self.hook, "validate_hook_configuration", return_value=True):
            self.hook.start_hook()

        self.app.hook_coordinator.start.assert_not_called()
        self.assertFalse(self.hook.hook_active)

    def test_resume_inactive_hook_enables_button(self):
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())

        self.hook.suspend_hook_for_dialog()
        self.hook.resume_hook_after_dialog()

        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")

    def test_nested_suspend_keeps_button_disabled_until_last_resume(self):
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())

        self.hook.suspend_hook_for_dialog()
        self.hook.suspend_hook_for_dialog()
        self.hook.resume_hook_after_dialog()
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "disabled")
        with patch.object(self.hook, "validate_hook_configuration", return_value=True):
            self.hook.start_hook()
        self.app.hook_coordinator.start.assert_not_called()
        self.assertFalse(self.hook.hook_active)

        self.hook.resume_hook_after_dialog()
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")

    def test_resume_restarts_previously_active_hook_and_enables_button(self):
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())
        self.hook.hook_active = True
        self.app.hook_coordinator.start.return_value = True

        self.hook.suspend_hook_for_dialog()
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "disabled")
        with patch.object(self.hook, "validate_hook_configuration", return_value=True):
            self.hook.resume_hook_after_dialog()

        self.app.hook_coordinator.start.assert_called_once()
        self.assertTrue(self.hook.hook_active)
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")

    def test_resume_start_error_enables_button_for_manual_retry(self):
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())
        self.hook.hook_active = True

        self.hook.suspend_hook_for_dialog()
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "disabled")
        with patch.object(self.hook, "validate_hook_configuration", side_effect=RuntimeError("start failed")):
            with self.assertRaisesRegex(RuntimeError, "start failed"):
                self.hook.resume_hook_after_dialog()

        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.assertFalse(self.hook.hook_active)
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")

        with patch.object(self.hook, "validate_hook_configuration", return_value=True):
            self.hook.start_hook()

        self.app.hook_coordinator.start.assert_called_once()

    def test_failed_suspend_rolls_back_without_destroy_resume(self):
        window = self.make_window()
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())
        self.hook.hook_active = True
        with patch.object(self.hook, "stop_hook", side_effect=RuntimeError("stop failed")) as stop, \
                patch.object(self.hook, "resume_hook_after_dialog") as resume, \
                patch.object(window, "destroy", wraps=window.destroy) as destroy:
            with self.assertRaisesRegex(RuntimeError, "stop failed"):
                self.hook.suspend_hook_for_dialog(window)
            stop.assert_called_once_with(reset_custom_input_mode=False)
            destroy.assert_called_once_with()
            self.app.update()
            resume.assert_not_called()
        self.assertFalse(window.winfo_exists())
        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.assertTrue(self.hook.hook_active)
        self.assertFalse(self.hook.hook_was_active_before_dialog)
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")
        self.assertEqual(self.hook.get_hook_pause_count(), 0)

    def test_second_suspend_does_not_stop_hook_again(self):
        self.hook.hook_active = True
        self.hook.suspend_hook_for_dialog()
        self.assertFalse(self.hook.hook_active)
        with patch.object(self.hook, "stop_hook") as stop:
            self.hook.suspend_hook_for_dialog()
            stop.assert_not_called()
        self.app.hook_coordinator.stop.assert_called_once_with()
        self.assertEqual(self.hook.get_hook_pause_count(), 2)

    def test_failed_suspend_after_partial_stop_keeps_hook_stopped(self):
        hook_button = Mock()
        self.hook.register_hook_buttons(hook_button, Mock())
        self.hook.hook_active = True

        def stop_then_fail(*, reset_custom_input_mode):
            self.hook.hook_active = False
            raise RuntimeError("stop failed after stopping")

        with patch.object(self.hook, "stop_hook", side_effect=stop_then_fail) as stop:
            with self.assertRaisesRegex(RuntimeError, "stop failed after stopping"):
                self.hook.suspend_hook_for_dialog()

        stop.assert_called_once_with(reset_custom_input_mode=False)
        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.assertFalse(self.hook.hook_active)
        self.assertEqual(hook_button.configure.call_args.kwargs["state"], "normal")

    def test_failed_suspend_destroys_window(self):
        window = self.make_window()
        self.hook.hook_active = True
        failure = RuntimeError("stop failed")
        with patch.object(self.hook, "stop_hook", side_effect=failure) as stop:
            with self.assertRaises(RuntimeError) as raised:
                self.hook.suspend_hook_for_dialog(window)
        stop.assert_called_once_with(reset_custom_input_mode=False)
        self.assertIs(raised.exception, failure)
        self.assertFalse(window.winfo_exists())
        self.assertEqual(self.hook.get_hook_pause_count(), 0)

    def test_failed_suspend_preserves_stop_error_when_destroy_fails(self):
        window = self.make_window()
        self.hook.hook_active = True
        failure = RuntimeError("stop failed")
        with patch.object(self.hook, "stop_hook", side_effect=failure) as stop, \
                patch.object(window, "destroy", side_effect=RuntimeError("destroy failed")) as destroy:
            with self.assertLogs("keyseq.presentation.controllers.hook_controller", level="ERROR") as logs:
                with self.assertRaises(RuntimeError) as raised:
                    self.hook.suspend_hook_for_dialog(window)
        stop.assert_called_once_with(reset_custom_input_mode=False)
        destroy.assert_called_once_with()
        self.assertIs(raised.exception, failure)
        self.assertEqual(self.hook.get_hook_pause_count(), 0)
        self.assertIn("Could not destroy dialog after failed suspend", logs.output[0])
        self.assertIn("destroy failed", logs.output[0])
