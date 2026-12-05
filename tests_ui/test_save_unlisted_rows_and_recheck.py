"""Unlisted source paths and overwrite checks for ordinary set saves."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import tkinter
import unittest
from unittest.mock import patch

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE,
    compose_sequence_key,
)
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.presentation.controllers.config_io.child_save_plan import build_save_plan
from keyseq.shared.i18n import fix_language

fix_language("ja")


class SaveUnlistedRowsAndRecheckTest(unittest.TestCase):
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

    def _save_initial_sequence(self, root):
        self.app.config_root = root
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        data = {"keymaps": [{
            "id": "map1", "label": "Map 1", "mappings": {},
            "triggers": [{"key": "f1", "label": "Run", "actions": [
                {"type": "text", "value": "original"},
            ]}],
        }], "triggers": [], "active_keymap_id": "map1"}
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            path, data, config_root=root, startup_data={}, write_startup_entry=False,
        )
        self.app.keymap_set_path = path
        return path

    def _prepare_alias_collision(self, root):
        self.app.config_root = root
        self.app.data = {"keymaps": [
            {"id": key, "label": key, "mappings": {}, "triggers": []}
            for key in ("map1", "map2")
        ], "triggers": [], "active_keymap_id": "map1"}
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        targets = self.app.config_service.resolve_child_save_targets(
            self.app.data, config_root=root, keymap_set_path=path,
        )
        alias = targets[(CHILD_KEYMAP, "map2")]
        shifted = os.path.splitext(alias)[0] + "_2.json"
        Path(shifted).parent.mkdir(parents=True, exist_ok=True)
        self.app.config_service.repository.save_json(
            shifted, {"_parent_refs": [path, os.path.join(root, "other.json")]},
        )
        self.assertFalse(Path(alias).exists())
        self.assertTrue(all(
            not item.get(self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH)
            for item in self.app.data["keymaps"]
        ))
        return path, alias, shifted

    @staticmethod
    def _core_actions(actions):
        return [(action.get("type"), action.get("value")) for action in actions]

    @staticmethod
    def _save_choices(rows):
        return {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}

    def _alias_choices(self, rows, alias):
        choices = self._save_choices(rows)
        choices[(CHILD_KEYMAP, "map1")] = (ACTION_SAVE_AS, alias)
        return choices

    def _collect_alias_plan(self, path, alias, confirmation):
        with patch.object(
            self.app.child_save_dialog, "ask_child_save_actions",
            side_effect=lambda rows: self._alias_choices(rows, alias),
        ), patch.object(
            self.app.child_save_dialog, "confirm_recalculated_overwrite",
            side_effect=confirmation,
        ) as confirm:
            result = self.app.keymap_set_io._child_save._collect_child_save_plan(path, "")
        confirm.assert_called_once()
        return result, confirm.call_args.args[0]

    def _check_shared_sequence(self, root, keeper_first):
        path = self._save_initial_sequence(root)
        service = self.app.config_service
        owner = self.app.data["keymaps"][0]
        writer = owner["triggers"][0]
        keeper = deepcopy(writer)
        keeper["key"] = "f2"
        keeper[service.INTERNAL_SEQUENCE_DIRTY] = False
        source = keeper[service.INTERNAL_SEQUENCE_SOURCE_PATH]
        original = Path(service.resolve_config_path(source, root)).read_bytes()
        writer["actions"] = [{"type": "text", "value": "changed"}]
        writer[service.INTERNAL_SEQUENCE_DIRTY] = True
        owner["triggers"] = [keeper, writer] if keeper_first else [writer, keeper]
        with patch.object(self.app.child_save_dialog, "ask_child_save_actions", side_effect=self._save_choices) as ask, patch.object(
            self.app.child_save_dialog, "confirm_recalculated_overwrite", side_effect=self._save_choices,
        ):
            plan, _, _ = self.app.keymap_set_io._child_save._collect_child_save_plan(path, "")
        ask.assert_called_once()
        listed = {(row.kind, row.key) for row in ask.call_args.args[0]}
        self.assertNotIn((CHILD_SEQUENCE, compose_sequence_key("map1", "f2")), listed)
        self.assertIn((CHILD_SEQUENCE, compose_sequence_key("map1", "f1")), listed)
        self._assert_shared_save(path, root, plan, source, original)

    def _assert_shared_save(self, path, root, plan, source, original):
        writer_id = (CHILD_SEQUENCE, compose_sequence_key("map1", "f1"))
        keeper_id = (CHILD_SEQUENCE, compose_sequence_key("map1", "f2"))
        self.assertIsNotNone(plan)
        self.assertEqual(plan.entry_for(*keeper_id).action, ACTION_SKIP)
        self.assertEqual(plan.entry_for(*writer_id).action, ACTION_SAVE)
        service = self.app.config_service
        targets = service.resolve_child_save_targets(
            self.app.data, config_root=root, keymap_set_path=path, save_plan=plan,
        )
        self.assertTrue(targets[writer_id].endswith("_2.json"))
        saved, _ = service.save_runtime_data(
            path, self.app.data, config_root=root, save_plan=plan, write_startup_entry=False,
        )
        triggers = {row["key"]: row for row in saved["keymaps"][0]["triggers"]}
        self.assertEqual(triggers["f2"][service.INTERNAL_SEQUENCE_SOURCE_PATH], source)
        self.assertEqual(Path(service.resolve_config_path(source, root)).read_bytes(), original)
        self.assertEqual(self._core_actions(triggers["f1"]["actions"]), [("text", "changed")])
        self.assertTrue(Path(targets[writer_id]).is_file())
        written = json.loads(Path(targets[writer_id]).read_text(encoding="utf-8"))
        self.assertEqual(self._core_actions(written["actions"]), [("text", "changed")])

    def test_shared_unlisted_sequence_is_skipped_in_both_orders(self):
        for keeper_first in (True, False):
            with self.subTest(keeper_first=keeper_first), tempfile.TemporaryDirectory() as root:
                self._check_shared_sequence(root, keeper_first)

    def test_default_save_rechecks_shifted_new_child_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            path, alias, shifted = self._prepare_alias_collision(root)
            original = Path(shifted).read_bytes()
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.paths, "is_within_config_root", return_value=True,
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: self._alias_choices(rows, alias),
            ) as ask, patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None,
            ) as confirm, patch.object(self.app.config_service.repository, "save_json") as write, patch.object(
                self.app.config_service, "save_runtime_data",
            ) as save, patch.object(tkinter.messagebox, "showerror") as error, patch.object(self.app, "_set_flash_message"):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    path, flash_message="saved", show_success_dialog=False,
                ))
            ask.assert_called_once()
            confirm.assert_called_once()
            self.assertEqual([(row.kind, row.key, row.target_path) for row in confirm.call_args.args[0]], [
                (CHILD_KEYMAP, "map2", shifted),
            ])
            save.assert_not_called()
            write.assert_not_called()
            error.assert_not_called()
            self.assertEqual(Path(shifted).read_bytes(), original)
            self.assertFalse(Path(path).exists())
            self.assertFalse(Path(alias).exists())

    def test_default_recalculation_returns_no_notice(self):
        with tempfile.TemporaryDirectory() as root:
            path, alias, shifted = self._prepare_alias_collision(root)
            with patch.object(self.app.config_service, "resolve_child_save_targets", wraps=self.app.config_service.resolve_child_save_targets) as resolve:
                (plan, notice, deferred), rows = self._collect_alias_plan(path, alias, self._save_choices)
            self.assertIsNotNone(plan)
            self.assertEqual(notice, "")
            self.assertFalse(deferred)
            self.assertEqual([(row.kind, row.key, row.target_path) for row in rows], [
                (CHILD_KEYMAP, "map2", shifted),
            ])
            self.assertGreater(resolve.call_count, 0)
            self.assertTrue(all(not call.kwargs.get("relocate_existing", False) for call in resolve.call_args_list))

    def test_unlisted_row_uses_original_existence_instead_of_provisional_target(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root, "original.json")
            source.write_text("{}", encoding="utf-8")
            child = (CHILD_KEYMAP, "map1")
            target = str(Path(root, "provisional_2.json"))
            self.assertFalse(Path(target).exists())
            arguments = dict(data={"keymaps": [{"id": "map1"}]}, rows=[], choices={}, targets={child: target})
            plan = build_save_plan(**arguments, original_paths={child: str(source)})
            self.assertEqual(plan.entry_for(*child).action, ACTION_SKIP)
            self.assertEqual(build_save_plan(**arguments).entry_for(*child).action, ACTION_SAVE)
            source.unlink()
            Path(target).write_text("{}", encoding="utf-8")
            plan = build_save_plan(**arguments, original_paths={child: str(source)})
            self.assertEqual(plan.entry_for(*child).action, ACTION_SAVE)
