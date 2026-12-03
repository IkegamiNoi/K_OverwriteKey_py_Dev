import json
import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service.child_save_location import (
    normalize_child_save_location,
)
from keyseq.application.config_service.split_payloads import build_keymap_set_payload
from keyseq.infrastructure.json_repository import JsonRepository


class ChildSaveLocationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repository = JsonRepository()
        self.service = ConfigService(self.repository)

    def test_normalize_child_save_location(self):
        for value, expected in (("nearby", "nearby"), ("default", "default"), (" nearby ", "nearby")):
            with self.subTest(value=value):
                self.assertEqual(normalize_child_save_location(value), expected)
        for value in ("Nearby", "other", "", None, 1, True, ["nearby"]):
            with self.subTest(value=value):
                self.assertEqual(normalize_child_save_location(value), "")

    def test_read_child_save_location(self):
        path = os.path.join(self.temp.name, "set.json")
        self.repository.save_json(path, {"child_save_location": " nearby "})
        self.assertEqual(self.service.read_child_save_location(path), "nearby")
        self.repository.save_json(path, {"child_save_location": "default"})
        self.assertEqual(self.service.read_child_save_location(path), "default")
        for payload in ({}, {"child_save_location": "bad"}, []):
            self.repository.save_json(path, payload)
            self.assertEqual(self.service.read_child_save_location(path), "")
        with open(path, "w", encoding="utf-8") as file:
            file.write("{")
        self.assertEqual(self.service.read_child_save_location(path), "")
        self.assertEqual(self.service.read_child_save_location(path + ".missing"), "")
        self.assertEqual(self.service.read_child_save_location(""), "")

    def test_build_keymap_set_payload_conditionally_writes_value(self):
        kwargs = {"config_root": self.temp.name, "trigger_set_path": ""}
        payload = build_keymap_set_payload(self.service, {}, {}, **kwargs)
        self.assertNotIn("child_save_location", payload)
        for value in ("nearby", "default"):
            payload = build_keymap_set_payload(
                self.service, {}, {}, child_save_location=value, **kwargs,
            )
            self.assertEqual(payload["child_save_location"], value)
        payload = build_keymap_set_payload(
            self.service, {}, {}, child_save_location="invalid", **kwargs,
        )
        self.assertNotIn("child_save_location", payload)

    def test_save_runtime_data_records_value_only_on_request(self):
        root = os.path.join(self.temp.name, "config")
        set_path = os.path.join(root, "user", "keymap_sets", "default.json")
        runtime = self.service.new_default_data()
        first, _ = self.service.save_runtime_data(
            set_path, runtime, config_root=root, child_save_location="nearby",
        )
        self.assertEqual(self.repository.load_json(set_path)["child_save_location"], "nearby")
        self.assertNotIn("child_save_location", first)
        self.assertEqual(self.service.read_child_save_location(set_path), "nearby")
        self.service.save_runtime_data(set_path, runtime, config_root=root)
        self.assertNotIn("child_save_location", self.repository.load_json(set_path))

    def test_directory_is_unrecorded_without_loading_json(self) -> None:
        file_path = os.path.join(self.temp.name, "set.json")
        self.repository.save_json(file_path, {"child_save_location": "nearby"})
        with patch.object(self.repository, "load_json", wraps=self.repository.load_json) as load_spy:
            self.assertEqual(self.service.read_child_save_location(file_path), "nearby")
            load_spy.assert_called_once_with(file_path)
            load_spy.reset_mock()

            self.assertEqual(self.service.read_child_save_location(self.temp.name), "")

            load_spy.assert_not_called()

    def test_recursive_json_is_unrecorded(self) -> None:
        path = os.path.join(self.temp.name, "set.json")
        self.repository.save_json(path, {"child_save_location": "nearby"})
        with patch.object(self.repository, "load_json", side_effect=RecursionError) as load_spy:
            self.assertEqual(self.service.read_child_save_location(path), "")
        load_spy.assert_called_once_with(path)


if __name__ == "__main__":
    unittest.main()
