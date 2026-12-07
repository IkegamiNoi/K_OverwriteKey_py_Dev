"""Runtime-only records for paths whose parent links were removed."""
import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service.disk_reference_chain import (
    DiskReference,
    DiskReferenceChain,
    collect_disk_references,
)
from keyseq.application.config_service import vacated_paths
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


class VacatedPathsTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _record(self, root, path, kind, parent):
        return {
            "path": os.path.join(root, path),
            "kind": kind,
            "parent_path": os.path.join(root, parent),
        }

    def _canonical(self, root, path):
        return self.service.canonical_path(os.path.join(root, path), root)

    def test_record_leave_deduplicates_canonical_triples_and_skips_empty_path(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = {}
            vacated_paths.record_leave(
                self.service, runtime, path="old/../old/child.json",
                kind=CHILD_KEYMAP,
                parent_paths=("set.json", "folder/../set.json", ""),
                config_root=root,
            )
            first = vacated_paths.vacated_entries(self.service, runtime)
            self.assertEqual(len(first), 1)
            self.assertEqual(first[0].path, os.path.join(root, "old/child.json"))
            self.assertEqual(first[0].parent_path, os.path.join(root, "set.json"))

            vacated_paths.record_leave(
                self.service, runtime, path="old/child.json", kind=CHILD_KEYMAP,
                parent_paths=(os.path.join(root, "set.json"),), config_root=root,
            )
            before_empty = list(runtime[self.service.INTERNAL_VACATED_PATHS])
            vacated_paths.record_leave(
                self.service, runtime, path="", kind=CHILD_KEYMAP,
                parent_paths=("another.json",), config_root=root,
            )
            self.assertEqual(runtime[self.service.INTERNAL_VACATED_PATHS], before_empty)
            self.assertEqual(len(vacated_paths.vacated_entries(self.service, runtime)), 1)

    def test_vacated_entries_skips_malformed_records_and_empty_parent_candidates(self):
        runtime = {self.service.INTERNAL_VACATED_PATHS: [
            {"path": "old.json", "kind": CHILD_KEYMAP, "parent_path": ""},
            {"path": 12, "kind": CHILD_KEYMAP, "parent_path": "set.json"},
            {"path": "old.json", "kind": "unknown", "parent_path": "set.json"},
            None,
        ]}

        self.assertEqual(vacated_paths.vacated_entries(self.service, runtime), ())
        self.assertEqual(vacated_paths.keymap_parents(""), ())
        self.assertEqual(vacated_paths.trigger_set_parents(
            self.service, {}, holder_keymaps=[], keymap_set_path="", config_root="",
        ), ())
        self.assertEqual(vacated_paths.sequence_parents(
            self.service, {}, trigger_set_source="",
        ), ())

    def test_parent_candidates_include_live_and_vacated_parent_paths(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = {self.service.INTERNAL_VACATED_PATHS: [
                self._record(root, "old-map.json", CHILD_KEYMAP, "old-set.json"),
                self._record(root, "old-triggers.json", CHILD_TRIGGER_SET, "old-map.json"),
                self._record(root, "unrelated.json", CHILD_SEQUENCE, "old-triggers.json"),
            ]}
            holder = [{self.service.INTERNAL_KEYMAP_SOURCE_PATH: "maps/live.json"}]

            keymap_parents = vacated_paths.keymap_parents("sets/live.json")
            trigger_parents = vacated_paths.trigger_set_parents(
                self.service, runtime, holder_keymaps=holder,
                keymap_set_path="sets/live.json", config_root=root,
            )
            sequence_parents = vacated_paths.sequence_parents(
                self.service, runtime, trigger_set_source="triggers/live.json",
            )

            self.assertEqual(keymap_parents, ("sets/live.json",))
            self.assertEqual(
                set(trigger_parents),
                {
                    os.path.join(root, "maps/live.json"),
                    os.path.join(root, "old-map.json"),
                    os.path.join(root, "sets/live.json"),
                },
            )
            self.assertEqual(
                set(sequence_parents),
                {"triggers/live.json", os.path.join(root, "old-triggers.json")},
            )

    def test_rows_leaving_tracks_deleted_source_but_keeps_shared_source(self):
        with tempfile.TemporaryDirectory() as root:
            source_key = self.service.INTERNAL_SEQUENCE_SOURCE_PATH
            before = [
                {"key": "f1", source_key: "sequences/deleted.json", "label": "before"},
                {"key": "f2", source_key: "sequences/shared.json", "label": "before"},
                {"key": "f3", "label": "new row without source"},
            ]
            after = [
                {"key": "f2", source_key: "sequences/shared.json", "label": "edited"},
                {"key": "f3", "label": "new row without source"},
            ]

            leaving = vacated_paths.rows_leaving(self.service, before, after, root)

            self.assertEqual(leaving, [before[0]])

    def test_rows_leaving_keeps_shared_source_when_one_duplicate_row_remains(self):
        with tempfile.TemporaryDirectory() as root:
            source_key = self.service.INTERNAL_SEQUENCE_SOURCE_PATH
            before = [
                {"key": "f1", source_key: "sequences/shared.json"},
                {"key": "f2", source_key: "sequences/shared.json"},
            ]
            after = [{"key": "f2", source_key: "sequences/shared.json"}]

            self.assertEqual(vacated_paths.rows_leaving(self.service, before, after, root), [])

    def test_prune_removes_proven_stale_or_unreached_records(self):
        with tempfile.TemporaryDirectory() as root:
            root_file = self._canonical(root, "set.json")
            read_parent = self._canonical(root, "maps/read.json")
            not_reached_parent = self._canonical(root, "maps/not-reached.json")
            stale_child = self._canonical(root, "maps/old-child.json")
            still_referenced_child = self._canonical(root, "maps/live-child.json")
            runtime = {self.service.INTERNAL_VACATED_PATHS: [
                {"path": stale_child, "kind": CHILD_KEYMAP, "parent_path": read_parent},
                {"path": still_referenced_child, "kind": CHILD_KEYMAP, "parent_path": read_parent},
                {"path": stale_child, "kind": CHILD_KEYMAP, "parent_path": not_reached_parent},
            ]}
            chain = DiskReferenceChain(
                references=(DiskReference(still_referenced_child, CHILD_KEYMAP, read_parent),),
                read_files=frozenset({root_file, read_parent}),
                reached_files=frozenset({root_file, read_parent}),
                root_read=True,
            )

            vacated_paths.prune(self.service, runtime, chain, root)

            remaining = vacated_paths.vacated_entries(self.service, runtime)
            self.assertEqual(
                {(entry.path, entry.parent_path) for entry in remaining},
                {(still_referenced_child, read_parent)},
            )

    def test_prune_keeps_uncertain_paths_and_does_nothing_without_root(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._canonical(root, "old.json")
            parent = self._canonical(root, "unread-parent.json")
            far_parent = self._canonical(root, "behind-unread-map.json")
            broken_map = self._canonical(root, "broken-map.json")
            raw = [
                {"path": path, "kind": CHILD_SEQUENCE, "parent_path": parent},
                {"path": path, "kind": CHILD_SEQUENCE, "parent_path": far_parent},
            ]
            runtime = {self.service.INTERNAL_VACATED_PATHS: list(raw)}
            unread_parent_chain = DiskReferenceChain(
                references=(
                    DiskReference(parent, CHILD_TRIGGER_SET,
                                  self._canonical(root, "set.json")),
                    DiskReference(broken_map, CHILD_KEYMAP,
                                  self._canonical(root, "set.json")),
                ),
                read_files=frozenset({self._canonical(root, "set.json")}),
                reached_files=frozenset({
                    self._canonical(root, "set.json"), parent, broken_map,
                }),
                unread_files=frozenset({parent, broken_map}),
                root_read=True,
            )
            vacated_paths.prune(self.service, runtime, unread_parent_chain, root)
            self.assertEqual(runtime[self.service.INTERNAL_VACATED_PATHS], raw)

            no_root = DiskReferenceChain(
                references=(), read_files=frozenset(), root_read=False,
                reached_files=frozenset(),
            )
            vacated_paths.prune(self.service, runtime, no_root, root)
            self.assertEqual(runtime[self.service.INTERNAL_VACATED_PATHS], raw)

    def test_apply_saved_child_paths_records_only_paths_that_changed(self):
        with tempfile.TemporaryDirectory() as root:
            source_key = self.service.INTERNAL_SEQUENCE_SOURCE_PATH
            runtime = {
                "keymaps": [{
                    "id": "km1",
                    self.service.INTERNAL_KEYMAP_SOURCE_PATH: "maps/old.json",
                    self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH: "triggers/current.json",
                    "triggers": [
                        {"key": "f1", source_key: "sequences/old.json"},
                        {"key": "f2", source_key: "sequences/unchanged.json"},
                    ],
                }],
            }
            payloads = {
                "keymaps": [{"id": "km1", "path": "maps/new.json", "skip": False}],
                "trigger_sets": [{
                    "key": "km1", "path": "triggers/current.json", "skip": False,
                    "payload": {},
                }],
                "sequences": [
                    {"key": compose_sequence_key("km1", "f1"),
                     "path": "sequences/new.json", "skip": False, "payload": {}},
                    {"key": compose_sequence_key("km1", "f2"),
                     "path": "sequences/unchanged.json", "skip": False, "payload": {}},
                ],
            }

            from keyseq.application.config_service.save_plan_execution import apply_saved_child_paths
            apply_saved_child_paths(
                self.service, runtime, payloads, root,
                keymap_set_path=os.path.join(root, "sets/main.json"),
            )

            records = {(entry.path, entry.kind) for entry in
                       vacated_paths.vacated_entries(self.service, runtime)}
            self.assertEqual(records, {
                (os.path.join(root, "maps/old.json"), CHILD_KEYMAP),
                (os.path.join(root, "sequences/old.json"), CHILD_SEQUENCE),
            })

    def test_apply_saved_child_paths_records_changed_trigger_set_but_skips_unchanged_one(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = {"keymaps": [
                {
                    "id": "km1",
                    self.service.INTERNAL_KEYMAP_SOURCE_PATH: "maps/one.json",
                    self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH: "triggers/old-one.json",
                    "triggers": [],
                },
                {
                    "id": "km2",
                    self.service.INTERNAL_KEYMAP_SOURCE_PATH: "maps/two.json",
                    self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH: "triggers/old-two.json",
                    "triggers": [],
                },
            ]}
            payloads = {
                "keymaps": [],
                "trigger_sets": [
                    {"key": "km1", "path": "triggers/new-one.json", "skip": False,
                     "payload": {}},
                    {"key": "km2", "path": "triggers/old-two.json", "skip": True,
                     "payload": {}},
                ],
                "sequences": [],
            }

            from keyseq.application.config_service.save_plan_execution import apply_saved_child_paths
            apply_saved_child_paths(
                self.service, runtime, payloads, root,
                keymap_set_path=os.path.join(root, "sets/main.json"),
            )

            records = {(entry.path, entry.kind) for entry in
                       vacated_paths.vacated_entries(self.service, runtime)}
            self.assertEqual(records, {
                (os.path.join(root, "triggers/old-one.json"), CHILD_TRIGGER_SET),
            })

    def test_vacated_paths_are_runtime_only_and_reopen_starts_empty(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = os.path.join(root, "sets/main.json")
            runtime = {
                "keymaps": [{"id": "km1", "label": "Main", "mappings": {},
                             "triggers": [{"key": "f1", "actions": []}],
                             self.service.INTERNAL_KEYMAP_SOURCE_PATH: "maps/old.json"}],
                "active_keymap_id": "km1",
                self.service.INTERNAL_VACATED_PATHS: [
                    self._record(root, "older.json", CHILD_KEYMAP, "sets/main.json"),
                ],
            }
            plan = SavePlan(entries=(ChildSaveEntry(
                CHILD_KEYMAP, "km1", ACTION_SAVE_AS,
                os.path.join(root, "maps/new.json"),
            ),))

            saved, _ = self.service.save_runtime_data(
                set_path, runtime, config_root=root, save_plan=plan,
                migration_source_keymap_set_path=os.path.join(root, "sets/old.json"),
                write_startup_entry=False,
            )

            saved_records = {(item.path, item.kind, item.parent_path) for item in
                             vacated_paths.vacated_entries(self.service, saved)}
            self.assertEqual(saved_records, set())
            input_records = vacated_paths.vacated_entries(self.service, runtime)
            self.assertEqual(len(input_records), 1)
            self.assertEqual(input_records[0].path, os.path.join(root, "older.json"))
            stored = self.service.repository.load_json(set_path)
            self.assertNotIn(self.service.INTERNAL_VACATED_PATHS, stored)
            reopened = self.service.load_runtime_data_from_keymap_set_path(
                set_path, config_root=root,
            )
            self.assertEqual(vacated_paths.vacated_entries(self.service, reopened), ())

    def test_sanitize_runtime_for_storage_removes_vacated_paths(self):
        runtime = {self.service.INTERNAL_VACATED_PATHS: [
            {"path": "old.json", "kind": CHILD_KEYMAP, "parent_path": "set.json"},
        ]}

        sanitized = self.service._sanitize_runtime_for_storage(runtime)

        self.assertNotIn(self.service.INTERNAL_VACATED_PATHS, sanitized)
        self.assertIn(self.service.INTERNAL_VACATED_PATHS, runtime)

    def test_full_save_prunes_old_parent_before_reloading_its_sequence(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.service
            path = lambda name: os.path.join(root, name + ".json")
            service.repository.save_json(path("main"), {"keymaps": [{"path": path("a-map")}]})
            service.repository.save_json(path("a-map"), {
                "id": "a", "mappings": {}, "trigger_set_path": path("a-set"),
            })
            service.repository.save_json(path("a-set"), {"triggers": [
                {"key": "f1", "sequence_path": path("a-seq")},
            ]})
            service.repository.save_json(path("a-seq"), {"actions": []})
            runtime = service.load_runtime_data_from_keymap_set_path(path("main"), config_root=root)
            owner = runtime["keymaps"][0]
            rows, _ = service.save_trigger_set_file(
                path("a-new"), runtime, config_root=root, keymap_set_path=path("main"),
                parent_ref=path("a-map"),
            )
            owner["triggers"] = rows
            owner[service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = path("a-new")
            rows[0].update(service.save_sequence_file(
                path("a-new-seq"), rows[0], config_root=root, runtime_data=runtime,
                parent_ref=path("a-new"), keymap_set_path=path("main"),
            ))
            old_reference = vacated_paths.VacatedPath(path("a-seq"), CHILD_SEQUENCE, path("a-set"))
            self.assertIn(old_reference, vacated_paths.vacated_entries(service, runtime))

            runtime, _ = service.save_runtime_data(
                path("main"), runtime, config_root=root,
                migration_source_keymap_set_path=path("main"), write_startup_entry=False,
            )
            self.assertNotIn(old_reference, vacated_paths.vacated_entries(service, runtime))
            owner = runtime["keymaps"][0]
            loaded_rows = service.load_trigger_set_file(path("a-set"), config_root=root)
            service.record_vacated_trigger_set_replacement(
                runtime, previous_path=owner[service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
                new_path=path("a-set"), keymap_set_path=path("main"), config_root=root,
            )
            owner["triggers"] = loaded_rows
            owner[service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = path("a-set")
            saved, _ = service.save_runtime_data(
                path("main"), runtime, config_root=root,
                migration_source_keymap_set_path=path("main"), write_startup_entry=False,
                save_plan=SavePlan(entries=(ChildSaveEntry(CHILD_TRIGGER_SET, "a", ACTION_SKIP),),
                                   allow_deferred_index=True),
            )
            self.assertEqual(service.canonical_path(
                saved["keymaps"][0]["triggers"][0][service.INTERNAL_SEQUENCE_SOURCE_PATH], root,
            ), service.canonical_path(path("a-seq"), root))

    def test_unread_keymap_keeps_records_beyond_it_even_when_also_a_sequence(self):
        with tempfile.TemporaryDirectory() as root:
            for also_sequence in (False, True):
                with self.subTest(also_sequence=also_sequence):
                    service = self.service
                    main = os.path.join(root, "main.json")
                    broken = os.path.join(root, "broken-map.json")
                    trigger_set = os.path.join(root, "readable-set.json")
                    service.repository.save_json(main, {
                        "keymaps": [broken], "trigger_set_path": trigger_set,
                    })
                    service.repository.save_json(broken, ["not a dictionary"])
                    service.repository.save_json(trigger_set, {"triggers": [
                        {"sequence_path": broken},
                    ] if also_sequence else []})
                    record = self._record(root, "old-seq.json", CHILD_SEQUENCE, "unseen-set.json")
                    runtime = {service.INTERNAL_VACATED_PATHS: [record]}
                    chain = collect_disk_references(
                        service, root_path=main, root_payload=None, written=(), config_root=root,
                    )
                    self.assertTrue(chain.root_read)
                    self.assertIn(service.canonical_path(broken, root), chain.unread_files)
                    self.assertEqual(any(ref.kind == CHILD_SEQUENCE for ref in chain.references),
                                     also_sequence)
                    vacated_paths.prune(service, runtime, chain, root)
                    self.assertEqual(runtime[service.INTERNAL_VACATED_PATHS], [record])


if __name__ == "__main__":
    unittest.main()
