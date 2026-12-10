import copy
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.controllers.config_io.startup_io import StartupIo


class StartupEnvironmentSettingsWriteTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.app = SimpleNamespace(
            config_root=temporary.name,
            config_service=ConfigService(JsonRepository()),
            _startup_settings={"keyboard_layout": "  custom  ", "select_before_run": 1},
            data={"untouched": {"value": 1}},
            paths=SimpleNamespace(preferred_startup_path=lambda: temporary.name + "/config.json"),
            hook=SimpleNamespace(suspend_hook_for_dialog=Mock(), resume_hook_after_dialog=Mock()),
        )
        self.app.config_service.apply_environment_settings(
            self.app.data, self.app._startup_settings, config_root=self.app.config_root,
        )
        self.io = StartupIo(self.app)

    def test_equal_normalized_values_do_not_write_or_apply(self):
        with patch.object(self.io, "write_startup", wraps=self.io.write_startup) as write, \
                patch.object(self.app.config_service, "apply_environment_settings",
                             wraps=self.app.config_service.apply_environment_settings) as apply:
            # Positive control establishes that both observed boundaries are live.
            self.assertTrue(self.io.write_environment_settings({"select_before_run": True}))
            write.assert_called_once_with({"select_before_run": True})
            apply.assert_called_once()
            write.reset_mock()
            apply.reset_mock()
            self.assertTrue(self.io.write_environment_settings({
                "keyboard_layout": "custom", "select_before_run": True,
            }))
            write.assert_not_called()
            apply.assert_not_called()

    def test_only_changed_keys_are_written_once_before_runtime_apply(self):
        old = copy.deepcopy(self.app.data)
        original_save = self.app.config_service.save_startup

        def save(path, payload):
            self.assertEqual(self.app.data, old)
            self.assertEqual(self.app._startup_settings["select_before_run"], 1)
            original_save(path, payload)

        with patch.object(self.app.config_service, "save_startup", side_effect=save) as save_mock, \
                patch.object(self.io, "write_startup", wraps=self.io.write_startup) as write:
            self.assertTrue(self.io.write_environment_settings({
                "keyboard_layout": "custom", "select_before_run": True,
                "keyboard_show_physical_key_labels": True,
            }))
        write.assert_called_once_with({
            "select_before_run": True, "keyboard_show_physical_key_labels": True,
        })
        save_mock.assert_called_once()
        stored = self.app.config_service.repository.load_json(self.app.startup_path)
        self.assertIs(stored["select_before_run"], True)
        self.assertIs(self.app._startup_settings["keyboard_show_physical_key_labels"], True)
        self.assertIs(self.app.data["select_before_run"], True)
        self.assertIs(self.app.data["keyboard_show_physical_key_labels"], True)
        self.assertEqual(self.app.data["untouched"], old["untouched"])

    def test_failed_save_leaves_startup_and_runtime_unchanged_even_during_error(self):
        old_runtime = copy.deepcopy(self.app.data)
        old_startup = copy.deepcopy(self.app._startup_settings)

        def show_error(*args):
            self.assertEqual(self.app.data, old_runtime)
            self.assertEqual(self.app._startup_settings, old_startup)

        with patch.object(self.app.config_service, "save_startup", side_effect=OSError("full")) as save, \
                patch("keyseq.presentation.controllers.config_io.startup_io.messagebox.showerror",
                      side_effect=show_error) as error:
            self.assertFalse(self.io.write_environment_settings({"select_before_run": True}))
        save.assert_called_once()
        error.assert_called_once()
        self.app.hook.suspend_hook_for_dialog.assert_called_once_with()
        self.app.hook.resume_hook_after_dialog.assert_called_once_with()
        self.assertEqual(self.app.data, old_runtime)
        self.assertEqual(self.app._startup_settings, old_startup)
