"""Nearby 保存で既存の子ファイルを付け替える契約。"""
import os
import tempfile
import unittest
from unittest.mock import patch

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

    def test_relocation_rejects_keymap_set_overwriting_moved_keymap_source(self):
        data = self.make_runtime()
        source_path = self.path("outside", "keymaps", "a.json")
        original = self.read(source_path)

        with self.assertRaises(SavePlanError) as raised:
            self.service.save_runtime_data(
                source_path,
                data,
                config_root=self.root,
                split_base_dir=self.split_base,
                write_startup_entry=False,
                relocate_existing=True,
            )

        self.assertEqual(str(raised.exception), tr(
            "application.save_plan_execution.relocation_source_overwrite",
            path=source_path,
        ))
        self.assertEqual(self.read(source_path), original)

    def test_relocated_keymap_keeps_source_filename_and_numbers_name_collisions(self):
        data = self.make_runtime(keymaps=("a", "b"))
        source_paths = (
            self.path("outside", "keymaps", "one", "my__map.json"),
            self.path("outside", "keymaps", "two", "my__map.json"),
        )
        for keymap, source_path in zip(data["keymaps"], source_paths):
            keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = source_path
            self.write(source_path, {"id": keymap["id"], "mappings": {}})

        self.save(data)

        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "my__map.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "my__map_2.json")))
        saved_maps = self.read(self.keymap_set_path)["keymaps"]
        self.assertEqual(saved_maps[0]["path"], self.relative(self.path("nearby", "keymaps", "my__map.json")))
        self.assertEqual(saved_maps[1]["path"], self.relative(self.path("nearby", "keymaps", "my__map_2.json")))

    def test_overwriting_external_keymap_set_relocates_only_external_children(self):
        data = self.make_runtime(keymaps=("a", "b"))
        already_nearby = self.path("nearby", "keymaps", "a.json")
        self.write(already_nearby, {"id": "a", "sentinel": "already nearby"})
        data["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = already_nearby

        payloads = split_payloads.build_split_save_payloads(
            self.service,
            data,
            config_root=self.root,
            startup_data=None,
            keymap_set_path=self.keymap_set_path,
            keymap_set_name_path=self.keymap_set_path,
            legacy_path="",
            split_base_dir=self.split_base,
            save_plan=SavePlan(),
            relocate_existing=True,
        )
        by_id = {item["id"]: item for item in payloads["keymaps"]}
        self.assertFalse(by_id["a"]["relocated"])
        self.assertTrue(by_id["b"]["relocated"])

        self.service.save_runtime_data(
            self.keymap_set_path,
            data,
            config_root=self.root,
            split_base_dir=self.split_base,
            write_startup_entry=False,
            relocate_existing=True,
        )

        self.assertEqual(self.read(already_nearby)["id"], "a")
        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "b.json")))
        self.assertTrue(os.path.exists(self.path("outside", "keymaps", "b.json")))

    def test_shared_trigger_set_and_sequence_are_copied_without_changing_source_refs(self):
        data = self.make_runtime(keymaps=("a", "b"), shared_trigger_set=True)
        other_set = self.path("outside", "other", "main.json")
        other_ref = self.relative(other_set)
        self.write(other_set, {"keymaps": [
            {"path": self.relative(self.path("outside", "keymaps", "a.json"))},
            {"path": self.relative(self.path("outside", "keymaps", "b.json"))},
        ]})
        keymap_refs = [
            self.path("outside", "keymaps", "a.json"),
            self.path("outside", "keymaps", "b.json"),
        ]
        for source_path in keymap_refs:
            payload = self.read(source_path)
            payload[self.service.PARENT_REFS_KEY] = [other_ref]
            self.write(source_path, payload)
        trigger_path = self.path("outside", "trigger_sets", "shared.json")
        sequence_path = self.path("outside", "sequences", "shared_f1.json")
        trigger_payload = self.read(trigger_path)
        trigger_payload[self.service.PARENT_REFS_KEY] = [self.relative(path) for path in keymap_refs]
        self.write(trigger_path, trigger_payload)
        sequence_payload = self.read(sequence_path)
        sequence_payload[self.service.PARENT_REFS_KEY] = [self.relative(trigger_path)]
        self.write(sequence_path, sequence_payload)
        data = self.service.load_runtime_data_from_keymap_set_path(
            self.keymap_set_path, config_root=self.root,
        )
        original_trigger = self.read(trigger_path)
        original_sequence = self.read(sequence_path)

        self.save(data)

        self.assertEqual(self.read(trigger_path), original_trigger)
        self.assertEqual(self.read(sequence_path), original_sequence)
        copied_trigger = self.read(self.path("nearby", "trigger_sets", "shared.json"))
        copied_sequence = self.read(self.path("nearby", "sequences", "shared_f1.json"))
        self.assertEqual(copied_trigger[self.service.PARENT_REFS_KEY], [
            self.relative(self.path("nearby", "keymaps", "a.json")),
            self.relative(self.path("nearby", "keymaps", "b.json")),
        ])
        self.assertEqual(copied_sequence[self.service.PARENT_REFS_KEY], [
            self.relative(self.path("nearby", "trigger_sets", "shared.json")),
        ])

    def test_failed_mid_save_does_not_change_original_relocation_sources(self):
        data = self.make_runtime()
        source_paths = (
            self.path("outside", "keymaps", "a.json"),
            self.path("outside", "trigger_sets", "a.json"),
            self.path("outside", "sequences", "a_f1.json"),
        )
        originals = {path: self.read(path) for path in source_paths}
        real_save = self.repo.save_json

        def fail_keymap_set(path, payload):
            if os.path.abspath(path) == os.path.abspath(self.keymap_set_path):
                raise OSError("keymap set write failed")
            real_save(path, payload)

        with patch.object(self.repo, "save_json", side_effect=fail_keymap_set), self.assertRaises(OSError):
            self.save(data)

        self.assertEqual({path: self.read(path) for path in source_paths}, originals)
        self.assertTrue(os.path.exists(self.path("nearby", "sequences", "a_f1.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "trigger_sets", "a.json")))
        self.assertTrue(os.path.exists(self.path("nearby", "keymaps", "a.json")))

    def test_save_as_children_do_not_reserve_relocation_filenames(self):
        for kind in (CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE):
            with self.subTest(kind=kind):
                data = self.make_runtime(keymaps=("a", "b"))
                for keymap, folder in zip(data["keymaps"], ("one", "two")):
                    source_path = self.path("outside", "keymaps", folder, "same.json")
                    keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = source_path
                    self.write(source_path, {"id": keymap["id"], "mappings": {}})
                    if kind == CHILD_TRIGGER_SET:
                        source_path = self.path("outside", "trigger_sets", folder, "same.json")
                        keymap[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = source_path
                        self.write(source_path, {"triggers": []})
                    elif kind == CHILD_SEQUENCE:
                        source_path = self.path("outside", "sequences", folder, "same.json")
                        keymap["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = source_path
                        self.write(source_path, {"actions": []})

                explicit_target = self.path("custom", "a.json")
                key = compose_sequence_key("a", "f1") if kind == CHILD_SEQUENCE else "a"
                plan = SavePlan(entries=(ChildSaveEntry(
                    kind, key, ACTION_SAVE_AS, explicit_target,
                ),))
                targets = self.service.resolve_child_save_targets(
                    data,
                    config_root=self.root,
                    keymap_set_path=self.keymap_set_path,
                    split_base_dir=self.split_base,
                    save_plan=plan,
                    relocate_existing=True,
                )
                other_key = compose_sequence_key("b", "f1") if kind == CHILD_SEQUENCE else "b"
                folder = {
                    CHILD_KEYMAP: "keymaps",
                    CHILD_TRIGGER_SET: "trigger_sets",
                    CHILD_SEQUENCE: "sequences",
                }[kind]

                self.assertEqual(targets[(kind, key)], explicit_target)
                self.assertEqual(targets[(kind, other_key)], self.path("nearby", folder, "same.json"))

    def test_symlinked_relocation_directory_rejects_source_overwrite(self):
        data = self.make_runtime()
        source = self.path("outside", "keymaps", "a.json")
        destination = self.path("nearby", "keymaps", "a.json")
        originals = self.file_snapshot()
        try:
            os.symlink(os.path.dirname(source), os.path.dirname(destination), target_is_directory=True)
        except (OSError, NotImplementedError, AttributeError) as error:
            self.skipTest(f"Directory symlinks are unavailable: {error}")
        data["keymaps"][0]["mappings"]["f1"] = "f3"

        with self.assertRaises(SavePlanError) as raised:
            self.save(data)

        self.assertEqual(str(raised.exception), tr(
            "application.save_plan_execution.relocation_source_overwrite", path=destination,
        ))
        self.assertEqual(self.file_snapshot(), originals)

    def test_failed_child_write_keeps_its_runtime_source_path(self):
        data = self.make_runtime()
        keymap = data["keymaps"][0]
        source_field = self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH
        original_source = keymap[source_field]
        destination = self.path("nearby", "trigger_sets", "a.json")
        real_save = self.repo.save_json

        def fail_trigger_set(path, payload):
            if os.path.abspath(path) == os.path.abspath(destination):
                raise OSError("trigger set write failed")
            real_save(path, payload)

        with patch.object(self.repo, "save_json", side_effect=fail_trigger_set) as save_spy:
            with self.assertRaisesRegex(OSError, "trigger set write failed"):
                self.save(data)

        self.assertTrue(any(call.args[0] == destination for call in save_spy.call_args_list))
        self.assertTrue(os.path.exists(self.path("nearby", "sequences", "a_f1.json")))
        self.assertEqual(keymap[source_field], original_source)
        self.assertNotEqual(
            self.service.canonical_path(keymap[source_field], self.root),
            self.service.canonical_path(destination, self.root),
        )

    def test_nearby_overwrite_reserves_existing_sequence_before_new_sequence(self) -> None:
        data = self.make_runtime()
        triggers = data["keymaps"][0]["triggers"]
        existing = triggers[0]
        source = self.path("nearby", "sequences", "X.json")
        existing[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = source
        existing["label"] = "X"
        self.write(source, {"actions": existing["actions"]})
        # 同じ既定名 X の新しいトリガーを先頭に置き、既存の子より先に処理する。
        triggers.insert(0, {
            "key": "f2", "label": "X",
            "actions": [{"type": "text", "value": "new sequence"}],
        })
        new_path = self.path("nearby", "sequences", "X_2.json")

        preview = {self.service.canonical_path(path, self.root): payload for path, payload in self.service.preview_child_payloads(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, save_plan=SavePlan(),
        )}

        source_key = self.service.canonical_path(source, self.root)
        new_key = self.service.canonical_path(new_path, self.root)
        self.assertEqual(preview[source_key]["actions"], existing["actions"])
        self.assertEqual(preview[new_key]["actions"][0]["value"], "new sequence")
        saved, _ = self.service.save_runtime_data(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, write_startup_entry=False,
        )
        self.assertEqual(self.read(source), preview[source_key])
        self.assertEqual(self.read(new_path), preview[new_key])
        self.assertEqual(self.service.canonical_path(saved["keymaps"][0]["triggers"][1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root), source_key)

    def test_nearby_overwrite_reserves_existing_keymap_before_new_keymap(self) -> None:
        # make_runtime の一覧順 a, b により、新しい a を既存の b より先に処理する。
        data = self.make_runtime(keymaps=("a", "b"))
        new, existing = data["keymaps"]
        new.pop(self.service.INTERNAL_KEYMAP_SOURCE_PATH)
        new["label"] = existing["label"] = "X"
        source = self.path("nearby", "keymaps", "X.json")
        existing[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = source
        self.save_keymap_file("b", source, existing[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH])
        new_path = self.path("nearby", "keymaps", "X_2.json")

        preview = {self.service.canonical_path(path, self.root): payload for path, payload in self.service.preview_child_payloads(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, save_plan=SavePlan(),
        )}

        source_key = self.service.canonical_path(source, self.root)
        new_key = self.service.canonical_path(new_path, self.root)
        self.assertEqual(preview[source_key]["id"], "b")
        self.assertEqual(preview[new_key]["id"], "a")
        saved, _ = self.service.save_runtime_data(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, write_startup_entry=False,
        )
        self.assertEqual(self.read(source), preview[source_key])
        self.assertEqual(self.read(new_path), preview[new_key])
        self.assertEqual(self.service.canonical_path(saved["keymaps"][1][self.service.INTERNAL_KEYMAP_SOURCE_PATH], self.root), source_key)

    def test_nearby_overwrite_reserves_existing_trigger_set_before_new_trigger_set(self) -> None:
        # make_runtime の一覧順 a, b により、新しい a のトリガーセットを先に処理する。
        data = self.make_runtime(keymaps=("a", "b"))
        new, existing = data["keymaps"]
        new.pop(self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH)
        parent = self.path("outside", "keymaps", "X.json")
        new[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = parent
        self.save_keymap_file("a", parent, "")
        source = self.path("nearby", "trigger_sets", "X.json")
        existing[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = source
        self.save_trigger_set_file(source, existing["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH])
        new_path = self.path("nearby", "trigger_sets", "X_2.json")

        preview = {self.service.canonical_path(path, self.root): payload for path, payload in self.service.preview_child_payloads(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, save_plan=SavePlan(),
        )}

        source_key = self.service.canonical_path(source, self.root)
        new_key = self.service.canonical_path(new_path, self.root)
        self.assertEqual(preview[source_key]["triggers"][0]["sequence_path"],
                         self.relative(self.path("outside", "sequences", "b_f1.json")))
        self.assertEqual(preview[new_key]["triggers"][0]["sequence_path"],
                         self.relative(self.path("outside", "sequences", "a_f1.json")))
        saved, _ = self.service.save_runtime_data(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=self.split_base, write_startup_entry=False,
        )
        self.assertEqual(self.read(source), preview[source_key])
        self.assertEqual(self.read(new_path), preview[new_key])
        self.assertEqual(self.service.canonical_path(saved["keymaps"][1][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], self.root), source_key)


if __name__ == "__main__":
    unittest.main()
