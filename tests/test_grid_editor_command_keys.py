"""Command-key handling for the grid editor without starting Tk."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

from keyseq.presentation.screen_grid.grid_editor_command_keys import GridEditorCommandKeys


class GridEditorCommandKeysTest(unittest.TestCase):
    def setUp(self):
        self.editor = Mock()
        self.panel = Mock()
        self.now = [1.0]
        self.keys = GridEditorCommandKeys(
            self.editor, self.panel, repeat_delay_ms=lambda: 500,
            clock=lambda: self.now[0],
        )

    def test_binds_editor_and_panel_for_command_press_and_escape(self):
        expected = [
            call("<Command-KeyPress>", self.keys.on_command_key),
            call("<Command-Escape>", self.keys.on_command_escape),
        ]
        self.assertEqual(self.editor.bind.call_args_list, expected)
        self.assertEqual(self.panel.bind.call_args_list, expected)

    def test_command_q_calls_tk_quit_once_and_returns_break(self):
        event = SimpleNamespace(keysym="q", keycode=12, state=0)
        self.assertEqual(self.keys.on_command_key(event), "break")
        self.editor.tk.call.assert_called_once_with("::tk::mac::Quit")

    def test_caps_lock_is_ignored_for_command_q(self):
        self.keys.on_command_key(SimpleNamespace(keysym="Q", keycode=12, state=0x2))
        self.editor.tk.call.assert_called_once_with("::tk::mac::Quit")

    def test_shift_control_or_option_prevents_quit(self):
        for state in (0x1, 0x4, 0x10):
            with self.subTest(state=state):
                self.keys.on_command_key(SimpleNamespace(keysym="q", keycode=12, state=state))
        self.editor.tk.call.assert_not_called()

    def test_other_key_and_command_escape_are_consumed_without_quit(self):
        self.assertEqual(self.keys.on_command_key(SimpleNamespace(keysym="w", keycode=13, state=0)), "break")
        self.assertEqual(
            self.keys.on_command_escape(SimpleNamespace(keysym="Escape", keycode=9, state=0)),
            "break",
        )
        self.assertTrue(self.keys.is_leftover_repeat(SimpleNamespace(keycode=9)))
        self.editor.tk.call.assert_not_called()

    def test_leftover_repeat_extends_deadline_and_expires(self):
        self.keys.on_command_key(SimpleNamespace(keysym="w", keycode=13, state=0))
        self.now[0] += 0.6
        repeat = SimpleNamespace(keycode=13)
        self.assertTrue(self.keys.is_leftover_repeat(repeat))
        self.now[0] += 0.6
        self.assertTrue(self.keys.is_leftover_repeat(repeat))
        self.now[0] += 0.701
        self.assertFalse(self.keys.is_leftover_repeat(repeat))

    def test_other_key_forgets_but_command_modifier_does_not(self):
        self.keys.on_command_key(SimpleNamespace(keysym="w", keycode=13, state=0))
        self.keys.on_command_key(SimpleNamespace(keysym="Meta_L", keycode=55, state=0))
        self.assertTrue(self.keys.is_leftover_repeat(SimpleNamespace(keycode=13)))
        self.assertFalse(self.keys.is_leftover_repeat(SimpleNamespace(keycode=14)))
        self.assertFalse(self.keys.is_leftover_repeat(SimpleNamespace(keycode=13)))

    def test_missing_keycode_is_never_a_leftover_repeat(self):
        self.keys.on_command_key(SimpleNamespace(keysym="w", keycode=13, state=0))
        self.assertFalse(self.keys.is_leftover_repeat(SimpleNamespace()))


if __name__ == "__main__":
    unittest.main()
