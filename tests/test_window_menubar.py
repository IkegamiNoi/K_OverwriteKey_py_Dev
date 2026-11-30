"""Tk を起動せず、付属窓のメニュー共有を確認する。"""

import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation import window_menubar


class WindowMenubarTests(unittest.TestCase):
    def setUp(self):
        for name, value in (("_menu", None), ("_windows", [])):
            patcher = patch.object(window_menubar, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        aqua_patch = patch.object(window_menubar.tk_platform, "is_aqua", return_value=True)
        self.is_aqua = aqua_patch.start()
        self.addCleanup(aqua_patch.stop)
        self.menu = Mock(spec=tk.Menu)
        self.menu.winfo_exists.return_value = 1
        self.window = Mock(spec=tk.Toplevel)
        self.window.winfo_exists.return_value = 1
        self.window.overrideredirect.return_value = False

    def test_non_aqua_does_not_attach(self):
        window_menubar.register(self.menu)
        self.is_aqua.return_value = False
        window_menubar.attach(self.window)
        self.is_aqua.assert_called_once_with(self.window)
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [])

    def test_no_registered_menu_does_not_attach(self):
        window_menubar.attach(self.window)
        self.is_aqua.assert_called_once_with(self.window)
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [])

    def test_destroyed_menu_does_not_attach(self):
        window_menubar.register(self.menu)
        self.menu.winfo_exists.return_value = 0
        window_menubar.attach(self.window)
        self.menu.winfo_exists.assert_called_once_with()
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [])

    def test_overrideredirect_does_not_attach(self):
        window_menubar.register(self.menu)
        self.window.overrideredirect.return_value = True
        window_menubar.attach(self.window)
        self.window.overrideredirect.assert_called_once_with()
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [])

    def test_attach_remembers_window_only_once(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        self.window.config.assert_called_once_with(menu=self.menu)
        self.window.bind.assert_called_once()
        self.assertEqual(self.window.bind.call_args.args[0], "<Destroy>")
        self.assertEqual(self.window.bind.call_args.kwargs, {"add": "+"})
        self.window.config.reset_mock()
        window_menubar.attach(self.window)
        self.window.config.assert_called_once_with(menu=self.menu)
        self.window.bind.assert_called_once()
        self.assertEqual(window_menubar._windows, [self.window])

    def test_own_destroy_forgets_window_but_child_destroy_does_not(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        self.window.bind.assert_called_once()
        on_destroy = self.window.bind.call_args.args[1]
        on_destroy(SimpleNamespace(widget=object()))
        self.assertEqual(window_menubar._windows, [self.window])
        on_destroy(SimpleNamespace(widget=self.window))
        self.assertEqual(window_menubar._windows, [])

    def test_replacement_defers_reattach_and_forgets_destroyed_window(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        destroyed = Mock(spec=tk.Toplevel)
        destroyed.overrideredirect.return_value = False
        window_menubar.attach(destroyed)
        destroyed.config.assert_called_once_with(menu=self.menu)
        destroyed.winfo_exists.return_value = 0
        self.window.config.reset_mock()
        destroyed.config.reset_mock()
        replacement = Mock(spec=tk.Menu)
        replacement.winfo_exists.return_value = 1

        window_menubar.register(replacement)

        replacement.after.assert_called_once_with(0, window_menubar._reattach)
        self.window.config.assert_not_called()
        destroyed.config.assert_not_called()
        replacement.after.call_args.args[1]()
        self.window.config.assert_called_once_with(menu=replacement)
        destroyed.winfo_exists.assert_called_once_with()
        destroyed.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [self.window])

    def test_first_and_same_registration_do_not_schedule_reattach(self):
        window_menubar.register(self.menu)
        self.assertIs(window_menubar._menu, self.menu)
        self.menu.after.assert_not_called()
        window_menubar.register(self.menu)
        self.assertIs(window_menubar._menu, self.menu)
        self.menu.after.assert_not_called()

    def test_deferred_reattach_uses_latest_registration(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        replacement = Mock(spec=tk.Menu)
        latest = Mock(spec=tk.Menu)
        latest.winfo_exists.return_value = 1
        window_menubar.register(replacement)
        window_menubar.register(latest)
        self.window.config.reset_mock()
        replacement.after.assert_called_once()
        replacement.after.call_args.args[1]()
        self.window.config.assert_called_once_with(menu=latest)

    def test_attach_absorbs_tcl_errors(self):
        window_menubar.register(self.menu)
        for target, method in (
            (window_menubar.tk_platform, "is_aqua"),
            (self.menu, "winfo_exists"),
            (self.window, "overrideredirect"),
            (self.window, "config"),
            (self.window, "bind"),
        ):
            with self.subTest(method=method):
                with patch.object(target, method, side_effect=tk.TclError("destroyed")) as failing:
                    window_menubar.attach(self.window)
                failing.assert_called_once()
                self.assertEqual(window_menubar._windows, [])

    def test_register_absorbs_after_tcl_error(self):
        window_menubar.register(self.menu)
        replacement = Mock(spec=tk.Menu)
        replacement.after.side_effect = tk.TclError("destroyed menu")
        window_menubar.register(replacement)
        replacement.after.assert_called_once_with(0, window_menubar._reattach)
        self.assertIs(window_menubar._menu, replacement)

    def test_reattach_forgets_window_when_existence_check_raises(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        self.window.config.reset_mock()
        self.window.winfo_exists.side_effect = tk.TclError("destroyed window")
        replacement = Mock(spec=tk.Menu)
        window_menubar.register(replacement)
        replacement.after.assert_called_once()
        replacement.after.call_args.args[1]()
        self.window.winfo_exists.assert_called_once_with()
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [])

    def test_reattach_absorbs_destroyed_menu_tcl_error(self):
        window_menubar.register(self.menu)
        window_menubar.attach(self.window)
        self.window.config.reset_mock()
        replacement = Mock(spec=tk.Menu)
        replacement.winfo_exists.side_effect = tk.TclError("destroyed menu")
        window_menubar.register(replacement)
        replacement.after.assert_called_once()
        replacement.after.call_args.args[1]()
        replacement.winfo_exists.assert_called_once_with()
        self.window.config.assert_not_called()
        self.assertEqual(window_menubar._windows, [self.window])
