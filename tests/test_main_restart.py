import unittest
from unittest.mock import patch

import main as main_module
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


class MainRestartTest(unittest.TestCase):
    def _run_main(self, restart_requested, relaunch_result=None):
        events = []
        app = unittest.mock.Mock()
        app.restart_requested = restart_requested
        app.mainloop.side_effect = lambda: events.append("mainloop")
        backend = unittest.mock.Mock()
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
        self.assertEqual(events, ["mainloop", "finish_switch", "relaunch"])
        showerror.assert_not_called()

        _app, relaunch, finish_switch, _showerror, events = self._run_main(False)
        relaunch.assert_not_called()
        finish_switch.assert_called_once_with()
        self.assertEqual(events, ["mainloop", "finish_switch"])

    def test_relaunch_failure_is_shown(self):
        error = OSError("denied")
        _app, relaunch, finish_switch, showerror, events = self._run_main(True, error)
        finish_switch.assert_called_once_with()
        relaunch.assert_called_once_with("C:/startup")
        showerror.assert_called_once_with(
            tr("dialog.language_restart.title"),
            tr("dialog.language_restart.failed", error=error),
        )
        self.assertEqual(events, ["mainloop", "finish_switch", "relaunch"])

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


if __name__ == "__main__":
    unittest.main()
