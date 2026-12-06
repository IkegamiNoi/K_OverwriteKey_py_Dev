import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import SavePlanError
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.shared.i18n import fix_language, tr


class IndividualSequenceSaveCrossKindTest(unittest.TestCase):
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
        self.first, self.second = self.data["keymaps"]
        self.trigger = self.first["triggers"][0]

    @staticmethod
    def _keymap(key, trigger):
        return {"id": key, "label": key, "mappings": {}, "triggers": [{
            "key": trigger, "label": trigger, "actions": [{"type": "text", "value": key}],
        }]}

    def _rejected_unchanged(self, target, trigger):
        with open(target, "rb") as stream:
            before = stream.read()
        with self.assertRaises(SavePlanError) as ctx:
            self.service.save_sequence_file(target, trigger, config_root=self.root,
                runtime_data=self.data, keymap_set_path=self.set_path)
        self.assertIn(tr("application.save_plan_execution.destination_overlaps_unsaved_child",
                         path=target), str(ctx.exception))
        with open(target, "rb") as stream:
            self.assertEqual(stream.read(), before)

    def test_rejects_keymap_file_loaded_as_sequence(self):
        target = os.path.join(self.temp.name, "keymap.json")
        self.repo.save_json(target, self._keymap("external", "f9"))
        self.second[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = target
        loaded = self.service.load_sequence_file(target, config_root=self.root)
        loaded["key"] = self.trigger["key"]
        self._rejected_unchanged(target, loaded)

    def test_rejects_trigger_set_file_loaded_as_sequence(self):
        target = os.path.join(self.temp.name, "triggers.json")
        self.repo.save_json(target, {"triggers": [self.trigger]})
        self.second[self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = target
        loaded = self.service.load_sequence_file(target, config_root=self.root)
        loaded["key"] = self.trigger["key"]
        self._rejected_unchanged(target, loaded)

    def test_allows_shared_sequence_source(self):
        own = self.trigger[self.service.INTERNAL_SEQUENCE_SOURCE_PATH]
        self.second["triggers"].append(self.trigger)
        self.service.save_sequence_file(own, self.trigger, config_root=self.root,
            runtime_data=self.data, keymap_set_path=self.set_path)


if __name__ == "__main__":
    unittest.main()
