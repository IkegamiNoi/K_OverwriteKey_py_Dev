"""構成セット保存先の重なり検証（phase 90 task_02）。"""
import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import save_plan_execution
from keyseq.application.save_plan import (
    ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, SavePlanError, compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class SaveDestinationOverlapTest(unittest.TestCase):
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

    @staticmethod
    def core_actions(actions):
        return [{key: action.get(key) for key in ("type", "value")} for action in actions]

    def assert_fields(self, payload, fields):
        for key, value in fields.items():
            if key == "actions":
                self.assertEqual(self.core_actions(payload[key]), self.core_actions(value))
            else:
                self.assertEqual(payload[key], value)

    def make_runtime(self, keys=("a", "b"), *, shared_trigger_set=False):
        maps = []
        for key in keys:
            kp = self.path("outside", "keymaps", key + ".json")
            trigger_key = keys[0] if shared_trigger_set else key
            tp = self.path("outside", "trigger_sets", trigger_key + ".json")
            sp = self.path("outside", "sequences", key + "_f1.json")
            self.write(kp, {"id": key, "label": key, "mappings": {"f1": "f2"},
                            "trigger_set_path": self.service.to_config_relative_or_absolute(tp, self.root)})
            if not shared_trigger_set or key == keys[0]:
                self.write(tp, {"triggers": [{"key": "f1", "label": key,
                                               "sequence_path": self.service.to_config_relative_or_absolute(sp, self.root)}]})
            self.write(sp, {"actions": [{"type": "text", "value": key}]})
            maps.append({"path": self.service.to_config_relative_or_absolute(kp, self.root)})
        self.write(self.set_path, {"keymaps": maps, "active_keymap_path": maps[0]["path"]})
        return self.service.load_runtime_data_from_keymap_set_path(self.set_path, config_root=self.root)

    def snapshot(self):
        paths = []
        for parent, _, names in os.walk(self.base):
            paths.extend(os.path.join(parent, name) for name in names if name.endswith(".json"))
        return {path: self.read(path) for path in paths}

    def reject(self, data, plan, key, target, *, preview=False,
               split_base="", relocate=False, **kwargs):
        before = self.snapshot()
        with self.assertRaises(SavePlanError) as ctx:
            if preview:
                if kwargs:
                    save_plan_execution.preview_child_payloads(
                        self.service, self.set_path, data, config_root=self.root,
                        split_base_dir=split_base, save_plan=plan,
                        relocate_existing=relocate, **kwargs)
                else:
                    self.service.preview_child_payloads(self.set_path, data, config_root=self.root,
                        split_base_dir=split_base, save_plan=plan,
                        relocate_existing=relocate)
            else:
                self.service.save_runtime_data(self.set_path, data, config_root=self.root,
                    save_plan=plan, write_startup_entry=False,
                    split_base_dir=split_base, relocate_existing=relocate)
        self.assertIn(tr("application.save_plan_execution." + key, path=target), str(ctx.exception))
        self.assertEqual(self.snapshot(), before)

    def set_sequence_source(self, sequence, path, label="X"):
        sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = path
        sequence["label"] = label
        self.write(path, {"actions": sequence["actions"]})

    def set_default_trigger_source(self, owner):
        path = self.path("config", "user", "trigger_sets", "a.json")
        owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = path
        self.write(path, {"triggers": []})

    def target(self, data, child_kind, key, *, plan=None):
        return self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.set_path,
            split_base_dir="", save_plan=plan,
        )[(child_kind, key)]

    def preview(self, data, *, plan=None):
        return {
            os.path.abspath(path): payload
            for path, payload in self.service.preview_child_payloads(
                self.set_path, data, config_root=self.root,
                split_base_dir="", save_plan=plan or SavePlan(),
            )
        }

    def save(self, data, *, plan=None):
        return self.service.save_runtime_data(
            self.set_path, data, config_root=self.root,
            split_base_dir="", save_plan=plan, write_startup_entry=False,
        )[0]

    def save_and_assert_payloads(self, data, expected, *, plan=None):
        preview = self.preview(data, plan=plan)
        for path, fields in expected.items():
            self.assert_fields(preview[os.path.abspath(path)], fields)
        saved = self.save(data, plan=plan)
        for path, payload in preview.items():
            self.assert_fields(self.read(path), payload)
        for path, fields in expected.items():
            self.assert_fields(self.read(path), fields)
        return preview, saved

    def test_1_skip_child_source_is_protected(self):
        """task_02 #1"""
        data = self.make_runtime()
        target = self.path("outside", "keymaps", "b.json")
        self.reject(data, SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, target),
            ChildSaveEntry(CHILD_KEYMAP, "b", ACTION_SKIP))), "destination_overlaps_unsaved_child", target)

    def test_2_set_and_startup_destinations_are_protected(self):
        """task_02 #2"""
        data = self.make_runtime(("a",))
        plan = SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, self.set_path),))
        self.reject(data, plan, "destination_duplicate", self.set_path)
        startup = self.service._startup_entry_path(self.root)
        self.reject(data, SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, startup),)),
                    "destination_duplicate", startup, preview=True, write_startup_entry=True)

    def test_3_preset_destination_is_protected_in_preview(self):
        """task_02 #3"""
        data = self.make_runtime(("a",)); preset = self.path("outside", "preset.json")
        self.reject(data, SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, preset),)),
                    "destination_duplicate", preset, preview=True, additional_destination_paths=(preset,))

    def test_4a_overwrite_without_plan_saves_to_own_sources(self):
        """task_02 #4a: 計画なしの上書き保存は自分の source_path に書く。"""
        data = self.make_runtime()
        expected = {}
        for owner in data["keymaps"]:
            key = owner["id"]
            owner["label"] = "saved " + key
            sequence = owner["triggers"][0]
            sequence["actions"] = [{"type": "text", "value": "saved " + key}]
            keymap_path = self.path("outside", "keymaps", key + ".json")
            trigger_path = self.path("outside", "trigger_sets", key + ".json")
            sequence_path = self.path("outside", "sequences", key + "_f1.json")
            self.assertEqual(self.target(data, CHILD_KEYMAP, key), keymap_path)
            self.assertEqual(self.target(data, CHILD_TRIGGER_SET, key), trigger_path)
            self.assertEqual(self.target(data, CHILD_SEQUENCE, compose_sequence_key(key, "f1")), sequence_path)
            expected[keymap_path] = {"id": key, "label": owner["label"], "mappings": owner["mappings"]}
            expected[sequence_path] = {"actions": sequence["actions"]}
            expected[trigger_path] = self.preview(data)[trigger_path]
        self.save_and_assert_payloads(data, expected)

    def test_4b_shared_trigger_set_is_saved_once(self):
        """task_02 #4b: 読込時から共有するトリガーセットは一回だけ保存する。"""
        data = self.make_runtime(shared_trigger_set=True)
        target = self.path("outside", "trigger_sets", "a.json")
        self.assertIs(data["keymaps"][0]["triggers"], data["keymaps"][1]["triggers"])
        for owner in data["keymaps"]:
            self.assertEqual(owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH], target)
        preview = self.preview(data)
        self.assertEqual(len(preview[target]["triggers"]), 1)
        expected = {target: preview[target]}
        for key in ("a", "b"):
            expected[self.path("outside", "keymaps", key + ".json")] = {
                "id": key,
                "trigger_set_path": self.service.to_config_relative_or_absolute(target, self.root),
            }
        sequence_path = self.path("outside", "sequences", "a_f1.json")
        expected[sequence_path] = {"actions": [{"type": "text", "value": "a"}]}
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as write:
            self.save_and_assert_payloads(data, expected)
        self.assertEqual(sum(os.path.abspath(call.args[0]) == target
                             for call in write.call_args_list), 1)

    def test_4c_skipped_sequences_can_share_a_source(self):
        """task_02 #4c: 書かない二行の共有元を保ち、別の子は保存する。"""
        self.make_runtime(("a",))
        source = self.path("outside", "sequences", "a_f1.json")
        trigger_path = self.path("outside", "trigger_sets", "a.json")
        trigger_payload = self.read(trigger_path)
        trigger_payload["triggers"].append({
            "key": "f2", "label": "shared",
            "sequence_path": self.service.to_config_relative_or_absolute(source, self.root),
        })
        self.write(trigger_path, trigger_payload)
        data = self.service.load_runtime_data_from_keymap_set_path(self.set_path, config_root=self.root)
        owner = data["keymaps"][0]
        self.assertEqual(len(owner["triggers"]), 2)
        before = self.read(source)
        for sequence in owner["triggers"]:
            self.assertEqual(sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH], source)
            sequence["actions"] = [{"type": "text", "value": "must not be saved"}]
        owner["label"] = "saved a"
        plan = SavePlan(entries=tuple(ChildSaveEntry(
            CHILD_SEQUENCE, compose_sequence_key("a", key), ACTION_SKIP,
        ) for key in ("f1", "f2")))
        self.save_and_assert_payloads(data, {
            self.path("outside", "keymaps", "a.json"): {"id": "a", "label": "saved a"},
            trigger_path: self.preview(data, plan=plan)[trigger_path],
        }, plan=plan)
        self.assert_fields(self.read(source), before)

    def test_4d_save_as_can_reuse_a_vacated_source(self):
        """task_02 #4d: B の別名保存で空く元のパスに A を保存できる。"""
        data = self.make_runtime()
        target = self.path("outside", "keymaps", "b.json")
        moved = self.path("outside", "keymaps", "b_moved.json")
        plan = SavePlan(entries=(
            ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, target),
            ChildSaveEntry(CHILD_KEYMAP, "b", ACTION_SAVE_AS, moved),
        ))
        self.save_and_assert_payloads(data, {
            target: {"id": "a", "label": "a", "mappings": {"f1": "f2"}},
            moved: {"id": "b", "label": "b", "mappings": {"f1": "f2"}},
            **{self.path("outside", "sequences", key + "_f1.json"):
               {"actions": [{"type": "text", "value": key}]} for key in ("a", "b")},
        }, plan=plan)

    def test_5_shared_sequence_source_row_orders_are_allowed(self):
        """task_02 #5: 共有元の書かない行と上書きする行は両順序で保存できる。"""
        for skip_first in (True, False):
            with self.subTest(skip_first=skip_first):
                data = self.make_runtime(("a",))
                self.set_default_trigger_source(data["keymaps"][0])
                triggers = data["keymaps"][0]["triggers"]
                skipped = triggers[0]
                source = self.path("config", "user", "sequences", "X.json")
                self.set_sequence_source(skipped, source)
                before = self.read(source)
                overwritten = {
                    "key": "f2", "label": "X",
                    "actions": [{"type": "text", "value": "written"}],
                    self.service.INTERNAL_SEQUENCE_SOURCE_PATH: source,
                }
                triggers.insert(len(triggers) if skip_first else 0, overwritten)
                skip_key = compose_sequence_key("a", "f1")
                write_key = compose_sequence_key("a", "f2")
                plan = SavePlan(entries=(ChildSaveEntry(CHILD_SEQUENCE, skip_key, ACTION_SKIP),))
                shifted = self.path("config", "user", "sequences", "X_2.json")
                self.assertEqual(self.target(data, CHILD_SEQUENCE, skip_key, plan=plan), source)
                self.assertEqual(self.target(data, CHILD_SEQUENCE, write_key, plan=plan), shifted)
                preview, _ = self.save_and_assert_payloads(data, {
                    shifted: {"actions": overwritten["actions"]},
                }, plan=plan)
                self.assertNotIn(os.path.abspath(source), preview)
                self.assert_fields(self.read(source), before)

    def test_6_existing_source_collision_modes(self):
        """task_02 #6: B の計画なしの上書きと ACTION_SKIP で拒否理由が異なる。"""
        for kind in (CHILD_KEYMAP, CHILD_TRIGGER_SET):
            for order in (("a", "b"), ("b", "a")):
                for skip_b, reason in ((False, "destination_duplicate"),
                                       (True, "destination_overlaps_unsaved_child")):
                    with self.subTest(kind=kind, order=order, skip_b=skip_b):
                        data = self.make_runtime(order)
                        target = self.target(data, kind, "b")
                        entries = (ChildSaveEntry(kind, "a", ACTION_SAVE_AS, target),)
                        if skip_b:
                            entries += (ChildSaveEntry(kind, "b", ACTION_SKIP),)
                        plan = SavePlan(entries=entries)
                        self.assertEqual(self.target(data, kind, "b", plan=plan), target)
                        self.assertEqual(self.target(data, kind, "a", plan=plan), target)
                        self.reject(data, plan, reason, target)

    def test_7a_relocation_source_takes_priority_over_skipped_source(self):
        """task_02 #7a: 移す子かつ書かない B の元ファイルは移動元保護を優先する。"""
        data = self.make_runtime()
        target = self.path("outside", "keymaps", "b.json")
        self.reject(data, SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, target),
            ChildSaveEntry(CHILD_KEYMAP, "b", ACTION_SKIP))), "relocation_source_overwrite", target,
            split_base=os.path.dirname(self.set_path), relocate=True)

    def test_7b_skipped_source_takes_priority_over_duplicate_destinations(self):
        """task_02 #7b: A と C の保存先重複より、書かない B の元ファイルを優先する。"""
        data = self.make_runtime(("a", "b", "c"))
        target = self.path("outside", "keymaps", "b.json")
        plan = SavePlan(entries=(
            ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, target),
            ChildSaveEntry(CHILD_KEYMAP, "b", ACTION_SKIP),
            ChildSaveEntry(CHILD_KEYMAP, "c", ACTION_SAVE_AS, target),
        ))
        self.reject(data, plan, "destination_overlaps_unsaved_child", target)

    def test_8_symlink_to_skipped_child_source_is_protected(self):
        """task_02 #8"""
        data = self.make_runtime()
        source = self.path("outside", "keymaps", "b.json"); link = self.path("alias.json")
        try:
            os.symlink(source, link)
        except (OSError, NotImplementedError, AttributeError) as error:
            self.skipTest(f"Symlinks are unavailable: {error}")
        self.reject(data, SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "a", ACTION_SAVE_AS, link),
            ChildSaveEntry(CHILD_KEYMAP, "b", ACTION_SKIP))), "destination_overlaps_unsaved_child", link)
