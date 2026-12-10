import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, PropertyMock, patch

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.layout_controller import LayoutController
from keyseq.presentation.keyboard_layouts import KeyboardLayout


class LayoutControllerRegistrationTest(unittest.TestCase):
    def test_registration_stores_config_relative_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_root = os.path.join(tmp, "config")
            layout_path = str(Path(config_root) / "user" / "keylayout" / "jis.json")
            paths = ConfigPaths(
                base_dir=tmp,
                config_root=config_root,
                user_root=os.path.join(tmp, "user"),
                config_service=ConfigService(JsonRepository()),
            )
            app = SimpleNamespace(
                data={"external_keyboard_layouts": []},
                _startup_settings={"external_keyboard_layouts": []},
                base_dir=tmp,
                paths=paths,
                config_root=config_root,
                config_service=Mock(),
                startup_io=Mock(),
                _set_flash_message=Mock(),
            )
            app.config_service.normalize_environment_settings.return_value = {
                "external_keyboard_layouts": []
            }
            app.startup_io.write_environment_settings.return_value = True
            app.startup_io.write_environment_settings.side_effect = (
                lambda updates: app.data.update(updates) or True
            )
            controller = LayoutController.__new__(LayoutController)
            controller._app = app
            controller.keyboard_layouts_dir = ""
            controller._keyboard_layout_entries = {}
            controller.keyboard_window = None
            controller.reload_keyboard_layouts = Mock()

            with patch(
                "keyseq.presentation.controllers.layout_controller.filedialog.askopenfilename",
                return_value=layout_path,
            ), patch(
                "keyseq.presentation.controllers.layout_controller.load_layout_from_json",
                return_value=SimpleNamespace(layout_id="jis", key_symbols_invalid_reason=""),
            ):
                controller.add_external_keyboard_layout()

            self.assertEqual(
                app.data["external_keyboard_layouts"],
                [{"path": "user/keylayout/jis.json"}],
            )
            controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
            app.startup_io.write_environment_settings.assert_called_once_with(
                {"external_keyboard_layouts": [{"path": "user/keylayout/jis.json"}]}
            )

    def test_registration_stores_outside_config_path_as_absolute_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_root = os.path.join(tmp, "config")
            layout_path = os.path.join(tmp, "outside", "jis.json")
            paths = ConfigPaths(
                base_dir=tmp,
                config_root=config_root,
                user_root=os.path.join(tmp, "user"),
                config_service=ConfigService(JsonRepository()),
            )
            app = SimpleNamespace(
                data={"external_keyboard_layouts": []},
                _startup_settings={"external_keyboard_layouts": []},
                base_dir=tmp,
                paths=paths,
                config_root=config_root,
                config_service=Mock(),
                startup_io=Mock(),
                _set_flash_message=Mock(),
            )
            app.config_service.normalize_environment_settings.return_value = {
                "external_keyboard_layouts": []
            }
            app.startup_io.write_environment_settings.return_value = True
            app.startup_io.write_environment_settings.side_effect = (
                lambda updates: app.data.update(updates) or True
            )
            controller = LayoutController.__new__(LayoutController)
            controller._app = app
            controller.keyboard_layouts_dir = ""
            controller._keyboard_layout_entries = {}
            controller.keyboard_window = None
            controller.reload_keyboard_layouts = Mock()

            with patch(
                "keyseq.presentation.controllers.layout_controller.filedialog.askopenfilename",
                return_value=layout_path,
            ), patch(
                "keyseq.presentation.controllers.layout_controller.load_layout_from_json",
                return_value=SimpleNamespace(layout_id="jis", key_symbols_invalid_reason=""),
            ):
                controller.add_external_keyboard_layout()

            self.assertEqual(
                app.data["external_keyboard_layouts"],
                [{"path": os.path.abspath(layout_path).replace("\\", "/")}],
            )
            controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
            app.startup_io.write_environment_settings.assert_called_once_with(
                {"external_keyboard_layouts": [
                    {"path": os.path.abspath(layout_path).replace("\\", "/")}
                ]}
            )


class LayoutControllerRefreshListsTest(unittest.TestCase):
    def _controller(self):
        panel = SimpleNamespace(refresh_triggers=Mock(), refresh_actions=Mock())
        app = SimpleNamespace(
            data={"keyboard_layout": "default", "external_keyboard_layouts": []},
            trigger_panel=panel,
            ui_vars=SimpleNamespace(keyboard_layout_var=Mock()),
            paths=SimpleNamespace(config_root=""),
            _set_flash_message=Mock(),
            startup_io=SimpleNamespace(write_environment_settings=Mock(return_value=True)),
            config_service=Mock(),
            _startup_settings={"keyboard_layout": "default", "external_keyboard_layouts": []},
            config_root="",
        )
        app.config_service.normalize_environment_settings.return_value = {
            "keyboard_layout": "default", "external_keyboard_layouts": []
        }
        app.startup_io.write_environment_settings.side_effect = lambda updates: app.data.update(updates) or True
        controller = LayoutController.__new__(LayoutController)
        controller._app = app
        controller.keyboard_layout_id = "default"
        controller._keyboard_layout_entries = {
            "default": SimpleNamespace(
                source="builtin",
                path=None,
                layout=SimpleNamespace(display_name="Default"),
            ),
            "external": SimpleNamespace(
                source="external",
                path="external.json",
                layout=SimpleNamespace(display_name="External"),
            ),
        }
        controller._keyboard_layout_display_to_id = {"Default": "default"}
        controller._keyboard_layout_id_to_display = {"default": "Default"}
        controller._layout_combos = []
        controller.refresh_keyboard_window = Mock()
        controller._refresh_active_layout = Mock()
        controller.reload_keyboard_layouts = Mock()
        return controller

    def _assert_refreshed_once(self, panel):
        panel.refresh_triggers.assert_called_once_with()
        panel.refresh_actions.assert_called_once_with()

    def test_set_selection_refreshes_without_persist(self):
        controller = self._controller()

        result = controller.set_keyboard_layout_selection("external")

        self.assertTrue(result)
        self._assert_refreshed_once(controller._app.trigger_panel)

    def test_set_selection_does_not_write_environment_settings(self):
        controller = self._controller()
        writer = controller._app.startup_io.write_environment_settings
        writer({"keyboard_layout": "default"})
        writer.assert_called_once_with({"keyboard_layout": "default"})
        writer.reset_mock()

        result = controller.set_keyboard_layout_selection("default")

        self.assertTrue(result)
        controller._app.startup_io.write_environment_settings.assert_not_called()
        self._assert_refreshed_once(controller._app.trigger_panel)

    def test_dropdown_selection_refreshes_after_reload(self):
        controller = self._controller()
        controller._app.ui_vars.keyboard_layout_var.get = Mock(return_value="Default")
        controller._app.startup_io.write_environment_settings.return_value = True

        controller.on_keyboard_layout_selected()

        controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
        self._assert_refreshed_once(controller._app.trigger_panel)
        controller._app.startup_io.write_environment_settings.assert_called_once_with(
            {"keyboard_layout": "default"}
        )

    def test_external_layout_addition_refreshes_after_reload(self):
        controller = self._controller()
        controller.keyboard_layouts_dir = ""
        controller._app.base_dir = "."
        controller._keyboard_layout_entries = {"default": controller._keyboard_layout_entries["default"]}
        controller._app.paths.to_config_relative_or_absolute = Mock(return_value="external.json")
        controller._app.config_service.normalize_environment_settings.return_value = {
            "keyboard_layout": "default", "external_keyboard_layouts": []
        }

        with patch(
            "keyseq.presentation.controllers.layout_controller.filedialog.askopenfilename",
            return_value="external.json",
        ), patch(
            "keyseq.presentation.controllers.layout_controller.load_layout_from_json",
            return_value=SimpleNamespace(
                layout_id="new_external", key_symbols_invalid_reason=""
            ),
        ):
            controller.add_external_keyboard_layout()

        controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
        controller._app.startup_io.write_environment_settings.assert_called_once_with(
            {"external_keyboard_layouts": [{"path": "external.json"}]}
        )
        self._assert_refreshed_once(controller._app.trigger_panel)

    def test_external_layout_deletion_refreshes_after_reload(self):
        controller = self._controller()
        dialog = SimpleNamespace(result="external", wait_window=Mock())

        with patch(
            "keyseq.presentation.controllers.layout_controller.LayoutDeleteDialog",
            return_value=dialog,
        ), patch(
            "keyseq.presentation.controllers.layout_controller.messagebox.askyesno",
            return_value=True,
        ):
            controller.delete_keyboard_layout()

        controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
        self._assert_refreshed_once(controller._app.trigger_panel)

    def test_deleting_selected_layout_keeps_state_when_write_fails(self):
        controller = self._controller()
        controller.keyboard_layout_id = "external"
        controller._app.data["external_keyboard_layouts"] = [{"path": "external.json"}]
        controller._app.config_service.normalize_environment_settings.return_value = {
            "keyboard_layout": "external", "external_keyboard_layouts": [{"path": "external.json"}]
        }
        controller._app.startup_io.write_environment_settings.side_effect = None
        controller._app.startup_io.write_environment_settings.return_value = False
        order = []
        controller._app.trigger_panel.refresh_triggers.side_effect = lambda: order.append("refresh")
        writer = controller._app.startup_io.write_environment_settings
        writer.side_effect = lambda updates: controller._app.data.update(updates) or True
        writer({
            "external_keyboard_layouts": [{"path": "external.json"}],
            "keyboard_layout": "external",
        })
        writer.assert_called_once_with({
            "external_keyboard_layouts": [{"path": "external.json"}],
            "keyboard_layout": "external",
        })
        writer.reset_mock()
        writer.side_effect = None
        writer.return_value = False
        controller.reload_keyboard_layouts()
        controller.reload_keyboard_layouts.assert_called_once_with()
        controller.reload_keyboard_layouts.reset_mock()
        controller._app.trigger_panel.refresh_triggers()
        controller._app.trigger_panel.refresh_triggers.assert_called_once_with()
        controller._app.trigger_panel.refresh_triggers.reset_mock()
        controller._app.trigger_panel.refresh_actions()
        controller._app.trigger_panel.refresh_actions.assert_called_once_with()
        controller._app.trigger_panel.refresh_actions.reset_mock()
        order.clear()
        controller.reload_keyboard_layouts.side_effect = lambda **_kwargs: order.append("reload")
        dialog = SimpleNamespace(result="external", wait_window=Mock())

        with patch(
            "keyseq.presentation.controllers.layout_controller.LayoutDeleteDialog",
            return_value=dialog,
        ), patch(
            "keyseq.presentation.controllers.layout_controller.messagebox.askyesno",
            return_value=True,
        ):
            controller.delete_keyboard_layout()

        controller._app.startup_io.write_environment_settings.assert_called_once_with(
            {"external_keyboard_layouts": [], "keyboard_layout": "default"}
        )
        self.assertEqual(controller.keyboard_layout_id, "external")
        self.assertEqual(controller._app.data["external_keyboard_layouts"], [{"path": "external.json"}])
        controller.reload_keyboard_layouts.assert_not_called()
        controller._app.trigger_panel.refresh_triggers.assert_not_called()
        controller._app.trigger_panel.refresh_actions.assert_not_called()
        self.assertEqual(order, [])

    def test_reload_and_control_sync_do_not_refresh_lists(self):
        reload_controller = self._controller()
        reload_controller._app.held_inputs = None
        reload_controller._keyboard_layout_entries = {}
        sync_spy = Mock()
        reload_controller.sync_keyboard_layout_controls = sync_spy
        reload_spy = Mock(
            wraps=LayoutController.reload_keyboard_layouts.__get__(
                reload_controller, LayoutController
            )
        )
        reload_controller.reload_keyboard_layouts = reload_spy

        with patch(
            "keyseq.presentation.controllers.layout_controller.collect_keyboard_layouts",
            return_value={},
        ):
            reload_controller.reload_keyboard_layouts()

        reload_spy.assert_called_once_with()
        sync_spy.assert_called_once_with(refresh_window=True)
        reload_controller._app.trigger_panel.refresh_triggers.assert_not_called()
        reload_controller._app.trigger_panel.refresh_actions.assert_not_called()

        sync_controller = self._controller()
        rebuild_spy = Mock()
        sync_controller.rebuild_keyboard_layout_display_maps = rebuild_spy
        sync_controller.sync_keyboard_layout_controls()

        rebuild_spy.assert_called_once_with()
        sync_controller._app.trigger_panel.refresh_triggers.assert_not_called()
        sync_controller._app.trigger_panel.refresh_actions.assert_not_called()

    def test_deleting_selected_layout_refreshes_once_when_persist_succeeds(self):
        controller = self._controller()
        controller.keyboard_layout_id = "external"
        controller._app.data["external_keyboard_layouts"] = [{"path": "external.json"}]
        controller._app.config_service.normalize_environment_settings.return_value = {
            "keyboard_layout": "external", "external_keyboard_layouts": [{"path": "external.json"}]
        }
        order = []
        controller._app.trigger_panel.refresh_triggers.side_effect = lambda: order.append("refresh")
        controller._app.startup_io.write_environment_settings.side_effect = lambda updates: (
            order.append("persist"), controller._app.data.update(updates), True
        )[-1]
        controller.reload_keyboard_layouts.side_effect = lambda **_kwargs: (
            order.append("reload"), setattr(controller, "keyboard_layout_id", "default")
        )[-1]
        dialog = SimpleNamespace(result="external", wait_window=Mock())

        with patch(
            "keyseq.presentation.controllers.layout_controller.LayoutDeleteDialog",
            return_value=dialog,
        ), patch(
            "keyseq.presentation.controllers.layout_controller.messagebox.askyesno",
            return_value=True,
        ):
            controller.delete_keyboard_layout()

        self.assertEqual(controller.keyboard_layout_id, "default")
        self.assertEqual(controller._app.data["external_keyboard_layouts"], [])
        controller._app.startup_io.write_environment_settings.assert_called_once_with(
            {"external_keyboard_layouts": [], "keyboard_layout": "default"}
        )
        controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
        self._assert_refreshed_once(controller._app.trigger_panel)
        controller.refresh_keyboard_window.assert_not_called()
        self.assertEqual(order, ["persist", "reload", "refresh"])

    def test_set_selection_refreshes_keyboard_once_without_trigger_panel(self):
        controller = self._controller()
        del controller._app.trigger_panel

        result = controller.set_keyboard_layout_selection("external")

        self.assertTrue(result)
        self.assertEqual(controller._app.data["keyboard_layout"], "external")
        controller.refresh_keyboard_window.assert_called_once_with()

    def test_control_sync_can_skip_keyboard_refresh_and_refreshes_by_default(self):
        controller = self._controller()
        controller.rebuild_keyboard_layout_display_maps = Mock()

        controller.sync_keyboard_layout_controls(refresh_window=False)

        controller.rebuild_keyboard_layout_display_maps.assert_called_once_with()
        controller._refresh_active_layout.assert_called_once_with()
        controller.refresh_keyboard_window.assert_not_called()

        controller.rebuild_keyboard_layout_display_maps.reset_mock()
        controller._refresh_active_layout.reset_mock()
        controller.refresh_keyboard_window.reset_mock()

        controller.sync_keyboard_layout_controls()

        controller.rebuild_keyboard_layout_display_maps.assert_called_once_with()
        controller._refresh_active_layout.assert_called_once_with()
        controller.refresh_keyboard_window.assert_called_once_with()

    def test_reload_passes_disabled_keyboard_refresh_to_control_sync(self):
        controller = self._controller()
        controller.sync_keyboard_layout_controls = Mock()

        with patch(
            "keyseq.presentation.controllers.layout_controller.collect_keyboard_layouts",
            return_value={},
        ) as collect:
            LayoutController.reload_keyboard_layouts(controller, refresh_window=False)

        collect.assert_called_once_with([], base_dir="")
        controller.sync_keyboard_layout_controls.assert_called_once_with(refresh_window=False)
        controller.refresh_keyboard_window.assert_not_called()
        controller._app.trigger_panel.refresh_triggers.assert_not_called()
        controller._app.trigger_panel.refresh_actions.assert_not_called()

    def test_set_selection_can_skip_refresh_without_writing_environment_settings(self):
        controller = self._controller()
        writer = controller._app.startup_io.write_environment_settings
        writer({"keyboard_layout": "default"})
        writer.assert_called_once_with({"keyboard_layout": "default"})
        writer.reset_mock()

        result = controller.set_keyboard_layout_selection("external", refresh=False)

        self.assertTrue(result)
        self.assertEqual(controller._app.data["keyboard_layout"], "external")
        controller._refresh_active_layout.assert_called_once_with()
        controller._app.startup_io.write_environment_settings.assert_not_called()
        controller.refresh_keyboard_window.assert_not_called()
        controller._app.trigger_panel.refresh_triggers.assert_not_called()
        controller._app.trigger_panel.refresh_actions.assert_not_called()

    def test_dropdown_write_failure_returns_false_without_refreshing(self):
        controller = self._controller()
        controller._keyboard_layout_display_to_id["External"] = "external"
        controller._app.ui_vars.keyboard_layout_var.get.return_value = "External"
        writer = controller._app.startup_io.write_environment_settings
        writer({"keyboard_layout": "default"})
        writer.assert_called_once_with({"keyboard_layout": "default"})
        writer.reset_mock()
        writer.side_effect = None
        writer.return_value = False

        reload_layouts = controller.reload_keyboard_layouts
        reload_layouts()
        reload_layouts.assert_called_once_with()
        reload_layouts.reset_mock()
        refresh_triggers = controller._app.trigger_panel.refresh_triggers
        refresh_actions = controller._app.trigger_panel.refresh_actions
        refresh_triggers()
        refresh_triggers.assert_called_once_with()
        refresh_triggers.reset_mock()
        refresh_actions()
        refresh_actions.assert_called_once_with()
        refresh_actions.reset_mock()

        result = controller.on_keyboard_layout_selected()

        self.assertFalse(result)
        self.assertEqual(controller.keyboard_layout_id, "default")
        self.assertEqual(controller._app.data["keyboard_layout"], "default")
        writer.assert_called_once_with({"keyboard_layout": "external"})
        controller._app.ui_vars.keyboard_layout_var.set.assert_called_once_with("Default")
        reload_layouts.assert_not_called()
        refresh_triggers.assert_not_called()
        refresh_actions.assert_not_called()


class LayoutControllerKeySymbolsWarningTest(unittest.TestCase):
    def _controller(self, app=None):
        if app is None:
            app = SimpleNamespace(
                data={"keyboard_layout": "normal", "external_keyboard_layouts": []},
                _startup_settings={"keyboard_layout": "normal", "external_keyboard_layouts": []},
                config_root="",
                config_service=Mock(),
                startup_io=SimpleNamespace(write_environment_settings=Mock()),
                _set_flash_message=Mock(),
                set_flash_underlay=Mock(),
                ui_vars=SimpleNamespace(keyboard_layout_var=Mock()),
                trigger_panel=SimpleNamespace(
                    refresh_triggers=Mock(), refresh_actions=Mock()
                ),
            )
            app.config_service.normalize_environment_settings.return_value = {
                "keyboard_layout": "normal", "external_keyboard_layouts": []
            }
            app.startup_io.write_environment_settings.side_effect = (
                lambda updates: app.data.update(updates) or True
            )
        controller = LayoutController.__new__(LayoutController)
        controller._app = app
        controller.keyboard_layout_id = "normal"
        controller._keyboard_layout_entries = {
            "normal": SimpleNamespace(
                layout=SimpleNamespace(
                    layout_id="normal",
                    display_name="Normal",
                    keys=(),
                    key_symbols_invalid_reason="",
                )
            ),
            "invalid": SimpleNamespace(
                layout=SimpleNamespace(
                    layout_id="invalid",
                    display_name="Invalid layout",
                    keys=(),
                    key_symbols_invalid_reason="Invalid value",
                )
            ),
        }
        controller._keyboard_layout_id_to_display = {
            "normal": "Normal",
            "invalid": "Invalid layout",
        }
        controller._layout_combos = []
        controller.refresh_keyboard_window = Mock()
        controller._refresh_lists_after_layout_change = Mock()
        controller.reload_keyboard_layouts = Mock()
        return controller

    def test_active_layout_warning_is_set_and_cleared(self):
        from keyseq.shared.i18n import tr

        controller = self._controller()
        backend = SimpleNamespace(keyboard=SimpleNamespace(set_layout_key_ids=Mock()))

        with patch(
            "keyseq.presentation.controllers.layout_controller.get_backend",
            return_value=backend,
        ):
            controller._app.set_flash_underlay.reset_mock()
            controller.set_keyboard_layout_selection("invalid")

            controller._app.set_flash_underlay.assert_called_once()
            warning = controller._app.set_flash_underlay.call_args.args[0]
            self.assertEqual(
                warning,
                tr(
                    "keyboard.layout.key_symbols.ignored",
                    name="Invalid layout",
                    reason="Invalid value",
                ),
            )
            self.assertIn("Invalid layout", warning)
            self.assertIn("Invalid value", warning)

            controller._app.set_flash_underlay.reset_mock()
            controller.set_keyboard_layout_selection("normal")

        controller._app.set_flash_underlay.assert_called_once_with("")

    def test_active_layout_warning_is_skipped_without_app_setter(self):
        app = SimpleNamespace(data={})
        controller = self._controller(app)
        backend = SimpleNamespace(keyboard=SimpleNamespace(set_layout_key_ids=Mock()))

        with patch(
            "keyseq.presentation.controllers.layout_controller.get_backend",
            return_value=backend,
        ):
            controller.keyboard_layout_id = "invalid"
            controller._refresh_active_layout()

        self.assertEqual(controller._active_layout.display_name, "Invalid layout")

    def _add_layout(self, invalid_reason, display_label: str | None = None):
        controller = self._controller()
        controller.keyboard_layouts_dir = ""
        controller._app.base_dir = "."
        controller._app.paths = SimpleNamespace(
            to_config_relative_or_absolute=Mock(return_value="external.json")
        )
        controller._keyboard_layout_entries = {}
        if display_label is not None:
            controller._keyboard_layout_id_to_display["new_external"] = display_label
        controller._refresh_lists_after_layout_change = Mock()
        loaded_layout = SimpleNamespace(
            layout_id="new_external",
            display_name="New external",
            key_symbols_invalid_reason=invalid_reason,
        )
        with patch(
            "keyseq.presentation.controllers.layout_controller.filedialog.askopenfilename",
            return_value="external.json",
        ), patch(
            "keyseq.presentation.controllers.layout_controller.load_layout_from_json",
            return_value=loaded_layout,
        ):
            controller._app._set_flash_message.reset_mock()
            controller.add_external_keyboard_layout()
        return controller

    def test_add_invalid_layout_reports_added_and_warning(self):
        from keyseq.shared.i18n import tr

        controller = self._add_layout("Invalid value")

        controller._app._set_flash_message.assert_called_once()
        message = controller._app._set_flash_message.call_args.args[0]
        self.assertEqual(
            message,
            tr(
                "keyboard.layout.added_key_symbols_ignored",
                layout_id="new_external",
                name="New external",
                reason="Invalid value",
            ),
        )
        self.assertIn("Invalid value", message)

    def test_add_valid_layout_keeps_existing_added_message(self):
        from keyseq.shared.i18n import tr

        controller = self._add_layout("")

        controller._app._set_flash_message.assert_called_once_with(
            tr("keyboard.layout.added", layout_id="new_external")
        )

    def test_duplicate_display_name_is_used_in_active_layout_warning(self) -> None:
        from keyseq.shared.i18n import tr

        controller = self._controller()
        controller._keyboard_layout_entries["normal"].layout.display_name = "Invalid layout"
        controller._app.data["keyboard_layout"] = "invalid"
        backend = SimpleNamespace(keyboard=SimpleNamespace(set_layout_key_ids=Mock()))

        with patch(
            "keyseq.presentation.controllers.layout_controller.get_backend",
            return_value=backend,
        ):
            controller.sync_keyboard_layout_controls()

        controller._app.ui_vars.keyboard_layout_var.set.assert_called_once_with(
            "Invalid layout [invalid]"
        )
        controller._app.set_flash_underlay.assert_called_once_with(
            tr(
                "keyboard.layout.key_symbols.ignored",
                name="Invalid layout [invalid]",
                reason="Invalid value",
            )
        )

    def test_duplicate_display_name_is_used_in_added_layout_warning(self) -> None:
        from keyseq.shared.i18n import tr

        controller = self._add_layout(
            "Invalid value", display_label="New external [new_external]"
        )

        controller.reload_keyboard_layouts.assert_called_once_with(refresh_window=False)
        controller._app._set_flash_message.assert_called_once_with(
            tr(
                "keyboard.layout.added_key_symbols_ignored",
                layout_id="new_external",
                name="New external [new_external]",
                reason="Invalid value",
            )
        )

    def test_current_key_symbols_returns_selected_layout_map(self) -> None:
        controller = self._controller()
        controller._keyboard_layout_entries["normal"].layout = KeyboardLayout(
            "normal", "Normal", (), key_symbols=(("-", "−"),)
        )
        controller._keyboard_layout_entries["invalid"].layout = KeyboardLayout(
            "invalid", "Invalid layout", (), key_symbols=(("-", "－"),)
        )
        backend = SimpleNamespace(keyboard=SimpleNamespace(set_layout_key_ids=Mock()))

        with patch(
            "keyseq.presentation.controllers.layout_controller.get_backend",
            return_value=backend,
        ):
            controller.set_keyboard_layout_selection("normal")
            self.assertEqual(controller.current_key_symbols(), {"-": "−"})
            controller.set_keyboard_layout_selection("invalid")
            self.assertEqual(controller.current_key_symbols(), {"-": "－"})

    def test_current_key_symbols_logs_failure_and_returns_none(self) -> None:
        controller = self._controller()
        controller._active_layout = KeyboardLayout("normal", "Normal", ())

        with patch.object(
            KeyboardLayout, "key_symbol_map", new_callable=PropertyMock,
            side_effect=RuntimeError("unavailable"),
        ) as key_symbol_map, self.assertLogs(
            "keyseq.presentation.controllers.layout_controller", level="ERROR"
        ) as logs:
            self.assertIsNone(controller.current_key_symbols())

        key_symbol_map.assert_called_once_with()
        self.assertEqual(len(logs.records), 1)
        self.assertIsNotNone(logs.records[0].exc_info)
        self.assertIn("RuntimeError: unavailable", logs.output[0])


if __name__ == "__main__":
    unittest.main()
