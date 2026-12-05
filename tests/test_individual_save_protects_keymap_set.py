"""個別保存で構成セット本体と startup を保護する。"""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE_AS, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, SavePlanError, sequence_row_token,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class IndividualSaveProtectsKeymapSetTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = os.path.join(self.base, "config")
        self.path = os.path.join(self.base, "sets", "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)
        self.data = {"keymaps": [{"id": "map", "label": "Map", "mappings": {},
                                  "triggers": [{"key": "f1", "label": "F1",
                                                "actions": [{"type": "text", "value": "x"}]}]}]}
        self.service.save_runtime_data(
            self.path, self.data, config_root=self.root, startup_data={},
            write_startup_entry=False,
        )
        self.data = self.service.load_runtime_data_from_keymap_set_path(
            self.path, config_root=self.root,
        )
        self.startup = self.service._startup_entry_path(self.root)
        self.repo.save_json(self.startup, {"keymap_set_path": self.path})

    def _bytes(self, path):
        with open(path, "rb") as stream:
            return stream.read()

    def _keymap_save_as(self, target, *, parent_ref=None):
        keymap = self.data["keymaps"][0]
        return self.service.save_keymap_file(
            target, keymap, parent_ref=self.path if parent_ref is None else parent_ref,
            config_root=self.root, runtime_data={"keymaps": [keymap]},
            save_plan=SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "map", ACTION_SAVE_AS, target),),
                               allow_deferred_index=True),
            reservation_runtime=self.data,
        )

    def test_keymap_save_as_rejects_composition_set_path_without_writes(self):
        before = self._bytes(self.path), self._bytes(self.startup)
        with self.assertRaises(SavePlanError) as ctx:
            self._keymap_save_as(self.path)
        self.assertIn(tr("application.save_plan_execution.destination_duplicate", path=self.path), str(ctx.exception))
        self.assertEqual((self._bytes(self.path), self._bytes(self.startup)), before)

    def test_keymap_save_as_rejects_startup_path(self):
        with self.assertRaises(SavePlanError) as ctx:
            self._keymap_save_as(self.startup)
        self.assertIn(tr("application.save_plan_execution.destination_duplicate", path=self.startup), str(ctx.exception))

    def test_trigger_set_and_sequence_save_as_reject_composition_set_path(self):
        data = self.data
        trigger_set_path = self.service.resolve_config_path(
            data["keymaps"][0][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root,
        )
        before = self._bytes(self.path), self._bytes(self.startup)
        cases = (
            (CHILD_TRIGGER_SET, self.path, SavePlan()),
            (CHILD_SEQUENCE, trigger_set_path, SavePlan(
                entries=(ChildSaveEntry(CHILD_SEQUENCE, sequence_row_token("f1"), ACTION_SAVE_AS, self.path),),
            )),
        )
        for kind, target, plan in cases:
            with self.subTest(kind=kind):
                with self.assertRaises(SavePlanError) as ctx:
                    self.service.save_trigger_set_file(
                        target, data, config_root=self.root, save_plan=plan,
                        keymap_set_path=self.path,
                    )
                self.assertIn(tr("application.save_plan_execution.destination_duplicate", path=self.path), str(ctx.exception))
                self.assertEqual((self._bytes(self.path), self._bytes(self.startup)), before)

    def test_empty_parent_still_rejects_startup_and_trigger_set_without_keymap_set_path(self):
        keymap = self.data["keymaps"][0]
        with self.assertRaises(SavePlanError) as ctx:
            self._keymap_save_as(self.startup, parent_ref="")
        self.assertIn(tr("application.save_plan_execution.destination_duplicate", path=self.startup), str(ctx.exception))
        trigger_path = self.service.resolve_config_path(
            keymap[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root,
        )
        with self.assertRaises(SavePlanError) as ctx:
            self.service.save_trigger_set_file(self.startup, self.data, config_root=self.root)
        self.assertIn(tr("application.save_plan_execution.destination_duplicate", path=self.startup), str(ctx.exception))
