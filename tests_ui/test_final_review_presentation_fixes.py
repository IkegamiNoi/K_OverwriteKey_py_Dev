"""Final review regressions for presentation save rechecks and sequence labels."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
import tkinter
import unittest
from unittest.mock import patch

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, CHILD_SEQUENCE, ChildSaveEntry, SavePlan, SavePlanError,
    compose_sequence_key,
)
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.presentation.controllers.config_io.individual_save_recheck import (
    confirm_recalculated_overwrites,
)
from keyseq.shared.i18n import fix_language

fix_language("ja")


class FinalReviewPresentationFixesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(app_module.ConfigService, "load_startup", return_value={}), patch.object(
            app_module.os, "makedirs"
        ):
            cls.app = app_module.App()
            cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        for target, attribute, value in (
            (message_box_module, "_default_parent", None),
            (modal_module.state, "_active_modals", []),
            (modal_module.state, "_modal_help_follow", {}),
            (modal_module.state, "_modal_last_inputs", {}),
        ):
            replacement = patch.object(target, attribute, value)
            replacement.start()
            self.addCleanup(replacement.stop)
        self.app.data = {"keymaps": [], "triggers": [], "active_keymap_id": ""}
        self.app.keymap_set_path = ""
        self.app._startup_settings = {}
        self.app.startup_io.entry_loaded = False
        tracker = self.app.dirty_tracker
        tracker.set_trigger_set_source_path("")
        tracker.trigger_set_imported = False
        tracker.trigger_set_dirty = False
        tracker.is_dirty = False
        tracker.config_dirty = False

    def _prepare_two_sequences(self, root: str) -> tuple[str, dict, dict]:
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        data = {"keymaps": [{
            "id": "map1", "label": "Map 1", "mappings": {}, "triggers": [
                {"key": "f1", "label": "Writer", "actions": [{"type": "text", "value": "one"}]},
                {"key": "f2", "label": "Keeper", "actions": [{"type": "text", "value": "two"}]},
            ],
        }], "triggers": [], "active_keymap_id": "map1"}
        self.app.config_root = root
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            path, data, config_root=root, startup_data={}, write_startup_entry=False,
        )
        self.app.keymap_set_path = path
        owner = self.app.data["keymaps"][0]
        owner["triggers"][0][self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH] = owner["triggers"][1][
            self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH
        ]
        return path, owner["triggers"][0], owner["triggers"][1]

    def _colliding_destination(self, source: str) -> tuple[str, str]:
        target = Path(source)
        shifted = target.with_name(f"{target.stem}_2{target.suffix}")
        shifted.parent.mkdir(parents=True, exist_ok=True)
        shifted.write_text('{"external": true}', encoding="utf-8")
        return str(target), str(shifted)

    @staticmethod
    def _save_choices(rows: list) -> dict:
        return {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}

    def test_keymap_set_rechecks_unlisted_sequence_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            path, writer, keeper = self._prepare_two_sequences(root)
            service = self.app.config_service
            keeper_path = service.resolve_config_path(keeper[service.INTERNAL_SEQUENCE_SOURCE_PATH], root)
            Path(keeper_path).unlink()
            _, shifted = self._colliding_destination(keeper_path)
            writer[service.INTERNAL_SEQUENCE_DIRTY] = True
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.paths, "is_within_config_root", return_value=True,
            ), patch.object(self.app.child_save_dialog, "ask_child_save_actions", side_effect=self._save_choices) as ask, patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None,
            ) as confirm, patch.object(service, "save_runtime_data") as save, patch.object(
                service.repository, "save_json",
            ) as write, patch.object(message_box_module, "showerror") as errors:
                before = {item: item.read_bytes() for item in Path(root).rglob("*.json")}
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    path, flash_message="saved", show_success_dialog=False,
                ))
            ask.assert_called_once()
            asked = {(row.kind, row.key) for row in ask.call_args.args[0]}
            self.assertNotIn((CHILD_SEQUENCE, compose_sequence_key("map1", "f2")), asked)
            confirm.assert_called_once()
            self.assertEqual([(row.kind, row.key) for row in confirm.call_args.args[0]], [
                (CHILD_SEQUENCE, compose_sequence_key("map1", "f2")),
            ])
            self.assertEqual([row.target_path for row in confirm.call_args.args[0]], [shifted])
            self.assertEqual({item: item.read_bytes() for item in Path(root).rglob("*.json")}, before)
            save.assert_not_called()
            write.assert_not_called()
            errors.assert_not_called()

    def test_individual_keymap_save_rechecks_unlisted_sequence_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            _, writer, keeper = self._prepare_two_sequences(root)
            service = self.app.config_service
            keeper_path = service.resolve_config_path(keeper[service.INTERNAL_SEQUENCE_SOURCE_PATH], root)
            Path(keeper_path).unlink()
            _, shifted = self._colliding_destination(keeper_path)
            writer[service.INTERNAL_SEQUENCE_DIRTY] = True
            keymap = self.app.data["keymaps"][0]
            keymap_path = service.resolve_config_path(keymap[service.INTERNAL_KEYMAP_SOURCE_PATH], root)
            with patch.object(self.app.child_save_dialog, "ask_child_save_actions", side_effect=self._save_choices) as ask, patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None,
            ) as confirm, patch.object(service, "save_keymap_file") as save, patch.object(
                service.repository, "save_json",
            ) as write, patch.object(message_box_module, "showerror") as errors:
                before = {item: item.read_bytes() for item in Path(root).rglob("*.json")}
                self.assertFalse(self.app.keymap_io.save_keymap_to_path(0, keymap, keymap_path))
            ask.assert_called_once()
            asked = {(row.kind, row.key) for row in ask.call_args.args[0]}
            self.assertNotIn((CHILD_SEQUENCE, compose_sequence_key("map1", "f2")), asked)
            confirm.assert_called_once()
            self.assertEqual([(row.kind, row.key) for row in confirm.call_args.args[0]], [
                (CHILD_SEQUENCE, compose_sequence_key("map1", "f2")),
            ])
            self.assertEqual([row.target_path for row in confirm.call_args.args[0]], [shifted])
            self.assertEqual({item: item.read_bytes() for item in Path(root).rglob("*.json")}, before)
            save.assert_not_called()
            write.assert_not_called()
            errors.assert_not_called()

    def test_unlisted_save_to_own_source_does_not_confirm_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            _, writer, _ = self._prepare_two_sequences(root)
            self.app.data["keymaps"][0]["triggers"] = [writer]
            child_id = (CHILD_SEQUENCE, compose_sequence_key("map1", "f1"))
            source = self.app.config_service.resolve_config_path(
                writer[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH], root,
            )
            Path(source).write_text('{"_parent_refs": ["external.json"]}', encoding="utf-8")
            plan = SavePlan(entries=(ChildSaveEntry(*child_id, ACTION_SAVE),))
            with patch.object(self.app.config_service, "resolve_child_save_targets", wraps=self.app.config_service.resolve_child_save_targets) as resolve, patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite",
            ) as confirm:
                result = confirm_recalculated_overwrites(
                    self.app, self.app.data, [], {}, lambda choices: plan,
                )
            self.assertIs(result, plan)
            self.assertGreater(resolve.call_count, 0)
            confirm.assert_not_called()

    def _save_as_with_linked_label(self, root: str, *, fail: bool) -> tuple[dict, str]:
        path = os.path.join(root, "After.json")
        self.app.config_root = root
        trigger = {"key": "f1", "label": "Before", "actions": []}
        error = SavePlanError("blocked")
        result = {**trigger, "label": "After", self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH: path}
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value=path,
        ), patch.object(self.app.io_dialogs, "ask_link_label_to_filename", return_value=True), patch.object(
            self.app.config_service, "save_sequence_file",
            side_effect=error if fail else None, return_value=result,
        ) as save, patch.object(message_box_module, "showerror"), patch.object(
            self.app, "_set_flash_message",
        ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
            self.app.trigger_panel, "refresh_actions",
        ), patch.object(message_box_module, "showinfo"):
            success = self.app.sequence_io.save_selected_sequence_as()
        save.assert_called_once()
        self.assertEqual(success, not fail)
        return trigger, path if success else ""

    def test_sequence_save_as_restores_linked_label_when_save_plan_fails(self):
        with tempfile.TemporaryDirectory() as root:
            trigger, _ = self._save_as_with_linked_label(root, fail=True)
        self.assertEqual(trigger["label"], "Before")

    def test_sequence_save_as_keeps_filename_label_when_save_succeeds(self):
        with tempfile.TemporaryDirectory() as root:
            trigger, path = self._save_as_with_linked_label(root, fail=False)
        self.assertEqual(trigger["label"], "After")
        self.assertEqual(Path(path).stem, trigger["label"])

    def test_keymap_set_rechecks_unlisted_sequence_and_keeps_save_as_replacement(self):
        with tempfile.TemporaryDirectory() as root:
            path, writer, keeper = self._prepare_two_sequences(root)
            service = self.app.config_service
            keeper_path = service.resolve_config_path(keeper[service.INTERNAL_SEQUENCE_SOURCE_PATH], root)
            Path(keeper_path).unlink()
            _, shifted = self._colliding_destination(keeper_path)
            replacement_path = os.path.join(root, "replacement.json")
            writer[service.INTERNAL_SEQUENCE_DIRTY] = True
            keeper_id = (CHILD_SEQUENCE, compose_sequence_key("map1", "f2"))
            replacement = {keeper_id: (ACTION_SAVE_AS, replacement_path)}

            with patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=self._save_choices,
            ), patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=replacement,
            ) as confirm:
                plan, _, _ = self.app.keymap_set_io._child_save._collect_child_save_plan(path, "")

            entry = plan.entry_for(*keeper_id)
            self.assertEqual(entry.action, ACTION_SAVE_AS)
            self.assertEqual(entry.target_path, replacement_path)
            confirm.assert_called_once()
            self.assertEqual([row.target_path for row in confirm.call_args.args[0]], [shifted])

    def test_keymap_set_confirms_unlisted_row_alongside_defaulted_save_as(self):
        with tempfile.TemporaryDirectory() as root:
            path, writer, keeper = self._prepare_two_sequences(root)
            service = self.app.config_service
            keeper_path = service.resolve_config_path(keeper[service.INTERNAL_SEQUENCE_SOURCE_PATH], root)
            Path(keeper_path).unlink()
            _, shifted = self._colliding_destination(keeper_path)
            writer[service.INTERNAL_SEQUENCE_DIRTY] = True
            keeper_id = (CHILD_SEQUENCE, compose_sequence_key("map1", "f2"))
            defaulted_calls = 0

            def defaulted_once(rows, choices, confirmed):
                nonlocal defaulted_calls
                defaulted_calls += 1
                return list(rows[:1]) if defaulted_calls == 1 else []

            def save_as_choice(rows):
                return {(rows[0].kind, rows[0].key): (ACTION_SAVE_AS, os.path.join(root, "replacement.json"))}

            with patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=self._save_choices,
            ), patch.object(
                self.app.keymap_set_io._child_save, "_defaulted_save_as_rows", side_effect=defaulted_once,
            ), patch.object(
                self.app.keymap_set_io._child_save, "_recalculated_save_as_choices", side_effect=save_as_choice,
            ), patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None,
            ) as confirm:
                result = self.app.keymap_set_io._child_save._collect_child_save_plan(path, "")

            self.assertIsNone(result[0])
            confirm.assert_called_once()
            self.assertGreaterEqual(len(confirm.call_args.args[0]), 1)
            self.assertIn(shifted, [row.target_path for row in confirm.call_args.args[0]])
