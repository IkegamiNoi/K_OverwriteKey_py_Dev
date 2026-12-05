"""構成セット保存で子の source_path を予約する契約。"""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    SavePlan,
    compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository


class ChildPathReservationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = self.temp.name
        self.root = os.path.join(self.base, "config")
        self.nearby = os.path.join(self.base, "nearby")
        self.keymap_set_path = os.path.join(self.nearby, "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)

    def path(self, *parts):
        return os.path.join(self.base, *parts)

    def relative(self, path):
        return self.service.to_config_relative_or_absolute(path, self.root)

    def write(self, path, payload):
        self.repo.save_json(path, payload)

    def read(self, path):
        return self.repo.load_json(path)

    def set_sequence_source(self, sequence, path, label="X"):
        sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = path
        sequence["label"] = label
        self.write(path, {"actions": sequence["actions"]})

    def set_default_trigger_source(self, owner):
        path = self.path("config", "user", "trigger_sets", "a.json")
        owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = path
        self.write(path, {"triggers": []})

    def assert_source_path(self, actual, expected):
        self.assertEqual(self.service.canonical_path(actual, self.root),
                         self.service.canonical_path(expected, self.root))

    @staticmethod
    def core_actions(actions):
        # 保存時の正規化で付く既定のキー（label 等）は比較しない。
        return [{key: action.get(key) for key in ("type", "value")} for action in actions]

    def assert_fields(self, payload, fields):
        for key, value in fields.items():
            if key == "actions":
                self.assertEqual(self.core_actions(payload[key]), self.core_actions(value))
            else:
                self.assertEqual(payload[key], value)

    def save_and_assert_payloads(self, data, expected, *, split_base="", plan=None, relocate=False):
        preview = self.preview(data, split_base=split_base, plan=plan, relocate=relocate)
        for path, fields in expected.items():
            self.assert_fields(preview[os.path.abspath(path)], fields)
        saved = self.save(data, split_base=split_base, plan=plan, relocate=relocate)
        for path, fields in expected.items():
            self.assert_fields(self.read(path), fields)
        return preview, saved

    def make_runtime(self, keymaps=("a",)):
        maps = []
        for keymap_id in keymaps:
            keymap_path = self.path("outside", "keymaps", f"{keymap_id}.json")
            trigger_path = self.path("outside", "trigger_sets", f"{keymap_id}.json")
            sequence_path = self.path("outside", "sequences", f"{keymap_id}_f1.json")
            self.write(keymap_path, {
                "id": keymap_id, "label": keymap_id.upper(), "mappings": {"f1": "f2"},
                "trigger_set_path": self.relative(trigger_path),
            })
            self.write(trigger_path, {"triggers": [{
                "key": "f1", "label": keymap_id.upper(),
                "sequence_path": self.relative(sequence_path),
            }]})
            self.write(sequence_path, {"actions": [{"type": "text", "value": f"original {keymap_id}"}]})
            maps.append({"path": self.relative(keymap_path)})
        self.write(self.keymap_set_path, {
            "keymaps": maps, "active_keymap_path": maps[0]["path"],
        })
        return self.service.load_runtime_data_from_keymap_set_path(
            self.keymap_set_path, config_root=self.root,
        )

    def target(self, data, child_kind, key, *, split_base="", plan=None, relocate=False):
        return self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir=split_base, save_plan=plan or SavePlan(),
            relocate_existing=relocate,
        )[(child_kind, key)]

    def preview(self, data, *, split_base="", plan=None, relocate=False):
        return {
            os.path.abspath(path): payload
            for path, payload in self.service.preview_child_payloads(
                self.keymap_set_path, data, config_root=self.root,
                split_base_dir=split_base, save_plan=plan or SavePlan(),
                relocate_existing=relocate,
            )
        }

    def save(self, data, *, split_base="", plan=None, relocate=False):
        return self.service.save_runtime_data(
            self.keymap_set_path, data, config_root=self.root,
            split_base_dir=split_base, save_plan=plan or SavePlan(),
            relocate_existing=relocate, write_startup_entry=False,
        )[0]

    def test_default_area_sequence_reservation_keeps_existing_source(self):
        data = self.make_runtime()
        owner = data["keymaps"][0]
        triggers = data["keymaps"][0]["triggers"]
        existing = triggers[0]
        source = self.path("config", "user", "sequences", "X.json")
        self.set_default_trigger_source(owner)
        existing["actions"] = [{"type": "text", "value": "existing"}]
        self.set_sequence_source(existing, source)
        new = {"key": "f2", "label": "X", "actions": [
            {"type": "text", "value": "new"},
        ]}
        triggers.insert(0, new)
        new_path = os.path.join(self.root, "user", "sequences", "X_2.json")

        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
        )
        self.assertEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("a", "f2"))], new_path)
        expected = {
            source: {"actions": existing["actions"]},
            new_path: {"actions": new["actions"]},
        }
        _, saved = self.save_and_assert_payloads(data, expected)
        self.assert_source_path(saved["keymaps"][0]["triggers"][1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], source)

    def test_default_area_keymap_reservation_keeps_existing_source(self):
        data = self.make_runtime(keymaps=("a", "b"))
        new, existing = data["keymaps"]
        new.pop(self.service.INTERNAL_KEYMAP_SOURCE_PATH)
        new["label"] = existing["label"] = "X"
        source = self.path("config", "user", "keymaps", "X.json")
        existing[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = source
        existing["mappings"] = {"f1": "existing"}
        self.write(source, {"id": "b", "label": "X", "mappings": {"f1": "existing"}})
        new_path = os.path.join(self.root, "user", "keymaps", "X_2.json")

        self.assertEqual(self.target(data, CHILD_KEYMAP, "a"), new_path)
        preview = self.preview(data)
        self.assertEqual(preview[os.path.abspath(source)]["id"], "b")
        self.assertEqual(preview[os.path.abspath(new_path)]["id"], "a")
        saved = self.save(data)
        self.assertEqual(self.read(source)["id"], "b")
        self.assertEqual(self.read(new_path)["id"], "a")
        self.assert_source_path(saved["keymaps"][1][self.service.INTERNAL_KEYMAP_SOURCE_PATH], source)

    def test_default_area_trigger_set_reservation_keeps_existing_source(self):
        data = self.make_runtime(keymaps=("a", "b"))
        new, existing = data["keymaps"]
        new[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = self.path("outside", "keymaps", "X.json")
        new["label"] = "X"
        new.pop(self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH)
        existing_source = self.path("config", "user", "trigger_sets", "X.json")
        existing[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = existing_source
        self.write(existing_source, {"triggers": []})
        new_path = os.path.join(self.root, "user", "trigger_sets", "X_2.json")

        self.assertEqual(self.target(data, CHILD_TRIGGER_SET, "a"), new_path)
        preview = self.preview(data)
        self.assertIn(os.path.abspath(existing_source), preview)
        self.assertIn(os.path.abspath(new_path), preview)
        expected = {existing_source: preview[os.path.abspath(existing_source)],
                    new_path: preview[os.path.abspath(new_path)]}
        saved = self.save(data)
        self.assertTrue(os.path.exists(existing_source))
        self.assertTrue(os.path.exists(new_path))
        self.assertEqual(self.read(existing_source), expected[existing_source])
        self.assertEqual(self.read(new_path), expected[new_path])
        self.assert_source_path(saved["keymaps"][1][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], existing_source)

    def test_split_area_reserves_nearby_sequence_without_relocation(self):
        for split_base in (self.nearby, os.path.join(self.root, "profiles", "nearby")):
            with self.subTest(split_base=split_base):
                data = self.make_runtime()
                triggers = data["keymaps"][0]["triggers"]
                existing = triggers[0]
                source = os.path.join(split_base, "sequences", "X.json")
                data["keymaps"][0][self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = os.path.join(
                    split_base, "trigger_sets", "a.json",
                )
                existing["actions"] = [{"type": "text", "value": "nearby existing"}]
                self.set_sequence_source(existing, source)
                new = {"key": "f2", "label": "X", "actions": [
                    {"type": "text", "value": "nearby new"},
                ]}
                triggers.insert(0, new)
                new_path = os.path.join(split_base, "sequences", "X_2.json")

                self.assertEqual(self.target(data, CHILD_SEQUENCE, compose_sequence_key("a", "f2"),
                                             split_base=split_base), new_path)
                expected = {source: {"actions": existing["actions"]},
                            new_path: {"actions": new["actions"]}}
                _, saved = self.save_and_assert_payloads(data, expected, split_base=split_base)
                saved_source = saved["keymaps"][0]["triggers"][1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
                self.assert_source_path(saved_source, source)

    def test_relocated_trigger_set_keeps_moved_sequence_source_reserved(self):
        data = self.make_runtime(keymaps=("a", "b"))
        owner_a, owner_b = data["keymaps"]
        moved_sequence = owner_a["triggers"][0]
        source = self.path("config", "user", "sequences", "X.json")
        self.set_sequence_source(moved_sequence, source)
        owner_a[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path("outside", "trigger_sets", "a.json")

        owner_b[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = ""
        new_sequence = {"key": "f2", "label": "X", "actions": [
            {"type": "text", "value": "new"},
        ]}
        owner_b["triggers"] = [new_sequence]
        save_as = self.path("config", "user", "trigger_sets", "renamed.json")
        plan = SavePlan([ChildSaveEntry(CHILD_TRIGGER_SET, "b", ACTION_SAVE_AS, save_as)])
        moved_target = os.path.join(self.nearby, "sequences", "X.json")
        new_target = os.path.join(self.root, "user", "sequences", "X_2.json")

        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            split_base_dir=self.nearby, save_plan=plan, relocate_existing=True,
        )
        self.assertEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("a", "f1"))], moved_target)
        self.assertEqual(targets[(CHILD_SEQUENCE, compose_sequence_key("b", "f2"))], new_target)
        preview, _ = self.save_and_assert_payloads(data, {
            moved_target: {"actions": moved_sequence["actions"]},
            new_target: {"actions": new_sequence["actions"]},
        }, split_base=self.nearby, plan=plan, relocate=True)
        self.assertNotIn(os.path.abspath(source), preview)
        self.assertEqual(self.read(source)["actions"], moved_sequence["actions"])

    def test_skipped_and_overwritten_shared_sequences_are_order_independent(self):
        for skip_first in (True, False):
            with self.subTest(skip_first=skip_first):
                data = self.make_runtime()
                self.set_default_trigger_source(data["keymaps"][0])
                triggers = data["keymaps"][0]["triggers"]
                skipped = triggers[0]
                source = self.path("config", "user", "sequences", "X.json")
                self.set_sequence_source(skipped, source)
                overwritten = {
                    "key": "f2", "label": "X", "actions": [
                        {"type": "text", "value": "written"},
                    ],
                    self.service.INTERNAL_SEQUENCE_SOURCE_PATH: source,
                }
                if skip_first:
                    triggers.append(overwritten)
                    skip_key = compose_sequence_key("a", "f1")
                    write_key = compose_sequence_key("a", "f2")
                else:
                    triggers.insert(0, overwritten)
                    skip_key = compose_sequence_key("a", "f1")
                    write_key = compose_sequence_key("a", "f2")
                plan = SavePlan([ChildSaveEntry(CHILD_SEQUENCE, skip_key, ACTION_SKIP)])
                shifted = os.path.join(self.root, "user", "sequences", "X_2.json")

                self.assertEqual(self.target(data, CHILD_SEQUENCE, write_key, plan=plan), shifted)
                self.assertEqual(self.target(data, CHILD_SEQUENCE, skip_key, plan=plan), source)
                preview = self.preview(data, plan=plan)
                self.assertNotIn(os.path.abspath(source), preview)
                self.assertIn(os.path.abspath(shifted), preview)
                self.save(data, plan=plan)
                self.assert_fields(self.read(source), {"actions": skipped["actions"]})
                self.assert_fields(self.read(shifted), {"actions": overwritten["actions"]})

    def test_shared_overwrites_use_original_then_numbered_name(self):
        data = self.make_runtime()
        self.set_default_trigger_source(data["keymaps"][0])
        triggers = data["keymaps"][0]["triggers"]
        source = self.path("config", "user", "sequences", "X.json")
        first = triggers[0]
        self.set_sequence_source(first, source)
        second = {"key": "f2", "label": "X", "actions": [
            {"type": "text", "value": "second"},
        ], self.service.INTERNAL_SEQUENCE_SOURCE_PATH: source}
        triggers.append(second)
        numbered = os.path.join(self.root, "user", "sequences", "X_2.json")

        self.assertEqual(self.target(data, CHILD_SEQUENCE, compose_sequence_key("a", "f1")), source)
        self.assertEqual(self.target(data, CHILD_SEQUENCE, compose_sequence_key("a", "f2")), numbered)
        expected = {source: {"actions": first["actions"]},
                    numbered: {"actions": second["actions"]}}
        self.save_and_assert_payloads(data, expected)

    def test_explicit_save_as_keeps_used_mark_for_numbered_child(self):
        data = self.make_runtime()
        self.set_default_trigger_source(data["keymaps"][0])
        triggers = data["keymaps"][0]["triggers"]
        reserved_owner = triggers[0]
        source = self.path("config", "user", "sequences", "X.json")
        reserved_owner.pop(self.service.INTERNAL_SEQUENCE_SOURCE_PATH, None)
        reserved_owner["label"] = "X"
        alias = {"key": "f2", "label": "alias", "actions": [
            {"type": "text", "value": "explicit alias"},
        ]}
        triggers.insert(0, alias)
        alias_key = compose_sequence_key("a", "f2")
        reserved_key = compose_sequence_key("a", "f1")
        plan = SavePlan([ChildSaveEntry(CHILD_SEQUENCE, alias_key, ACTION_SAVE_AS, source)])
        shifted = os.path.join(self.root, "user", "sequences", "X_2.json")

        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.keymap_set_path,
            save_plan=plan,
        )
        self.assertEqual(targets[(CHILD_SEQUENCE, alias_key)], source)
        self.assertEqual(targets[(CHILD_SEQUENCE, reserved_key)], shifted)
        self.save_and_assert_payloads(data, {
            source: {"actions": alias["actions"]},
            shifted: {"actions": reserved_owner["actions"]},
        }, plan=plan)

    def test_save_as_child_keeps_its_source_reserved_for_new_sequence(self):
        data = self.make_runtime()
        self.set_default_trigger_source(data["keymaps"][0])
        triggers = data["keymaps"][0]["triggers"]
        existing = triggers[0]
        source = self.path("config", "user", "sequences", "X.json")
        self.set_sequence_source(existing, source)
        existing_key = compose_sequence_key("a", "f1")
        other_path = self.path("config", "user", "sequences", "elsewhere.json")
        new_sequence = {"key": "f2", "label": "X", "actions": [
            {"type": "text", "value": "new"},
        ]}
        triggers.append(new_sequence)
        new_key = compose_sequence_key("a", "f2")
        plan = SavePlan([ChildSaveEntry(CHILD_SEQUENCE, existing_key, ACTION_SAVE_AS, other_path)])
        numbered = os.path.join(self.root, "user", "sequences", "X_2.json")

        self.assertEqual(self.target(data, CHILD_SEQUENCE, new_key, plan=plan), numbered)
        self.assertEqual(self.target(data, CHILD_SEQUENCE, existing_key, plan=plan), other_path)
        _, saved = self.save_and_assert_payloads(data, {
            other_path: {"actions": existing["actions"]},
            numbered: {"actions": new_sequence["actions"]},
        }, plan=plan)
        self.assert_source_path(saved["keymaps"][0]["triggers"][0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH], other_path)

    def test_overwrite_keeps_own_source_despite_explicit_destination(self):
        source_keys = {
            CHILD_KEYMAP: self.service.INTERNAL_KEYMAP_SOURCE_PATH,
            CHILD_TRIGGER_SET: self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH,
            CHILD_SEQUENCE: self.service.INTERNAL_SEQUENCE_SOURCE_PATH,
        }
        for kind, source_key in source_keys.items():
            for alias_first in (True, False):
                with self.subTest(kind=kind, alias_first=alias_first):
                    data = self.make_runtime(("a", "b"))
                    owner = data["keymaps"][1]
                    child = owner["triggers"][0] if kind == CHILD_SEQUENCE else owner
                    source = child[source_key]
                    alias_key = compose_sequence_key("a", "f1") if kind == CHILD_SEQUENCE else "a"
                    owner_key = compose_sequence_key("b", "f1") if kind == CHILD_SEQUENCE else "b"
                    if not alias_first:
                        data["keymaps"].reverse()
                    plan = SavePlan((ChildSaveEntry(kind, alias_key, ACTION_SAVE_AS, source),))

                    targets = self.service.resolve_child_save_targets(
                        data, config_root=self.root, keymap_set_path=self.keymap_set_path,
                        save_plan=plan,
                    )

                    self.assertEqual(targets[(kind, alias_key)], source)
                    self.assertEqual(targets[(kind, owner_key)], source)

    def test_explicit_destination_does_not_restore_consumed_source_mark(self):
        source_keys = {
            CHILD_KEYMAP: self.service.INTERNAL_KEYMAP_SOURCE_PATH,
            CHILD_TRIGGER_SET: self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH,
            CHILD_SEQUENCE: self.service.INTERNAL_SEQUENCE_SOURCE_PATH,
        }
        for kind, source_key in source_keys.items():
            with self.subTest(kind=kind):
                data = self.make_runtime(("b", "a", "c"))
                first, _, last = data["keymaps"]
                if kind == CHILD_SEQUENCE:
                    first, last = first["triggers"][0], last["triggers"][0]
                source = first[source_key]
                last[source_key] = source
                alias_key = compose_sequence_key("a", "f1") if kind == CHILD_SEQUENCE else "a"
                first_key = compose_sequence_key("b", "f1") if kind == CHILD_SEQUENCE else "b"
                last_key = compose_sequence_key("c", "f1") if kind == CHILD_SEQUENCE else "c"
                plan = SavePlan((ChildSaveEntry(kind, alias_key, ACTION_SAVE_AS, source),))

                targets = self.service.resolve_child_save_targets(
                    data, config_root=self.root, keymap_set_path=self.keymap_set_path,
                    save_plan=plan,
                )

                self.assertEqual(targets[(kind, first_key)], source)
                self.assertEqual(targets[(kind, alias_key)], source)
                self.assertNotEqual(targets[(kind, last_key)], source)


if __name__ == "__main__":
    unittest.main()
