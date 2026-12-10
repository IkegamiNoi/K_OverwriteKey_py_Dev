import unittest
from unittest.mock import Mock

from keyseq.presentation.controllers.layout_controller import LayoutController


class LayoutControllerPhysicalLabelsTests(unittest.TestCase):
    def make_controller(self):
        app = Mock()
        app.data = {}
        app.ui_vars.keyboard_show_physical_key_labels_var.get.return_value = True
        controller = LayoutController.__new__(LayoutController)
        controller._app = app
        controller.refresh_keyboard_window = Mock()
        return controller, app

    def test_persist_writes_setting_before_applying_it(self):
        controller, app = self.make_controller()
        app.startup_io = Mock()
        app.startup_io.write_environment_settings.return_value = True

        result = controller.persist_keyboard_show_physical_key_labels(False)

        self.assertTrue(result)
        app.startup_io.write_environment_settings.assert_called_once_with(
            {"keyboard_show_physical_key_labels": False}
        )
        app.ui_vars.keyboard_show_physical_key_labels_var.set.assert_called_once_with(False)
        controller.refresh_keyboard_window.assert_called_once_with()
        app.dirty_tracker.set_dirty.assert_not_called()
        app.keymap_set_io.save_keymap_set.assert_not_called()

    def test_persist_failure_restores_saved_checkbox_value(self):
        controller, app = self.make_controller()
        app._startup_settings = {"keyboard_show_physical_key_labels": True}
        app.config_service = Mock()
        app.config_root = "config"
        app.config_service.normalize_environment_settings.return_value = {
            "keyboard_show_physical_key_labels": True
        }
        app.startup_io = Mock()
        app.startup_io.write_environment_settings.return_value = False

        result = controller.persist_keyboard_show_physical_key_labels(False)

        self.assertFalse(result)
        app.startup_io.write_environment_settings.assert_called_once_with(
            {"keyboard_show_physical_key_labels": False}
        )
        app.ui_vars.keyboard_show_physical_key_labels_var.set.assert_called_once_with(True)
        controller.refresh_keyboard_window.assert_not_called()

    def test_refresh_uses_app_data_when_physical_label_var_differs(self):
        controller, app = self.make_controller()
        del controller.refresh_keyboard_window
        controller._active_layout = Mock()
        controller.keyboard_window = Mock()
        controller.keyboard_window.winfo_exists.return_value = True

        for value in (False, True):
            with self.subTest(value=value):
                app.data["keyboard_show_physical_key_labels"] = value
                app.ui_vars.keyboard_show_physical_key_labels_var.get.return_value = not value
                controller.keyboard_window.update_from_config.reset_mock()

                controller.refresh_keyboard_window()

                controller.keyboard_window.update_from_config.assert_called_once_with(
                    app.data, custom_enabled=True, show_physical_key_labels=value,
                )


if __name__ == "__main__":
    unittest.main()
