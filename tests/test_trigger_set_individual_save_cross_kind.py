"""Cross-kind reservations and confirmed destinations for individual saves."""
import os
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE,
    CHILD_TRIGGER_SET, ChildSaveEntry, SavePlan, compose_sequence_key,
    sequence_row_token, sequence_rows, split_sequence_row_token,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language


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
