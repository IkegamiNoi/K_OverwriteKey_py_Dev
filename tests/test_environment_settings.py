import os
import tempfile
import unittest
from unittest.mock import patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service import import_adaptation
from keyseq.domain.config import DEFAULT_KEYBOARD_LAYOUT_ID
from keyseq.infrastructure.json_repository import JsonRepository


ENVIRONMENT_SETTING_KEYS = (
    "keyboard_layout",
    "external_keyboard_layouts",
    "keyboard_show_physical_key_labels",
    "debug_jis_special_key_events",
    "select_before_run",
)


class EnvironmentSettingsTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_normalize_environment_settings_uses_each_value_rule(self):
        with tempfile.TemporaryDirectory() as root:
            values = {
                "keyboard_layout": "  custom_layout  ",
                "external_keyboard_layouts": [
                    "  user/keylayouts/first.json  ",
                    {"path": " user/keylayouts/second.json "},
                    {"path": os.path.join(root, "external", "absolute.json")},
                    None,
                    3,
                    {"path": "  "},
                    {"path": 17},
                    {"other": "ignored.json"},
                ],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": False,
                "select_before_run": True,
            }

            actual = self.service.normalize_environment_settings(values, config_root=root)

        self.assertEqual(
            actual,
            {
                "keyboard_layout": "custom_layout",
                "external_keyboard_layouts": [
                    {"path": "user/keylayouts/first.json"},
                    {"path": "user/keylayouts/second.json"},
                    {"path": "external/absolute.json"},
                ],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": False,
                "select_before_run": True,
            },
        )
        self.assertEqual(set(actual), set(ENVIRONMENT_SETTING_KEYS))

    def test_normalize_environment_settings_defaults_invalid_and_missing_values(self):
        with tempfile.TemporaryDirectory() as root:
            invalid_values = (
                {"keyboard_layout": ""},
                {"keyboard_layout": "   "},
                {"keyboard_layout": 1},
                {"external_keyboard_layouts": "user/keylayouts/a.json"},
                {"external_keyboard_layouts": {"path": "user/keylayouts/a.json"}},
                {"external_keyboard_layouts": 7},
                {"keyboard_show_physical_key_labels": 1},
                {"keyboard_show_physical_key_labels": ""},
                {"debug_jis_special_key_events": "true"},
                {"select_before_run": None},
            )
            expected_defaults = {
                "keyboard_layout": DEFAULT_KEYBOARD_LAYOUT_ID,
                "external_keyboard_layouts": [],
                "keyboard_show_physical_key_labels": False,
                "debug_jis_special_key_events": False,
                "select_before_run": False,
            }
            for startup_settings in (*invalid_values, {}, None, [], "not a mapping"):
                with self.subTest(startup_settings=startup_settings):
                    actual = self.service.normalize_environment_settings(
                        startup_settings, config_root=root,
                    )
                    self.assertEqual(actual, expected_defaults)

            valid_settings = {
                "keyboard_layout": "custom",
                "external_keyboard_layouts": ["user/keylayouts/valid.json"],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            }
            for key, bad_value, expected_value in (
                ("keyboard_layout", "  ", DEFAULT_KEYBOARD_LAYOUT_ID),
                ("external_keyboard_layouts", {"path": "bad.json"}, []),
                ("keyboard_show_physical_key_labels", 1, False),
                ("debug_jis_special_key_events", "true", False),
                ("select_before_run", 0, False),
            ):
                with self.subTest(invalid_key=key):
                    startup_settings = {**valid_settings, key: bad_value}
                    actual = self.service.normalize_environment_settings(
                        startup_settings, config_root=root,
                    )
                    expected = {**valid_settings, key: expected_value}
                    expected["external_keyboard_layouts"] = (
                        [] if key == "external_keyboard_layouts"
                        else [{"path": "user/keylayouts/valid.json"}]
                    )
                    self.assertEqual(actual, expected)

    def test_boolean_settings_accept_only_bool_values(self):
        boolean_keys = ENVIRONMENT_SETTING_KEYS[2:]
        with tempfile.TemporaryDirectory() as root:
            for key in boolean_keys:
                for raw_value in (True, False, 1, 0, "true", "false", "", None):
                    with self.subTest(key=key, raw_value=raw_value):
                        actual = self.service.normalize_environment_settings(
                            {key: raw_value}, config_root=root,
                        )
                        self.assertIs(actual[key], raw_value if isinstance(raw_value, bool) else False)

    def test_apply_environment_settings_overwrites_only_five_keys_and_returns_same_runtime(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = {
                "keyboard_layout": "old",
                "external_keyboard_layouts": [{"path": "old.json"}],
                "keyboard_show_physical_key_labels": False,
                "debug_jis_special_key_events": False,
                "select_before_run": False,
                "other_setting": {"preserved": True},
            }
            startup_settings = {
                "keyboard_layout": "  new  ",
                "external_keyboard_layouts": ["user/keylayouts/new.json"],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            }

            actual = self.service.apply_environment_settings(
                runtime, startup_settings, config_root=root,
            )

        self.assertIs(actual, runtime)
        self.assertEqual(
            {key: actual[key] for key in ENVIRONMENT_SETTING_KEYS},
            {
                "keyboard_layout": "new",
                "external_keyboard_layouts": [{"path": "user/keylayouts/new.json"}],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            },
        )
        self.assertEqual(actual["other_setting"], {"preserved": True})
        self.assertEqual(set(actual), {*ENVIRONMENT_SETTING_KEYS, "other_setting"})

    def test_save_export_and_legacy_copy_omit_environment_keys_and_preserve_sequence_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            legacy_path = os.path.join(tmp, "legacy.json")
            export_path = os.path.join(tmp, "export.json")
            runtime = self.service.new_default_data()
            environment_values = {
                "keyboard_layout": "custom_layout",
                "external_keyboard_layouts": [{"path": "user/keylayouts/custom.json"}],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            }
            runtime.update(environment_values)
            runtime["keymaps"][0]["triggers"][0]["select_before_run"] = True

            saved, startup = self.service.save_runtime_data(
                "", runtime, config_root=root, startup_data={}, keep_legacy_copy=True,
                legacy_path=legacy_path,
            )
            keymap_set_path = os.path.join(root, startup["keymap_set_path"])
            keymap_set_payload = self.service.repository.load_json(keymap_set_path)
            legacy_payload = self.service.repository.load_json(legacy_path)
            self.service.export_runtime_data(export_path, runtime)
            export_payload = self.service.repository.load_json(export_path)
            sequence_files = [
                os.path.join(directory, name)
                for directory, _subdirs, names in os.walk(os.path.join(root, "user", "sequences"))
                for name in names
                if name.endswith(".json")
            ]
            sequence_payloads = [self.service.repository.load_json(path) for path in sequence_files]

        for payload_name, payload in (
            ("keymap set", keymap_set_payload),
            ("legacy copy", legacy_payload),
            ("export", export_payload),
        ):
            with self.subTest(payload=payload_name):
                for key in ENVIRONMENT_SETTING_KEYS:
                    self.assertNotIn(key, payload)
        self.assertTrue(any(item.get("select_before_run") is True for item in sequence_payloads))
        for payload_name, payload in (("legacy copy", legacy_payload), ("export", export_payload)):
            with self.subTest(sequence_flag_payload=payload_name):
                self.assertTrue(any(
                    trigger.get("select_before_run") is True
                    for keymap in payload.get("keymaps", [])
                    if isinstance(keymap, dict)
                    for trigger in keymap.get("triggers", [])
                    if isinstance(trigger, dict)
                ))
        self.assertEqual({key: saved[key] for key in ENVIRONMENT_SETTING_KEYS}, environment_values)

    def test_split_loading_ignores_stored_environment_settings(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.service.repository.save_json(keymap_set_path, {
                "keyboard_layout": "legacy_layout",
                "external_keyboard_layouts": [{"path": "legacy.json"}],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            })

            runtime = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path, config_root=root,
            )
            defaults = self.service.new_base_data()

        for key in ENVIRONMENT_SETTING_KEYS:
            with self.subTest(key=key):
                self.assertEqual(runtime[key], defaults[key])

    def test_import_drops_environment_settings_before_adaptation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "import.json")
            external_path = r"C:\layouts\environment-only.json"
            self.service.repository.save_json(path, {
                "source_os": "windows",
                "keyboard_layout": "imported_layout",
                "external_keyboard_layouts": [{"path": external_path}],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
                "keymaps": [],
            })

            with patch.object(
                import_adaptation, "decide_adaptation",
                wraps=import_adaptation.decide_adaptation,
            ) as decide:
                candidate = self.service.load_import_candidate(path, "macos")
            self.assertIsNotNone(candidate.decision)
            decide.assert_called_once()
            decision_input = decide.call_args.args[0]
            for key in ENVIRONMENT_SETTING_KEYS:
                self.assertNotIn(key, decision_input)
            self.assertNotIn(external_path, repr(decision_input))
            adapted, report = self.service.adapt_import_data(
                candidate.data, candidate.decision, "macos",
            )

        for key in ENVIRONMENT_SETTING_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, candidate.data)
                self.assertNotIn(key, adapted)
        self.assertEqual(candidate.decision.source_os, "windows")
        self.assertEqual(report.converted_paths, 0)
        self.assertEqual(report.skipped, ())
        self.assertNotIn(external_path, repr(candidate.data))
        self.assertNotIn(external_path, repr(report))

    def test_save_preserves_startup_environment_settings_on_disk_and_in_returned_payload(self):
        with tempfile.TemporaryDirectory() as root:
            startup_data = {
                "keyboard_layout": "startup_layout",
                "external_keyboard_layouts": [{"path": "user/keylayouts/startup.json"}],
                "keyboard_show_physical_key_labels": True,
                "debug_jis_special_key_events": True,
                "select_before_run": True,
            }
            runtime = self.service.new_default_data()
            runtime.update({
                "keyboard_layout": "runtime_layout",
                "external_keyboard_layouts": [{"path": "user/keylayouts/runtime.json"}],
                "keyboard_show_physical_key_labels": False,
                "debug_jis_special_key_events": False,
                "select_before_run": False,
            })

            _saved, startup = self.service.save_runtime_data(
                "", runtime, config_root=root, startup_data=startup_data,
            )
            disk_payload = self.service.repository.load_json(os.path.join(root, "config.json"))

        for payload_name, payload in (("config.json", disk_payload), ("startup", startup)):
            with self.subTest(payload=payload_name):
                for key, value in startup_data.items():
                    self.assertEqual(payload[key], value, key)


if __name__ == "__main__":
    unittest.main()
