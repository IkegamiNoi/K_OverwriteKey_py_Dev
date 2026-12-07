"""Disk reference protection through the four public save APIs."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from keyseq.application.config_service import ConfigService, vacated_paths
from keyseq.application.config_service.disk_reference_chain import collect_disk_references
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, SavePlanError, compose_sequence_key,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class DiskReferenceCheckTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = self.temp.name
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)
        self.set_path = self.path("main")
        for key in ("a", "b"):
            self.repo.save_json(self.path(key + "-map"), {
                "id": key, "label": key, "mappings": {}, "trigger_set_path": self.path(key + "-set")})
            self.repo.save_json(self.path(key + "-set"), {"triggers": [
                {"key": "f1", "sequence_path": self.path(key + "-seq")}]})
            self.repo.save_json(self.path(key + "-seq"), {"actions": [{"type": "text", "value": key}]})
        self.repo.save_json(self.set_path, {"keymaps": [
            {"path": self.path(key + "-map")} for key in ("a", "b")],
            "active_keymap_path": self.path("a-map")})
        self.reload()

    def path(self, name):
        return os.path.join(self.root, name + ".json")

    def reload(self):
        self.data = self.service.load_runtime_data_from_keymap_set_path(self.set_path, config_root=self.root)

    def owner(self, key="a"):
        return next(item for item in self.data["keymaps"] if item["id"] == key)

    def row(self, key="a", index=0):
        return self.owner(key)["triggers"][index]

    def entry(self, kind, key, name=None):
        return ChildSaveEntry(kind, key, ACTION_SAVE_AS if name else ACTION_SKIP,
                              self.path(name) if name else "")

    def plan(self, *entries):
        return SavePlan(entries=entries, allow_deferred_index=True)

    def save(self, plan=None, **kwargs):
        return self.service.save_runtime_data(
            self.set_path, self.data, config_root=self.root, save_plan=plan,
            migration_source_keymap_set_path=self.set_path, write_startup_entry=False, **kwargs)[0]

    def save_row(self, name, key="a", index=0):
        row = self.row(key, index)
        saved = self.service.save_sequence_file(
            self.path(name), row, config_root=self.root, runtime_data=self.data,
            parent_ref=self.owner(key)[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
            keymap_set_path=self.set_path)
        row.update(saved)

    def save_trigger(self, name, key="a", plan=None):
        self.data["active_keymap_id"] = key
        rows, _ = self.service.save_trigger_set_file(
            self.path(name), self.data, config_root=self.root, keymap_set_path=self.set_path,
            parent_ref=self.owner(key)[self.service.INTERNAL_KEYMAP_SOURCE_PATH], save_plan=plan)
        owner = self.owner(key)
        owner["triggers"] = rows
        owner[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path(name)

    def reject(self, operation, target, parent, reason="destination_overlaps_disk_reference"):
        before = copy.deepcopy(self.data)
        with patch.object(self.repo, "save_json", wraps=self.repo.save_json) as write:
            self.service.save_sequence_file(self.path("control"), {"actions": []}, config_root=self.root)
            write.assert_called()
            write.reset_mock()
            snapshot = {path: path.read_bytes() for path in Path(self.root).rglob("*.json")}
            with self.assertRaises(SavePlanError) as error:
                operation()
            self.assertEqual(str(error.exception), tr("application.save_plan_execution." + reason,
                             path=self.path(target), parent=self.path(parent)))
            write.assert_not_called()
        self.assertEqual(snapshot, {path: path.read_bytes() for path in Path(self.root).rglob("*.json")})
        self.assertEqual(self.data, before)

    def load_old_row(self, name, key="b", index=0):
        self.row(key, index).update(self.service.load_sequence_file(self.path(name), config_root=self.root))

    def test_reloaded_trigger_cannot_overwrite_departed_source(self):
        self.save_trigger("a-new")
        self.owner("b")["triggers"] = self.service.load_trigger_set_file(self.path("a-set"), config_root=self.root)
        self.owner("b")[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path("a-set")
        self.data["active_keymap_id"] = "b"
        self.reject(lambda: self.save_trigger("a-set", "b"), "a-set", "a-map")

    def test_handoff_requires_parent_and_prunes_before_next_individual_save(self):
        entries = (self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "b-seq"),
                   self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "b-new"))
        self.reject(lambda: self.save(self.plan(*entries, self.entry(CHILD_TRIGGER_SET, "b"))),
                    "b-seq", "b-set")
        self.data = self.save(self.plan(*entries))
        self.assertEqual(vacated_paths.vacated_entries(self.service, self.data), ())
        self.save_row("b-seq")

    def test_separate_trigger_set_old_source_is_protected_for_composition_and_sequence(self):
        payload = self.repo.load_json(self.path("b-set"))
        payload["triggers"][0]["sequence_path"] = self.path("a-seq")
        self.repo.save_json(self.path("b-set"), payload)
        self.reload()
        self.save_row("a-new")
        self.reject(lambda: self.save_row("a-seq", "b"), "a-seq", "a-set")
        self.reject(lambda: self.save(self.plan(self.entry(CHILD_TRIGGER_SET, "a"))),
                    "a-seq", "a-set")

    def test_return_to_original_path_requires_parent_save(self):
        self.save_trigger("a-new")
        self.reject(lambda: self.save_trigger("a-set"), "a-set", "a-map")
        self.data = self.save()
        self.save_trigger("a-set")

    def test_cross_kind_writes_protect_old_trigger_and_its_sequence(self):
        self.save_trigger("a-new")
        self.reject(lambda: self.save_row("a-set", "b"), "a-set", "a-map")
        self.save_row("a-new-seq")
        self.data["active_keymap_id"] = "b"
        self.reject(lambda: self.save_trigger("a-seq", "b"), "a-seq", "a-set")

    def test_individual_keymap_keeps_old_disk_chain_and_excludes_root_from_written(self):
        owner = self.owner()
        scoped = {**self.data, "keymaps": [copy.deepcopy(owner)]}
        plan = self.plan(self.entry(CHILD_KEYMAP, "a", "a-new-map"),
                         self.entry(CHILD_TRIGGER_SET, "a", "a-new-set"))
        blocked = self.plan(*plan.entries, self.entry(
            CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-set"))
        self.reject(lambda: self.service.save_keymap_file(
            self.path("a-new-map"), owner, runtime_data=scoped, reservation_runtime=self.data,
            parent_ref=self.set_path, config_root=self.root, save_plan=blocked), "a-set", "a-map")
        with patch("keyseq.application.config_service.disk_reference_check.collect_disk_references",
                   wraps=collect_disk_references) as collect:
            self.service.save_keymap_file(self.path("a-new-map"), owner, runtime_data=scoped,
                reservation_runtime=self.data, parent_ref=self.set_path, config_root=self.root, save_plan=plan)
            self.save_row("b-seq", "b")
            self.save_trigger("b-set", "b")
            collect.assert_called()
            self.assertTrue(all(item.path != self.set_path for call in collect.call_args_list
                                for item in call.kwargs["written"]))
        self.service.merge_vacated_paths(scoped, self.data, replace=True)
        self.data["keymaps"][0] = scoped["keymaps"][0]
        self.reject(lambda: self.save_row("a-set", "b"), "a-set", "a-map")

    def test_unreferenced_old_path_and_rewritten_parent_do_not_block(self):
        self.save_trigger("a-new")
        self.save_row("a-new-seq")
        self.data = self.save(self.plan(self.entry(
            CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "a-seq")))
        self.save_row("a-seq", "b")

    def test_own_and_shared_sequence_overwrites_succeed(self):
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        self.save_row("a-seq")
        self.save_row("a-seq", index=1)

    def test_move_delete_reload_and_single_delete_preserve_old_reference(self):
        for moved in (False, True):
            with self.subTest(moved=moved):
                self.repo.save_json(self.path("a-other-seq"), {"actions": []})
                self.repo.save_json(self.path("a-set"), {"triggers": [
                    {"key": "f1", "sequence_path": self.path("a-seq")},
                    {"key": "f2", "sequence_path": self.path("a-other-seq")}]})
                self.reload()
                if moved:
                    self.save_row("a-new-seq")
                rows = self.owner()["triggers"]
                self.service.record_vacated_rows_leaving(self.data, rows, rows[1:],
                    trigger_set_source=self.path("a-set"), config_root=self.root)
                self.owner()["triggers"] = rows[1:]
                self.load_old_row("a-seq", "a")
                self.reject(lambda: self.save_row("a-seq"), "a-seq", "a-set")

    def test_deleted_keymap_keeps_disk_descendants_protected(self):
        self.service.record_vacated_keymap_removal(self.data, self.owner(),
            keymap_set_path=self.set_path, config_root=self.root)
        self.data["keymaps"] = [self.owner("b")]
        self.data["active_keymap_id"] = "b"
        self.reject(lambda: self.save_row("a-seq", "b"), "a-seq", "a-set")

    def test_legacy_root_reference_is_protected_in_both_states(self):
        original = copy.deepcopy(self.data)
        for state in ("same", "migrated"):
            with self.subTest(state=state):
                self.data = copy.deepcopy(original)
                payload = self.repo.load_json(self.set_path)
                payload["trigger_set_path"] = self.path("a-set")
                self.repo.save_json(self.set_path, payload)
                keymap = self.repo.load_json(self.path("a-map"))
                keymap["trigger_set_path"] = ""
                self.repo.save_json(self.path("a-map"), keymap)
                self.owner()["triggers"] = self.service.load_trigger_set_file(
                    self.path("a-set"), config_root=self.root)
                self.owner()[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path("a-set")
                self.data[self.service.INTERNAL_LEGACY_TRIGGER_SET] = {
                    "state": state, "path": self.path("a-set"), "keymap_id": "a"}
                self.save_trigger("a-new")
                self.load_old_row("a-seq", "b")
                self.data["active_keymap_id"] = "b"
                self.reject(lambda: self.save_trigger("a-set", "b"), "a-set", "main")

    def test_moved_parent_then_moved_row_protects_old_parent_reference(self):
        self.save_trigger("a-new")
        self.save_row("a-new-seq")
        self.load_old_row("a-seq", "a")
        self.reject(lambda: self.save_row("a-seq"), "a-seq", "a-set",
                    "destination_overlaps_disk_reference")

    def test_shared_sequence_renumbering_only_vacates_written_parent(self):
        payload = self.repo.load_json(self.path("b-set"))
        payload["triggers"][0]["sequence_path"] = self.path("a-seq")
        self.repo.save_json(self.path("b-set"), payload)
        self.reload()
        self.data = self.save(self.plan(self.entry(CHILD_TRIGGER_SET, "a")))
        self.assertNotEqual(self.service.resolve_config_path(
            self.row("b")[self.service.INTERNAL_SEQUENCE_SOURCE_PATH], self.root), self.path("a-seq"))
        self.save_row("a-seq")

    def test_individual_save_does_not_check_unwritten_app_destinations(self):
        history = os.path.join(self.root, self.service.KEYMAP_SET_HISTORY_RELATIVE_PATH)
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({"key": "f2", "sequence_path": history})
        self.repo.save_json(self.path("a-set"), payload)
        self.save_row("b-seq", "b")
        self.save_trigger("b-set", "b")
        scoped = {**self.data, "keymaps": [self.owner("b")], "active_keymap_id": "b"}
        self.service.save_keymap_file(self.path("b-map"), self.owner("b"), runtime_data=scoped,
            reservation_runtime=self.data, parent_ref=self.set_path, config_root=self.root, save_plan=SavePlan())

    def test_relocation_with_parent_does_not_protect_replaced_links(self):
        self.data = self.save(split_base_dir=os.path.join(self.root, "moved"), relocate_existing=True)
        self.assertTrue(self.service.resolve_config_path(
            self.owner()[self.service.INTERNAL_KEYMAP_SOURCE_PATH], self.root).startswith(
                os.path.join(self.root, "moved") + os.sep))

    def test_preview_rejects_before_preset_copy(self):
        self.save_trigger("a-new")
        self.data["hotkey_presets_individual"] = True
        self.data["hotkey_presets_path"] = self.path("presets")
        self.repo.save_json(self.path("presets"), {"hotkey_presets": []})
        plan = self.plan(self.entry(CHILD_KEYMAP, "a"),
                         self.entry(CHILD_TRIGGER_SET, "b", "a-set"))
        def preview_then_copy():
            self.service.preview_child_payloads(
                self.path("new-main"), self.data, config_root=self.root, split_base_dir="", save_plan=plan,
                migration_source_keymap_set_path=self.set_path)
            self.service.relocate_individual_hotkey_presets(
                self.data, config_root=self.root, keymap_set_path=self.path("new-main"))
        self.reject(preview_then_copy, "a-set", "a-map")

    def test_success_prunes_and_failed_write_keeps_vacated_records(self):
        self.save_trigger("a-new")
        before = copy.deepcopy(self.data)
        with patch.object(self.repo, "save_json", side_effect=OSError("write failed")) as write:
            with self.assertRaises(OSError):
                self.save()
            write.assert_called()
        self.assertEqual(self.data, before)
        self.data = self.save()
        self.assertEqual(vacated_paths.vacated_entries(self.service, self.data), ())
        stale = {self.service.INTERNAL_VACATED_PATHS: before[self.service.INTERNAL_VACATED_PATHS]}
        self.service.merge_vacated_paths(self.data, stale, replace=True)
        self.assertEqual(vacated_paths.vacated_entries(self.service, stale), ())

    def test_unsharing_preserves_old_shared_parent(self):
        payload = self.repo.load_json(self.path("b-map"))
        payload["trigger_set_path"] = self.path("a-set")
        self.repo.save_json(self.path("b-map"), payload)
        self.reload()
        self.service.record_vacated_trigger_set_replacement(self.data,
            previous_path=self.path("a-set"), new_path=self.path("b-set"),
            keymap_set_path=self.set_path, config_root=self.root)
        self.owner()["triggers"] = self.service.load_trigger_set_file(self.path("b-set"), config_root=self.root)
        self.owner()[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path("b-set")
        self.save_trigger("b-new", "b")
        self.owner("b")[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = self.path("a-set")
        self.data["active_keymap_id"] = "b"
        self.reject(lambda: self.save_trigger("a-set", "b"), "a-set", "a-map")

    def test_locales_include_parent_and_destination(self):
        locales = Path(__file__).resolve().parents[1] / "keyseq/shared/i18n/locales"
        for language in ("ja", "en"):
            with self.subTest(language=language):
                catalog = json.loads((locales / (language + ".json")).read_text(encoding="utf-8"))
                message = catalog["application.save_plan_execution.destination_overlaps_disk_reference"]
                self.assertIn("{path}", message)
                self.assertIn("{parent}", message)

    def test_reason_priority_keeps_relocation_then_unsaved_ahead_of_disk(self):
        plan = self.plan(self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1")),
                         self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "a-seq"),
                         self.entry(CHILD_TRIGGER_SET, "a"))
        self.reject(lambda: self.save(plan), "a-seq", "a-set", "destination_overlaps_unsaved_child")
        self.reject(lambda: self.save(plan, split_base_dir=os.path.join(self.root, "moved"),
                    relocate_existing=True), "a-seq", "a-set", "relocation_source_overwrite")

    def test_disk_reason_precedes_duplicate_destinations(self):
        self.save_trigger("a-new")
        plan = self.plan(self.entry(CHILD_KEYMAP, "a"),
                         self.entry(CHILD_TRIGGER_SET, "a", "a-set"),
                         self.entry(CHILD_TRIGGER_SET, "b", "a-set"))
        self.reject(lambda: self.save(plan), "a-set", "a-map")

    def test_composition_replacing_ancestors_allows_old_trigger_path_handoff(self):
        plan = self.plan(self.entry(CHILD_KEYMAP, "a", "a-new-map"),
                         self.entry(CHILD_TRIGGER_SET, "a", "a-new-set"),
                         self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-set"))
        self.data = self.save(plan)
        self.assertIn("actions", self.repo.load_json(self.path("a-set")))

    def test_shared_row_move_keeps_remaining_source_writable(self):
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        self.save_row("a-new")
        self.assertFalse(any(entry.path == self.path("a-seq") for entry in
                             vacated_paths.vacated_entries(self.service, self.data)))
        self.row(index=1)["actions"] = [{"type": "text", "value": "remaining"}]
        self.save_row("a-seq", index=1)
        self.data = self.save(self.plan(self.entry(CHILD_TRIGGER_SET, "a")))
        self.assertEqual(self.repo.load_json(self.path("a-seq"))["actions"][0]["value"],
                         "remaining")

    def test_planned_shared_row_move_uses_all_post_save_paths(self):
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        plan = self.plan(self.entry(CHILD_TRIGGER_SET, "a"),
                         self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-new"),
                         self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f2"), "a-seq"))
        self.data = self.save(plan)
        self.assertFalse(any(entry.path == self.path("a-seq") for entry in
                             vacated_paths.vacated_entries(self.service, self.data)))
        self.save_row("a-seq", index=1)

    def test_shared_row_trigger_save_keeps_unwritten_row_source(self):
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        plan = self.plan(self.entry(CHILD_SEQUENCE, "f1", "a-new"),
                         self.entry(CHILD_SEQUENCE, "f2"))
        self.save_trigger("a-new-set", plan=plan)
        self.assertFalse(any(entry.path == self.path("a-seq") for entry in
                             vacated_paths.vacated_entries(self.service, self.data)))
        self.save_row("a-seq", index=1)

    def test_all_shared_rows_moving_still_protects_old_source(self):
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        self.data = self.save(self.plan(self.entry(CHILD_TRIGGER_SET, "a"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-new"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f2"), "a-other")))
        self.assertTrue(any(entry.path == self.path("a-seq") for entry in
                            vacated_paths.vacated_entries(self.service, self.data)))
        self.load_old_row("a-seq", "b")
        self.reject(lambda: self.save_row("a-seq", "b"), "a-seq", "a-set")

    def test_deleted_shared_rows_old_source_remains_protected(self):
        rows = self.owner()["triggers"]
        rows.append({**copy.deepcopy(rows[0]), "key": "f2"})
        self.service.record_vacated_rows_leaving(self.data, rows, [],
            trigger_set_source=self.path("a-set"), config_root=self.root)
        self.owner()["triggers"] = []
        self.load_old_row("a-seq", "b")
        self.reject(lambda: self.save_row("a-seq", "b"), "a-seq", "a-set")

    def test_individual_load_keeps_shared_source_until_last_row_leaves(self):
        rows = self.owner()["triggers"]
        rows.append({**copy.deepcopy(rows[0]), "key": "f2",
                     self.service.INTERNAL_SEQUENCE_SOURCE_PATH: "a-seq.json"})
        replacement = self.service.load_sequence_file(self.path("b-seq"), config_root=self.root)
        self.service.record_vacated_rows_leaving(self.data, [rows[0]],
            [{**rows[0], **replacement}, rows[1]],
            trigger_set_source=self.path("a-set"), config_root=self.root)
        rows[0].update(replacement)
        self.assertFalse(any(entry.path == self.path("a-seq") for entry in
                             vacated_paths.vacated_entries(self.service, self.data)))
        self.save_row("a-seq", index=1)

    def test_shared_trigger_set_members_use_the_same_remaining_rows(self):
        payload = self.repo.load_json(self.path("b-map"))
        payload["trigger_set_path"] = self.path("a-set")
        self.repo.save_json(self.path("b-map"), payload)
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"].append({**payload["triggers"][0], "key": "f2"})
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        self.assertIs(self.owner()["triggers"], self.owner("b")["triggers"])
        self.save_row("a-new")
        self.save_row("a-seq", "b", index=1)
        self.assertFalse(any(entry.path == self.path("a-seq") for entry in
                             vacated_paths.vacated_entries(self.service, self.data)))

    def test_idea_84_individual_trigger_set_save_cannot_reuse_departed_path(self):
        self.save_trigger("a-new")
        self.data["active_keymap_id"] = "b"
        self.reject(lambda: self.save_trigger("a-set", "b"), "a-set", "a-map")

    def test_other_child_write_into_departed_keymap_path_is_blocked(self):
        scoped = {**self.data, "keymaps": [self.owner()]}
        plan = self.plan(self.entry(CHILD_KEYMAP, "a", "a-new-map"),
                         self.entry(CHILD_TRIGGER_SET, "a", "a-new-set"))
        self.service.save_keymap_file(self.path("a-new-map"), self.owner(),
            runtime_data=scoped, reservation_runtime=self.data, parent_ref=self.set_path,
            config_root=self.root, save_plan=plan)
        self.service.merge_vacated_paths(scoped, self.data, replace=True)
        self.assertIn(vacated_paths.VacatedPath(self.path("a-map"), CHILD_KEYMAP, self.set_path),
                      vacated_paths.vacated_entries(self.service, self.data))
        self.reject(lambda: self.save_row("a-map", "b"), "a-map", "main")

    def test_new_keymap_set_save_checks_payload_chain_not_previous_disk_root(self):
        self.repo.save_json(self.path("c-map"), {"id": "c", "label": "C", "mappings": {},
            "trigger_set_path": self.path("c-set")})
        self.repo.save_json(self.path("c-set"), {"triggers": [
            {"key": "f1", "sequence_path": self.path("c-seq")}]})
        self.repo.save_json(self.path("c-seq"), {"actions": [{"type": "text", "value": "stale"}]})
        old_root = self.repo.load_json(self.set_path)
        old_root["keymaps"].append({"path": self.path("c-map")})
        self.repo.save_json(self.set_path, old_root)
        self.save_row("a-new-seq")
        skipped = (self.entry(CHILD_KEYMAP, "a"), self.entry(CHILD_TRIGGER_SET, "a"),
                   self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1")))
        blocked = self.plan(*skipped,
            self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "a-seq"))
        self.assertFalse(os.path.exists(self.path("new-main")))
        self.reject(lambda: self.service.save_runtime_data(self.path("new-main"), self.data,
            config_root=self.root, save_plan=blocked, migration_source_keymap_set_path=self.set_path,
            write_startup_entry=False), "a-seq", "a-set")
        self.assertFalse(os.path.exists(self.path("new-main")))
        plan = self.plan(*skipped,
            self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "c-seq"))
        saved, _ = self.service.save_runtime_data(self.path("new-main"), self.data,
            config_root=self.root, save_plan=plan, migration_source_keymap_set_path=self.set_path,
            write_startup_entry=False)
        self.assertTrue(os.path.isfile(self.path("new-main")))
        self.assertEqual(self.repo.load_json(self.path("c-seq"))["actions"][0]["value"], "b")
        self.assertEqual(self.repo.load_json(self.set_path), old_root)
        self.assertEqual(self.service.canonical_path(
            saved["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH], self.root),
            self.path("a-map"))

    def test_legacy_root_trigger_reference_allows_own_source_overwrite(self):
        payload = self.repo.load_json(self.set_path)
        payload["trigger_set_path"] = self.path("a-set")
        self.repo.save_json(self.set_path, payload)
        for state in ("same", "migrated"):
            with self.subTest(state=state):
                self.data[self.service.INTERNAL_LEGACY_TRIGGER_SET] = {
                    "state": state, "path": self.path("a-set"), "keymap_id": "a"}
                self.save_trigger("a-set")

    def test_writing_referenced_link_traverses_its_payload_during_validation(self):
        link_path = self.path("linked-set")
        try:
            os.symlink(self.path("a-set"), link_path)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"symlink unavailable: {error}")
        keymap = self.repo.load_json(self.path("a-map"))
        keymap["trigger_set_path"] = link_path
        self.repo.save_json(self.path("a-map"), keymap)
        self.reload()
        old_target = Path(self.path("a-set")).read_bytes()
        plan = self.plan(self.entry(CHILD_KEYMAP, "a"),
            self.entry(CHILD_TRIGGER_SET, "a", "linked-set"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-new-seq"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "a-seq"))
        self.data = self.save(plan)
        self.assertFalse(os.path.islink(link_path))
        self.assertEqual(Path(self.path("a-set")).read_bytes(), old_target)
        self.assertEqual(self.repo.load_json(self.path("a-seq"))["actions"][0]["value"], "b")
        self.assertEqual(self.service.resolve_config_path(
            self.repo.load_json(link_path)["triggers"][0]["sequence_path"], self.root),
            self.path("a-new-seq"))

    def test_writing_link_keeps_its_referenced_target_chain_protected(self):
        try:
            os.symlink(self.path("a-set"), self.path("linked-set"))
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"symlink unavailable: {error}")
        plan = self.plan(self.entry(CHILD_KEYMAP, "a"),
            self.entry(CHILD_TRIGGER_SET, "a", "linked-set"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1"), "a-new-seq"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("b", "f1"), "a-seq"))
        self.reject(lambda: self.save(plan), "a-seq", "a-set")

    def test_writing_link_target_traverses_payload_before_disk_reference_check(self):
        try:
            os.symlink(self.path("a-set"), self.path("linked-set"))
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"symlink unavailable: {error}")
        keymap = self.repo.load_json(self.path("a-map"))
        keymap["trigger_set_path"] = self.path("linked-set")
        self.repo.save_json(self.path("a-map"), keymap)
        self.reload()
        chains = []

        def collect(*args, **kwargs):
            chain = collect_disk_references(*args, **kwargs)
            chains.append(chain)
            return chain

        with patch("keyseq.application.config_service.disk_reference_check.collect_disk_references",
                   side_effect=collect):
            self.reject(lambda: self.save_trigger("a-set", plan=self.plan(
                self.entry(CHILD_SEQUENCE, "f1", "a-new-seq"))), "a-set", "a-map")
        self.assertEqual(len(chains), 1)
        self.assertTrue(chains[0].root_read)
        self.assertIn(self.service.canonical_path(self.path("a-new-seq"), self.root),
                      chains[0].reached_files)
        self.assertFalse(any(ref.path == self.path("a-seq") for ref in chains[0].references))

    def test_hardlink_alias_overwrite_does_not_change_disk_reference_target(self):
        self.save_trigger("a-new")
        hardlink_path = self.path("hardlinked-set")
        try:
            os.link(self.path("a-set"), hardlink_path)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"hard links unavailable: {error}")
        old_target = Path(self.path("a-set")).read_bytes()
        self.save_trigger("hardlinked-set", "b")
        self.assertEqual(Path(self.path("a-set")).read_bytes(), old_target)
        self.assertFalse(os.path.samefile(self.path("a-set"), hardlink_path))

    def test_automatically_indexed_destination_in_old_reference_is_blocked(self):
        old_path = self.path("sequences/generated_2")
        self.repo.save_json(old_path, {"actions": [{"type": "text", "value": "old"}]})
        payload = self.repo.load_json(self.path("a-set"))
        payload["triggers"][0]["sequence_path"] = old_path
        self.repo.save_json(self.path("a-set"), payload)
        self.reload()
        self.save_row("a-new-seq")
        self.save_row("sequences/generated", "b")
        self.owner("b")["triggers"].append({"key": "f2", "label": "generated", "actions": []})
        plan = self.plan(
            self.entry(CHILD_KEYMAP, "a"),
            self.entry(CHILD_TRIGGER_SET, "a"),
            self.entry(CHILD_SEQUENCE, compose_sequence_key("a", "f1")),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("b", "f2"), ACTION_SAVE),
        )
        self.reject(lambda: self.save(plan), "sequences/generated_2", "a-set")

    def test_rootless_individual_save_uses_only_current_overlap_checks(self):
        self.save_row("a-new-seq")
        chains = []

        def collect(*args, **kwargs):
            chain = collect_disk_references(*args, **kwargs)
            chains.append(chain)
            return chain

        def save_without_root(name):
            return self.service.save_sequence_file(self.path(name), self.row("b"),
                runtime_data=self.data, config_root=self.root,
                parent_ref=self.path("b-set"), keymap_set_path="")

        with patch("keyseq.application.config_service.disk_reference_check.collect_disk_references",
                   side_effect=collect):
            saved = save_without_root("a-seq")
            self.assertEqual(saved["actions"][0]["value"], "b")
            self.reject(lambda: save_without_root("a-map"), "a-map", "main",
                        "destination_overlaps_unsaved_child")
        self.assertEqual(len(chains), 2)
        for chain in chains:
            self.assertFalse(chain.root_read)
            self.assertEqual(chain.references, ())
            self.assertEqual(chain.reached_files, frozenset())
            self.assertEqual(chain.unread_files, frozenset())
