"""Nearby 保存で既存の子ファイルを付け替える契約。"""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import split_payloads
from keyseq.application.save_plan import (
    ACTION_SKIP,
    ACTION_SAVE_AS,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    SavePlan,
    SavePlanError,
    compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import tr


class SaveNearbyRelocationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = os.path.join(self.base, "config")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)
        self.split_base = os.path.join(self.base, "nearby")
        self.keymap_set_path = os.path.join(self.split_base, "main.json")

    def path(self, *parts):
        return os.path.join(self.base, *parts)

    def write(self, path, payload):
        self.repo.save_json(path, payload)

    def read(self, path):
        return self.repo.load_json(path)

    def relative(self, path):
        return self.service.to_config_relative_or_absolute(path, self.root)

    def save_keymap_file(self, keymap_id, keymap_path, trigger_set_path):
        self.write(keymap_path, {
            "id": keymap_id,
            "label": keymap_id.upper(),
            "mappings": {"f1": "f2"},
            "trigger_set_path": self.relative(trigger_set_path),
            "_parent_refs": ["outside/other/main.json"],
        })

    def save_trigger_set_file(self, trigger_set_path, sequence_path, *, empty=False):
        triggers = [] if empty else [{
            "key": "f1",
            "sequence_path": self.relative(sequence_path),
        }]
        self.write(trigger_set_path, {
            "triggers": triggers,
            "_parent_refs": ["outside/legacy-parent.json"],
        })

    def make_keymap_set_file(self, maps):
        self.write(self.keymap_set_path, {
            "keymaps": maps,
            "active_keymap_path": maps[0]["path"],
        })

    def make_runtime(self, *, keymaps=("a",), shared_trigger_set=False, empty=False):
        """Create source files outside the nearby folders and load runtime data."""
        maps = []
        for keymap_id in keymaps:
            keymap_path = self.path("outside", "keymaps", f"{keymap_id}.json")
            trigger_set_id = "shared" if shared_trigger_set else keymap_id
            trigger_set_path = self.path("outside", "trigger_sets", f"{trigger_set_id}.json")
            sequence_path = self.path("outside", "sequences", f"{trigger_set_id}_f1.json")
            if not os.path.exists(keymap_path):
                self.save_keymap_file(keymap_id, keymap_path, trigger_set_path)
            if not os.path.exists(trigger_set_path):
                self.save_trigger_set_file(trigger_set_path, sequence_path, empty=empty)
            if not empty and not os.path.exists(sequence_path):
                self.write(sequence_path, {
                    "actions": [{"type": "text", "value": "original"}],
                    "_parent_refs": [self.relative(trigger_set_path), "outside/other-parent.json"],
                })
            maps.append({"path": self.relative(keymap_path)})
        self.make_keymap_set_file(maps)
        return self.service.load_runtime_data_from_keymap_set_path(
            self.keymap_set_path, config_root=self.root,
        )

    def save(self, data, *, relocate=True, plan=None, split_base=None):
        return self.service.save_runtime_data(
            self.keymap_set_path,
            data,
            config_root=self.root,
            split_base_dir=self.split_base if split_base is None else split_base,
            relocate_existing=relocate,
            save_plan=plan,
            write_startup_entry=False,
        )

    def collision_sources(self, data, kind):
        if kind == CHILD_KEYMAP:
            moving = self.path("outside", "keymaps", "same.json")
            stationary = self.path("nearby", "keymaps", "same.json")
            data["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = moving
            data["keymaps"][1][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = stationary
            return moving, stationary, os.path.dirname(stationary)
        moving = self.path("outside", "trigger_sets" if kind == CHILD_TRIGGER_SET else "sequences", "same.json")
        stationary = self.path("nearby", "trigger_sets" if kind == CHILD_TRIGGER_SET else "sequences", "same.json")
        if kind == CHILD_TRIGGER_SET:
            data["keymaps"][0][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = moving
            data["keymaps"][1][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = stationary
        else:
            data["keymaps"][0]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = moving
            data["keymaps"][1]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = stationary
        return moving, stationary, os.path.dirname(stationary)

    def stationary_skip_entry(self, kind):
        if kind == CHILD_KEYMAP:
            return ChildSaveEntry(kind, "stationary", ACTION_SKIP)
        if kind == CHILD_TRIGGER_SET:
            return ChildSaveEntry(kind, "stationary", ACTION_SKIP)
        return ChildSaveEntry(kind, compose_sequence_key("stationary", "f1"), ACTION_SKIP)

    def file_snapshot(self):
        result = {}
        for directory, _, filenames in os.walk(self.base):
            for filename in filenames:
                path = os.path.join(directory, filename)
                with open(path, "rb") as source:
                    result[path] = source.read()
        return result

    def test_relocates_keymap_trigger_set_and_sequence_and_updates_references(self):
        data = self.make_runtime()
        data["keymaps"][0]["mappings"]["f1"] = "f3"
        data["keymaps"][0]["triggers"][0]["actions"][0]["value"] = "edited sequence"

        self.save(data)

        keymap_path = self.path("nearby", "keymaps", "a.json")
        trigger_path = self.path("nearby", "trigger_sets", "a.json")
        sequence_path = self.path("nearby", "sequences", "a_f1.json")
        self.assertEqual(self.read(keymap_path)["mappings"]["f1"], "f3")
        self.assertEqual(self.read(trigger_path)["triggers"][0]["sequence_path"], self.relative(sequence_path))
        self.assertEqual(self.read(sequence_path)["actions"][0]["value"], "edited sequence")
        saved_set = self.read(self.keymap_set_path)
        self.assertEqual(saved_set["keymaps"][0]["path"], self.relative(keymap_path))
        self.assertEqual(self.read(keymap_path)["trigger_set_path"], self.relative(trigger_path))

    def test_relocation_preserves_original_files_and_parent_refs(self):
        data = self.make_runtime()
        original_paths = [
            self.path("outside", "keymaps", "a.json"),
            self.path("outside", "trigger_sets", "a.json"),
            self.path("outside", "sequences", "a_f1.json"),
        ]
        before = [self.read(path) for path in original_paths]

        self.save(data)

        self.assertEqual([self.read(path) for path in original_paths], before)
        copies = (
            self.path("nearby", "keymaps", "a.json"),
            self.path("nearby", "trigger_sets", "a.json"),
            self.path("nearby", "sequences", "a_f1.json"),
        )
        for path, parent in zip(copies, (self.keymap_set_path, *copies[:2])):
            self.assertEqual(self.read(path)["_parent_refs"], [self.relative(parent)])

    def test_shared_child_keeps_original_for_other_keymap_set(self):
        data = self.make_runtime(keymaps=("a", "b"), shared_trigger_set=True)
        original_keymap = self.path("outside", "keymaps", "a.json")
        original_trigger = self.path("outside", "trigger_sets", "shared.json")
        original_sequence = self.path("outside", "sequences", "shared_f1.json")
        other_set_path = self.path("outside", "other", "main.json")
        self.write(other_set_path, {"keymaps": [{"path": self.relative(original_keymap)}]})
        keymap = self.read(original_keymap)
        keymap["_parent_refs"] = [self.relative(other_set_path)]
        self.write(original_keymap, keymap)
        data = self.service.load_runtime_data_from_keymap_set_path(
            self.keymap_set_path, config_root=self.root,
        )
        other_set_before = self.read(other_set_path)
        before = [self.read(path) for path in (original_keymap, original_trigger, original_sequence)]

        self.save(data)

        self.assertEqual([self.read(path) for path in (original_keymap, original_trigger, original_sequence)], before)
        self.assertEqual(self.read(other_set_path), other_set_before)
        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "a.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "b.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "trigger_sets", "shared.json")))

    def test_second_save_does_not_create_another_copy(self):
        data = self.make_runtime()
        data, _ = self.save(data)
        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir=self.split_base, relocate_existing=True,
        )
        payloads = split_payloads.build_split_save_payloads(
            self.service, data, config_root=self.root, startup_data=None,
            keymap_set_path=self.keymap_set_path, keymap_set_name_path=self.keymap_set_path,
            legacy_path="", split_base_dir=self.split_base, save_plan=SavePlan(),
            relocate_existing=True,
        )
        self.assertEqual(targets[(CHILD_KEYMAP, "a")], self.path("nearby", "keymaps", "a.json"))
        self.assertFalse(payloads["keymaps"][0]["relocated"])
        self.assertFalse(payloads["trigger_sets"][0]["relocated"])
        self.assertFalse(payloads["sequences"][0]["relocated"])
        before = sorted(os.listdir(self.path("nearby", kind)) for kind in ("keymaps", "trigger_sets", "sequences"))
        self.save(data)
        after = sorted(os.listdir(self.path("nearby", kind)) for kind in ("keymaps", "trigger_sets", "sequences"))
        self.assertEqual(after, before)

    def test_default_relocation_flag_keeps_existing_sources(self):
        data = self.make_runtime()
        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir=self.split_base,
        )
        for kind, key, folder, stem in (
            (CHILD_KEYMAP, "a", "keymaps", "a"),
            (CHILD_TRIGGER_SET, "a", "trigger_sets", "a"),
            (CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "sequences", "a_f1"),
        ):
            self.assertEqual(targets[(kind, key)], self.path("outside", folder, f"{stem}.json"))
        self.save(data, relocate=False)
        self.assertFalse(os.path.exists(self.path("nearby", "keymaps", "a.json")))

    def test_move_collision_is_allocated_inside_destination_folder(self):
        for kind in (CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE):
            with self.subTest(kind=kind):
                data = self.make_runtime(keymaps=("moving", "stationary"))
                moving_source, stationary_source, folder = self.collision_sources(data, kind)
                self.write(moving_source, {"sentinel": "moving"})
                self.write(stationary_source, {"sentinel": "preserve"})
                source_snapshot = self.read(stationary_source)
                skip_entry = self.stationary_skip_entry(kind)
                targets = self.service.resolve_child_save_targets(
                    data, config_root=self.root, keymap_set_path=self.keymap_set_path,
                    split_base_dir=self.split_base, relocate_existing=True,
                    save_plan=SavePlan(entries=(skip_entry,), allow_deferred_index=True),
                )
                self.save(data, plan=SavePlan(entries=(skip_entry,), allow_deferred_index=True))
                moving_key = compose_sequence_key("moving", "f1") if kind == CHILD_SEQUENCE else "moving"
                target = targets[(kind, moving_key)]
                self.assertNotEqual(target, stationary_source)
                self.assertEqual(os.path.dirname(target), folder)
                self.assertNotEqual(os.path.basename(target), os.path.basename(stationary_source))
                self.assertEqual(self.read(stationary_source), source_snapshot)
                self.assertTrue(os.path.exists(moving_source))
                self.assertTrue(os.path.exists(target))

    def test_save_as_cannot_overwrite_a_relocated_child_source(self):
        data = self.make_runtime(keymaps=("a", "b"))
        sources = (
            self.path("outside", "keymaps", "a.json"),
            self.path("outside", "keymaps", "b.json"),
            self.path("outside", "sequences", "b_f1.json"),
        )
        before = self.file_snapshot()
        for target in sources:
            with self.subTest(target=target):
                plan = SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, target),))
                with self.assertRaises(SavePlanError) as raised:
                    self.save(data, plan=plan)
                self.assertEqual(str(raised.exception), tr(
                    "application.save_plan_execution.relocation_source_overwrite", path=target,
                ))
                self.assertEqual(self.file_snapshot(), before)

    def test_sequence_stays_in_nearby_folder_when_trigger_set_saved_as_default_area(self):
        data = self.make_runtime()
        trigger_target = os.path.join(self.root, "user", "trigger_sets", "renamed.json")
        plan = SavePlan(entries=(ChildSaveEntry(CHILD_TRIGGER_SET, "a", ACTION_SAVE_AS, trigger_target),))

        self.save(data, plan=plan)

        self.assertTrue(os.path.exists(self.path("nearby", "sequences", "a_f1.json")))
        self.assertEqual(self.read(trigger_target)["triggers"][0]["sequence_path"], self.relative(self.path("nearby", "sequences", "a_f1.json")))

    def test_shared_trigger_set_is_written_once_and_used_by_both_keymaps(self):
        data = self.make_runtime(keymaps=("a", "b"), shared_trigger_set=True)

        self.save(data)

        saved = self.read(self.keymap_set_path)["keymaps"]
        keymap_paths = [self.service._resolve_config_relative_path(item["path"], self.root) for item in saved]
        trigger_paths = [self.read(path)["trigger_set_path"] for path in keymap_paths]
        self.assertEqual(trigger_paths[0], trigger_paths[1])
        self.assertEqual(trigger_paths[0], self.relative(self.path("nearby", "trigger_sets", "shared.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "trigger_sets", "shared.json")))
        self.assertEqual(len([name for name in os.listdir(self.path("nearby", "trigger_sets")) if name.startswith("shared")]), 1)

    def test_existing_empty_trigger_set_is_relocated(self):
        data = self.make_runtime(empty=True)

        self.save(data)

        relocated = self.path("nearby", "trigger_sets", "a.json")
        self.assertTrue(os.path.exists(relocated))
        self.assertEqual(self.read(relocated)["triggers"], [])

    def test_resolve_relocation_returns_moved_children_and_direct_parents(self):
        data = self.make_runtime()

        plan = self.service.resolve_relocation(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir=self.split_base,
        )
        empty = self.service.resolve_relocation(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir="",
        )

        sequence_key = compose_sequence_key("a", "f1")
        self.assertEqual(plan.moved, frozenset({
            (CHILD_KEYMAP, "a"), (CHILD_TRIGGER_SET, "a"), (CHILD_SEQUENCE, sequence_key),
        }))
        self.assertEqual(plan.required_parents, frozenset({
            (CHILD_KEYMAP, "a"), (CHILD_TRIGGER_SET, "a"),
        }))
        self.assertEqual(empty.moved, frozenset())
        self.assertEqual(empty.required_parents, frozenset())


if __name__ == "__main__":
    unittest.main()
