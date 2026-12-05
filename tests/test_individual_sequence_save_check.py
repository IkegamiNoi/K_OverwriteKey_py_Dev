import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import SavePlanError
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class IndividualSequenceSaveCheckTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = os.path.join(self.temp.name, "config")
        self.set_path = os.path.join(self.temp.name, "sets", "main.json")
        self.repo = JsonRepository()
        self.service = ConfigService(self.repo)
        self.service.save_runtime_data(self.set_path, {"keymaps": [
            self._keymap("one", "f1"), self._keymap("two", "f2"),
        ]}, config_root=self.root, startup_data={}, write_startup_entry=False)
        self.data = self.service.load_runtime_data_from_keymap_set_path(
            self.set_path, config_root=self.root,
        )
        self.startup = self.service._startup_entry_path(self.root)
        self.repo.save_json(self.startup, {"keymap_set_path": self.set_path})
        self.first, self.second = self.data["keymaps"]
        self.trigger = self.first["triggers"][0]

    @staticmethod
    def _keymap(key, trigger):
        return {"id": key, "label": key, "mappings": {}, "triggers": [{
            "key": trigger, "label": trigger, "actions": [{"type": "text", "value": key}],
        }]}

    def _path(self, row, field):
        return self.service.resolve_config_path(row[field], self.root)

    def _save(self, target, *, runtime=True, trigger=None):
        return self.service.save_sequence_file(
            target, trigger or self.trigger, config_root=self.root,
            runtime_data=self.data if runtime else None, keymap_set_path=self.set_path,
        )

    def _assert_rejected_unchanged(self, target, key):
        with open(target, "rb") as stream:
            before = stream.read()
        with self.assertRaises(SavePlanError) as ctx:
            self._save(target)
        self.assertIn(tr("application.save_plan_execution." + key, path=target), str(ctx.exception))
        with open(target, "rb") as stream:
            self.assertEqual(stream.read(), before)

    def test_rejects_keymap_set_and_startup_destinations(self):
        self._assert_rejected_unchanged(self.set_path, "destination_duplicate")
        self._assert_rejected_unchanged(self.startup, "destination_duplicate")

    def test_rejects_other_child_destinations(self):
        targets = (
            self._path(self.second, self.service.INTERNAL_KEYMAP_SOURCE_PATH),
            self._path(self.second, self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH),
            self._path(self.second["triggers"][0], self.service.INTERNAL_SEQUENCE_SOURCE_PATH),
        )
        for target in targets:
            with self.subTest(target=target):
                self._assert_rejected_unchanged(target, "destination_overlaps_unsaved_child")

    def test_allows_own_source_even_when_shared(self):
        own = self._path(self.trigger, self.service.INTERNAL_SEQUENCE_SOURCE_PATH)
        self.second["triggers"].append(self.trigger)
        self._save(own)

    def test_allows_new_path_and_legacy_call_without_runtime(self):
        target = os.path.join(self.temp.name, "new-sequence.json")
        self._save(target)
        legacy_target = self.set_path
        self._save(legacy_target, runtime=False)


if __name__ == "__main__":
    unittest.main()
