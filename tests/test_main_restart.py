import unittest
from unittest.mock import patch

import main as main_module
from keyseq.shared.i18n import fix_language, tr
from keyseq.infrastructure.os_backend.contracts import InstanceLockStatus
from pathlib import Path

fix_language("ja")


class MainRestartTest(unittest.TestCase):
    def _run_main(self, restart_requested, relaunch_result=None, status=InstanceLockStatus.ACQUIRED):
        events = []
        app = unittest.mock.Mock()
        app.restart_requested = restart_requested
        app.mainloop.side_effect = lambda: events.append("mainloop")
        backend = unittest.mock.Mock()
        backend.app.app_data_root.return_value = Path("/temporary")
        backend.app.acquire_instance_lock.return_value.status = status
        backend.app.acquire_instance_lock.return_value.release.side_effect = lambda: events.append("release")
        backend.app.relaunch.return_value = relaunch_result
        backend.app.relaunch.side_effect = lambda *_args: events.append("relaunch") or relaunch_result
        backend.ime.finish_own_open_switch.side_effect = lambda: events.append("finish_switch")
        with patch.object(main_module, "get_backend", return_value=backend), patch.object(
            main_module.os, "getcwd", return_value="C:/startup"
        ), patch.object(main_module, "App", return_value=app) as create_app, patch.object(
            main_module.messagebox, "showerror"
        ) as showerror:
            main_module.main()
            create_app.assert_called_once_with(first_launch_welcome=True)
            backend.app.apply_process_identity.assert_called_once_with(main_module.APP_USER_MODEL_ID)
        return app, backend.app.relaunch, backend.ime.finish_own_open_switch, showerror, events

    def test_relaunches_only_when_restart_was_requested(self):
        app, relaunch, finish_switch, showerror, events = self._run_main(True)
        app.mainloop.assert_called_once_with()
        finish_switch.assert_called_once_with()
        relaunch.assert_called_once_with("C:/startup")
        self.assertEqual(events, ["mainloop", "finish_switch", "release", "relaunch"])
        showerror.assert_not_called()

        _app, relaunch, finish_switch, _showerror, events = self._run_main(False)
        relaunch.assert_not_called()
        finish_switch.assert_called_once_with()
        self.assertEqual(events, ["mainloop", "finish_switch", "release"])

    def test_relaunch_failure_is_shown(self):
        error = OSError("denied")
        _app, relaunch, finish_switch, showerror, events = self._run_main(True, error)
        finish_switch.assert_called_once_with()
        relaunch.assert_called_once_with("C:/startup")
        showerror.assert_called_once_with(
            tr("dialog.language_restart.title"),
            tr("dialog.language_restart.failed", error=error),
        )
        self.assertEqual(events, ["mainloop", "finish_switch", "release", "relaunch"])

    def test_switch_finish_is_skipped_when_mainloop_raises(self):
        _control_app, relaunch, finish_switch, _showerror, _events = self._run_main(True)
        finish_switch.assert_called_once_with()
        relaunch.assert_called_once_with("C:/startup")
        finish_switch.reset_mock()
        relaunch.reset_mock()

        app = unittest.mock.Mock()
        error = RuntimeError("Tk failed")
        app.mainloop.side_effect = error
        backend = unittest.mock.Mock()
        backend.app.app_data_root.return_value = Path("/temporary")
        backend.app.acquire_instance_lock.return_value.status = InstanceLockStatus.ACQUIRED
        backend.ime.finish_own_open_switch = finish_switch
        backend.app.relaunch = relaunch
        with patch.object(main_module, "get_backend", return_value=backend), patch.object(
            main_module.os, "getcwd", return_value="C:/startup"
        ), patch.object(main_module, "App", return_value=app):
            with self.assertRaises(RuntimeError) as raised:
                main_module.main()
        self.assertIs(raised.exception, error)
        app.mainloop.assert_called_once_with()
        backend.ime.finish_own_open_switch.assert_not_called()
        backend.app.relaunch.assert_not_called()

    def test_held_elsewhere_shows_notice_without_app(self):
        backend = unittest.mock.Mock()
        backend.app.app_data_root.return_value = Path("/temporary")
        lock = backend.app.acquire_instance_lock.return_value
        lock.status = InstanceLockStatus.ACQUIRED
        with patch.object(main_module, "get_backend", return_value=backend), patch.object(
            main_module, "App"
        ) as create_app, patch.object(main_module, "show_already_running") as notice:
            create_app.return_value.restart_requested = False
            main_module.main()
            create_app.assert_called_once()
            create_app.reset_mock()
            lock.status = InstanceLockStatus.HELD_ELSEWHERE
            main_module.main()
            create_app.assert_not_called()
            notice.assert_called_once_with(Path("/temporary/config"))
            backend.app.acquire_instance_lock.assert_called_with(Path("/temporary/config/instance.lock"))

    def test_unavailable_starts_normally(self):
        app, _relaunch, finish, _showerror, events = self._run_main(
            False, status=InstanceLockStatus.UNAVAILABLE,
        )
        app.mainloop.assert_called_once_with()
        finish.assert_called_once_with()
        self.assertEqual(events, ["mainloop", "finish_switch", "release"])

    def test_release_precedes_relaunch(self):
        _app, _relaunch, _finish, _error, events = self._run_main(True)
        self.assertEqual(events, ["mainloop", "finish_switch", "release", "relaunch"])

    def test_app_error_releases_lock_and_skips_relaunch(self):
        error = RuntimeError("App failed")
        backend = unittest.mock.Mock()
        backend.app.app_data_root.return_value = Path("/temporary")
        lock = backend.app.acquire_instance_lock.return_value
        lock.status = InstanceLockStatus.ACQUIRED
        events = []
        lock.release.side_effect = lambda: events.append("release")
        with patch.object(main_module, "get_backend", return_value=backend), patch.object(
            main_module.os, "getcwd", return_value="C:/startup"
        ), patch.object(main_module, "App", side_effect=error) as create_app:
            with self.assertRaises(RuntimeError) as raised:
                main_module.main()
        self.assertIs(raised.exception, error)
        create_app.assert_called_once_with(first_launch_welcome=True)
        lock.release.assert_called_once_with()
        backend.app.relaunch.assert_not_called()
        self.assertEqual(events, ["release"])

    def test_mainloop_error_releases_lock_and_skips_relaunch(self):
        error = RuntimeError("Tk failed")
        app = unittest.mock.Mock()
        app.mainloop.side_effect = error
        backend = unittest.mock.Mock()
        backend.app.app_data_root.return_value = Path("/temporary")
        lock = backend.app.acquire_instance_lock.return_value
        lock.status = InstanceLockStatus.ACQUIRED
        events = []
        lock.release.side_effect = lambda: events.append("release")
        with patch.object(main_module, "get_backend", return_value=backend), patch.object(
            main_module.os, "getcwd", return_value="C:/startup"
        ), patch.object(main_module, "App", return_value=app):
            with self.assertRaises(RuntimeError) as raised:
                main_module.main()
        self.assertIs(raised.exception, error)
        app.mainloop.assert_called_once_with()
        lock.release.assert_called_once_with()
        backend.app.relaunch.assert_not_called()
        self.assertEqual(events, ["release"])


if __name__ == "__main__":
    unittest.main()
