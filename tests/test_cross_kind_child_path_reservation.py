"""構成セット保存時の子ファイル予約を種類横断で確認する（phase 92 task_01）。"""
from __future__ import annotations

import copy
import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import child_path_reservation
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


class CrossKindChildPathReservationTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = self.path("config")
        self.set_path = self.path("nearby", "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)

    def path(self, *parts):
        return os.path.join(self.base, *parts)

    def write(self, path, payload):
        self.repo.save_json(path, payload)

    def make_runtime(self):
        """Load a normal split runtime so tests exercise the public save path."""
        keymap_path = self.path("outside", "keymaps", "alpha.json")
        trigger_path = self.path("outside", "trigger_sets", "alpha.json")
        sequence_path = self.path("outside", "sequences", "alpha_f1.json")
        self.write(keymap_path, {
            "id": "alpha", "label": "alpha", "mappings": {"f1": "f2"},
            "trigger_set_path": trigger_path,
        })
        self.write(trigger_path, {"triggers": [{
            "key": "f1", "label": "alpha_f1", "sequence_path": sequence_path,
        }]})
        self.write(sequence_path, {"actions": [{"type": "text", "value": "original"}]})
        self.write(self.set_path, {"keymaps": [{"path": keymap_path}], "active_keymap_path": keymap_path})
        return self.service.load_runtime_data_from_keymap_set_path(self.set_path, config_root=self.root)

    def targets(self, data, plan=None, *, reservation_runtime=None, split_base_dir=""):
        return self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.set_path,
            split_base_dir=split_base_dir, save_plan=plan or SavePlan(),
            reservation_runtime=reservation_runtime,
        )

    def save(self, data, plan=None, *, relocate=False, split_base_dir=""):
        return self.service.save_runtime_data(
            self.set_path, data, config_root=self.root, save_plan=plan or SavePlan(),
            write_startup_entry=False, relocate_existing=relocate,
            split_base_dir=split_base_dir,
        )

    def snapshot(self):
        paths = [os.path.join(parent, name) for parent, _, names in os.walk(self.base)
                 for name in names if name.endswith(".json")]
        return {path: self.repo.load_json(path) for path in paths}

    @staticmethod
    def new_keymap(template, key):
        result = copy.deepcopy(template)
        result["id"] = key
        result["label"] = key
        result.pop(ConfigService.INTERNAL_KEYMAP_SOURCE_PATH, None)
        result.pop(ConfigService.INTERNAL_TRIGGER_SET_SOURCE_PATH, None)
        result.pop(ConfigService.INTERNAL_TRIGGER_SET_PARENT_REFS, None)
        result["triggers"] = [{"key": "f9", "label": key + "_f9",
                               "actions": [{"type": "text", "value": key}]}]
        return result

    def set_source(self, child, key, path):
        child[key] = path
        self.write(path, {"actions": [{"type": "text", "value": "reserved"}]})

    def test_01_all_six_cross_kind_directions_reserve_existing_child_paths(self):
        """keymap/sequence, trigger-set/sequence, keymap/trigger-set in both directions."""
        cases = (
            (CHILD_KEYMAP, CHILD_SEQUENCE), (CHILD_SEQUENCE, CHILD_KEYMAP),
            (CHILD_TRIGGER_SET, CHILD_SEQUENCE), (CHILD_SEQUENCE, CHILD_TRIGGER_SET),
            (CHILD_KEYMAP, CHILD_TRIGGER_SET), (CHILD_TRIGGER_SET, CHILD_KEYMAP),
        )
        split_dir = self.path("shared-output")
        for existing_kind, new_kind in cases:
            with self.subTest(existing=existing_kind, new=new_kind):
                data = self.make_runtime()
                template = data["keymaps"][0]
                if new_kind == CHILD_KEYMAP:
                    new_child = self.new_keymap(template, "newbie")
                    data["keymaps"].append(new_child)
                    new_key = "newbie"
                elif new_kind == CHILD_SEQUENCE:
                    template["triggers"].append({"key": "f9", "label": "reserved_name",
                                                 "actions": [{"type": "text", "value": "new"}]})
                    new_key = compose_sequence_key("alpha", "f9")
                else:
                    new_child = self.new_keymap(template, "newbie")
                    # This new keymap also introduces a new trigger set.
                    data["keymaps"].append(new_child)
                    new_key = "newbie"

                # First determine the normal candidate, then make an existing child of
                # another kind own that exact path. This keeps the collision spelling exact.
                first_targets = self.targets(data, split_base_dir=split_dir)
                candidate = first_targets[(new_kind, new_key)]
                if existing_kind == CHILD_TRIGGER_SET:
                    self.set_source(template, self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH, candidate)
                elif existing_kind == CHILD_SEQUENCE:
                    self.set_source(template["triggers"][0], self.service.INTERNAL_SEQUENCE_SOURCE_PATH, candidate)
                else:
                    self.set_source(template, self.service.INTERNAL_KEYMAP_SOURCE_PATH, candidate)

                actual_targets = self.targets(data, split_base_dir=split_dir)
                actual = actual_targets[(new_kind, new_key)]
                self.assertEqual(os.path.splitext(actual)[0], os.path.splitext(candidate)[0] + "_2")
                self.save(data, split_base_dir=split_dir)
                self.assertTrue(os.path.isfile(actual))

    def test_02_other_kind_explicit_save_as_path_is_reserved_before_allocation(self):
        data = self.make_runtime()
        data["keymaps"][0]["triggers"].append({
            "key": "f9", "label": "new_sequence",
            "actions": [{"type": "text", "value": "new"}],
        })
        new_key = compose_sequence_key("alpha", "f9")
        candidate = self.targets(data)[(CHILD_SEQUENCE, new_key)]
        plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE_AS, candidate),))
        actual = self.targets(data, plan)[(CHILD_SEQUENCE, new_key)]
        self.assertNotEqual(os.path.normcase(actual), os.path.normcase(candidate))
        self.save(data, plan)
        self.assertTrue(os.path.isfile(actual))
        self.assertTrue(os.path.isfile(candidate))

        # The early keymap allocation must also honor a later sequence's explicit
        # destination before the sequence payload is calculated.
        data = self.make_runtime()
        data["keymaps"].append(self.new_keymap(data["keymaps"][0], "new_map"))
        map_candidate = self.targets(data)[(CHILD_KEYMAP, "new_map")]
        sequence_key = compose_sequence_key("alpha", "f1")
        plan = SavePlan((ChildSaveEntry(CHILD_SEQUENCE, sequence_key, ACTION_SAVE_AS, map_candidate),))
        allocated = self.targets(data, plan)[(CHILD_KEYMAP, "new_map")]
        self.assertEqual(os.path.splitext(allocated)[0], os.path.splitext(map_candidate)[0] + "_2")
        self.save(data, plan)

    def test_03_keymap_allocation_avoids_later_trigger_and_sequence_sources(self):
        for existing_kind in (CHILD_TRIGGER_SET, CHILD_SEQUENCE):
            with self.subTest(existing=existing_kind):
                data = self.make_runtime()
                data["keymaps"].append(self.new_keymap(data["keymaps"][0], "reserved_name"))
                candidate = self.targets(data)[(CHILD_KEYMAP, "reserved_name")]
                if existing_kind == CHILD_TRIGGER_SET:
                    self.set_source(data["keymaps"][0], self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH, candidate)
                else:
                    self.set_source(data["keymaps"][0]["triggers"][0],
                                    self.service.INTERNAL_SEQUENCE_SOURCE_PATH, candidate)
                actual = self.targets(data)[(CHILD_KEYMAP, "reserved_name")]
                self.assertEqual(os.path.splitext(actual)[0], os.path.splitext(candidate)[0] + "_2")
                self.save(data)

    def test_04_same_string_key_does_not_release_another_kind_reservation(self):
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        shared = keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH]
        keymap[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = shared
        self.write(shared, {"triggers": [{"key": "f1"}]})
        plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE),
                         ChildSaveEntry(CHILD_TRIGGER_SET, "alpha", ACTION_SKIP)))
        before = self.snapshot()
        original = child_path_reservation.release_reserved_source
        observed = []

        def capture_release(service, source, config_root, reserved, child_ref):
            original(service, source, config_root, reserved, child_ref)
            if source and service.canonical_path(
                service._resolve_config_relative_path(source, config_root), config_root,
            ) == service.canonical_path(shared, config_root):
                observed.append((child_ref, set(reserved.get(service.canonical_path(shared, config_root), set()))))

        with patch.object(child_path_reservation, "release_reserved_source", side_effect=capture_release):
            self.targets(data, plan)
        self.assertTrue(observed)
        self.assertEqual(observed[0][0], (CHILD_KEYMAP, "alpha"))
        self.assertIn((CHILD_TRIGGER_SET, "alpha"), observed[0][1])
        # Validation remains the final authority: skipped trigger set still protects P.
        with self.assertRaises(SavePlanError):
            self.save(data, plan)
        self.assertEqual(self.snapshot(), before)

    def test_05_cross_kind_shared_source_skip_relocation_and_filtered_child_reject_without_writes(self):
        for mode in ("skip", "relocate", "filtered", "both"):
            with self.subTest(mode=mode):
                data = self.make_runtime()
                keymap = data["keymaps"][0]
                seq = keymap["triggers"][0]
                shared = seq[self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
                keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
                self.write(shared, {"actions": [{"type": "text", "value": "keep"}]})
                if mode == "skip":
                    plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE),
                                     ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("alpha", "f1"), ACTION_SKIP)))
                    runtime, kwargs = data, {}
                elif mode == "relocate":
                    split_dir = self.path("relocated")
                    shared = os.path.join(split_dir, "keymaps", "shared.json")
                    keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
                    seq[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = shared
                    self.write(shared, {"actions": [{"type": "text", "value": "keep"}]})
                    plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE),))
                    runtime, kwargs = data, {"relocate": True, "split_base_dir": split_dir}
                elif mode == "filtered":
                    # A filtered individual keymap save must still see a sequence in
                    # reservation_runtime that keeps the same source path.
                    beta = self.new_keymap(keymap, "beta")
                    beta["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = shared
                    self.write(shared, {"actions": [{"type": "text", "value": "keep"}]})
                    data["keymaps"].append(beta)
                    plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE),))
                    runtime = data
                    kwargs = {}
                else:
                    plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "alpha", ACTION_SAVE),
                                     ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("alpha", "f1"), ACTION_SAVE)))
                    runtime, kwargs = data, {}
                before = self.snapshot()
                if mode == "both":
                    targets = self.targets(data, plan)
                    self.assertEqual(targets[(CHILD_KEYMAP, "alpha")], shared)
                    self.assertEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("alpha", "f1"))], shared)
                with self.assertRaises(SavePlanError) as ctx:
                    if mode == "filtered":
                        self.service.save_keymap_file(
                            keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH], keymap,
                            config_root=self.root, runtime_data={"keymaps": [keymap]},
                            reservation_runtime=data, save_plan=plan,
                        )
                    else:
                        self.save(runtime, plan, **kwargs)
                message_key = {
                    "skip": "destination_overlaps_unsaved_child",
                    "relocate": "relocation_source_overwrite",
                    "filtered": "destination_overlaps_unsaved_child",
                    "both": "destination_duplicate",
                }[mode]
                self.assertIn(
                    tr("application.save_plan_execution." + message_key, path=shared),
                    str(ctx.exception),
                )
                self.assertEqual(self.snapshot(), before)

    def test_06_same_kind_allocation_and_parent_rewrite_cases_still_succeed(self):
        # A same-kind skip owner prevents both a map and a sequence from using P.
        # The saved children move by their normal same-kind rules, so the skipped
        # children keep P and the write succeeds without touching it.
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        shared = keymap["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
        keymap["triggers"].append({
            "key": "f2", "label": "shared", self.service.INTERNAL_SEQUENCE_SOURCE_PATH: shared,
            "actions": [{"type": "text", "value": "second"}],
        })
        beta = self.new_keymap(keymap, "beta")
        beta[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
        # beta has no trigger set, so skipping beta does not leave a new trigger set unindexed.
        beta["triggers"] = []
        data["keymaps"].append(beta)
        b_key = compose_sequence_key("alpha", "f1")
        c_key = compose_sequence_key("alpha", "f2")
        plan = SavePlan((ChildSaveEntry(CHILD_KEYMAP, "beta", ACTION_SKIP),
                         ChildSaveEntry(CHILD_SEQUENCE, c_key, ACTION_SKIP)))
        targets = self.targets(data, plan)
        self.assertNotEqual(os.path.normcase(targets[(CHILD_KEYMAP, "alpha")]), os.path.normcase(shared))
        self.assertNotEqual(os.path.normcase(targets[(CHILD_SEQUENCE, b_key)]), os.path.normcase(shared))
        original_payload = self.repo.load_json(shared)
        self.save(data, plan)
        self.assertEqual(self.repo.load_json(shared), original_payload)
        self.assertTrue(os.path.isfile(targets[(CHILD_KEYMAP, "alpha")]))
        self.assertTrue(os.path.isfile(targets[(CHILD_SEQUENCE, b_key)]))

        # A cross-kind shared source remains valid when this save rewrites the parent
        # and the other sequence leaves the shared path by same-kind save-as.
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        shared = keymap["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
        keymap["triggers"].append({
            "key": "f2", "label": "second", self.service.INTERNAL_SEQUENCE_SOURCE_PATH: shared,
            "actions": [{"type": "text", "value": "second"}],
        })
        plan = SavePlan((ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("alpha", "f2"),
                                        ACTION_SAVE_AS, self.path("alternate", "second.json")),))
        targets = self.targets(data, plan)
        self.assertEqual(targets[(CHILD_KEYMAP, "alpha")], shared)
        self.assertNotEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("alpha", "f1"))], shared)
        self.assertEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("alpha", "f2"))],
                         self.path("alternate", "second.json"))
        saved_runtime, _ = self.save(data, plan)
        self.assertTrue(os.path.isfile(self.path("alternate", "second.json")))
        self.assertEqual(
            self.service.canonical_path(
                saved_runtime["keymaps"][0]["triggers"][1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
                self.root,
            ),
            self.service.canonical_path(self.path("alternate", "second.json"), self.root),
        )

    def test_07_cross_kind_save_as_with_unwritten_parent_keeps_overwrite_source_and_rejects(self):
        # The sequence moves to a new file by save-as, but its parent trigger set is not
        # written, so the old file stays referenced on disk and is protected by validation.
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        sequence = keymap["triggers"][0]
        shared = sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
        self.write(shared, {"actions": [{"type": "text", "value": "keep"}]})
        sequence_key = compose_sequence_key("alpha", "f1")
        plan = SavePlan((
            ChildSaveEntry(CHILD_TRIGGER_SET, "alpha", ACTION_SKIP),
            ChildSaveEntry(CHILD_SEQUENCE, sequence_key, ACTION_SAVE_AS, self.path("alternate", "f1.json")),
        ))
        targets = self.targets(data, plan)
        self.assertEqual(targets[(CHILD_KEYMAP, "alpha")], shared)

        before = self.snapshot()
        with self.assertRaises(SavePlanError) as ctx:
            self.save(data, plan)
        self.assertIn(
            tr("application.save_plan_execution.destination_overlaps_disk_reference", path=shared,
               parent=keymap[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH]),
            str(ctx.exception),
        )
        self.assertEqual(self.snapshot(), before)

    def test_08_trigger_set_individual_save_rejects_sequence_overwriting_keymap_source(self):
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        sequence = keymap["triggers"][0]
        shared = sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = shared
        self.write(shared, {"actions": [{"type": "text", "value": "keep"}]})
        trigger_set_path = keymap[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH]

        before = self.snapshot()
        with self.assertRaises(SavePlanError) as ctx:
            self.service.save_trigger_set_file(
                trigger_set_path, data, config_root=self.root, keymap_set_path=self.set_path,
            )
        self.assertIn(
            tr("application.save_plan_execution.destination_overlaps_unsaved_child", path=shared),
            str(ctx.exception),
        )
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
