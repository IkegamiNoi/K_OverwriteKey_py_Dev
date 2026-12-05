"""Overwrite rechecks for individual keymap and trigger-set saves."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, CHILD_SEQUENCE, CHILD_TRIGGER_SET, ChildSaveEntry, SavePlan,
    compose_sequence_key, sequence_row_token,
)
from keyseq.presentation.controllers.config_io.child_save_rows import ChildSaveRow, SHARE_SOLE
from keyseq.presentation.controllers.config_io.individual_save_recheck import retarget_rows
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.shared.i18n import fix_language

fix_language("ja")


class IndividualSaveRecheckTest(unittest.TestCase):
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

    @staticmethod
    def _keymap(key: str) -> dict:
        return {"id": key, "label": key, "mappings": {}, "triggers": [{
            "key": "f1", "label": "Existing",
            "actions": [{"type": "text", "value": "original"}],
        }]}

    def _prepare_runtime(self, root: str, *, second_map: bool = False) -> dict:
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        keymaps = [self._keymap("map1")]
        if second_map:
            keymaps.append(self._keymap("map2"))
        self.app.config_root = root
        self.app.keymap_set_path = path
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            path, {"keymaps": keymaps, "triggers": [], "active_keymap_id": "map1"},
            config_root=root, startup_data={}, write_startup_entry=False,
        )
        return self.app.data["keymaps"][0]

    def _add_new_sequence(self, keymap: dict, *, alias_existing: bool = False) -> dict:
        if alias_existing:
            keymap["triggers"][0][self.app.config_service.INTERNAL_SEQUENCE_DIRTY] = True
        sequence = {"key": "f2", "label": "New sequence",
                    "actions": [{"type": "text", "value": "new"}]}
        keymap["triggers"].append(sequence)
        return sequence

    def _provisional_path(self, keymap: dict) -> str:
        key = compose_sequence_key(keymap["id"], "f2")
        plan = SavePlan(entries=(ChildSaveEntry(CHILD_SEQUENCE, key, ACTION_SAVE),))
        scoped = {**self.app.data, "keymaps": [keymap], "active_keymap_id": keymap["id"]}
        return self.app.config_service.resolve_child_save_targets(
            scoped, config_root=self.app.config_root, keymap_set_path=self.app.keymap_set_path,
            save_plan=plan,
        )[(CHILD_SEQUENCE, key)]

    @staticmethod
    def _row_key(operation: str, key: str) -> str:
        return compose_sequence_key("map1", key) if operation == "keymap" else sequence_row_token(key)

    def _choices(self, rows: list, operation: str, alias: str = "") -> dict:
        choices = {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}
        if alias:
            choices[(CHILD_SEQUENCE, self._row_key(operation, "f1"))] = (ACTION_SAVE_AS, alias)
        return choices

    @contextmanager
    def _save_dialogs(self, operation: str, alias: str = ""):
        with ExitStack() as stack:
            def enter(target, name, **kwargs):
                return stack.enter_context(patch.object(target, name, **kwargs))

            ask = enter(self.app.child_save_dialog, "ask_child_save_actions",
                        side_effect=lambda rows: self._choices(rows, operation, alias))
            confirm = enter(self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None)
            service = self.app.config_service
            writes = enter(service.repository, "save_json", wraps=service.repository.save_json)
            resolve = enter(service, "resolve_child_save_targets", wraps=service.resolve_child_save_targets)
            keymap_save = enter(service, "save_keymap_file", wraps=service.save_keymap_file)
            trigger_save = enter(service, "save_trigger_set_file", wraps=service.save_trigger_set_file)
            errors = enter(message_box_module, "showerror")
            for target, name in (
                (self.app.paths, "is_within_config_root"),
                (self.app.keymap_panel, "refresh_keymap_list_ui"),
                (self.app.layout, "refresh_keyboard_window"),
                (self.app.trigger_panel, "refresh_triggers"),
                (self.app.trigger_panel, "refresh_actions"),
                (message_box_module, "showinfo"), (message_box_module, "showwarning"),
                (self.app, "_set_flash_message"),
            ):
                enter(target, name, return_value=True)
            yield SimpleNamespace(ask=ask, confirm=confirm, writes=writes, resolve=resolve,
                                  keymap_save=keymap_save, trigger_save=trigger_save, errors=errors)

    def _save(self, operation: str, keymap: dict) -> bool:
        service = self.app.config_service
        if operation == "keymap":
            return self.app.keymap_io.save_keymap_to_path(
                0, keymap, keymap[service.INTERNAL_KEYMAP_SOURCE_PATH],
            )
        path = service.resolve_config_path(
            keymap[service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.app.config_root,
        )
        return self.app.trigger_set_io.save_trigger_set_to_path(path)

    def _assert_cancelled_shift(self, operation: str) -> None:
        with tempfile.TemporaryDirectory() as root:
            keymap = self._prepare_runtime(root)
            self._add_new_sequence(keymap, alias_existing=True)
            provisional = self._provisional_path(keymap)
            shifted = Path(provisional).with_name(Path(provisional).stem + "_2.json")
            shifted.parent.mkdir(parents=True, exist_ok=True)
            shifted.write_text('{"external": true}', encoding="utf-8")
            before = {path: path.read_bytes() for path in Path(root).rglob("*.json")}
            with self._save_dialogs(operation, provisional) as calls:
                self.assertFalse(self._save(operation, keymap))
            calls.errors.assert_not_called()
            calls.ask.assert_called_once()
            displayed = {row.key: row.target_path for row in calls.ask.call_args.args[0]}
            self.assertEqual(displayed[self._row_key(operation, "f2")], provisional)
            calls.confirm.assert_called_once()
            confirmed = calls.confirm.call_args.args[0]
            self.assertEqual([(row.key, row.target_path) for row in confirmed],
                             [(self._row_key(operation, "f2"), str(shifted))])
            calls.writes.assert_not_called()
            calls.keymap_save.assert_not_called()
            calls.trigger_save.assert_not_called()
            self.assertEqual({path: path.read_bytes() for path in Path(root).rglob("*.json")}, before)

    def _assert_reserved_save(self, root: str) -> None:
        keymap = self._prepare_runtime(root, second_map=True)
        self._add_new_sequence(keymap)
        provisional = self._provisional_path(keymap)
        reserved = self.app.data["keymaps"][1]["triggers"][0]
        reserved[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH] = provisional
        Path(provisional).parent.mkdir(parents=True, exist_ok=True)
        Path(provisional).write_text('{"actions": [{"type": "text", "value": "keep"}]}', encoding="utf-8")
        original = Path(provisional).read_bytes()
        with self._save_dialogs("keymap") as calls:
            self.assertTrue(self._save("keymap", keymap))
        calls.errors.assert_not_called()
        calls.ask.assert_called_once()
        self.assertGreater(calls.writes.call_count, 0)
        calls.confirm.assert_not_called()
        rows = {row.key: row for row in calls.ask.call_args.args[0]}
        target = rows[compose_sequence_key("map1", "f2")].target_path
        self.assertEqual(target, str(Path(provisional).with_name(Path(provisional).stem + "_2.json")))
        self.assertTrue(Path(target).is_file())
        self.assertEqual(Path(provisional).read_bytes(), original)

    def _assert_no_confirmation(self, operation: str, alias_existing: bool) -> None:
        with tempfile.TemporaryDirectory() as root:
            keymap = self._prepare_runtime(root)
            self._add_new_sequence(keymap, alias_existing=alias_existing)
            provisional = self._provisional_path(keymap)
            target = Path(provisional)
            if alias_existing:
                target = target.with_name(target.stem + "_2.json")
            self.assertFalse(target.exists())
            with self._save_dialogs(operation, provisional if alias_existing else "") as calls:
                self.assertTrue(self._save(operation, keymap))
            calls.errors.assert_not_called()
            calls.ask.assert_called_once()
            self.assertGreater(calls.resolve.call_count, 0)
            self.assertGreater(calls.writes.call_count, 0)
            calls.confirm.assert_not_called()
            self.assertTrue(target.is_file())

    def test_keymap_save_rechecks_shifted_existing_sequence_and_cancel_writes_nothing(self):
        self._assert_cancelled_shift("keymap")

    def test_trigger_set_save_rechecks_shifted_existing_sequence_and_cancel_writes_nothing(self):
        self._assert_cancelled_shift("trigger_set")

    def test_keymap_save_preserves_other_keymaps_reserved_sequence_file(self):
        with tempfile.TemporaryDirectory() as root:
            self._assert_reserved_save(root)

    def test_both_individual_save_paths_skip_confirmation_without_shift(self):
        for operation in ("keymap", "trigger_set"):
            with self.subTest(operation=operation):
                self._assert_no_confirmation(operation, False)

    def test_both_individual_save_paths_skip_confirmation_for_nonexistent_shifted_target(self):
        for operation in ("keymap", "trigger_set"):
            with self.subTest(operation=operation):
                self._assert_no_confirmation(operation, True)

    def test_retarget_rows_preserves_row_when_canonical_target_is_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            self.app.config_root = root
            target = os.path.join(root, "child.json")
            row = ChildSaveRow(
                kind=CHILD_TRIGGER_SET, key="map1", display_name="Existing",
                target_path=target, share_state=SHARE_SOLE, share_text="sole",
                default_action=ACTION_SAVE,
            )

            result = retarget_rows(self.app, {}, [row], {(CHILD_TRIGGER_SET, "map1"): target})

        self.assertIs(result[0], row)
