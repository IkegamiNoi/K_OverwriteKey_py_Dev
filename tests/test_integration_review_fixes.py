"""Integration coverage for the phase 90 individual-save review fixes."""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, compose_sequence_key, sequence_row_token,
)
from keyseq.infrastructure.json_repository import JsonRepository


class IntegrationReviewFixesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = os.path.join(self.base, "config")
        self.set_path = self.path("sets", "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)

    def path(self, *parts):
        return os.path.join(self.base, *parts)

    def make_runtime(self):
        keymaps = []
        for key in ("x", "y"):
            kp = self.path("outside", "keymaps", key + ".json")
            tp = self.path("outside", "trigger_sets", key + ".json")
            sp = self.path("outside", "trigger_sets", "sequences", key + "_f1.json")
            self.repo.save_json(kp, {"id": key, "trigger_set_path": tp})
            self.repo.save_json(tp, {"triggers": [{"key": "f1", "label": key,
                "sequence_path": sp}]})
            self.repo.save_json(sp, {"actions": [{"type": "text", "value": key}]})
            keymaps.append({"path": kp})
        self.repo.save_json(self.set_path, {"keymaps": keymaps})
        return self.service.load_runtime_data_from_keymap_set_path(
            self.set_path, config_root=self.root,
        )

    def _dependency_case(self):
        data = self.make_runtime()
        x, y = data["keymaps"]
        x["triggers"][0]["label"] = "y_f1"
        x["triggers"][0]["actions"] = [{"type": "text", "value": "edited"}]
        x["triggers"][0][self.service.INTERNAL_SEQUENCE_DIRTY] = True
        x["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = y[
            "triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        sequence_id = compose_sequence_key("x", "f1")
        plan = SavePlan((
            ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SKIP),
            ChildSaveEntry(CHILD_SEQUENCE, sequence_id, ACTION_SAVE),
        ))
        return data, x, sequence_id, plan

    def _alias_case(self):
        data = self.make_runtime()
        x = data["keymaps"][0]
        x["triggers"][0][self.service.INTERNAL_SEQUENCE_DIRTY] = True
        x["triggers"].insert(0, {"key": "f2", "label": "fresh",
                              "actions": [{"type": "text", "value": "new"}]})
        alias = self.path("outside", "trigger_sets", "sequences", "fresh.json")
        return {**data, "keymaps": [x], "active_keymap_id": "x"}, x, alias

    def _token_collision_case(self):
        data = self.make_runtime()
        x, outside = data["keymaps"]
        collision = self.path("outside", "trigger_sets", "sequences", "samebase.json")
        rows = [
            {"key": "f1", "label": "active-first", "actions": [{"type": "text", "value": "a"}]},
            {"key": "f1", "label": "active-second", "actions": [{"type": "text", "value": "b"}]},
            {"key": "f2", "label": "samebase", "actions": [{"type": "text", "value": "new"}]},
        ]
        rows[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = x["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        rows[1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = collision
        x["triggers"] = rows
        outside["id"] = "f1"
        outside["triggers"][0]["key"] = "2"
        outside["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = collision
        self.repo.save_json(collision, {"actions": [{"type": "text", "value": "keep"}]})
        data["active_keymap_id"] = "x"
        return data, x, collision

    def test_dependency_parent_uses_full_runtime_reservations(self):
        data, x, sequence_id, plan = self._dependency_case()
        arguments = dict(config_root=self.root, keymap_set_path=self.set_path, save_plan=plan)
        without_reservations = self.service.find_dependency_blocked_parents(
            {"keymaps": [x]}, **arguments,
        )
        with_reservations = self.service.find_dependency_blocked_parents(
            {"keymaps": [x]}, **arguments, reservation_runtime=data,
        )
        self.assertNotIn((CHILD_TRIGGER_SET, "x"), without_reservations)
        self.assertEqual(with_reservations[(CHILD_TRIGGER_SET, "x")], [sequence_id])
        targets = self.service.resolve_child_save_targets(
            {"keymaps": [x]}, **arguments, reservation_runtime=data,
        )
        self.assertEqual(os.path.basename(targets[(CHILD_SEQUENCE, sequence_id)]), "y_f1_2.json")

    def test_trigger_set_save_as_reservation_matches_resolved_target(self):
        scoped, x, alias = self._alias_case()
        # The new row precedes the alias; explicit paths must be marked first.
        preview_plan = SavePlan((
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("x", "f1"), ACTION_SAVE_AS, alias),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("x", "f2"), ACTION_SAVE),
        ))
        write_plan = SavePlan((
            ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SAVE_AS, alias),
            ChildSaveEntry(CHILD_SEQUENCE, "f2", ACTION_SAVE),
        ))
        targets = self.service.resolve_child_save_targets(
            scoped, config_root=self.root, keymap_set_path=self.set_path,
            save_plan=preview_plan, reservation_runtime=scoped,
        )
        expected = targets[(CHILD_SEQUENCE, compose_sequence_key("x", "f2"))]
        trigger_path = self.service.resolve_config_path(x[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root)
        saved, _ = self.service.save_trigger_set_file(
            trigger_path, scoped, config_root=self.root, save_plan=write_plan,
        )
        actual = self.service.resolve_config_path(saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root)
        self.assertEqual(actual, expected)
        self.assertEqual(os.path.basename(expected), "fresh_2.json")
        self.assertEqual(self.repo.load_json(expected)["actions"][0]["value"], "new")
        self.assertEqual(self.repo.load_json(alias)["actions"][0]["value"], "x")

    def test_other_trigger_set_row_keeps_source_reservation_on_token_collision(self):
        data, x, collision = self._token_collision_case()
        token = sequence_row_token("f1", 2)
        self.assertEqual(token, compose_sequence_key("f1", "2"))
        plan = SavePlan((ChildSaveEntry(CHILD_SEQUENCE, token, ACTION_SAVE),))
        trigger_path = self.service.resolve_config_path(x[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root)
        saved, _ = self.service.save_trigger_set_file(
            trigger_path, data, config_root=self.root, save_plan=plan,
        )
        self.assertEqual(self.repo.load_json(collision)["actions"][0]["value"], "keep")
        new_source = saved[-1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        self.assertNotEqual(self.service.resolve_config_path(new_source, self.root), collision)
        self.assertEqual(os.path.basename(new_source), "samebase_2.json")
        self.assertEqual(self.repo.load_json(self.service.resolve_config_path(
            new_source, self.root))["actions"][0]["value"], "new")
