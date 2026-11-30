"""App を生成せず、モーダル通知からメニュー状態更新への配線を確認する。"""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from keyseq.presentation.app import App


class AppMenuItemStateWiringTests(unittest.TestCase):
    def test_modal_front_changed_updates_help_before_menu_item_state(self):
        calls = Mock()
        help_changed = Mock()
        app = SimpleNamespace(help=SimpleNamespace(on_modal_front_changed=help_changed))
        calls.attach_mock(help_changed, "help_changed")
        with patch("keyseq.presentation.app.apply_menu_item_state") as apply_state:
            calls.attach_mock(apply_state, "apply_state")

            App._on_modal_front_changed(app)

        self.assertEqual(calls.mock_calls, [call.help_changed(), call.apply_state(app)])

    def test_modal_presence_changed_applies_menu_item_state_before_topmost_policy(self):
        calls = Mock()
        app = SimpleNamespace(_apply_always_on_top=Mock())
        releases_topmost = Mock(return_value=True)
        backend = SimpleNamespace(window=SimpleNamespace(
            releases_topmost_during_modal=releases_topmost,
        ))
        with patch("keyseq.presentation.app.apply_menu_item_state") as apply_state, patch(
            "keyseq.infrastructure.os_backend.get_backend", return_value=backend,
        ) as get_backend:
            calls.attach_mock(apply_state, "apply_state")
            calls.attach_mock(get_backend, "get_backend")
            calls.attach_mock(releases_topmost, "releases_topmost")
            calls.attach_mock(app._apply_always_on_top, "apply_topmost")

            App._on_modal_presence_changed(app)

        self.assertEqual(calls.mock_calls, [
            call.apply_state(app), call.get_backend(),
            call.releases_topmost(), call.apply_topmost(),
        ])

    def test_modal_presence_changed_applies_menu_item_state_even_if_backend_raises(self):
        calls = Mock()
        app = SimpleNamespace(_apply_always_on_top=Mock())
        with patch("keyseq.presentation.app.apply_menu_item_state") as apply_state, patch(
            "keyseq.infrastructure.os_backend.get_backend",
            side_effect=RuntimeError("policy unavailable"),
        ) as get_backend, self.assertLogs("keyseq.presentation.app", level="ERROR"):
            calls.attach_mock(apply_state, "apply_state")
            calls.attach_mock(get_backend, "get_backend")
            calls.attach_mock(app._apply_always_on_top, "apply_topmost")

            App._on_modal_presence_changed(app)

        self.assertEqual(calls.mock_calls, [call.apply_state(app), call.get_backend()])
        app._apply_always_on_top.assert_not_called()


if __name__ == "__main__":
    unittest.main()
