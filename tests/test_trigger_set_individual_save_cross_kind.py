"""Cross-kind reservations and confirmed destinations for individual saves."""
import os
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import child_path_reservation
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE,
    CHILD_TRIGGER_SET, ChildSaveEntry, SavePlan, SavePlanError, compose_sequence_key,
    sequence_row_token, sequence_rows, split_sequence_row_token,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.controllers.config_io.child_save_plan import build_save_plan
from keyseq.shared.i18n import fix_language, tr


class TriggerSetIndividualSaveCrossKindTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = temporary.name
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)
        self.set_path = self.path("user", "keymap_sets", "main.json")

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def runtime(self):
        return {"active_keymap_id": "x", "keymaps": [
            {"id": "x", "label": "Owner", "mappings": {}, "triggers": [
                {"key": "f1", "label": "Blocked", "actions": [
                    {"type": "text", "value": "new"},
                ]},
            ]},
            {"id": "y", "label": "Outside", "mappings": {}, "triggers": []},
        ]}

    def assert_destinations(self, data, destination, plan=None):
        owner = data["keymaps"][0]
        scoped = {**data, "keymaps": [owner], "active_keymap_id": "x"}
        composite = SavePlan(entries=(
            ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SAVE_AS, destination),
            *(replace(entry, key=compose_sequence_key("x", *split_sequence_row_token(entry.key)))
              if entry.kind == CHILD_SEQUENCE else entry
              for entry in (plan or SavePlan()).entries),
        ))
        targets = self.service.resolve_child_save_targets(
            scoped, config_root=self.root, keymap_set_path=self.set_path,
            split_base_dir="", relocate_existing=False, save_plan=composite,
            reservation_runtime=data,
        )
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
            saved, payload = self.service.save_trigger_set_file(
                destination, data, config_root=self.root, save_plan=plan,
                keymap_set_path=self.set_path, parent_ref="parent.json",
                parent_refs=["parent.json", "shared-parent.json"],
            )
        written = [call.args[0] for call in writes.call_args_list]
        self.assertGreater(len(written), 0)
        expected_writes = [destination]
        for trigger, key, occurrence in sequence_rows(saved):
            entry = (plan or SavePlan()).entry_for(CHILD_SEQUENCE, sequence_row_token(key, occurrence))
            if entry is not None and entry.action == ACTION_SKIP:
                continue
            expected = targets[(CHILD_SEQUENCE, compose_sequence_key("x", key, occurrence))]
            actual = self.service.resolve_config_path(
                trigger[self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
            )
            self.assertEqual(actual, expected)
            expected_writes.append(expected)
            self.assertEqual(self.repo.load_json(actual)["actions"], trigger["actions"])
        self.assertCountEqual(written, expected_writes)
        self.assertEqual(payload["_parent_refs"], ["parent.json", "shared-parent.json"])
        return saved, targets

    def test_existing_children_of_all_kinds_reserve_new_sequence_name(self):
        for kind, source_key in (
            (CHILD_KEYMAP, self.service.INTERNAL_KEYMAP_SOURCE_PATH),
            (CHILD_TRIGGER_SET, self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH),
            (CHILD_SEQUENCE, self.service.INTERNAL_SEQUENCE_SOURCE_PATH),
        ):
            with self.subTest(kind=kind):
                data = self.runtime()
                blocked = self.path("user", "sequences", "Blocked.json")
                outside = data["keymaps"][1]
                if kind == CHILD_SEQUENCE:
                    outside["triggers"] = [{"key": "f9", source_key: blocked, "actions": []}]
                else:
                    outside[source_key] = blocked
                self.repo.save_json(blocked, {"keep": kind})
                saved, _ = self.assert_destinations(
                    data, self.path("user", "trigger_sets", "renamed.json"),
                )
                self.assertEqual(os.path.basename(saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]),
                                 "Blocked_2.json")
                self.assertEqual(self.repo.load_json(blocked), {"keep": kind})

    def test_explicit_destinations_of_all_kinds_reserve_new_sequence_name(self):
        for kind in (CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE):
            with self.subTest(kind=kind):
                data = self.runtime()
                blocked = self.path("user", "sequences", "Blocked.json")
                if kind == CHILD_SEQUENCE:
                    data["keymaps"][0]["triggers"].append({
                        "key": "f2", "label": "Explicit", "actions": [],
                    })
                entry_key = "f2" if kind == CHILD_SEQUENCE else "y"
                plan = SavePlan((ChildSaveEntry(kind, entry_key, ACTION_SAVE_AS, blocked),))
                saved, _ = self.assert_destinations(
                    data, self.path("user", "trigger_sets", "renamed.json"), plan,
                )
                self.assertEqual(os.path.basename(saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]),
                                 "Blocked_2.json")

    def test_owner_keymap_mark_still_blocks_new_sequence_after_source_release(self):
        data = self.runtime()
        blocked = self.path("user", "sequences", "Blocked.json")
        data["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = blocked
        self.repo.save_json(blocked, {"keep": "owner keymap"})
        saved, _ = self.assert_destinations(
            data, self.path("user", "trigger_sets", "renamed.json"),
        )
        self.assertEqual(os.path.basename(saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]),
                         "Blocked_2.json")
        self.assertEqual(self.repo.load_json(blocked), {"keep": "owner keymap"})

    def test_shared_trigger_set_uses_representative_owner_when_other_member_is_active(self):
        data = self.runtime()
        owner, member = data["keymaps"]
        member["triggers"] = owner["triggers"]
        data["active_keymap_id"] = "y"
        destination = self.path("user", "trigger_sets", "shared.json")
        owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = destination
        member[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = destination
        source = self.path("user", "sequences", "shared.json")
        owner["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = source
        self.repo.save_json(source, {"actions": []})
        saved, _ = self.assert_destinations(data, destination)
        self.assertEqual(self.service.resolve_config_path(
            saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
        ), source)

    def test_confirmed_targets_match_for_overwrite_and_save_as_with_duplicate_rows(self):
        for save_as in (False, True):
            with self.subTest(save_as=save_as):
                data = self.runtime()
                owner, outside = data["keymaps"]
                old = self.path("user", "trigger_sets", "original.json")
                owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = old
                self.repo.save_json(old, {"triggers": []})
                blocked = self.path("user", "sequences", "Blocked.json")
                outside[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = blocked
                self.repo.save_json(blocked, {"keep": True})
                owner["triggers"].extend([
                    {"key": "f1", "label": "Duplicate", "actions": []},
                    {"key": "f3", "label": "Skipped", "actions": [],
                     self.service.INTERNAL_SEQUENCE_SOURCE_PATH: "skipped.json"},
                ])
                plan = SavePlan((
                    ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SAVE),
                    ChildSaveEntry(CHILD_SEQUENCE, sequence_row_token("f1", 2), ACTION_SAVE_AS,
                                   self.path("user", "sequences", "alias.json")),
                    ChildSaveEntry(CHILD_SEQUENCE, "f3", ACTION_SKIP),
                ))
                destination = self.path("user", "trigger_sets", "renamed.json") if save_as else old
                saved, _ = self.assert_destinations(data, destination, plan)
                self.assertEqual(os.path.basename(saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]),
                                 "Blocked_2.json")
                self.assertEqual(self.repo.load_json(blocked), {"keep": True})
                if save_as:
                    self.assertEqual(self.repo.load_json(old), {"triggers": []})

    def test_display_plan_owner_defaults_match_actual_sequence_writes(self):
        # Use a common child folder so keymap allocation can consume a sequence candidate.
        for source_exists, explicit_owner in ((True, False), (False, False), (True, True)):
            with self.subTest(source_exists=source_exists, explicit_owner=explicit_owner), patch.object(
                self.service, "KEYMAPS_RELATIVE_DIR", self.service.SEQUENCES_RELATIVE_DIR,
            ):
                data = self.runtime()
                owner, outside = data["keymaps"]
                label = f"Blocked_{source_exists}_{explicit_owner}"
                owner["label"] = label
                owner["triggers"][0]["label"] = label
                source = self.path("user", "sequences", label + ".json")
                owner[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = os.path.relpath(source, self.root)
                outside[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = os.path.relpath(source, self.root)
                if source_exists:
                    self.repo.save_json(source, {"keep": "shared keymap"})
                scoped = {**data, "keymaps": [owner]}
                destination = self.path("user", "trigger_sets", label + ".json")
                confirmed = SavePlan((
                    ChildSaveEntry(CHILD_TRIGGER_SET, "x", ACTION_SAVE_AS, destination),
                    *((ChildSaveEntry(CHILD_KEYMAP, "x", ACTION_SAVE),) if explicit_owner else ()),
                ))
                initial = self.service.resolve_child_save_targets(
                    scoped, config_root=self.root, keymap_set_path=self.set_path,
                    split_base_dir="", save_plan=confirmed, reservation_runtime=data,
                )
                display_plan = build_save_plan(
                    data=scoped, rows=[], choices={}, targets=initial, confirmed=confirmed,
                    original_paths={(CHILD_KEYMAP, "x"): source},
                )
                expected_action = ACTION_SKIP if source_exists and not explicit_owner else ACTION_SAVE
                self.assertEqual(display_plan.entry_for(CHILD_KEYMAP, "x").action, expected_action)
                targets = self.service.resolve_child_save_targets(
                    scoped, config_root=self.root, keymap_set_path=self.set_path,
                    split_base_dir="", save_plan=display_plan, reservation_runtime=data,
                )
                writer_plan = SavePlan(tuple(
                    replace(entry, key="f1") if entry.kind == CHILD_SEQUENCE else entry
                    for entry in display_plan.entries
                    if entry.kind == CHILD_SEQUENCE or (explicit_owner and entry.kind == CHILD_KEYMAP)
                ))
                with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
                    saved, _ = self.service.save_trigger_set_file(
                        destination, data, config_root=self.root, save_plan=writer_plan,
                        keymap_set_path=self.set_path,
                    )
                expected = targets[(CHILD_SEQUENCE, compose_sequence_key("x", "f1"))]
                suffix = "_2" if source_exists and not explicit_owner else "_3"
                self.assertEqual(expected, self.path("user", "sequences", label + suffix + ".json"))
                self.assertEqual(self.service.resolve_config_path(
                    saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
                ), expected)
                self.assertCountEqual([call.args[0] for call in writes.call_args_list],
                                      [expected, destination])
                if source_exists:
                    self.assertEqual(self.repo.load_json(source), {"keep": "shared keymap"})

    def test_mixed_case_owner_id_overwrites_own_sequence_source(self):
        for keymap_id in ("x", "X"):
            with self.subTest(keymap_id=keymap_id):
                data = self.runtime()
                data["active_keymap_id"] = keymap_id
                owner = data["keymaps"][0]
                owner["id"] = keymap_id
                source = self.path("user", "sequences", "own.json")
                owner["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = source
                self.repo.save_json(source, {"actions": []})
                destination = self.path("user", "trigger_sets", "renamed.json")
                with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
                    saved, _ = self.service.save_trigger_set_file(
                        destination, data, config_root=self.root, keymap_set_path=self.set_path,
                    )
                self.assertEqual(self.service.resolve_config_path(
                    saved[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root,
                ), source)
                self.assertCountEqual([call.args[0] for call in writes.call_args_list],
                                      [source, destination])
                self.assertEqual(self.repo.load_json(source)["actions"], saved[0]["actions"])

    def test_missing_active_id_saves_new_trigger_set_destination(self):
        data = self.runtime()
        data.pop("active_keymap_id")
        owner = data["keymaps"][0]
        source = self.path("user", "sequences", "own.json")
        owner["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = source
        self.repo.save_json(source, {"actions": []})
        destination = self.path("user", "trigger_sets", "new.json")
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
            saved, payload = self.service.save_trigger_set_file(
                destination, data, config_root=self.root, keymap_set_path=self.set_path,
            )
        self.assertCountEqual([call.args[0] for call in writes.call_args_list], [source, destination])
        self.assertEqual(self.repo.load_json(destination), payload)
        self.assertEqual(self.repo.load_json(source)["actions"], saved[0]["actions"])

    def test_non_string_keymap_ids_are_not_reserved_and_do_not_prevent_save(self):
        data = self.runtime()
        data["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = self.path("owner.json")
        for invalid_id in (23, None, ["invalid"]):
            data["keymaps"].append({
                "id": invalid_id, "triggers": [],
                self.service.INTERNAL_KEYMAP_SOURCE_PATH: self.path("invalid.json"),
            })
        reserved = child_path_reservation.reserve_existing_children(
            self.service, data, self.root, "", SavePlan(), False, target_runtime=data,
        )
        invalid_path = self.service.canonical_path(self.path("invalid.json"), self.root)
        owner_path = self.service.canonical_path(self.path("owner.json"), self.root)
        self.assertIn((CHILD_KEYMAP, "x"), reserved[owner_path])
        self.assertNotIn(invalid_path, reserved)
        self.assertNotIn(invalid_path, reserved.overwrite_owners)
        destination = self.path("user", "trigger_sets", "valid.json")
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
            saved, payload = self.service.save_trigger_set_file(
                destination, data, config_root=self.root, keymap_set_path=self.set_path,
            )
        self.assertEqual(writes.call_count, 2)
        self.assertEqual(self.repo.load_json(destination), payload)
        self.assertEqual(len(saved), 1)

    def test_raw_non_string_keymap_source_blocks_sequence_destination(self):
        data = self.runtime()
        protected = self.path("user", "sequences", "protected.json")
        self.repo.save_json(protected, {"keep": "original"})
        data["keymaps"].append({
            "id": 23, "triggers": [],
            self.service.INTERNAL_KEYMAP_SOURCE_PATH: protected,
        })
        destination = self.path("user", "trigger_sets", "renamed.json")
        plan = SavePlan(entries=(ChildSaveEntry(
            CHILD_SEQUENCE, "f1", ACTION_SAVE_AS, protected,
        ),))
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
            with self.assertRaises(SavePlanError) as ctx:
                self.service.save_trigger_set_file(
                    destination, data, config_root=self.root, save_plan=plan,
                    keymap_set_path=self.set_path,
                )
        self.assertIn(
            tr("application.save_plan_execution.destination_overlaps_unsaved_child", path=protected),
            str(ctx.exception),
        )
        self.assertEqual(self.repo.load_json(protected), {"keep": "original"})
        writes.assert_not_called()

    def test_raw_non_string_keymap_trigger_set_source_blocks_sequence_destination(self):
        data = self.runtime()
        protected = self.path("user", "trigger_sets", "protected.json")
        self.repo.save_json(protected, {"keep": "original trigger set"})
        data["keymaps"].append({
            "id": 23, "triggers": [{"key": "f2", "actions": []}],
            self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH: protected,
        })
        destination = self.path("user", "trigger_sets", "renamed.json")
        plan = SavePlan(entries=(ChildSaveEntry(
            CHILD_SEQUENCE, "f1", ACTION_SAVE_AS, protected,
        ),))
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as writes:
            with self.assertRaises(SavePlanError) as ctx:
                self.service.save_trigger_set_file(
                    destination, data, config_root=self.root, save_plan=plan,
                    keymap_set_path=self.set_path,
                )
        self.assertIn(
            tr("application.save_plan_execution.destination_overlaps_unsaved_child", path=protected),
            str(ctx.exception),
        )
        self.assertEqual(self.repo.load_json(protected), {"keep": "original trigger set"})
        writes.assert_not_called()
