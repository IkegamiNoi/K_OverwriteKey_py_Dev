"""保存場所を選ばずに閉じた場合は保存を中止する。"""
from __future__ import annotations

import os
import time
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import CHILD_TRIGGER_SET, SavePlan
from keyseq.presentation import modal
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import keymap_set_io as io_module
from keyseq.presentation.controllers.config_io.child_save_dialog import DEPENDENCY_ABORTED
from keyseq.presentation.controllers.config_io.child_save_rows import SHARE_SHARED
from keyseq.presentation.controllers.quit_flow_controller import QuitFlowController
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
                self.io._child_save, "_collect_child_save_plan"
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

    def _prepare_dependency_abort(self):
        self.app.data = {}
        self.app.child_save_dialog = Mock()
        confirm = self.app.child_save_dialog.confirm_trigger_set_dependency
        confirm.return_value = DEPENDENCY_ABORTED
        parent_id = (CHILD_TRIGGER_SET, "parent")
        replacements = (
            ("choose_split_base_dir_for_keymap_set", ""),
            ("_collect_rows_and_targets", ({}, [])),
            ("_build_plan", SavePlan()),
            ("_blocked_parents", {parent_id: ["child"]}),
            ("_dependency_parent_row", SimpleNamespace(share_state=SHARE_SHARED)),
            ("_blocked_labels", ["child"]),
        )
        for name, result in replacements:
            patcher = patch.object(
                self.io if name == "choose_split_base_dir_for_keymap_set" else self.io._child_save,
                name, return_value=result,
            )
            patcher.start()
            self.addCleanup(patcher.stop)
        return confirm

    def test_dependency_abort_only_notifies_living_app(self):
        confirm = self._prepare_dependency_abort()
        for alive in (True, False):
            with self.subTest(alive=alive), patch.object(
                modal, "window_alive", return_value=alive
            ) as window_alive, patch.object(io_module.messagebox, "showerror") as showerror:
                confirm.reset_mock()
                self.app._set_flash_message.reset_mock()
                result = self.io.save_keymap_set_to(
                    self.path, flash_message="saved", show_success_dialog=True
                )
                self.assertFalse(result)
                confirm.assert_called_once_with(
                    blocked_labels=["child"],
                    trigger_set_row=self.io._child_save._dependency_parent_row.return_value,
                )
                window_alive.assert_called_once_with(self.app)
                self.app.config_service.save_runtime_data.assert_not_called()
                showerror.assert_not_called()
                if alive:
                    self.app._set_flash_message.assert_called_once_with(
                        tr("config_io.keymap_set.save_cancelled")
                    )
                else:
                    self.app._set_flash_message.assert_not_called()


class KeymapSetSaveAbortQuitFlowTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        for name, value in (
            ("_active_modals", []), ("_opened_while_minimized", []),
            ("_custody_window", None), ("_app_minimized", False),
            ("_hidden_by_minimize", []), ("_detached_transients", {}),
            ("_modal_presence_listener", None), ("_modal_front_listener", None),
            ("_modal_help_follow", {}), ("_modal_last_inputs", {}),
            ("_message_boxes", 0), ("_original_close_commands", {}),
            ("_closed_unchosen", set()),
        ):
            self._patch(modal.state, name, value)
        self._patch(modal.modal, "get_backend", return_value=Mock(window=Mock()))
        self._patch(modal.minimize_custody, "get_backend", return_value=Mock(window=Mock()))
        self.root._closing = False
        self.root.hook = Mock()
        self.root.menu_commands = Mock()
        self.root.on_close = Mock(side_effect=lambda: setattr(self.root, "_closing", True))
        self.root.paths = Mock(spec=ConfigPaths)
        self.root.paths.is_within_config_root.return_value = False
        self.flow = QuitFlowController(self.root)
        self.io = io_module.KeymapSetIo(self.root)
        self.root.update()

    def tearDown(self):
        self.root.destroy()

    def _patch(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        mocked = patcher.start()
        self.addCleanup(patcher.stop)
        return mocked

    def test_real_location_choice_closed_by_quit_returns_abort(self):
        closed = []
        original_close = modal.close_with_original

        def close(window):
            closed.append((window, modal.closed_unchosen(window)))
            original_close(window)

        def watchdog():
            window = modal.innermost_modal()
            if window is not None:
                window.destroy()

        timeout = self.root.after(2000, watchdog)
        self.root.after(0, self.flow.request_quit)
        with patch.object(modal, "close_with_original", side_effect=close):
            result = self.io.choose_split_base_dir_for_keymap_set("outside/profile.json")
            deadline = time.monotonic() + 2
            while not self.root.on_close.called and time.monotonic() < deadline:
                self.root.update()
        self.root.after_cancel(timeout)
        self.assertIsNone(result)
        self.assertEqual(len(closed), 1)
        window, marked = closed[0]
        self.assertTrue(marked)
        self.assertFalse(modal.window_alive(window))
        self.root.on_close.assert_called_once_with()
