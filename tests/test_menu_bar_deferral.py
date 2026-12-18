from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import tkinter as tk

from keyseq.presentation.views.menu_bar import _toggle_physical_labels, build_menu_bar
from keyseq.shared.i18n import available_languages


class MenuBarDeferralTests(unittest.TestCase):
    def test_menu_commands_and_language_radios_are_deferred_only(self):
        menus = []
        class FakeMenu:
            def __init__(self, *args, **kwargs):
                self.entries = []
                menus.append(self)
            def add_command(self, **kwargs): self.entries.append(("command", kwargs))
            def add_checkbutton(self, **kwargs): self.entries.append(("checkbutton", kwargs))
            def add_radiobutton(self, **kwargs): self.entries.append(("radiobutton", kwargs))
            def add_separator(self): self.entries.append(("separator", {}))
            def add_cascade(self, **kwargs): self.entries.append(("cascade", kwargs))

        deferred = []
        deferred_quits = []
        app = SimpleNamespace(
            menu_commands=SimpleNamespace(
                defer=lambda callback: deferred.append(callback) or (lambda: None),
                defer_quit=lambda callback: deferred_quits.append(callback) or (lambda: None),
            ),
            quit_flow=SimpleNamespace(request_quit=Mock()),
            keymap_set_io=SimpleNamespace(**{name: Mock() for name in ("new_config", "save_keymap_set", "save_as", "load_keymap_set_from", "import_config", "export_config", "set_startup_keymap_set", "restore_default")}),
            keymap_set_history_io=SimpleNamespace(open_history_dialog=Mock()),
            reference_cleanup_io=SimpleNamespace(run_cleanup=Mock()),
            orphan_sweep_io=SimpleNamespace(run_sweep=Mock()),
            quarantine_manage_io=SimpleNamespace(manage_quarantine=Mock()),
            layout=SimpleNamespace(**{name: Mock() for name in ("open_keyboard_window", "add_external_keyboard_layout", "delete_keyboard_layout")}),
            ui_vars=SimpleNamespace(keyboard_show_physical_key_labels_var=Mock(), ui_font_delta_var=Mock(), ui_language_var=Mock(), scroll_invert_vertical_var=Mock(), scroll_invert_horizontal_var=Mock()),
            open_preset_manager=Mock(), on_close=Mock(), set_ui_font_delta=Mock(), set_ui_language=Mock(), set_scroll_invert=Mock(),
            help=SimpleNamespace(open=Mock()), license=SimpleNamespace(open=Mock()), third_party_license=SimpleNamespace(open=Mock()),
            config=Mock(), tk=Mock(),
        )
        with patch.object(tk, "Menu", FakeMenu):
            build_menu_bar(app)

        entries = [entry for menu in menus for entry in menu.entries]
        commands = [options for kind, options in entries if kind == "command"]
        language_radios = [options for menu in menus for kind, options in menu.entries
                           if kind == "radiobutton" and options["variable"] is app.ui_vars.ui_language_var]
        font_radios = [options for menu in menus for kind, options in menu.entries
                       if kind == "radiobutton" and options["variable"] is app.ui_vars.ui_font_delta_var]
        physical_checks = [options for kind, options in entries
                           if kind == "checkbutton" and options["variable"] is app.ui_vars.keyboard_show_physical_key_labels_var]
        scroll_variables = (app.ui_vars.scroll_invert_vertical_var, app.ui_vars.scroll_invert_horizontal_var)
        scroll_checks = [options for kind, options in entries
                         if kind == "checkbutton" and any(options["variable"] is variable for variable in scroll_variables)]
        self.assertEqual(len(deferred), len(commands) - 1 + len(language_radios) + len(scroll_checks))
        self.assertEqual(deferred_quits, [app.quit_flow.request_quit])
        self.assertEqual(len(language_radios), len(available_languages()))
        self.assertEqual(len(font_radios), 7)
        self.assertEqual(len(physical_checks), 1)
        self.assertEqual(len(scroll_checks), 2)
        self.assertEqual(len(deferred), 24 + len(available_languages()))

    def test_physical_label_value_is_captured_then_saved_even_if_path_changes(self):
        scheduled = []
        variable = Mock()
        variable.get.return_value = True
        app = SimpleNamespace(
            keymap_set_path="first.json",
            layout=SimpleNamespace(
                persist_keyboard_show_physical_key_labels=Mock(),
            ),
            ui_vars=SimpleNamespace(keyboard_show_physical_key_labels_var=variable),
            menu_commands=SimpleNamespace(defer=lambda callback: lambda: scheduled.append(callback)),
        )
        app.layout.persist_keyboard_show_physical_key_labels(False)
        app.layout.persist_keyboard_show_physical_key_labels.assert_called_once_with(False)
        app.layout.persist_keyboard_show_physical_key_labels.reset_mock()
        _toggle_physical_labels(app)
        variable.get.assert_called_once_with()
        app.layout.persist_keyboard_show_physical_key_labels.assert_not_called()
        app.keymap_set_path = "second.json"
        scheduled[0]()
        app.layout.persist_keyboard_show_physical_key_labels.assert_called_once_with(True)

    def test_physical_label_saved_value_is_deferred_without_applying_first(self):
        scheduled = []
        app = SimpleNamespace(
            keymap_set_path="same.json",
            layout=SimpleNamespace(persist_keyboard_show_physical_key_labels=Mock()),
            ui_vars=SimpleNamespace(keyboard_show_physical_key_labels_var=Mock()),
            menu_commands=SimpleNamespace(defer=lambda callback: lambda: scheduled.append(callback)),
        )
        app.ui_vars.keyboard_show_physical_key_labels_var.get.return_value = False
        app.layout.persist_keyboard_show_physical_key_labels(True)
        app.layout.persist_keyboard_show_physical_key_labels.assert_called_once_with(True)
        app.layout.persist_keyboard_show_physical_key_labels.reset_mock()
        _toggle_physical_labels(app)
        app.layout.persist_keyboard_show_physical_key_labels.assert_not_called()
        scheduled[0]()
        app.layout.persist_keyboard_show_physical_key_labels.assert_called_once_with(False)

    def test_build_menu_bar_registers_created_menubar(self):
        app = Mock()
        menubar = Mock(spec=tk.Menu)
        with (
            patch.object(tk, "Menu", return_value=menubar) as create_menu,
            patch("keyseq.presentation.views.menu_bar.window_menubar.register") as register,
        ):
            build_menu_bar(app)
        self.assertGreater(create_menu.call_count, 0)
        self.assertIs(app.menubar, menubar)
        app.config.assert_called_once_with(menu=menubar)
        register.assert_called_once_with(menubar)

    def test_aqua_modal_guide_uses_after_without_calling_deferred(self):
        app = Mock()
        menus = [Mock(spec=tk.Menu) for _ in range(8)]
        deferred = Mock()
        app.menu_commands.defer.return_value = deferred
        with (
            patch.object(tk, "Menu", side_effect=menus),
            patch("keyseq.presentation.views.menu_bar.window_menubar.register"),
            patch("keyseq.presentation.views.menu_bar.menu_item_state.apply_menu_item_state"),
            patch("keyseq.presentation.views.menu_bar.is_aqua", return_value=True),
            patch("keyseq.presentation.views.menu_bar.modal.is_modal_active", return_value=True),
            patch("keyseq.presentation.views.menu_bar.menu_item_state.open_help_during_modal") as open_help,
        ):
            build_menu_bar(app)
            guide_command = menus[-2].add_command.call_args_list[0].kwargs["command"]
            deferred.reset_mock()
            app.after.reset_mock()
            guide_command()
            app.after.assert_called_once()
            self.assertEqual(app.after.call_args.args[0], 0)
            deferred.assert_not_called()
            app.after.call_args.args[1]()
            open_help.assert_called_once_with(app, "guide")

    def test_nonmodal_guide_calls_deferred_without_rebuilding_it(self):
        app = Mock()
        menus = [Mock(spec=tk.Menu) for _ in range(8)]
        deferred = Mock()
        app.menu_commands.defer.return_value = deferred
        with (
            patch.object(tk, "Menu", side_effect=menus),
            patch("keyseq.presentation.views.menu_bar.window_menubar.register"),
            patch("keyseq.presentation.views.menu_bar.menu_item_state.apply_menu_item_state"),
            patch("keyseq.presentation.views.menu_bar.is_aqua", return_value=True),
            patch("keyseq.presentation.views.menu_bar.modal.is_modal_active", return_value=False),
        ):
            build_menu_bar(app)
            guide_command = menus[-2].add_command.call_args_list[0].kwargs["command"]
            callback = app.menu_commands.defer.call_args_list[-6].args[0]
            app.menu_commands.defer.reset_mock()
            deferred.reset_mock()
            app.after.reset_mock()
            guide_command()
            deferred.assert_called_once_with()
            app.menu_commands.defer.assert_not_called()
            app.after.assert_not_called()
            callback()
            app.help.open.assert_called_once_with("guide")

    def test_build_records_exempt_items_and_applies_state_after_registration(self):
        from keyseq.shared.i18n import tr

        app = Mock()
        menus = [Mock(spec=tk.Menu) for _ in range(8)]
        events = Mock()
        with (
            patch.object(tk, "Menu", side_effect=menus),
            patch("keyseq.presentation.views.menu_bar.window_menubar.register") as register,
            patch("keyseq.presentation.views.menu_bar.menu_item_state.apply_menu_item_state") as apply_state,
        ):
            events.attach_mock(register, "register")
            events.attach_mock(apply_state, "apply_state")
            build_menu_bar(app)
        self.assertEqual(app.menu_exempt_items, {
            "quit": ((menus[1], tr("common.exit")),),
            "help": ((menus[-2], tr("menu.help.guide")), (menus[-2], tr("menu.help.faq"))),
        })
        self.assertEqual(events.mock_calls, [
            unittest.mock.call.register(menus[0]), unittest.mock.call.apply_state(app),
        ])


if __name__ == "__main__":
    unittest.main()
