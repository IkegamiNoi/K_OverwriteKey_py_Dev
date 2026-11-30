"""Tk を作らず Menu の再帰更新とヘルプの実行時判定を確認する。"""

import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation.views import menu_item_state


class FakeMenu:
    def __init__(self, *entries):
        self.entries = entries
        self.entryconfigure = Mock()

    def index(self, index):
        assert index == "end"
        return len(self.entries) - 1 if self.entries else None

    def type(self, index):
        return self.entries[index][0]

    def entrycget(self, index, option):
        value = self.entries[index][1][option]
        return str(value) if option == "menu" else value

    def nametowidget(self, name):
        return next(options["menu"] for kind, options in self.entries
                    if kind == "cascade" and str(options["menu"]) == name)


class MenuItemStateTests(unittest.TestCase):
    def setUp(self):
        self.inner = object()
        self.functions = {}
        for name, value in (
            ("is_modal_active", False), ("message_box_open", False),
            ("app_minimized", False), ("innermost_modal", self.inner),
            ("front_modal", self.inner),
        ):
            patcher = patch.object(menu_item_state.modal, name, return_value=value)
            self.functions[name] = patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(menu_item_state.tk_platform, "is_aqua", return_value=True)
        self.is_aqua = patcher.start()
        self.addCleanup(patcher.stop)
        self.nested = FakeMenu(("radiobutton", {"label": "radio"}))
        self.file = FakeMenu(
            ("tearoff", {}), ("command", {"label": "save"}),
            ("separator", {}), ("command", {"label": "exit"}),
        )
        self.settings = FakeMenu(
            ("checkbutton", {"label": "check"}),
            ("cascade", {"label": "nested", "menu": self.nested}),
            ("command", {"label": "guide"}),
        )
        self.help = FakeMenu(*(("command", {"label": label})
                               for label in ("guide", "faq", "license")))
        self.menubar = FakeMenu(*(("cascade", {"label": label, "menu": menu})
                                  for label, menu in (
                                      ("file", self.file), ("settings", self.settings),
                                      ("help", self.help),
                                  )))
        self.app = SimpleNamespace(
            menubar=self.menubar, quit_flow=SimpleNamespace(in_progress=False),
            help=SimpleNamespace(open=Mock()),
            menu_exempt_items={
                "quit": ((self.file, "exit"),),
                "help": ((self.help, "guide"), (self.help, "faq")),
            },
        )

    def _assert_states(self, restricted=False, help_allowed=False):
        for menu in (self.file, self.settings, self.nested, self.help):
            expected = []
            for i, (kind, options) in enumerate(menu.entries):
                if kind in ("separator", "tearoff"):
                    continue
                enabled = (not restricted or (menu is self.file and options["label"] == "exit")
                           or (menu is self.help and i < 2 and help_allowed))
                expected.append(unittest.mock.call(i, state="normal" if enabled else "disabled"))
            self.assertGreater(menu.entryconfigure.call_count, 0)
            self.assertEqual(menu.entryconfigure.call_args_list, expected)
        self.menubar.entryconfigure.assert_not_called()

    def test_non_aqua_does_not_configure_entries(self):
        self.is_aqua.return_value = False
        menu_item_state.apply_menu_item_state(self.app)
        self.is_aqua.assert_called_once_with(self.app)
        for menu in (self.menubar, self.file, self.settings, self.nested, self.help):
            menu.entryconfigure.assert_not_called()

    def test_unrestricted_sets_all_items_normal_and_skips_separator_and_tearoff(self):
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states()

    def test_modal_allows_quit_and_help_and_disables_nested_items(self):
        self.functions["is_modal_active"].return_value = True
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states(restricted=True, help_allowed=True)

    def test_inner_without_help_follow_disables_help(self):
        self.functions["is_modal_active"].return_value = True
        self.functions["front_modal"].return_value = object()
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states(restricted=True)

    def test_message_box_disables_help(self):
        self.functions["is_modal_active"].return_value = True
        self.functions["message_box_open"].return_value = True
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states(restricted=True)

    def test_quit_flow_without_modal_only_allows_quit(self):
        self.app.quit_flow.in_progress = True
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states(restricted=True)

    def test_restriction_removed_restores_all_items(self):
        self.app.quit_flow.in_progress = True
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states(restricted=True)
        for menu in (self.file, self.settings, self.nested, self.help):
            menu.entryconfigure.reset_mock()
        self.app.quit_flow.in_progress = False
        menu_item_state.apply_menu_item_state(self.app)
        self._assert_states()

    def test_missing_menubar_or_quit_flow_is_ignored(self):
        for name in ("menubar", "quit_flow"):
            with self.subTest(name=name):
                app = SimpleNamespace(**{key: value for key, value in vars(self.app).items()
                                         if key != name})
                menu_item_state.apply_menu_item_state(app)
                self.is_aqua.assert_called_with(app)
        self.assertEqual(self.is_aqua.call_count, 2)
        self.file.entryconfigure.assert_not_called()

    def test_destroyed_menu_tcl_error_is_absorbed(self):
        self.file.entryconfigure.side_effect = tk.TclError("destroyed")
        menu_item_state.apply_menu_item_state(self.app)
        self.file.entryconfigure.assert_called_once_with(1, state="normal")
        self.assertGreater(self.help.entryconfigure.call_count, 0)

    def test_help_requires_an_innermost_modal(self):
        self.functions["is_modal_active"].return_value = True
        self.functions["innermost_modal"].return_value = None
        self.assertFalse(menu_item_state.help_allowed_during_modal(self.app))
        self.functions["innermost_modal"].assert_called_once_with()

    def test_open_help_drops_each_blocking_condition(self):
        for condition in ("message_box_open", "app_minimized", "quit", "no_help_follow"):
            with self.subTest(condition=condition):
                self.app.help.open.reset_mock()
                self.functions["message_box_open"].return_value = condition == "message_box_open"
                self.functions["app_minimized"].return_value = condition == "app_minimized"
                self.app.quit_flow.in_progress = condition == "quit"
                self.functions["front_modal"].return_value = (
                    object() if condition == "no_help_follow" else self.inner
                )
                self.functions["message_box_open"].reset_mock()
                menu_item_state.open_help_during_modal(self.app, "guide")
                self.functions["message_box_open"].assert_called_once_with()
                self.app.help.open.assert_not_called()

    def test_open_help_opens_once_when_allowed(self):
        menu_item_state.open_help_during_modal(self.app, "faq")
        self.app.help.open.assert_called_once_with("faq")

    def test_open_help_opens_if_modal_closed_before_execution(self):
        self.functions["innermost_modal"].return_value = None
        menu_item_state.open_help_during_modal(self.app, "guide")
        self.app.help.open.assert_called_once_with("guide")

    def test_open_help_runs_inner_before_open_before_help(self):
        events = []
        with patch.object(menu_item_state.help_button, "run_before_open",
                          side_effect=lambda dialog: events.append(("before", dialog))):
            self.app.help.open.side_effect = lambda tab: events.append(("open", tab))
            menu_item_state.open_help_during_modal(self.app, "faq")
        self.assertEqual(events, [("before", self.inner), ("open", "faq")])

    def test_open_help_drops_do_not_run_before_open(self):
        for condition in ("message_box_open", "app_minimized", "quit", "no_help_follow"):
            with self.subTest(condition=condition):
                self.functions["message_box_open"].return_value = condition == "message_box_open"
                self.functions["app_minimized"].return_value = condition == "app_minimized"
                self.app.quit_flow.in_progress = condition == "quit"
                self.functions["front_modal"].return_value = (
                    object() if condition == "no_help_follow" else self.inner
                )
                with patch.object(menu_item_state.help_button, "run_before_open") as callback:
                    menu_item_state.open_help_during_modal(self.app, "guide")
                callback.assert_not_called()
        self.app.help.open.assert_not_called()

    def test_open_help_survives_before_open_exception(self):
        with patch.object(menu_item_state.help_button, "run_before_open",
                          side_effect=RuntimeError("capture stop failed")) as callback:
            menu_item_state.open_help_during_modal(self.app, "guide")
        callback.assert_called_once_with(self.inner)
        self.app.help.open.assert_called_once_with("guide")


if __name__ == "__main__":
    unittest.main()
