import unittest
from tkinter import filedialog
from unittest.mock import Mock, patch

from keyseq.presentation import file_dialog, modal
from keyseq.presentation.modal import state


class FileDialogEntryTests(unittest.TestCase):
    def setUp(self):
        state._file_dialogs = 0

    def tearDown(self):
        state._file_dialogs = 0

    def test_entries_forward_options_and_return_value_while_counted(self):
        for name in ("askopenfilename", "asksaveasfilename", "askdirectory"):
            for options in ({}, {"parent": None}, {"parent": object(), "initialdir": "chosen"}):
                with self.subTest(name=name, options=options):
                    result = object()

                    def show(**received):
                        self.assertTrue(modal.file_dialog_open())
                        self.assertEqual(state._file_dialogs, 1)
                        self.assertEqual(received, options)
                        return result

                    with patch.object(filedialog, name, side_effect=show) as native:
                        self.assertIs(getattr(file_dialog, name)(**options), result)
                    native.assert_called_once_with(**options)
                    self.assertEqual(state._file_dialogs, 0)
                    self.assertFalse(modal.file_dialog_open())

    def test_exceptions_propagate_and_clear_count(self):
        for name in ("askopenfilename", "asksaveasfilename", "askdirectory"):
            with self.subTest(name=name):
                error = RuntimeError("dialog failed")

                def show(**options):
                    self.assertTrue(modal.file_dialog_open())
                    self.assertEqual(state._file_dialogs, 1)
                    raise error

                with patch.object(filedialog, name, side_effect=show) as native:
                    with self.assertRaises(RuntimeError) as caught:
                        getattr(file_dialog, name)()
                native.assert_called_once_with()
                self.assertIs(caught.exception, error)
                self.assertEqual(state._file_dialogs, 0)
                self.assertFalse(modal.file_dialog_open())

    def test_nested_exception_preserves_outer_count(self):
        error = RuntimeError("inner failed")

        def inner(**options):
            self.assertEqual(state._file_dialogs, 2)
            self.assertTrue(modal.file_dialog_open())
            raise error

        def outer(**options):
            self.assertEqual(state._file_dialogs, 1)
            with self.assertRaises(RuntimeError) as caught:
                file_dialog.askdirectory()
            self.assertIs(caught.exception, error)
            self.assertEqual(state._file_dialogs, 1)
            self.assertTrue(modal.file_dialog_open())
            return "outer.json"

        with patch.object(filedialog, "askopenfilename", side_effect=outer) as open_file, \
                patch.object(filedialog, "askdirectory", side_effect=inner) as directory:
            self.assertEqual(file_dialog.askopenfilename(), "outer.json")
        open_file.assert_called_once_with()
        directory.assert_called_once_with()
        self.assertEqual(state._file_dialogs, 0)
        self.assertFalse(modal.file_dialog_open())

    def test_count_does_not_change_modal_presence_or_notify(self):
        for active in (False, True):
            with self.subTest(active=active):
                listener = Mock()

                def show(**options):
                    self.assertEqual(state._file_dialogs, 1)
                    self.assertTrue(modal.file_dialog_open())
                    self.assertEqual(modal.is_modal_active(), active)
                    return ""

                with patch.object(state, "_active_modals", [object()] if active else []), \
                        patch.object(state, "_message_boxes", 0), \
                        patch.object(state, "_modal_presence_listener", listener), \
                        patch.object(filedialog, "askopenfilename", side_effect=show) as native:
                    self.assertEqual(modal.is_modal_active(), active)
                    self.assertEqual(file_dialog.askopenfilename(), "")
                    native.assert_called_once_with()
                    self.assertEqual(modal.is_modal_active(), active)
                    self.assertEqual(state._file_dialogs, 0)
                    listener.assert_not_called()

    def test_leave_does_not_make_count_negative(self):
        modal.leave_file_dialog()
        self.assertEqual(state._file_dialogs, 0)
        self.assertFalse(modal.file_dialog_open())
