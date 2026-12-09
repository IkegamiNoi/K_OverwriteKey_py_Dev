import unittest
from unittest.mock import Mock

from keyseq.presentation.app import App


class StartupRevealTests(unittest.TestCase):
    def test_reveal_is_idempotent_and_cancels_fallback(self) -> None:
        app = Mock()
        app._startup_window_revealed = False
        app._startup_reveal_after_id = "fallback-id"

        App.reveal_startup_window(app)
        App.reveal_startup_window(app)

        app.attributes.assert_called_once_with("-alpha", 1.0)
        app.after_cancel.assert_called_once_with("fallback-id")
        self.assertIsNone(app._startup_reveal_after_id)

    def test_reveal_without_fallback_does_not_cancel(self) -> None:
        app = Mock()
        app._startup_window_revealed = False
        app._startup_reveal_after_id = None

        App.reveal_startup_window(app)

        app.attributes.assert_called_once_with("-alpha", 1.0)
        app.after_cancel.assert_not_called()


if __name__ == "__main__":
    unittest.main()
