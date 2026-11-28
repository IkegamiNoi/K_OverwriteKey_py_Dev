"""保存場所を選ばずに閉じた場合は保存を中止する。"""
from __future__ import annotations

import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import keymap_set_io as io_module
from keyseq.shared.i18n import tr


class KeymapSetSaveAbortTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.abspath(os.path.join("outside", "profile.json"))
        paths = Mock(spec=ConfigPaths)
        paths.is_within_config_root.return_value = False
        paths.normalize_keymap_set_save_path.return_value = self.path
        self.app = SimpleNamespace(
            paths=paths,
            keymap_set_path="",
            config_service=Mock(spec=ConfigService),
            _set_flash_message=Mock(),
        )
        self.io = io_module.KeymapSetIo(self.app)

    def test_location_choices_preserve_nearby_and_default_and_allow_abort(self):
        cases = (("nearby", os.path.dirname(self.path)), ("default", ""), ("abort", None))
        for choice, expected in cases:
            with self.subTest(choice=choice), patch.object(
                io_module.choice_dialog, "ask_choice", return_value=choice
            ) as ask:
                result = self.io.choose_split_base_dir_for_keymap_set(self.path)

            ask.assert_called_once()
            kwargs = ask.call_args.kwargs
            self.assertEqual(kwargs["abort"], "abort")
            self.assertNotIn(kwargs["abort"], [choice_id for choice_id, _ in kwargs["choices"]])
            self.assertEqual(kwargs["cancel"], "default")
            self.assertEqual(result, expected)

    def test_location_abort_prevents_save_and_only_notifies_living_app(self):
        for alive in (True, False):
            with self.subTest(alive=alive), patch.object(
                io_module.choice_dialog, "ask_choice", return_value="abort"
            ) as ask, patch.object(
                io_module.modal, "window_alive", return_value=alive
            ) as window_alive, patch.object(
                self.io, "_collect_child_save_plan"
            ) as collect, patch.object(io_module.messagebox, "showerror") as showerror:
                self.app._set_flash_message.reset_mock()
                self.app.config_service.save_runtime_data.reset_mock()

                result = self.io.save_keymap_set_to(
                    self.path, flash_message="saved", show_success_dialog=True
                )

                self.assertFalse(result)
                ask.assert_called_once()
                window_alive.assert_called_once_with(self.app)
                collect.assert_not_called()
                self.app.config_service.save_runtime_data.assert_not_called()
                showerror.assert_not_called()
                if alive:
                    self.app._set_flash_message.assert_called_once_with(
                        tr("config_io.keymap_set.save_cancelled")
                    )
                else:
                    self.app._set_flash_message.assert_not_called()
