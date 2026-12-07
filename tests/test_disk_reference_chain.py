import json
import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service.disk_reference_chain import (
    KIND_KEYMAP_SET, WrittenFile, collect_disk_references, reads_written_payload,
)
from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET
from keyseq.infrastructure.json_repository import JsonRepository


class DiskReferenceChainTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _save(self, root, path, payload):
        resolved = os.path.join(root, path)
        os.makedirs(os.path.dirname(resolved), exist_ok=True)
        with open(resolved, "w", encoding="utf-8") as stream:
            json.dump(payload, stream)
        return resolved

    def _collect(self, root, root_path, payload=None, written=()):
        return collect_disk_references(
            self.service, root_path=root_path, root_payload=payload,
            written=written, config_root=root,
        )

    def test_walks_keymap_trigger_and_sequence_references(self):
        with tempfile.TemporaryDirectory() as root:
            root_rel = "sets/main.json"
            self._save(root, root_rel, {"keymaps": ["maps/a.json", {"path": "maps/b.json"}],
                                       "active_keymap_path": "maps/a.json", "trigger_set_path": "triggers/old.json",
                                       "hotkey_presets_path": "presets/p.json", "external_keyboard_layouts": ["layout.json"]})
            self._save(root, "maps/a.json", {"mappings": {}, "trigger_set_path": "triggers/a.json"})
            self._save(root, "maps/b.json", {"mappings": {}, "trigger_set_path": "triggers/b.json"})
            self._save(root, "triggers/a.json", {"triggers": [{"sequence_path": "seq/a.json"}]})
            self._save(root, "triggers/b.json", {"triggers": [{"sequence_path": "seq/b.json"}]})
            result = self._collect(root, root_rel)
            kinds = {item.kind for item in result.references}
            self.assertEqual(kinds, {CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE})
            refs = {(os.path.relpath(item.path, root), item.kind, os.path.relpath(item.parent_path, root))
                    for item in result.references}
            # keymaps[] と active_keymap_path が同じ a.json を指すので 1 件にまとまる。old.json は無いので辿らない
            self.assertEqual(refs, {
                ("maps/a.json", CHILD_KEYMAP, root_rel), ("maps/b.json", CHILD_KEYMAP, root_rel),
                ("triggers/old.json", CHILD_TRIGGER_SET, root_rel),
                ("triggers/a.json", CHILD_TRIGGER_SET, "maps/a.json"),
                ("triggers/b.json", CHILD_TRIGGER_SET, "maps/b.json"),
                ("seq/a.json", CHILD_SEQUENCE, "triggers/a.json"),
                ("seq/b.json", CHILD_SEQUENCE, "triggers/b.json"),
            })
            self.assertEqual(len(result.references), 7)
            self.assertTrue(result.root_read)

    def test_written_keymap_payload_replaces_disk_references_but_walks_children(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "set.json", {"keymaps": ["a.json"]})
            self._save(root, "a.json", {"mappings": {}, "trigger_set_path": "stale.json"})
            self._save(root, "t.json", {"triggers": [{"sequence_path": "s.json"}]})
            written = WrittenFile(os.path.join(root, "a.json"), CHILD_KEYMAP,
                                  {"mappings": {}, "trigger_set_path": "t.json"})
            result = self._collect(root, "set.json", written=[written])
            paths = [os.path.basename(item.path) for item in result.references]
            self.assertNotIn("stale.json", paths)
            self.assertNotIn("t.json", paths)
            self.assertIn("s.json", paths)

    def test_root_payload_walks_new_root_without_reading_old_root(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "old.json", {"keymaps": ["wrong.json"]})
            self._save(root, "child.json", {"mappings": {}, "trigger_set_path": "t.json"})
            result = self._collect(root, "new.json", {"keymaps": ["child.json"]})
            self.assertTrue(result.root_read)
            self.assertEqual([os.path.basename(r.path) for r in result.references], ["t.json"])

    def test_empty_or_missing_root_returns_unread(self):
        with tempfile.TemporaryDirectory() as root:
            for path in ("", "missing.json"):
                result = self._collect(root, path)
                self.assertEqual(result.references, ())
                self.assertFalse(result.root_read)

    def test_missing_broken_and_non_object_child_references_remain(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "set.json", {"keymaps": ["missing.json", "bad.json", "scalar.json"]})
            self._save(root, "bad.json", {"broken": True})
            with open(os.path.join(root, "bad.json"), "w", encoding="utf-8") as stream:
                stream.write("{")
            self._save(root, "scalar.json", [])
            result = self._collect(root, "set.json")
            self.assertEqual(len(result.references), 3)
            self.assertFalse(any(os.path.basename(path) in {"missing.json", "bad.json", "scalar.json"}
                                 for path in result.read_files))

    def test_deduplicates_path_kind_and_reads_same_path_by_each_kind(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "set.json", {"keymaps": ["shared.json"], "trigger_set_path": "shared.json"})
            self._save(root, "shared.json", {"mappings": {}, "trigger_set_path": "next.json",
                                               "triggers": [{"sequence_path": "seq.json"}]})
            result = self._collect(root, "set.json")
            self.assertEqual(sum(r.path.endswith("shared.json") for r in result.references), 2)
            found = {(os.path.basename(r.path), r.kind) for r in result.references}
            self.assertIn(("next.json", CHILD_TRIGGER_SET), found)  # キーマップとして読んだ shared.json から
            self.assertIn(("seq.json", CHILD_SEQUENCE), found)  # トリガーセットとして読んだ shared.json から

    def test_written_file_of_other_kind_is_not_followed(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "set.json", {"trigger_set_path": "shared.json"})
            self._save(root, "shared.json", {"triggers": [{"sequence_path": "disk.json"}]})
            written = WrittenFile(os.path.join(root, "shared.json"), CHILD_KEYMAP, {"trigger_set_path": "x"})
            result = self._collect(root, "set.json", written=[written])
            self.assertEqual(len(result.references), 1)
            self.assertNotIn("disk.json", [os.path.basename(r.path) for r in result.references])

    def test_reads_written_payload_path_cases(self):
        with tempfile.TemporaryDirectory() as root:
            q = self._save(root, "q.json", {})
            self.assertTrue(reads_written_payload(q, q))
            alias = os.path.join(root, "alias.json")
            try:
                os.symlink(q, alias)
                self.assertTrue(reads_written_payload(alias, q))
                target_link = os.path.join(root, "q_link.json")
                os.symlink(os.path.join(root, "target.json"), target_link)
                self.assertFalse(reads_written_payload(os.path.join(root, "target.json"), target_link))
                loop1, loop2 = os.path.join(root, "loop1"), os.path.join(root, "loop2")
                os.symlink(loop2, loop1)
                os.symlink(loop1, loop2)
                self.assertFalse(reads_written_payload(loop1, q))
                linked_dir = os.path.join(root, "dir_link")
                os.symlink(root, linked_dir)
                self.assertTrue(reads_written_payload(os.path.join(linked_dir, "q.json"), q))
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symlink unavailable: {exc}")

    def test_read_files_includes_root_and_payload_read_child(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "disk-set.json", {"keymaps": ["map.json"]})
            payload = {"mappings": {}, "trigger_set_path": "t.json"}
            written = WrittenFile(os.path.join(root, "map.json"), CHILD_KEYMAP, payload)
            result = self._collect(root, "disk-set.json", written=[written])
            expected = {
                self.service.canonical_path(os.path.join(root, "disk-set.json"), root),
                self.service.canonical_path(os.path.join(root, "map.json"), root),
            }
            self.assertTrue(expected.issubset(result.read_files))

    def test_read_files_includes_readable_root_payload(self):
        with tempfile.TemporaryDirectory() as root:
            root_path = os.path.join(root, "new-set.json")
            result = self._collect(root, "new-set.json", {"keymaps": []})
            self.assertIn(self.service.canonical_path(root_path, root), result.read_files)

    def test_reached_files_includes_unread_references_but_not_unreferenced_files(self):
        with tempfile.TemporaryDirectory() as root:
            self._save(root, "set.json", {"keymaps": ["map.json", "missing.json"]})
            self._save(root, "map.json", {
                "mappings": {},
                "trigger_set_path": "triggers.json",
            })
            self._save(root, "triggers.json", {
                "triggers": [{"sequence_path": "sequence.json"}],
            })
            self._save(root, "unreferenced.json", {})

            result = self._collect(root, "set.json")
            reached = result.reached_files
            expected_reached = {
                self.service.canonical_path(os.path.join(root, path), root)
                for path in (
                    "set.json", "map.json", "missing.json",
                    "triggers.json", "sequence.json",
                )
            }
            self.assertTrue(expected_reached.issubset(reached))
            self.assertNotIn(
                self.service.canonical_path(
                    os.path.join(root, "unreferenced.json"), root,
                ),
                reached,
            )

    def test_reached_files_includes_written_payload_children_and_unread_root(self):
        with tempfile.TemporaryDirectory() as root:
            written_path = os.path.join(root, "map.json")
            written = WrittenFile(written_path, CHILD_KEYMAP, {"trigger_set_path": "missing.json"})
            result = self._collect(root, "set.json", {"keymaps": ["map.json"]}, [written])
            self.assertEqual(result.reached_files, frozenset(
                self.service.canonical_path(os.path.join(root, path), root)
                for path in ("set.json", "map.json", "missing.json")
            ))
            unread = self._collect(root, "absent-set.json")
            self.assertFalse(unread.root_read)
            self.assertEqual(unread.reached_files, frozenset({
                self.service.canonical_path(os.path.join(root, "absent-set.json"), root),
            }))

    def test_directory_references_and_root_are_unread_without_opening_them(self):
        with tempfile.TemporaryDirectory() as root:
            directory = os.path.join(root, "directory.json")
            os.mkdir(directory)
            self._assert_non_file_is_not_opened(root, directory)

    def test_fifo_references_and_root_are_unread_without_opening_them(self):
        with tempfile.TemporaryDirectory() as root:
            fifo = os.path.join(root, "pipe.json")
            if not hasattr(os, "mkfifo"):
                self.skipTest("named pipes unavailable")
            try:
                os.mkfifo(fifo)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"named pipes unavailable: {error}")
            self._assert_non_file_is_not_opened(root, fifo)

    def _assert_non_file_is_not_opened(self, root, non_file):
        root_file = self._save(root, "main.json", {"keymaps": [non_file]})
        load_json = self.service.repository.load_json

        def load_regular_file(path):
            if self.service.canonical_path(path, root) == self.service.canonical_path(non_file, root):
                self.fail("non-regular file must not be opened")
            return load_json(path)

        with patch.object(self.service.repository, "load_json", side_effect=load_regular_file) as load:
            result = self._collect(root, root_file)
            load.assert_called_once_with(root_file)
            self.assertTrue(result.root_read)
            self.assertEqual([(ref.path, ref.kind, ref.parent_path) for ref in result.references],
                             [(non_file, CHILD_KEYMAP, root_file)])
            self.assertEqual(result.unread_files, frozenset({
                self.service.canonical_path(non_file, root),
            }))
            load.reset_mock()
            unread_root = self._collect(root, non_file)
            load.assert_not_called()
            self.assertFalse(unread_root.root_read)
            self.assertEqual(unread_root.unread_files, result.unread_files)


if __name__ == "__main__":
    unittest.main()
