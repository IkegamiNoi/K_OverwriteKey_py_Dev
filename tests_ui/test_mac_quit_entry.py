import tkinter as tk
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.presentation import file_dialog, modal
from keyseq.presentation.controllers.mac_quit_entry import (
    install_mac_quit_entry,
    make_mac_quit_handler,
)
from keyseq.presentation.views.menu_command_queue import MenuCommandQueue


class MacQuitEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        modal.state._file_dialogs = 0
        modal.state._message_boxes = 0
        self.app = SimpleNamespace(
            tk=self.__class__.root.tk, winfo_exists=self.__class__.root.winfo_exists,
            _closing=False, quit_flow=SimpleNamespace(
                in_progress=False, request_quit=Mock()
            ), menu_commands=MenuCommandQueue(self.__class__.root),
        )
        self.patchers = []

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.app.menu_commands.cancel_all()
        try:
            self.__class__.root.tk.deletecommand("::tk::mac::Quit")
        except tk.TclError:
            pass
        modal.state._file_dialogs = 0
        modal.state._message_boxes = 0

    def _patch(self, target, name=None, **kwargs):
        patcher = patch(target, **kwargs) if name is None else patch.object(target, name, **kwargs)
        self.patchers.append(patcher)
        return patcher.start()

    def _pump_until(self, condition, timeout=2.0):
        deadline = time.monotonic() + timeout
        while not condition() and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.root.update()
        self.assertTrue(condition(), "condition was not met before timeout")

    def _pump_for(self, duration):
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)

    def _install(self):
        self._patch("keyseq.presentation.controllers.mac_quit_entry.is_aqua", return_value=True)
        self._patch("keyseq.presentation.views.menu_command_queue.is_aqua", return_value=True)
        install_mac_quit_entry(self.app)

    def test_registers_native_quit_command(self):
        self._install()
        self.root.tk.call("::tk::mac::Quit")
        self.assertEqual(len(self.app.menu_commands.commands), 1)
        self.assertTrue(self.app.menu_commands.commands[0]._is_quit_command)

    def test_does_not_register_off_aqua(self):
        self.app.tk = Mock()
        self._patch("keyseq.presentation.controllers.mac_quit_entry.is_aqua", return_value=False)
        install_mac_quit_entry(self.app)
        self.app.tk.createcommand.assert_not_called()

    def test_modal_deferral_calls_quit_immediately(self):
        self._install()
        self._patch(modal, "is_modal_active", return_value=True)
        self.root.tk.call("::tk::mac::Quit")
        self.app.quit_flow.request_quit.assert_called_once_with()

    def test_rejects_inactive_or_busy_app(self):
        for configure in (
            lambda: self._patch(modal, "window_alive", return_value=False),
            lambda: setattr(self.app.quit_flow, "in_progress", True),
            lambda: setattr(self.app, "_closing", True),
            lambda: self._patch(modal, "message_box_open", return_value=True),
            lambda: self._patch(modal, "file_dialog_open", return_value=True),
        ):
            self.app.quit_flow.in_progress = False
            self.app._closing = False
            self._install()
            configure()
            before = len(self.app.menu_commands.commands)
            self.root.tk.call("::tk::mac::Quit")
            self.assertEqual(len(self.app.menu_commands.commands), before)
            self.app.quit_flow.request_quit.assert_not_called()
            self.tearDown()
            self.setUp()

    def test_rejects_late_quit_during_running_command(self):
        self._install()
        events = []

        def active_command():
            self.app._closing = True
            self.root.tk.call("::tk::mac::Quit")
            self.app._closing = False
            events.append(True)

        self.app.menu_commands.commands.append(active_command)
        self.app.menu_commands._schedule(0)
        self.root.update()
        self.assertEqual(events, [True])
        self.app.quit_flow.request_quit.assert_not_called()

    def test_nested_file_dialog_rejects_until_outer_returns(self):
        self._install()
        with patch("keyseq.presentation.file_dialog._filedialog.askdirectory", side_effect=RuntimeError):
            with patch("keyseq.presentation.file_dialog._filedialog.askopenfilename") as outer:
                def nested(**_kwargs):
                    with self.assertRaises(RuntimeError):
                        file_dialog.askdirectory()
                    self.root.tk.call("::tk::mac::Quit")
                    return ""
                outer.side_effect = nested
                file_dialog.askopenfilename()
        self.assertEqual(modal.state._file_dialogs, 0)
        self.assertEqual(len(self.app.menu_commands.commands), 0)
        self.root.tk.call("::tk::mac::Quit")
        self.assertEqual(len(self.app.menu_commands.commands), 1)
        self.assertTrue(self.app.menu_commands.commands[0]._is_quit_command)

    def test_handler_absorbs_entry_exception(self):
        handler = make_mac_quit_handler(self.app, Mock(side_effect=RuntimeError("fail")))
        handler()

    def test_queue_waits_for_file_dialog_and_then_runs(self):
        self._patch("keyseq.presentation.views.menu_command_queue.is_aqua", return_value=True)
        command = Mock()
        enqueue = self.app.menu_commands.defer_quit(command)
        enqueue()
        modal.state._file_dialogs = 1
        self._pump_for(0.15)
        command.assert_not_called()
        modal.state._file_dialogs = 0
        self._pump_until(lambda: command.called)
        command.assert_called_once_with()

        ordinary = Mock()
        self.app.menu_commands.defer_quit(ordinary)()
        self._pump_until(lambda: ordinary.called)
        ordinary.assert_called_once_with()

    def test_rejects_quit_while_capture_accepts_command(self):
        accepts_command = self._patch(
            "keyseq.presentation.controllers.mac_quit_entry.key_capture_ime.capture_accepts_command",
            return_value=True,
        )
        entry = Mock()
        handler = make_mac_quit_handler(self.app, entry)

        handler()
        entry.assert_not_called()

        accepts_command.return_value = False
        handler()
        entry.assert_called_once_with()
