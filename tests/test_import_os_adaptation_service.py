import os
import tempfile
import unittest

from keyseq.application.config_service import ConfigService, split_payloads
from keyseq.application.config_service.environment_settings import ENVIRONMENT_SETTING_KEYS
from keyseq.domain.os_adaptation import AdaptationDecision, adapt_runtime
from keyseq.infrastructure.json_repository import JsonRepository


class ImportOsAdaptationServiceTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_export_source_os_and_runtime_are_independent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "export.json")
            for value, expected in (("windows", "windows"), ("macos", "macos"), ("", None), ("linux", None)):
                data = {"source_os": "stale"}
                result = self.service.export_runtime_data(path, data, source_os=value)
                payload = self.service.repository.load_json(path)
                self.assertEqual(payload.get("source_os"), expected)
                # The returned runtime keeps the input value; only the written payload changes.
                self.assertEqual(result.get("source_os"), "stale")
                self.assertEqual(data, {"source_os": "stale"})

    def test_load_candidate_removes_source_os_and_decides(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "import.json")
            self.service.repository.save_json(path, {"source_os": " WINDOWS ", "triggers": []})
            candidate = self.service.load_import_candidate(path, "macos")
            self.assertNotIn("source_os", candidate.data)
            self.assertEqual(candidate.decision, AdaptationDecision("windows", "all", False))
            self.service.repository.save_json(path, {"triggers": [{"key": "ctrl"}]})
            candidate = self.service.load_import_candidate(path, "macos")
            self.assertNotIn("source_os", candidate.data)
            self.assertIsNone(candidate.decision)

    def test_adapt_import_data_matches_domain_without_mutating_input(self):
        data = {"keymaps": []}
        original = {"keymaps": []}
        decision = AdaptationDecision("windows", "all", False)
        expected = adapt_runtime(data, decision, "macos")
        actual = self.service.adapt_import_data(data, decision, "macos")
        self.assertEqual(actual, expected)
        self.assertEqual(data, original)

    def test_split_keymap_set_payload_omits_source_os(self):
        runtime = {"source_os": "windows", "keymaps": []}
        payload = split_payloads.build_keymap_set_payload(
            self.service,
            runtime,
            {},
            config_root="",
            trigger_set_path="",
        )
        self.assertNotIn("source_os", payload)

    def test_missing_source_os_infers_foreign_only_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "import.json")
            self.service.repository.save_json(path, {
                "keymaps": [{"id": "main", "triggers": [{"key": "left windows", "actions": []}]}],
            })
            candidate = self.service.load_import_candidate(path, "macos")
            self.assertEqual(candidate.decision, AdaptationDecision("windows", "foreign_only", True))

    def test_candidate_matches_normalized_load_without_source_os(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "legacy.json")
            self.service.repository.save_json(path, {
                "source_os": "windows",
                "trigger_key": " F8 ",
                "actions": [],
            })
            expected = self.service.load(path)
            expected.pop("source_os", None)
            for key in ENVIRONMENT_SETTING_KEYS:
                expected.pop(key, None)
            candidate = self.service.load_import_candidate(path, "macos")
            self.assertEqual(candidate.data, expected)

    def test_adapt_import_data_converts_keys_without_mutating_input(self):
        data = {
            "keymaps": [{
                "id": "main",
                "triggers": [{
                    "key": "left windows",
                    "actions": [{"type": "hotkey", "value": "ctrl+c"}],
                }],
            }],
        }
        original = {
            "keymaps": [{
                "id": "main",
                "triggers": [{
                    "key": "left windows",
                    "actions": [{"type": "hotkey", "value": "ctrl+c"}],
                }],
            }],
        }
        decision = AdaptationDecision("windows", "all", False)
        adapted, report = self.service.adapt_import_data(data, decision, "macos")
        trigger = adapted["keymaps"][0]["triggers"][0]
        self.assertEqual(trigger["key"], "left command")
        self.assertEqual(trigger["actions"][0]["value"], "command+c")
        self.assertGreater(report.converted_keys, 0)
        self.assertEqual(data, original)
