"""Regression tests for the final application save-validation fixes."""
import copy
import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import keymap_set_history, save_plan_execution
from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    SavePlan,
    SavePlanError,
    compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class FinalReviewApplicationFixesTest(unittest.TestCase):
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

    def write(self, path, payload):
        self.repo.save_json(path, payload)

    def read(self, path):
        return self.repo.load_json(path)

    def make_runtime(self, keys=("a", "b")):
        keymaps = []
        for key in keys:
            keymaps.append({
                "path": self.service.to_config_relative_or_absolute(
                    self.path("outside", "keymaps", key + ".json"), self.root,
                ),
            })
            self._write_runtime_child(key)
        self.write(self.set_path, {
            "keymaps": keymaps,
            "active_keymap_path": keymaps[0]["path"],
        })
        return self.service.load_runtime_data_from_keymap_set_path(
            self.set_path, config_root=self.root,
        )

    def _write_runtime_child(self, key):
        keymap_path = self.path("outside", "keymaps", key + ".json")
        trigger_path = self.path("outside", "trigger_sets", key + ".json")
        sequence_path = self.path("outside", "sequences", key + "_f1.json")
        stored_sequence = self.service.to_config_relative_or_absolute(sequence_path, self.root)
        self.write(keymap_path, {"id": key, "label": key, "mappings": {"f1": "f2"},
                                 "trigger_set_path": self.service.to_config_relative_or_absolute(
                                     trigger_path, self.root)})
        self.write(trigger_path, {"triggers": [{"key": "f1", "label": key + "_f1",
                                                 "sequence_path": stored_sequence}]})
        self.write(sequence_path, {"actions": [{"type": "text", "value": key}]})

    def snapshot(self):
        paths = [
            os.path.join(parent, name)
            for parent, _, names in os.walk(self.base)
            for name in names if name.endswith(".json")
        ]
        return {path: self.read(path) for path in paths}

    def reject_without_writes(self, operation, *, message_key, target, parent=None):
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as save_json:
            self.service.save_sequence_file(
                self.path("control", "sequence.json"), {"actions": []},
                config_root=self.root,
            )
            save_json.assert_called()
            save_json.reset_mock()
            before = self.snapshot()
            with self.assertRaises(SavePlanError) as ctx:
                operation()
            self.assertIn(
                tr(message_key, path=target, **({"parent": parent} if parent else {})), str(ctx.exception),
            )
            save_json.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_save_as_sequence_source_is_protected_when_trigger_set_is_skipped(self):
        data = self.make_runtime()
        sequence_b = data["keymaps"][1]["triggers"][0]
        b_source = self.service._resolve_config_relative_path(
            sequence_b[self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
        )
        plan = SavePlan(
            entries=(
                ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"),
                               ACTION_SAVE_AS, b_source),
                ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"),
                               ACTION_SAVE_AS, self.path("new", "b-sequence.json")),
                ChildSaveEntry(CHILD_TRIGGER_SET, "b", ACTION_SKIP),
            ),
            allow_deferred_index=True,
        )
        self.reject_without_writes(
            lambda: self.service.save_runtime_data(
                self.set_path, data, config_root=self.root, save_plan=plan,
                write_startup_entry=False,
            ),
            message_key="application.save_plan_execution.destination_overlaps_disk_reference",
            target=b_source,
            parent=self.path("outside", "trigger_sets", "b.json"),
        )

    def test_save_as_sequence_source_is_allowed_when_parent_trigger_set_is_saved(self):
        data = self.make_runtime()
        b_source = self.service._resolve_config_relative_path(
            data["keymaps"][1]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
            self.root,
        )
        plan = SavePlan(entries=(
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"),
                           ACTION_SAVE_AS, b_source),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"),
                           ACTION_SAVE_AS, self.path("new", "b-sequence.json")),
            ChildSaveEntry(CHILD_TRIGGER_SET, "b", ACTION_SAVE),
        ), allow_deferred_index=True)
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as save_json:
            save_json.reset_mock()
            self.service.save_runtime_data(
                self.set_path, data, config_root=self.root, save_plan=plan,
                write_startup_entry=False,
            )
            save_json.assert_called()

    def test_save_as_trigger_set_source_is_protected_when_parent_keymap_is_skipped(self):
        data = self.make_runtime()
        a_source = self.service._resolve_config_relative_path(
            data["keymaps"][0][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root,
        )
        plan = SavePlan(entries=(
            ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SKIP),
            ChildSaveEntry(CHILD_TRIGGER_SET, "a", ACTION_SAVE_AS,
                           self.path("new", "a-trigger-set.json")),
            ChildSaveEntry(CHILD_TRIGGER_SET, "b", ACTION_SAVE_AS, a_source),
        ), allow_deferred_index=True)
        self.reject_without_writes(
            lambda: self.service.save_runtime_data(
                self.set_path, data, config_root=self.root, save_plan=plan,
                write_startup_entry=False,
            ),
            message_key="application.save_plan_execution.destination_overlaps_disk_reference",
            target=a_source,
            parent=self.path("outside", "keymaps", "a.json"),
        )

    def test_missing_parent_in_filtered_payload_protects_save_as_source(self):
        data = self.make_runtime()
        a, b = data["keymaps"]
        source = b["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        parent = self.path("outside", "trigger_sets", "b.json")
        new = self.path("new", "b-sequence.json")
        self.service.record_vacated_path_change(
            data, path=source, new_path=new, kind=CHILD_SEQUENCE,
            parent_paths=(parent,), config_root=self.root,
        )
        b["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = new
        scoped = {**data, "keymaps": [a], "active_keymap_id": "a"}
        plan = SavePlan(entries=(ChildSaveEntry(
            CHILD_SEQUENCE, compose_sequence_key("a", "f1"), ACTION_SAVE_AS, source),))
        self.reject_without_writes(
            lambda: self.service.save_keymap_file(
                a[self.service.INTERNAL_KEYMAP_SOURCE_PATH], a, runtime_data=scoped,
                reservation_runtime=data, parent_ref=self.set_path,
                config_root=self.root, save_plan=plan,
            ), message_key="application.save_plan_execution.destination_overlaps_disk_reference",
            target=self.service.resolve_config_path(source, self.root), parent=parent,
        )

    def test_shared_trigger_set_source_is_protected_when_any_parent_is_skipped(self):
        self.make_runtime(("a", "b", "c"))
        source = self.path("outside", "trigger_sets", "a.json")
        b_path = self.path("outside", "keymaps", "b.json")
        b_payload = self.read(b_path)
        b_payload["trigger_set_path"] = source
        self.write(b_path, b_payload)
        data = self.service.load_runtime_data_from_keymap_set_path(self.set_path, config_root=self.root)
        plan = SavePlan(entries=(
            ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SKIP),
            ChildSaveEntry(CHILD_TRIGGER_SET, "a", ACTION_SAVE_AS, self.path("new", "shared.json")),
            ChildSaveEntry(CHILD_TRIGGER_SET, "c", ACTION_SAVE_AS, source),
        ), allow_deferred_index=True)
        self.reject_without_writes(
            lambda: self.service.save_runtime_data(
                self.set_path, data, config_root=self.root, save_plan=plan, write_startup_entry=False,
            ), message_key="application.save_plan_execution.destination_overlaps_disk_reference",
            target=source, parent=self.path("outside", "keymaps", "a.json"),
        )

    def test_history_path_is_reserved_for_save_and_preview_paths(self):
        for case in ("composition", "keymap", "trigger_set", "sequence"):
            with self.subTest(case=case):
                self._assert_history_write_rejected(case)

    def _assert_history_write_rejected(self, case):
        data = self.make_runtime()
        history_path = keymap_set_history.history_absolute_path(
            self.service, config_root=self.root,
        )
        self.reject_without_writes(
            self._history_save_operation(case, data, history_path),
            message_key="application.save_plan_execution.destination_duplicate",
            target=history_path,
        )

    def test_preview_rejects_history_path(self):
        data = self.make_runtime()
        history_path = keymap_set_history.history_absolute_path(
            self.service, config_root=self.root,
        )
        plan = SavePlan(entries=(ChildSaveEntry(
            CHILD_SEQUENCE, compose_sequence_key("a", "f1"), ACTION_SAVE_AS, history_path,
        ),))
        operation = lambda: self.service.preview_child_payloads(
            self.set_path, data, config_root=self.root, split_base_dir="", save_plan=plan,
        )
        self.reject_without_writes(
            operation, message_key="application.save_plan_execution.destination_duplicate",
            target=history_path,
        )

    def _history_save_operation(self, case, data, history_path):
        sequence_entry = ChildSaveEntry(
            CHILD_SEQUENCE, compose_sequence_key("a", "f1"), ACTION_SAVE_AS, history_path,
        )
        if case == "composition":
            plan = SavePlan(entries=(sequence_entry,))
            return lambda: self.service.save_runtime_data(
                self.set_path, data, config_root=self.root, save_plan=plan,
                write_startup_entry=False,
            )
        if case == "keymap":
            return self._keymap_history_operation(data, history_path)
        if case == "trigger_set":
            return lambda: self.service.save_trigger_set_file(
                history_path, data, config_root=self.root, keymap_set_path=self.set_path,
            )
        trigger = data["keymaps"][0]["triggers"][0]
        return lambda: self.service.save_sequence_file(
            history_path, trigger, config_root=self.root,
            runtime_data=data, keymap_set_path=self.set_path,
        )

    def _keymap_history_operation(self, data, history_path):
        keymap = data["keymaps"][0]
        plan = SavePlan(entries=(ChildSaveEntry(
            CHILD_KEYMAP, "a", ACTION_SAVE_AS, history_path,
        ),))
        return lambda: self.service.save_keymap_file(
            history_path, keymap, parent_ref=self.set_path,
            config_root=self.root, runtime_data={"keymaps": [keymap]},
            save_plan=plan, reservation_runtime=data,
        )

    def test_explicit_keymap_destination_wins_over_new_keymap_candidate_in_both_orders(self):
        for order in (("a", "b"), ("b", "a")):
            with self.subTest(order=order):
                self._assert_explicit_keymap_order(order)

    def _assert_explicit_keymap_order(self, order):
        data = self.make_runtime(("a",))
        original = data["keymaps"][0]
        added = copy.deepcopy(original)
        added.update(id="b", label="B", triggers=[])
        added.pop(self.service.INTERNAL_KEYMAP_SOURCE_PATH, None)
        added.pop(self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH, None)
        data["keymaps"] = [{"a": original, "b": added}[key] for key in order]
        args = dict(config_root=self.root, keymap_set_path=self.set_path)
        candidate = self.service.resolve_child_save_targets(data, **args)[(CHILD_KEYMAP, "b")]
        plan = SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, candidate),))
        targets = self.service.resolve_child_save_targets(data, **args, save_plan=plan)
        self.assertEqual(targets[(CHILD_KEYMAP, "a")], candidate)
        self.assertNotEqual(targets[(CHILD_KEYMAP, "b")], candidate)
        stem, extension = os.path.splitext(candidate)
        self.assertEqual(targets[(CHILD_KEYMAP, "b")], stem + "_2" + extension)
        self.service.save_runtime_data(
            self.set_path, data, config_root=self.root, save_plan=plan,
            write_startup_entry=False,
        )
        self.assertEqual(self.read(candidate)["id"], "a")
        self.assertEqual(self.read(targets[(CHILD_KEYMAP, "b")])["id"], "b")

    def test_keymap_save_uses_reservation_runtime_for_blocked_parent_validation(self):
        data, keymap, plan = self._dependency_case()
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as save_json:
            save_json.reset_mock()
            self.service.save_keymap_file(
                keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH], keymap,
                parent_ref=self.set_path, config_root=self.root,
                runtime_data={"keymaps": [keymap]}, save_plan=plan,
            )
            save_json.assert_called()

            data, keymap, plan = self._dependency_case()
            save_json.reset_mock()
            with self.assertRaises(SavePlanError) as ctx:
                self.service.save_keymap_file(
                    keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH], keymap,
                    parent_ref=self.set_path, config_root=self.root,
                    runtime_data={"keymaps": [keymap]}, save_plan=plan,
                    reservation_runtime=data,
                )
            expected = tr("application.keymap_save_plan.trigger_set_save_required")
            self.assertIn(expected, str(ctx.exception))
            save_json.assert_not_called()

    def _dependency_case(self):
        data = self.make_runtime()
        keymap, other = data["keymaps"]
        sequence = keymap["triggers"][0]
        sequence["label"] = "b_f1"
        sequence["actions"] = [{"type": "text", "value": "edited"}]
        sequence[self.service.INTERNAL_SEQUENCE_DIRTY] = True
        sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = other["triggers"][0][
            self.service.INTERNAL_SEQUENCE_SOURCE_PATH
        ]
        sequence_key = compose_sequence_key("a", "f1")
        plan = SavePlan(
            entries=(
                ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE),
                ChildSaveEntry(CHILD_TRIGGER_SET, "a", ACTION_SKIP),
                ChildSaveEntry(CHILD_SEQUENCE, sequence_key, ACTION_SAVE),
            ),
            allow_deferred_index=True,
        )
        filtered = {"keymaps": [keymap]}
        arguments = dict(config_root=self.root, keymap_set_path=self.set_path, save_plan=plan)
        self._assert_reservation_shifts_sequence(filtered, arguments, data, sequence_key)
        return data, keymap, plan

    def _assert_reservation_shifts_sequence(self, filtered, arguments, data, sequence_key):
        without_reservations = self.service.find_dependency_blocked_parents(filtered, **arguments)
        self.assertNotIn((CHILD_TRIGGER_SET, "a"), without_reservations)
        unreserved_target = self.service.resolve_child_save_targets(
            filtered, **arguments,
        )[(CHILD_SEQUENCE, sequence_key)]
        other_sequence = data["keymaps"][1]["triggers"][0]
        other_sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = (
            self.service.to_config_relative_or_absolute(unreserved_target, self.root)
        )
        os.makedirs(os.path.dirname(unreserved_target), exist_ok=True)
        self.write(unreserved_target, {"id": "collision"})
        blocked = self.service.find_dependency_blocked_parents(
            filtered, **arguments, reservation_runtime=data,
        )
        self.assertEqual(blocked[(CHILD_TRIGGER_SET, "a")], [sequence_key])
        target = self.service.resolve_child_save_targets(
            filtered, **arguments, reservation_runtime=data,
        )[(CHILD_SEQUENCE, sequence_key)]
        self.assertNotEqual(target, unreserved_target)


if __name__ == "__main__":
    unittest.main()
