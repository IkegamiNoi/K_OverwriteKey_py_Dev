"""グリッド編集窓のポインタによる入力先切替を UI なしで検査する。"""

import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation import modal
from keyseq.presentation.screen_grid.grid_editor_pointer_focus import install_pointer_focus


class GridEditorPointerFocusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.editor = Mock()
        self.editor.winfo_exists.return_value = True
        self.editor.winfo_viewable.return_value = True
        self.editor.canvas = Mock()
        self.panel = Mock()
        self.panel.winfo_viewable.return_value = True
        self.panel.winfo_rootx.return_value = 100
        self.panel.winfo_rooty.return_value = 200
        self.panel.winfo_width.return_value = 40
        self.panel.winfo_height.return_value = 30
        self.callbacks = []

        def schedule(delay, callback):
            self.callbacks.append((delay, callback))
            return "after-id"

        self.editor.after.side_effect = schedule
        self.innermost = self.editor
        self.message_open = False
        self.mocks = {
            "innermost_modal": Mock(side_effect=lambda: self.innermost),
            "message_box_open": Mock(side_effect=lambda: self.message_open),
            "is_own_process_foreground": Mock(return_value=True),
            "app_minimized": Mock(return_value=False),
        }
        self.patcher = patch.multiple(modal, **self.mocks)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def start(self, *, interval_ms=50):
        install_pointer_focus(self.editor, self.panel, interval_ms=interval_ms)
        self.assertEqual(len(self.callbacks), 1)
        self.assertEqual(self.callbacks[0][0], interval_ms)

    def tick(self, x, y):
        _, callback = self.callbacks.pop(0)
        self.editor.winfo_pointerxy.return_value = (x, y)
        callback()

    def test_pointer_enter_and_leave_focus_only_on_transitions(self):
        self.start()

        self.tick(110, 210)
        self.panel.focus_force.assert_called_once_with()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)

        self.tick(111, 211)
        self.panel.focus_force.assert_called_once_with()
        self.editor.canvas.focus_force.assert_not_called()

        self.tick(99, 210)
        self.editor.canvas.focus_force.assert_called_once_with()
        self.panel.focus_force.assert_called_once_with()

        self.tick(98, 210)
        self.editor.canvas.focus_force.assert_called_once_with()

    def test_panel_rectangle_uses_inclusive_origin_and_exclusive_far_edges(self):
        self.start()

        self.tick(100, 200)
        self.panel.focus_force.assert_called_once_with()
        self.tick(139, 229)
        self.panel.focus_force.assert_called_once_with()
        self.tick(140, 215)
        self.editor.canvas.focus_force.assert_called_once_with()

    def test_non_innermost_modal_does_not_check_pointer_or_update_transition(self):
        self.start()
        self.innermost = Mock()

        self.tick(110, 210)

        # The monitor ran and scheduled its next check, but did not inspect or focus.
        self.mocks["innermost_modal"].assert_called_once_with()
        self.editor.winfo_pointerxy.assert_not_called()
        self.panel.focus_force.assert_not_called()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)

        self.innermost = self.editor
        self.tick(110, 210)
        self.panel.focus_force.assert_called_once_with()

    def test_message_box_does_not_check_pointer_or_update_transition(self):
        self.start()
        self.message_open = True

        self.tick(110, 210)

        self.mocks["message_box_open"].assert_called_once_with()
        self.editor.winfo_pointerxy.assert_not_called()
        self.panel.focus_force.assert_not_called()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)

        self.message_open = False
        self.tick(110, 210)
        self.panel.focus_force.assert_called_once_with()

    def test_destroyed_editor_stops_without_pointer_check_or_reschedule(self):
        self.start()
        self.editor.winfo_exists.return_value = False

        _, callback = self.callbacks.pop(0)
        callback()

        self.editor.winfo_exists.assert_called_once_with()
        self.editor.winfo_pointerxy.assert_not_called()
        self.editor.after.assert_called_once()
        self.assertEqual(self.callbacks, [])

    def test_tcl_error_stops_monitor(self):
        self.start()
        self.editor.winfo_pointerxy.side_effect = tk.TclError("destroyed")

        _, callback = self.callbacks.pop(0)
        callback()

        self.editor.winfo_pointerxy.assert_called_once_with()
        self.assertEqual(self.callbacks, [])
        self.editor.after.assert_called_once()

    def test_non_tcl_error_propagates(self):
        self.start()
        error = RuntimeError("unexpected")
        self.editor.winfo_pointerxy.side_effect = error

        _, callback = self.callbacks.pop(0)
        with self.assertRaisesRegex(RuntimeError, "unexpected"):
            callback()

        self.assertEqual(self.callbacks, [])

    def test_background_pauses_transition_until_foreground_returns(self):
        self.start()
        self.mocks["is_own_process_foreground"].return_value = False

        self.tick(110, 210)

        self.panel.focus_force.assert_not_called()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)

        self.mocks["is_own_process_foreground"].return_value = True
        self.tick(110, 210)
        self.panel.focus_force.assert_called_once_with()

    def test_minimized_or_hidden_panel_pauses_transition(self):
        self.start()
        self.mocks["app_minimized"].return_value = True

        self.tick(110, 210)

        self.panel.focus_force.assert_not_called()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)

        self.mocks["app_minimized"].return_value = False
        self.panel.winfo_viewable.return_value = False
        self.tick(110, 210)
        self.panel.focus_force.assert_not_called()
        self.editor.canvas.focus_force.assert_not_called()
        self.assertEqual(len(self.callbacks), 1)


if __name__ == "__main__":
    unittest.main()
