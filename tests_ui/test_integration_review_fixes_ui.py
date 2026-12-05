"""Presentation integration coverage for phase 90 review fixes."""
from copy import deepcopy
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SKIP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, compose_sequence_key,
)
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.shared.i18n import fix_language, tr
from keyseq.presentation.controllers.config_io.child_save_rows import SHARE_SOLE

fix_language("ja")


class IntegrationReviewFixesUiTest(unittest.TestCase):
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

    def _load(self, root, *, second=False):
        self.app.config_root = root
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        keymaps = [{"id": key, "label": key, "mappings": {}, "triggers": [{
            "key": "f1", "label": "shared", "actions": [{"type": "text", "value": key}],
        }]} for key in (("x", "y") if second else ("x",))]
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            path, {"keymaps": keymaps, "triggers": [], "active_keymap_id": "x"},
            config_root=root, startup_data={}, write_startup_entry=False,
        )
        self.app.keymap_set_path = path
        return self.app.data["keymaps"][0]

    def _shared_sequence(self, root, keeper_first):
        keymap = self._load(root)
        service = self.app.config_service
        writer = keymap["triggers"][0]
        keeper = deepcopy(writer)
        keeper["key"] = "f2"
        keeper[service.INTERNAL_SEQUENCE_DIRTY] = False
        source = service.resolve_config_path(writer[service.INTERNAL_SEQUENCE_SOURCE_PATH], root)
        original = Path(source).read_bytes()
        writer["actions"] = [{"type": "text", "value": "changed"}]
        writer[service.INTERNAL_SEQUENCE_DIRTY] = True
        keymap["triggers"] = [keeper, writer] if keeper_first else [writer, keeper]
        return keymap, source, original

    def test_keymap_controller_promotes_required_trigger_set_to_save(self):
        with tempfile.TemporaryDirectory() as root:
            keymap = self._load(root, second=True)
            service = self.app.config_service
            shared_source = self.app.data[
                "keymaps"][1]["triggers"][0][service.INTERNAL_SEQUENCE_SOURCE_PATH]
            keymap["triggers"][0][service.INTERNAL_SEQUENCE_SOURCE_PATH] = shared_source
            keymap["triggers"][0][service.INTERNAL_SEQUENCE_DIRTY] = True
            keymap["triggers"][0]["actions"] = [{"type": "text", "value": "edited"}]
            keymap["triggers"][0]["label"] = Path(service.resolve_config_path(
                shared_source, root)).stem
            plan = SavePlan((
                ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SKIP),
                ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("x", "f1"), ACTION_SAVE),
            ))
            with patch.object(service, "find_dependency_blocked_parents", wraps=service.find_dependency_blocked_parents) as blocked:
                result = self.app.keymap_io._save_required_trigger_sets(
                    {**self.app.data, "keymaps": [keymap]}, plan, [],
                )
            blocked.assert_called_once()
            self.assertIs(blocked.call_args.kwargs.get("reservation_runtime"), self.app.data)
            self.assertEqual(result.entry_for(CHILD_TRIGGER_SET, "x").action, ACTION_SAVE)

    def test_target_and_relocation_recalculation_returns_sequence_notice(self):
        collector = self.app.keymap_set_io._child_save
        plan = SavePlan((ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SAVE),))
        row = SimpleNamespace(kind=CHILD_SEQUENCE, key=compose_sequence_key("x", "f1"), target_path="/before.json")
        targets = {(CHILD_SEQUENCE, row.key): "/after.json"}
        choices = {}
        with patch.object(collector, "_collect_rows_and_targets", return_value=(targets, [row])), \
             patch.object(self.app.child_save_dialog, "ask_child_save_actions", return_value=choices), \
             patch.object(collector, "_build_plan", return_value=plan), \
             patch.object(collector, "_relocation_targets_changed", return_value=True), \
             patch.object(collector, "_trigger_target_changed", return_value=True), \
             patch.object(collector, "_rebuild_plan_with_targets", return_value=(plan, targets)), \
             patch.object(collector, "_confirm_recalculated_overwrites", return_value=(plan, choices, targets)), \
             patch.object(collector, "_blocked_parents", return_value={}):
            result = collector._collect_child_save_plan("/set.json", "")
        self.assertEqual(result[1], tr("config_io.keymap_set.recalculated_sequences_notice", count=1))

    def test_keymap_individual_save_preserves_unlisted_shared_sequence_in_both_orders(self):
        for keeper_first in (True, False):
            with self.subTest(keeper_first=keeper_first), tempfile.TemporaryDirectory() as root:
                keymap, source, original = self._shared_sequence(root, keeper_first)
                service = self.app.config_service
                saved = patch.object(service, "save_keymap_file", wraps=service.save_keymap_file)
                with patch.object(self.app.child_save_dialog, "ask_child_save_actions",
                                  side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}), \
                     saved as save_call, \
                     patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), \
                     patch.object(self.app.layout, "refresh_keyboard_window"), \
                     patch.object(message_box_module, "showinfo"), \
                     patch.object(message_box_module, "showerror"), \
                     patch.object(self.app, "_set_flash_message"):
                    self.assertTrue(self.app.keymap_io.save_keymap_to_path(
                        0, keymap, keymap[service.INTERNAL_KEYMAP_SOURCE_PATH],
                    ))
                save_call.assert_called_once()
                plan = save_call.call_args.kwargs["save_plan"]
                self.assertEqual(plan.entry_for(CHILD_SEQUENCE, compose_sequence_key("x", "f2")).action,
                                 ACTION_SKIP)
                self.assertEqual(Path(source).read_bytes(), original)

    def test_trigger_set_individual_save_preserves_unlisted_shared_sequence_in_both_orders(self):
        for keeper_first in (True, False):
            with self.subTest(keeper_first=keeper_first), tempfile.TemporaryDirectory() as root:
                keymap, source, original = self._shared_sequence(root, keeper_first)
                service = self.app.config_service
                saved = patch.object(service, "save_trigger_set_file", wraps=service.save_trigger_set_file)
                with patch.object(self.app.child_save_dialog, "ask_child_save_actions",
                                  side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}), \
                     saved as save_call, \
                     patch.object(self.app.trigger_panel, "refresh_triggers"), \
                     patch.object(self.app.trigger_panel, "refresh_actions"), \
                     patch.object(message_box_module, "showinfo"), \
                     patch.object(message_box_module, "showerror"), \
                     patch.object(self.app, "_set_flash_message"):
                    trigger_path = service.resolve_config_path(
                        keymap[service.INTERNAL_TRIGGER_SET_SOURCE_PATH], root,
                    )
                    self.assertTrue(self.app.trigger_set_io.save_trigger_set_to_path(trigger_path))
                save_call.assert_called_once()
                plan = save_call.call_args.kwargs["save_plan"]
                self.assertEqual(plan.entry_for(CHILD_SEQUENCE, "f2").action, ACTION_SKIP)
                self.assertEqual(Path(source).read_bytes(), original)

    def test_dependency_trigger_target_recalculation_returns_sequence_notice(self):
        collector = self.app.keymap_set_io._child_save
        parent_id = (CHILD_TRIGGER_SET, "x")
        plan = SavePlan((ChildSaveEntry(*parent_id, ACTION_SKIP),))
        row = SimpleNamespace(kind=CHILD_SEQUENCE, key=compose_sequence_key("x", "f1"), target_path="/before.json")
        targets = {(CHILD_SEQUENCE, row.key): "/after.json"}
        choices = {}
        with patch.object(collector, "_collect_rows_and_targets", return_value=(targets, [row])), \
             patch.object(self.app.child_save_dialog, "ask_child_save_actions", return_value=choices), \
             patch.object(collector, "_build_plan", return_value=plan), \
             patch.object(collector, "_relocation_targets_changed", side_effect=[False, True]), \
             patch.object(collector, "_trigger_target_changed", side_effect=[False, True]), \
             patch.object(collector, "_rebuild_plan_with_targets", return_value=(plan, targets)), \
             patch.object(collector, "_confirm_recalculated_overwrites", return_value=(plan, choices, targets)), \
             patch.object(collector, "_blocked_parents", side_effect=[{parent_id: [row.key]}, {}]), \
             patch.object(collector, "_dependency_parent_row", return_value=SimpleNamespace(share_state=SHARE_SOLE)):
            result = collector._collect_child_save_plan("/set.json", "")
        self.assertEqual(result[1], tr("config_io.keymap_set.recalculated_sequences_notice", count=1))
