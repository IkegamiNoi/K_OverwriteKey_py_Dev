"""個別保存の予約と保存前重なり検証（phase 90 task_04）。"""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE,
    CHILD_TRIGGER_SET, ChildSaveEntry, SavePlan, SavePlanError, compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class IndividualSaveReservationTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = os.path.join(self.base, "config")
        self.set_path = os.path.join(self.base, "nearby", "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)

    def path(self, *parts):
        return os.path.join(self.base, *parts)

    def make_runtime(self, *, shared=False):
        keymaps = []
        for key in ("x", "y"):
            kp = self.path("outside", "keymaps", key + ".json")
            trigger_id = "x" if shared else key
            tp = self.path("outside", "trigger_sets", trigger_id + ".json")
            sp = self.path("outside", "trigger_sets", "sequences", key + "_f1.json")
            self.repo.save_json(kp, {"id": key, "trigger_set_path": tp})
            if not shared or key == "x":
                self.repo.save_json(tp, {"triggers": [{"key": "f1", "label": key,
                    "sequence_path": sp}]})
            self.repo.save_json(sp, {"actions": [{"type": "text", "value": key}]})
            keymaps.append({"path": kp})
        self.repo.save_json(self.set_path, {"keymaps": keymaps})
        data = self.service.load_runtime_data_from_keymap_set_path(
            self.set_path, config_root=self.root,
        )
        return data

    def snapshot(self):
        paths = [os.path.join(parent, name) for parent, _, names in os.walk(self.base)
                 for name in names if name.endswith(".json")]
        return {path: self.repo.load_json(path) for path in paths}

    def test_keymap_save_as_cannot_target_other_keymaps_sequence(self):
        data = self.make_runtime()
        x = data["keymaps"][0]
        y_sequence = data["keymaps"][1]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        resolved_y_sequence = self.service.resolve_config_path(y_sequence, self.root)
        plan = SavePlan((
            ChildSaveEntry(CHILD_KEYMAP, "x", ACTION_SAVE),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("x", "f1"), ACTION_SAVE_AS, resolved_y_sequence),
        ))
        before = self.snapshot()
        with self.assertRaises(SavePlanError) as ctx:
            self.service.save_keymap_file(
                x[self.service.INTERNAL_KEYMAP_SOURCE_PATH], x, config_root=self.root,
                runtime_data={"keymaps": [x]}, reservation_runtime=data, save_plan=plan,
            )
        self.assertIn(tr("application.save_plan_execution.destination_overlaps_unsaved_child", path=resolved_y_sequence), str(ctx.exception))
        self.assertEqual(self.snapshot(), before)

    def test_keymap_new_sequence_reserves_other_keymaps_source_name(self):
        data = self.make_runtime()
        x = data["keymaps"][0]
        y_source = data["keymaps"][1]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        x["triggers"].append({"key": "f1", "label": "y_f1", "actions": [{"type": "text", "value": "new"}]})
        targets = self.service.resolve_child_save_targets(
            {"keymaps": [x]}, config_root=self.root, keymap_set_path=self.set_path,
            reservation_runtime=data,
        )
        new_key = compose_sequence_key("x", "f1", 2)
        target = targets[(CHILD_SEQUENCE, new_key)]
        self.assertEqual(os.path.basename(target), "y_f1_2.json")
        resolved_target = self.service.resolve_config_path(target, self.root)
        self.assertNotEqual(resolved_target, self.service.resolve_config_path(y_source, self.root))
        self.service.save_keymap_file(
            x[self.service.INTERNAL_KEYMAP_SOURCE_PATH], x, config_root=self.root,
            runtime_data={"keymaps": [x]}, reservation_runtime=data,
            save_plan=SavePlan((ChildSaveEntry(CHILD_KEYMAP, "x", ACTION_SAVE),)),
        )
        self.assertEqual(self.repo.load_json(resolved_target)["actions"][0]["value"], "new")
        self.assertEqual(self.repo.load_json(self.service.resolve_config_path(y_source, self.root))["actions"][0]["value"], "y")

    def test_trigger_set_save_as_cannot_target_other_keymaps_trigger_set(self):
        data = self.make_runtime()
        y_trigger = data["keymaps"][1][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH]
        y_trigger = self.service.resolve_config_path(y_trigger, self.root)
        plan = SavePlan((
            ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SAVE_AS, y_trigger),
            ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SAVE),
            ChildSaveEntry(CHILD_TRIGGER_SET, "y", ACTION_SKIP),
        ))
        before = self.snapshot()
        with self.assertRaises(SavePlanError) as ctx:
            self.service.save_trigger_set_file(
                y_trigger, data, config_root=self.root, save_plan=plan,
            )
        self.assertIn(tr("application.save_plan_execution.destination_overlaps_unsaved_child", path=y_trigger), str(ctx.exception))
        self.assertEqual(self.snapshot(), before)

    def test_trigger_set_save_reserves_other_keymaps_sequence_name(self):
        data = self.make_runtime()
        x = data["keymaps"][0]
        y_sequence = data["keymaps"][1]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        x["triggers"].append({"key": "f2", "label": "y_f1", "actions": [{"type": "text", "value": "new"}]})
        saved_triggers, _ = self.service.save_trigger_set_file(
            x[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], data, config_root=self.root,
        )
        saved_new = saved_triggers[-1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        self.assertEqual(os.path.basename(saved_new), "y_f1_2.json")
        self.assertNotEqual(
            self.service.resolve_config_path(saved_new, self.root),
            self.service.resolve_config_path(y_sequence, self.root),
        )
        self.assertEqual(self.repo.load_json(self.service.resolve_config_path(y_sequence, self.root))["actions"][0]["value"], "y")
        self.assertEqual(self.repo.load_json(self.service.resolve_config_path(saved_new, self.root))["actions"][0]["value"], "new")

    def test_filtered_keymaps_can_overwrite_their_own_source(self):
        data = self.make_runtime(shared=True)
        x = data["keymaps"][0]
        own_keymap = x[self.service.INTERNAL_KEYMAP_SOURCE_PATH]
        x["label"] = "X updated"
        keymap_plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "x", ACTION_SAVE),))
        self.service.save_keymap_file(
            own_keymap, x, config_root=self.root, runtime_data={"keymaps": [x]},
            reservation_runtime=data, save_plan=keymap_plan,
        )
        y = data["keymaps"][1]
        y["label"] = "Y updated"
        self.service.save_keymap_file(
            y[self.service.INTERNAL_KEYMAP_SOURCE_PATH], y, config_root=self.root,
            runtime_data={"keymaps": [y]}, reservation_runtime=data,
            save_plan=SavePlan((ChildSaveEntry(CHILD_KEYMAP, "y", ACTION_SAVE),)),
        )
        self.assertEqual(self.repo.load_json(own_keymap)["label"], "X updated")
        self.assertEqual(self.repo.load_json(y[self.service.INTERNAL_KEYMAP_SOURCE_PATH])["label"], "Y updated")

    def test_shared_trigger_set_can_overwrite_own_source_and_sequence(self):
        data = self.make_runtime(shared=True)
        x = data["keymaps"][0]
        shared_path = self.service.resolve_config_path(x[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root)
        x["triggers"][0]["suppress"] = True
        own_sequence = self.service.resolve_config_path(
            x["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
        )
        x["triggers"][0]["actions"][0]["value"] = "sequence updated"
        trigger_plan = SavePlan((ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SAVE),))
        saved_triggers, _ = self.service.save_trigger_set_file(
            shared_path, data, config_root=self.root, save_plan=trigger_plan,
        )
        self.assertEqual(self.service.resolve_config_path(
            saved_triggers[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
        ), own_sequence)
        self.assertTrue(self.repo.load_json(shared_path)["triggers"][0]["suppress"])
        self.assertEqual(self.repo.load_json(own_sequence)["actions"][0]["value"], "sequence updated")
