import ntpath
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from keyseq.domain.keymap_triggers import get_active_triggers
from keyseq.application.config_service import ConfigService, hotkey_presets_files, save_path_resolution, split_payloads
from keyseq.application.config_service import split_loading
from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    compose_sequence_key,
    ChildSaveEntry,
    SavePlan,
)
from keyseq.domain.config import build_base_config, safe_deepcopy
from keyseq.infrastructure.json_repository import JsonRepository


def strip_internal(item):
    return {
        k: [strip_internal(trigger) for trigger in v] if k == "triggers" else v
        for k, v in item.items() if not k.startswith("_")
    }


def make_runtime_data():
    triggers = [
        {
            "key": "f1",
            "suppress": True,
            "label": "copy",
            "run_to_end": False,
            "run_to_end_delay_ms": 300,
            "actions": [{"type": "text", "value": "hello", "label": ""}],
        }
    ]
    return {
        "triggers": [],
        "hotkey_presets": [{"label": "Alt+Tab", "value": "alt+tab"}],
        "hook_stop_key": "f12",
        "hook_toggle_key": "",
        "keyboard_layout": "us_tkl",
        "keyboard_show_physical_key_labels": False,
        "debug_jis_special_key_events": False,
        "external_keyboard_layouts": [],
        "keymaps": [{"id": "km1", "label": "Main", "mappings": {"a": "b"}, "triggers": triggers}],
        "active_keymap_id": "km1",
        "keymap_switch_keys": {"1": "km1"},
    }


class SaveLoadRoundTripTest(unittest.TestCase):
    def test_round_trip_preserves_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())
            saved, startup = service.save_runtime_data(
                "",
                make_runtime_data(),
                config_root=root,
                startup_data={},
                split_base_dir="",
            )
            self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/default.json")

            for rel in (
                "config.json",
                os.path.join("user", "keymap_sets", "default.json"),
                os.path.join("user", "trigger_sets", "Main.json"),
                os.path.join("user", "keymaps", "Main.json"),
                os.path.join("user", "sequences", "copy.json"),
            ):
                self.assertTrue(os.path.exists(os.path.join(root, rel)), rel)
            self.assertFalse(
                os.path.exists(os.path.join(root, service.HOTKEY_PRESETS_RELATIVE_PATH))
            )

            loaded = service.load_runtime_data_from_keymap_set_path(
                os.path.join(root, "user", "keymap_sets", "default.json"),
                config_root=root,
            )
            self.assertEqual(
                [strip_internal(t) for t in get_active_triggers(loaded)],
                [strip_internal(t) for t in get_active_triggers(saved)],
            )
            self.assertEqual(
                [strip_internal(k) for k in loaded["keymaps"]],
                [strip_internal(k) for k in saved["keymaps"]],
            )
            self.assertEqual(loaded["hotkey_presets"], build_base_config()["hotkey_presets"])
            self.assertEqual(loaded["active_keymap_id"], "km1")
            self.assertEqual(loaded["keymaps"][0]["id"], "km1")
            self.assertEqual(loaded["keymap_switch_keys"], {"1": "km1"})
            self.assertEqual(loaded["hook_stop_key"], "f12")
            self.assertEqual(loaded["keyboard_layout"], "us_tkl")

    def test_round_trip_preserves_other_os_modifier_names_in_existing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())
            runtime = make_runtime_data()
            runtime["hook_stop_key"] = "command"
            runtime["hook_toggle_key"] = "option"
            runtime["keymaps"][0]["mappings"] = {"left windows": "right alt"}
            runtime["keymaps"][0]["triggers"][0]["key"] = "left command"
            runtime["keymaps"][0]["triggers"][0]["actions"] = [
                {"type": "key_hold", "edge": "down", "value": "left option", "label": "legacy"},
            ]

            _, startup = service.save_runtime_data(
                "", runtime, config_root=root, startup_data={}, split_base_dir="",
            )
            loaded = service.load_runtime_data_from_keymap_set_path(
                os.path.join(root, startup["keymap_set_path"]), config_root=root,
            )

            self.assertEqual(loaded["hook_stop_key"], "command")
            self.assertEqual(loaded["hook_toggle_key"], "option")
            self.assertEqual(loaded["keymaps"][0]["mappings"], {"left windows": "right alt"})
            self.assertEqual(loaded["keymaps"][0]["triggers"][0]["key"], "left command")
            self.assertEqual(
                loaded["keymaps"][0]["triggers"][0]["actions"][0]["value"],
                "left option",
            )

    def test_save_runtime_data_omits_prompt_if_missing_without_existing_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())

            _, startup = service.save_runtime_data(
                "",
                make_runtime_data(),
                config_root=root,
                startup_data={},
                split_base_dir="",
            )

            self.assertNotIn("prompt_if_missing", startup)

    def test_save_runtime_data_preserves_existing_prompt_if_missing_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())

            _, startup = service.save_runtime_data(
                "",
                make_runtime_data(),
                config_root=root,
                startup_data={"prompt_if_missing": True},
                split_base_dir="",
            )

            self.assertEqual(startup["prompt_if_missing"], True)
            self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/default.json")

    def test_round_trip_preserves_uppercase_and_lowercase_mapping_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())
            runtime = make_runtime_data()
            runtime["keymaps"][0]["mappings"].update({"x": "A", "y": "b"})

            _, startup = service.save_runtime_data(
                "", runtime, config_root=root, startup_data={}, split_base_dir="",
            )
            keymap_path = os.path.join(root, "user", "keymaps", "Main.json")
            loaded = service.load_runtime_data_from_keymap_set_path(
                os.path.join(root, startup["keymap_set_path"]), config_root=root,
            )

            self.assertEqual(loaded["keymaps"][0]["mappings"]["x"], "A")
            self.assertEqual(loaded["keymaps"][0]["mappings"]["y"], "b")
            with open(keymap_path, encoding="utf-8") as keymap_file:
                self.assertIn('"A"', keymap_file.read())


class StartupEntryPreservationTest(unittest.TestCase):
    def test_loaded_startup_entry_is_preserved(self):
        with tempfile.TemporaryDirectory() as root:
            service = ConfigService(JsonRepository())
            _, startup = service.save_runtime_data(
                "", make_runtime_data(), config_root=root,
                startup_data={"keymap_set_path": "user/keymap_sets/original.json"},
                startup_entry_loaded=True,
            )
            self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/original.json")
            self.assertEqual(service.repository.load_json(os.path.join(root, "config.json")), startup)

    def test_failed_startup_entry_and_default_false_update_to_save_target(self):
        for kwargs in ({"startup_entry_loaded": False}, {}):
            with self.subTest(kwargs=kwargs), tempfile.TemporaryDirectory() as root:
                service = ConfigService(JsonRepository())
                _, startup = service.save_runtime_data(
                    "", make_runtime_data(), config_root=root,
                    startup_data={"keymap_set_path": "user/keymap_sets/broken.json"},
                    **kwargs,
                )
                self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/default.json")

    def test_unset_startup_entry_updates_even_when_loaded(self):
        for startup_data in ({}, {"keymap_set_path": ""}, {"keymap_set_path": 42}):
            with self.subTest(startup_data=startup_data), tempfile.TemporaryDirectory() as root:
                service = ConfigService(JsonRepository())
                _, startup = service.save_runtime_data(
                    "", make_runtime_data(), config_root=root,
                    startup_data=startup_data, startup_entry_loaded=True,
                )
                self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/default.json")

    def test_preserved_startup_entry_still_saves_other_keys(self):
        with tempfile.TemporaryDirectory() as root:
            service = ConfigService(JsonRepository())
            _, startup = service.save_runtime_data(
                "", make_runtime_data(), config_root=root,
                startup_data={
                    "keymap_set_path": "user/keymap_sets/original.json",
                    "ui_font_delta_pt": "2", "last_used_directory": "chosen",
                    "unknown_key": {"nested": [1]}, "config_path": "legacy.json",
                },
                startup_entry_loaded=True,
            )
            self.assertEqual(startup, {
                "keymap_set_path": "user/keymap_sets/original.json",
                "ui_font_delta_pt": 2, "last_used_directory": "chosen",
                "unknown_key": {"nested": [1]},
            })
            self.assertEqual(service.repository.load_json(os.path.join(root, "config.json")), startup)


class HookKeyResolutionTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _load_keymap_set(self, root, keymap_set):
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        self.service.repository.save_json(path, keymap_set)
        return self.service.load_runtime_data_from_keymap_set_path(path, config_root=root)

    def _save_global_hook_keys(self, root, stop_key, toggle_key):
        self.service.repository.save_json(
            os.path.join(root, "config.json"),
            {"hook_stop_key": stop_key, "hook_toggle_key": toggle_key},
        )

    def test_off_legacy_keymap_set_uses_global_hook_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_hook_keys(root, "f11", "f12")

            loaded = self._load_keymap_set(
                root,
                {"hook_stop_key": "", "hook_toggle_key": ""},
            )

            self.assertEqual(loaded["hook_stop_key"], "f11")
            self.assertEqual(loaded["hook_toggle_key"], "f12")

    def test_on_legacy_keymap_set_keeps_individual_hook_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_hook_keys(root, "f11", "f12")

            loaded = self._load_keymap_set(
                root,
                {"hook_stop_key": "f3", "hook_toggle_key": ""},
            )

            self.assertTrue(loaded["hook_keys_individual"])
            self.assertEqual(loaded["hook_stop_key"], "f3")
            self.assertEqual(loaded["hook_toggle_key"], "")

    def test_explicit_off_keymap_set_uses_global_hook_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_hook_keys(root, "f11", "f12")

            loaded = self._load_keymap_set(
                root,
                {
                    "hook_keys_individual": False,
                    "hook_stop_key": "f3",
                    "hook_toggle_key": "f4",
                },
            )

            self.assertFalse(loaded["hook_keys_individual"])
            self.assertEqual(loaded["hook_stop_key"], "f11")
            self.assertEqual(loaded["hook_toggle_key"], "f12")

    def test_missing_or_invalid_global_hook_key_config_uses_empty_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            for name, content in (("missing", None), ("invalid", "{")):
                with self.subTest(name=name):
                    config_path = os.path.join(root, "config.json")
                    if content is not None:
                        Path(config_path).write_text(content, encoding="utf-8")

                    loaded = self._load_keymap_set(
                        root,
                        {"hook_stop_key": "", "hook_toggle_key": ""},
                    )

                    self.assertEqual(loaded["hook_stop_key"], "")
                    self.assertEqual(loaded["hook_toggle_key"], "")
                    if content is not None:
                        os.remove(config_path)

    def test_global_hook_keys_are_normalized_when_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_hook_keys(root, "F1", " F2 ")

            loaded = self._load_keymap_set(
                root,
                {"hook_stop_key": "", "hook_toggle_key": ""},
            )

            self.assertEqual(loaded["hook_stop_key"], "f1")
            self.assertEqual(loaded["hook_toggle_key"], "f2")

    def test_off_flag_is_preserved_after_global_hook_key_injection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_hook_keys(root, "f11", "f12")

            loaded = self._load_keymap_set(
                root,
                {"hook_keys_individual": False, "hook_stop_key": "", "hook_toggle_key": ""},
            )

            self.assertFalse(loaded["hook_keys_individual"])
            self.assertEqual(loaded["hook_stop_key"], "f11")
            self.assertEqual(loaded["hook_toggle_key"], "f12")

    def test_off_save_clears_individual_hook_keys_and_reloads_global_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self._save_global_hook_keys(root, "f11", "f12")
            runtime = make_runtime_data()
            runtime.update(
                {
                    "hook_keys_individual": False,
                    "hook_stop_key": "f11",
                    "hook_toggle_key": "f12",
                }
            )

            self.service.save_runtime_data(
                keymap_set_path,
                runtime,
                config_root=root,
                startup_data=self.service.load_startup(os.path.join(root, "config.json")),
            )

            keymap_set = self.service.repository.load_json(keymap_set_path)
            self.assertFalse(keymap_set["hook_keys_individual"])
            self.assertEqual(keymap_set["hook_stop_key"], "")
            self.assertEqual(keymap_set["hook_toggle_key"], "")

            loaded = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path,
                config_root=root,
            )

            self.assertFalse(loaded["hook_keys_individual"])
            self.assertEqual(loaded["hook_stop_key"], "f11")
            self.assertEqual(loaded["hook_toggle_key"], "f12")


class GlobalHotkeyPresetsPathTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _load_path(self, root):
        return hotkey_presets_files.load_global_hotkey_presets_path(
            self.service,
            config_root=root,
        )

    def test_configured_relative_path_is_returned_without_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            configured_path = "user/hotkey_presets/custom.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": configured_path},
            )

            self.assertEqual(self._load_path(root), configured_path)

    def test_missing_path_uses_new_global_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(os.path.join(root, "config.json"), {})

            self.assertEqual(
                self._load_path(root),
                os.path.join("user", "hotkey_presets", "global", "default.json"),
            )

    def test_empty_or_non_string_path_uses_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            config_path = os.path.join(root, "config.json")
            for value in ("", "   ", None, 42):
                with self.subTest(value=value):
                    self.service.repository.save_json(
                        config_path,
                        {"hotkey_presets_path": value},
                    )

                    self.assertEqual(
                        self._load_path(root),
                        self.service.HOTKEY_PRESETS_RELATIVE_PATH,
                    )

    def test_missing_or_non_dict_config_uses_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            config_path = os.path.join(root, "config.json")
            for name, content in (("missing", None), ("non_dict", [])):
                with self.subTest(name=name):
                    if content is not None:
                        self.service.repository.save_json(config_path, content)

                    self.assertEqual(
                        self._load_path(root),
                        self.service.HOTKEY_PRESETS_RELATIVE_PATH,
                    )

                    if content is not None:
                        os.remove(config_path)

    def test_empty_config_root_uses_default(self):
        self.assertEqual(
            hotkey_presets_files.load_global_hotkey_presets_path(self.service, config_root=""),
            self.service.HOTKEY_PRESETS_RELATIVE_PATH,
        )


class HotkeyPresetIndividualKeymapSetSchemaTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _load_keymap_set(self, root, keymap_set):
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        self.service.repository.save_json(path, keymap_set)
        return self.service.load_runtime_data_from_keymap_set_path(path, config_root=root)

    def test_legacy_path_without_individual_flag_stays_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load_keymap_set(
                os.path.join(tmp, "config"),
                {"hotkey_presets_path": "user/hotkey_presets/legacy.json"},
            )

            self.assertFalse(loaded["hotkey_presets_individual"])

    def test_true_individual_flag_and_path_round_trip_into_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load_keymap_set(
                os.path.join(tmp, "config"),
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": "  user/hotkey_presets/personal.json  ",
                },
            )

            self.assertTrue(loaded["hotkey_presets_individual"])
            self.assertEqual(loaded["hotkey_presets_path"], "user/hotkey_presets/personal.json")

    def test_non_boolean_individual_flag_stays_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            for raw_flag in ("true", 1, None):
                with self.subTest(raw_flag=raw_flag):
                    loaded = self._load_keymap_set(
                        root,
                        {"hotkey_presets_individual": raw_flag},
                    )

                    self.assertFalse(loaded["hotkey_presets_individual"])

    def test_legacy_residual_path_is_not_loaded_or_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global/default.json"
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            legacy_path = "user/hotkey_presets/default.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self.service.repository.save_json(
                os.path.join(root, global_path),
                {"hotkey_presets": global_presets},
            )
            self.service.repository.save_json(
                os.path.join(root, legacy_path),
                {"hotkey_presets": [{"label": "Legacy", "value": "ctrl+l"}]},
            )

            loaded = self._load_keymap_set(
                root,
                {"hotkey_presets_path": legacy_path},
            )

            self.assertFalse(loaded["hotkey_presets_individual"])
            self.assertEqual(loaded["hotkey_presets_path"], "")
            self.assertEqual(loaded["hotkey_presets"], global_presets)

    def test_false_individual_flag_keeps_hotkey_presets_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            loaded = self._load_keymap_set(
                os.path.join(tmp, "config"),
                {
                    "hotkey_presets_individual": False,
                    "hotkey_presets_path": "user/hotkey_presets/main.json",
                },
            )

            self.assertFalse(loaded["hotkey_presets_individual"])
            self.assertEqual(loaded["hotkey_presets_path"], "user/hotkey_presets/main.json")

    def test_true_individual_flag_loads_presets_from_stored_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            individual_path = "user/hotkey_presets/main.json"
            individual_presets = [{"label": "Individual", "value": "ctrl+i"}]
            self.service.repository.save_json(
                os.path.join(root, individual_path),
                {"hotkey_presets": individual_presets},
            )

            loaded = self._load_keymap_set(
                root,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": individual_path,
                },
            )

            self.assertTrue(loaded["hotkey_presets_individual"])
            self.assertEqual(loaded["hotkey_presets"], individual_presets)

    def test_legacy_residual_path_uses_keymap_set_stem_for_individual_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.service.repository.save_json(
                keymap_set_path,
                {"hotkey_presets_path": "user/hotkey_presets/default.json"},
            )
            runtime = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path,
                config_root=root,
            )

            self.assertEqual(
                self.service.resolve_hotkey_presets_save_path(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                    individual=True,
                ),
                "user/hotkey_presets/main.json",
            )


class SelectBeforeRunStorageTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _load_keymap_set(self, root, keymap_set):
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        self.service.repository.save_json(path, keymap_set)
        return self.service.load_runtime_data_from_keymap_set_path(path, config_root=root)

    def test_keymap_set_flag_round_trip_and_legacy_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            for value in (True, False):
                with self.subTest(value=value):
                    runtime = self.service.new_default_data()
                    runtime["select_before_run"] = value
                    runtime["counter_starts"] = {"n": 5} if value else {}
                    _saved, startup = self.service.save_runtime_data(
                        "", runtime, config_root=root, startup_data={}, split_base_dir="",
                    )
                    keymap_set_path = os.path.join(root, startup["keymap_set_path"])
                    payload = self.service.repository.load_json(keymap_set_path)
                    self.assertIs(payload["select_before_run"], value)
                    self.assertEqual(payload["counter_starts"], runtime["counter_starts"])
                    loaded = self.service.load_runtime_data_from_keymap_set_path(
                        keymap_set_path, config_root=root,
                    )
                    self.assertIs(loaded["select_before_run"], value)
                    self.assertEqual(loaded["counter_starts"], runtime["counter_starts"])

            self.assertFalse(self._load_keymap_set(root, {})["select_before_run"])
            self.assertEqual(self._load_keymap_set(root, {})["counter_starts"], {})
            for raw_flag in ("yes", 1, None):
                with self.subTest(raw_flag=raw_flag):
                    self.assertFalse(
                        self._load_keymap_set(root, {"select_before_run": raw_flag})[
                            "select_before_run"
                        ]
                    )

    def test_sequence_flag_split_and_individual_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            runtime = make_runtime_data()
            runtime["keymaps"][0]["triggers"][0]["select_before_run"] = True
            _saved, startup = self.service.save_runtime_data(
                "", runtime, config_root=root, startup_data={}, split_base_dir="",
            )
            keymap_set_path = os.path.join(root, startup["keymap_set_path"])
            sequence_path = os.path.join(root, "user", "sequences", "copy.json")
            self.assertTrue(self.service.repository.load_json(sequence_path)["select_before_run"])
            loaded = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path, config_root=root,
            )
            self.assertTrue(loaded["keymaps"][0]["triggers"][0]["select_before_run"])

            standalone_path = os.path.join(tmp, "standalone.json")
            saved = self.service.save_sequence_file(
                standalone_path,
                {"label": "copy", "select_before_run": True, "actions": []},
            )
            reread = self.service.load_sequence_file(standalone_path)
            self.assertTrue(saved["select_before_run"])
            self.assertTrue(reread["select_before_run"])

    def test_trigger_set_value_is_read_and_sequence_value_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            _saved, startup = self.service.save_runtime_data(
                "", make_runtime_data(), config_root=root, startup_data={}, split_base_dir="",
            )
            keymap_set_path = os.path.join(root, startup["keymap_set_path"])
            trigger_set_path = os.path.join(root, "user", "trigger_sets", "Main.json")
            sequence_path = os.path.join(root, "user", "sequences", "copy.json")
            trigger_set = self.service.repository.load_json(trigger_set_path)
            trigger_set["triggers"][0]["select_before_run"] = True
            self.service.repository.save_json(trigger_set_path, trigger_set)
            sequence = self.service.repository.load_json(sequence_path)
            sequence["select_before_run"] = False
            self.service.repository.save_json(sequence_path, sequence)

            loaded = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path, config_root=root,
            )
            self.assertFalse(loaded["keymaps"][0]["triggers"][0]["select_before_run"])

            trigger_set["triggers"][0]["sequence_path"] = ""
            for raw_flag, expected in ((1, True), (0, False), (None, False)):
                with self.subTest(raw_flag=raw_flag):
                    trigger_set["triggers"][0]["select_before_run"] = raw_flag
                    self.service.repository.save_json(trigger_set_path, trigger_set)
                    loaded = self.service.load_runtime_data_from_keymap_set_path(
                        keymap_set_path, config_root=root,
                    )
                    self.assertIs(
                        loaded["keymaps"][0]["triggers"][0]["select_before_run"],
                        expected,
                    )

    def test_sequence_normalization_uses_run_to_end_boolean_interpretation(self):
        cases = (
            ({}, False),
            ({"select_before_run": 1}, True),
            ({"select_before_run": 0}, False),
            ({"select_before_run": None}, False),
        )
        for payload, expected in cases:
            with self.subTest(payload=payload):
                self.assertIs(
                    self.service._normalize_sequence_payload(payload)["select_before_run"],
                    expected,
                )

    def test_single_json_import_export_preserves_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "import.json")
            exported = os.path.join(tmp, "export.json")
            self.service.repository.save_json(source, {
                "select_before_run": True,
                "triggers": [{"key": "f1", "select_before_run": True, "actions": []}],
            })
            imported = self.service.load(source)
            self.service.export_runtime_data(exported, imported)
            reread = self.service.load(exported)
            self.assertTrue(reread["select_before_run"])
            imported["counter_starts"] = {"n": -3}
            self.service.export_runtime_data(exported, imported)
            reread = self.service.load(exported)
            self.assertEqual(reread["counter_starts"], {"n": -3})
            self.assertTrue(get_active_triggers(reread)[0]["select_before_run"])


class GlobalHotkeyPresetsSavingTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_save_writes_to_configured_or_default_global_presets_path(self):
        presets = [{"label": "Save", "value": "ctrl+s"}]
        for configured_path in ("user/hotkey_presets/custom.json", None):
            with self.subTest(configured_path=configured_path), tempfile.TemporaryDirectory() as tmp:
                root = os.path.join(tmp, "config")
                if configured_path is not None:
                    self.service.repository.save_json(
                        os.path.join(root, "config.json"),
                        {"hotkey_presets_path": configured_path},
                    )
                expected_path = configured_path or self.service.HOTKEY_PRESETS_RELATIVE_PATH

                self.service.save_global_hotkey_presets(presets, config_root=root)

                self.assertEqual(
                    self.service.repository.load_json(os.path.join(root, expected_path)),
                    {"hotkey_presets": presets},
                )

    def test_save_round_trips_presets_including_empty_list(self):
        for presets in ([], [{"label": "Paste", "value": "ctrl+v"}]):
            with self.subTest(presets=presets), tempfile.TemporaryDirectory() as tmp:
                root = os.path.join(tmp, "config")

                self.service.save_global_hotkey_presets(presets, config_root=root)

                self.assertEqual(
                    hotkey_presets_files.load_global_hotkey_presets(
                        self.service,
                        config_root=root,
                    ),
                    presets,
                )

    def test_save_propagates_repository_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(
                self.service.repository,
                "save_json",
                side_effect=OSError("no disk"),
            ):
                with self.assertRaisesRegex(OSError, "no disk"):
                    self.service.save_global_hotkey_presets(
                        [],
                        config_root=os.path.join(tmp, "config"),
                    )


class IndividualHotkeyPresetsSavingTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_default_path_uses_keymap_set_stem_and_does_not_collide_with_global(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")

            path = save_path_resolution.default_individual_hotkey_presets_path(
                self.service,
                keymap_set_path,
                config_root=root,
            )
            fallback_path = save_path_resolution.default_individual_hotkey_presets_path(
                self.service,
                os.path.join(root, "user", "keymap_sets", "..."),
                config_root=root,
            )
            global_path = self.service.resolve_config_path(
                self.service.HOTKEY_PRESETS_RELATIVE_PATH,
                root,
            )

            self.assertEqual(path, os.path.join(root, "user", "hotkey_presets", "main.json"))
            self.assertEqual(
                fallback_path,
                os.path.join(root, "user", "hotkey_presets", "default.json"),
            )
            self.assertEqual(
                global_path,
                os.path.join(root, "user", "hotkey_presets", "global", "default.json"),
            )
            self.assertNotEqual(fallback_path, global_path)

    def test_resolve_save_path_redirects_invalid_individual_paths_to_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            outside_path = os.path.join(tmp, "outside.json")

            cases = (
                (
                    {"hotkey_presets_individual": True, "hotkey_presets_path": "user/hotkey_presets/custom.json"},
                    "user/hotkey_presets/custom.json",
                ),
                (
                    {"hotkey_presets_individual": True, "hotkey_presets_path": ""},
                    "user/hotkey_presets/main.json",
                ),
                ({"hotkey_presets_individual": False}, ""),
                ({}, ""),
                (
                    {"hotkey_presets_individual": True, "hotkey_presets_path": outside_path},
                    "user/hotkey_presets/main.json",
                ),
            )
            for runtime, expected_path in cases:
                with self.subTest(runtime=runtime):
                    self.assertEqual(
                        self.service.resolve_hotkey_presets_save_path(
                            runtime,
                            config_root=root,
                            keymap_set_path=keymap_set_path,
                        ),
                        expected_path,
                    )

    def test_readable_outside_individual_path_still_saves_to_default_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            outside_path = os.path.join(tmp, "outside.json")
            self.service.repository.save_json(
                outside_path,
                {"hotkey_presets": [{"label": "Outside", "value": "ctrl+o"}]},
            )

            self.assertEqual(
                self.service.resolve_hotkey_presets_save_path(
                    {
                        "hotkey_presets_individual": True,
                        "hotkey_presets_path": outside_path,
                    },
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                    individual=True,
                ),
                "user/hotkey_presets/main.json",
            )

    def test_resolve_save_path_preview_override_redirects_without_mutating_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            runtime = {
                "hotkey_presets_individual": False,
                "hotkey_presets_path": os.path.join(tmp, "outside.json"),
            }
            before = safe_deepcopy(runtime)

            self.assertEqual(
                self.service.resolve_hotkey_presets_save_path(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                    individual=True,
                ),
                "user/hotkey_presets/main.json",
            )
            self.assertEqual(
                self.service.resolve_hotkey_presets_save_path(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                    individual=False,
                ),
                "",
            )
            self.assertEqual(runtime, before)

    def test_individual_save_path_rejection_reason_rejects_reserved_global_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")

            self.assertEqual(
                self.service.individual_hotkey_presets_save_rejection_reason(
                    "user/hotkey_presets/global/individual.json",
                    config_root=root,
                ),
                "reserved_dir",
            )

    def test_individual_save_path_rejection_reason_detects_global_file_across_notations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": "user/hotkey_presets/default.json"},
            )
            resolved_default_path = self.service.resolve_hotkey_presets_save_path(
                {"hotkey_presets_individual": True, "hotkey_presets_path": ""},
                config_root=root,
                keymap_set_path=os.path.join(root, "user", "keymap_sets", "default.json"),
            )

            self.assertEqual(resolved_default_path, "user/hotkey_presets/default.json")
            self.assertEqual(
                self.service.individual_hotkey_presets_save_rejection_reason(
                    resolved_default_path,
                    config_root=root,
                ),
                "global_conflict",
            )

        with patch("keyseq.application.config_service.os.path", ntpath), patch.object(
            self.service,
            "_load_optional_json",
            return_value={"hotkey_presets_path": r"user\hotkey_presets\default.json"},
        ):
            root = r"C:\Config"
            resolved_default_path = self.service.resolve_hotkey_presets_save_path(
                {"hotkey_presets_individual": True, "hotkey_presets_path": ""},
                config_root=root,
                keymap_set_path=r"C:\Config\user\keymap_sets\default.json",
            )

            self.assertEqual(resolved_default_path, "user/hotkey_presets/default.json")
            for stored_path in (
                r"user\hotkey_presets\default.json",
                r"C:\Config\user\hotkey_presets\default.json",
            ):
                with self.subTest(stored_path=stored_path):
                    self.assertEqual(
                        self.service.individual_hotkey_presets_save_rejection_reason(
                            stored_path,
                            config_root=root,
                        ),
                        "global_conflict",
                    )

    def test_individual_save_path_rejection_reason_allows_separate_default_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            stored_path = self.service.resolve_hotkey_presets_save_path(
                {"hotkey_presets_individual": True, "hotkey_presets_path": ""},
                config_root=root,
                keymap_set_path=keymap_set_path,
            )

            self.assertEqual(stored_path, "user/hotkey_presets/main.json")
            self.assertEqual(
                self.service.individual_hotkey_presets_save_rejection_reason(
                    stored_path,
                    config_root=root,
                ),
                "",
            )

    def test_describe_individual_hotkey_presets_overwrite_returns_conflict_and_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            stored_path = "user/hotkey_presets/personal.json"
            loaded_presets = [{"label": "Loaded", "value": "ctrl+l"}]

            self.assertEqual(
                self.service.describe_individual_hotkey_presets_overwrite(
                    stored_path,
                    loaded_presets,
                    config_root=root,
                ),
                {"conflict": False, "existing": None},
            )

            self.service.repository.save_json(
                os.path.join(root, stored_path),
                {"hotkey_presets": [{"label": " Loaded ", "value": "CTRL+L"}]},
            )
            self.assertEqual(
                self.service.describe_individual_hotkey_presets_overwrite(
                    stored_path,
                    loaded_presets,
                    config_root=root,
                ),
                {"conflict": False, "existing": loaded_presets},
            )

            self.service.repository.save_json(
                os.path.join(root, stored_path),
                {"hotkey_presets": [{"label": "Stored", "value": "ctrl+s"}]},
            )
            stored_presets = [{"label": "Stored", "value": "ctrl+s"}]
            self.assertEqual(
                self.service.describe_individual_hotkey_presets_overwrite(
                    stored_path,
                    loaded_presets,
                    config_root=root,
                ),
                {"conflict": True, "existing": stored_presets},
            )

            self.service.repository.save_json(
                os.path.join(root, stored_path),
                {"hotkey_presets": "invalid"},
            )
            self.assertEqual(
                self.service.describe_individual_hotkey_presets_overwrite(
                    stored_path,
                    loaded_presets,
                    config_root=root,
                ),
                {"conflict": True, "existing": None},
            )

            self.service.repository.save_json(
                os.path.join(root, stored_path),
                {"hotkey_presets": stored_presets},
            )
            self.assertEqual(
                self.service.describe_individual_hotkey_presets_overwrite(
                    stored_path,
                    None,
                    config_root=root,
                ),
                {"conflict": False, "existing": stored_presets},
            )

    def test_keymap_set_payload_normalizes_hotkey_presets_path_and_keeps_empty_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            expected_keys = [
                "trigger_set_path",
                "hotkey_presets_path",
                "hotkey_presets_individual",
                "select_before_run",
                "counter_starts",
                "active_keymap_path",
                "keymaps",
                "hook_stop_key",
                "hook_toggle_key",
                "hook_keys_individual",
                "keyboard_layout",
                "keyboard_show_physical_key_labels",
                "debug_jis_special_key_events",
                "external_keyboard_layouts",
            ]
            for stored_path in (
                r"user\hotkey_presets\main.json",
                os.path.join(root, "user", "hotkey_presets", "main.json"),
            ):
                with self.subTest(stored_path=stored_path):
                    payload = split_payloads.build_keymap_set_payload(
                        self.service,
                        {
                            "hotkey_presets_individual": True,
                            "hotkey_presets_path": stored_path,
                        },
                        {},
                        config_root=root,
                        trigger_set_path="",
                    )
                    self.assertEqual(payload["hotkey_presets_path"], "user/hotkey_presets/main.json")
                    self.assertEqual(list(payload), expected_keys)

            off_payload = split_payloads.build_keymap_set_payload(
                self.service,
                {"hotkey_presets_individual": False, "hotkey_presets_path": ""},
                {},
                config_root=root,
                trigger_set_path="",
            )
            self.assertEqual(off_payload["hotkey_presets_path"], "")
            self.assertEqual(list(off_payload), expected_keys)

    def test_save_to_specified_path_writes_payload_and_propagates_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            stored_path = "user/hotkey_presets/custom.json"
            presets = [{"label": "Save", "value": "ctrl+s"}]

            self.service.save_hotkey_presets(
                presets,
                config_root=root,
                stored_path=stored_path,
            )

            self.assertEqual(
                self.service.repository.load_json(os.path.join(root, stored_path)),
                {"hotkey_presets": presets},
            )
            with patch.object(
                self.service.repository,
                "save_json",
                side_effect=OSError("no disk"),
            ):
                with self.assertRaisesRegex(OSError, "no disk"):
                    self.service.save_hotkey_presets(
                        presets,
                        config_root=root,
                        stored_path=stored_path,
                    )

    def test_individual_save_round_trips_through_split_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            stored_path = "user/hotkey_presets/main.json"
            presets = [{"label": "Paste", "value": "ctrl+v"}]
            self.service.repository.save_json(
                keymap_set_path,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": stored_path,
                },
            )

            self.service.save_hotkey_presets(
                presets,
                config_root=root,
                stored_path=stored_path,
            )

            loaded = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path,
                config_root=root,
            )
            self.assertEqual(loaded["hotkey_presets"], presets)

    def test_clear_individual_hotkey_presets_sets_keys_without_changing_presets(self):
        presets = [{"label": "Keep", "value": "ctrl+k"}]
        for runtime in (
            {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": "user/hotkey_presets/old.json",
                "hotkey_presets": presets,
                "other": "keep",
            },
            {"hotkey_presets": presets, "other": "keep"},
        ):
            with self.subTest(runtime=runtime):
                result = self.service.clear_individual_hotkey_presets(runtime)

                self.assertIs(result, runtime)
                self.assertIs(runtime["hotkey_presets_individual"], False)
                self.assertEqual(runtime["hotkey_presets_path"], "")
                self.assertIs(runtime["hotkey_presets"], presets)
                self.assertEqual(runtime["other"], "keep")

    def test_relocate_individual_hotkey_presets_handles_copy_conditions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "renamed.json")
            source_stored_path = "user/hotkey_presets/original.json"
            source_path = os.path.join(root, source_stored_path)
            destination_path = os.path.join(root, "user", "hotkey_presets", "renamed.json")
            destination_stored_path = "user/hotkey_presets/renamed.json"
            runtime = {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": source_stored_path,
            }

            self.service.repository.save_json(source_path, {"hotkey_presets": ["source"]})
            self.assertEqual(
                self.service.relocate_individual_hotkey_presets(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                ),
                destination_stored_path,
            )
            self.assertEqual(self.service.repository.load_json(source_path), {"hotkey_presets": ["source"]})
            self.assertEqual(self.service.repository.load_json(destination_path), {"hotkey_presets": ["source"]})

            self.service.repository.save_json(destination_path, {"hotkey_presets": ["destination"]})
            self.service.repository.save_json(source_path, {"hotkey_presets": ["new source"]})
            self.assertEqual(
                self.service.relocate_individual_hotkey_presets(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                ),
                destination_stored_path,
            )
            self.assertEqual(
                self.service.repository.load_json(destination_path),
                {"hotkey_presets": ["destination"]},
            )

            os.remove(destination_path)
            os.remove(source_path)
            self.assertEqual(
                self.service.relocate_individual_hotkey_presets(
                    runtime,
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                ),
                destination_stored_path,
            )
            self.assertFalse(os.path.exists(destination_path))

            self.service.repository.save_json(source_path, {"hotkey_presets": ["off source"]})
            self.assertEqual(
                self.service.relocate_individual_hotkey_presets(
                    {"hotkey_presets_individual": False, "hotkey_presets_path": source_stored_path},
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                ),
                "",
            )
            self.assertFalse(os.path.exists(destination_path))

            outside_path = os.path.join(tmp, "outside.json")
            self.service.repository.save_json(outside_path, {"hotkey_presets": ["outside"]})
            self.assertEqual(
                self.service.relocate_individual_hotkey_presets(
                    {"hotkey_presets_individual": True, "hotkey_presets_path": outside_path},
                    config_root=root,
                    keymap_set_path=keymap_set_path,
                ),
                destination_stored_path,
            )
            self.assertFalse(os.path.exists(destination_path))

    def test_relocate_individual_hotkey_presets_returns_new_relative_stem_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            result = self.service.relocate_individual_hotkey_presets(
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": "user/hotkey_presets/missing.json",
                },
                config_root=root,
                keymap_set_path=os.path.join(root, "user", "keymap_sets", "new-name.json"),
            )

            self.assertEqual(result, "user/hotkey_presets/new-name.json")
            self.assertNotIn("\\\\", result)


class HotkeyPresetsSourceDescriptionTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_describes_individual_state_and_displayed_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            individual_path = "user/hotkey_presets/personal.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self.service.repository.save_json(
                os.path.join(root, global_path),
                {"hotkey_presets": [{"label": "Global", "value": "ctrl+g"}]},
            )

            self.assertEqual(
                self.service.describe_hotkey_presets_source({}, config_root=root),
                {"individual_state": "off", "displayed_source": "global"},
            )

            self.service.repository.save_json(
                os.path.join(root, individual_path),
                {"hotkey_presets": [{"label": "Individual", "value": "ctrl+i"}]},
            )
            self.assertEqual(
                self.service.describe_hotkey_presets_source(
                    {
                        "hotkey_presets_individual": True,
                        "hotkey_presets_path": individual_path,
                    },
                    config_root=root,
                ),
                {"individual_state": "active", "displayed_source": "individual"},
            )
            self.assertEqual(
                self.service.describe_hotkey_presets_source(
                    {
                        "hotkey_presets_individual": True,
                        "hotkey_presets_path": "user/hotkey_presets/missing.json",
                    },
                    config_root=root,
                ),
                {"individual_state": "missing", "displayed_source": "global"},
            )
            self.assertEqual(
                self.service.describe_hotkey_presets_source(
                    {
                        "hotkey_presets_individual": True,
                        "hotkey_presets_path": os.path.join(tmp, "outside.json"),
                    },
                    config_root=root,
                ),
                {"individual_state": "external_missing", "displayed_source": "global"},
            )

            os.remove(os.path.join(root, global_path))
            self.assertEqual(
                self.service.describe_hotkey_presets_source(
                    {
                        "hotkey_presets_individual": True,
                        "hotkey_presets_path": "user/hotkey_presets/missing.json",
                    },
                    config_root=root,
                )["displayed_source"],
                "builtin",
            )

    def test_describes_readable_and_unreadable_outside_individual_paths_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            outside_path = os.path.join(tmp, "outside.json")
            self.service.repository.save_json(
                outside_path,
                {"hotkey_presets": [{"label": "Outside", "value": "ctrl+o"}]},
            )
            runtime = {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": outside_path,
            }

            self.assertEqual(
                self.service.describe_hotkey_presets_source(runtime, config_root=root),
                {"individual_state": "external", "displayed_source": "individual"},
            )

            os.remove(outside_path)
            self.assertEqual(
                self.service.describe_hotkey_presets_source(runtime, config_root=root),
                {"individual_state": "external_missing", "displayed_source": "builtin"},
            )


class GlobalHotkeyPresetsLoadingTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _load_keymap_set(self, root, keymap_set):
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        self.service.repository.save_json(path, keymap_set)
        return self.service.load_runtime_data_from_keymap_set_path(path, config_root=root)

    def _save_presets(self, root, relative_path, presets):
        self.service.repository.save_json(
            os.path.join(root, relative_path),
            {"hotkey_presets": presets},
        )

    def test_loads_presets_from_configured_global_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            expected_presets = [{"label": "Global", "value": "ctrl+g"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, expected_presets)

            loaded = self._load_keymap_set(root, {})

            self.assertEqual(loaded["hotkey_presets"], expected_presets)

    def test_ignores_keymap_set_path_and_uses_global_presets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            legacy_path = "user/hotkey_presets/legacy.json"
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            legacy_presets = [{"label": "Legacy", "value": "ctrl+l"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)
            self._save_presets(root, legacy_path, legacy_presets)

            loaded = self._load_keymap_set(root, {"hotkey_presets_path": legacy_path})

            self.assertEqual(loaded["hotkey_presets"], global_presets)

    def test_individual_presets_override_global_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            individual_path = "user/hotkey_presets/gaming.json"
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            individual_presets = [{"label": "Gaming", "value": "ctrl+i"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)
            self._save_presets(root, individual_path, individual_presets)

            loaded = self._load_keymap_set(
                root,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": individual_path,
                },
            )

            self.assertEqual(loaded["hotkey_presets"], individual_presets)

    def test_individual_presets_are_ignored_when_disabled_or_flag_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            individual_path = "user/hotkey_presets/gaming.json"
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            individual_presets = [{"label": "Gaming", "value": "ctrl+i"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)
            self._save_presets(root, individual_path, individual_presets)

            for flag in (False, None):
                with self.subTest(flag=flag):
                    keymap_set = {"hotkey_presets_path": individual_path}
                    if flag is not None:
                        keymap_set["hotkey_presets_individual"] = flag

                    loaded = self._load_keymap_set(root, keymap_set)

                    self.assertEqual(loaded["hotkey_presets"], global_presets)

    def test_unreadable_individual_presets_fall_back_to_global(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            individual_path = "user/hotkey_presets/gaming.json"
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            individual_file_path = os.path.join(root, individual_path)
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)

            for name, content in (
                ("missing", None),
                ("invalid", "{"),
                ("non_list_root", {"hotkey_presets": {}}),
            ):
                with self.subTest(name=name):
                    if os.path.exists(individual_file_path):
                        os.remove(individual_file_path)
                    if isinstance(content, str):
                        Path(individual_file_path).parent.mkdir(parents=True, exist_ok=True)
                        Path(individual_file_path).write_text(content, encoding="utf-8")
                    elif content is not None:
                        self.service.repository.save_json(individual_file_path, content)

                    loaded = self._load_keymap_set(
                        root,
                        {
                            "hotkey_presets_individual": True,
                            "hotkey_presets_path": individual_path,
                        },
                    )

                    self.assertEqual(loaded["hotkey_presets"], global_presets)

    def test_unreadable_individual_and_global_presets_keep_builtin_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": "user/hotkey_presets/missing-global.json"},
            )

            loaded = self._load_keymap_set(
                root,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": "user/hotkey_presets/missing-individual.json",
                },
            )

            self.assertEqual(loaded["hotkey_presets"], build_base_config()["hotkey_presets"])

    def test_readable_empty_individual_presets_prevent_global_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            individual_path = "user/hotkey_presets/gaming.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, [{"label": "Global", "value": "ctrl+g"}])
            self._save_presets(root, individual_path, [])

            loaded = self._load_keymap_set(
                root,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": individual_path,
                },
            )

            self.assertEqual(loaded["hotkey_presets"], [])

    def test_outside_individual_presets_path_is_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            outside_path = os.path.join(tmp, "outside.json")
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)
            self.service.repository.save_json(
                outside_path,
                {"hotkey_presets": [{"label": "Outside", "value": "ctrl+o"}]},
            )
            keymap_set = {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": outside_path,
            }

            loaded = self._load_keymap_set(root, keymap_set)

            self.assertEqual(
                loaded["hotkey_presets"],
                [{"label": "Outside", "value": "ctrl+o"}],
            )
            self.assertEqual(loaded["hotkey_presets_path"], outside_path)

    def test_unreadable_outside_individual_presets_path_falls_back_to_global_or_builtin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            outside_path = os.path.join(tmp, "missing-outside.json")
            global_presets = [{"label": "Global", "value": "ctrl+g"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, global_presets)
            keymap_set = {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": outside_path,
            }

            self.assertEqual(
                self._load_keymap_set(root, keymap_set)["hotkey_presets"],
                global_presets,
            )

            os.remove(os.path.join(root, global_path))
            self.assertEqual(
                self._load_keymap_set(root, keymap_set)["hotkey_presets"],
                build_base_config()["hotkey_presets"],
            )

    def test_reading_outside_individual_presets_path_keeps_stored_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            outside_path = os.path.join(tmp, "outside.json")
            self.service.repository.save_json(
                outside_path,
                {"hotkey_presets": [{"label": "Outside", "value": "ctrl+o"}]},
            )
            keymap_set = {
                "hotkey_presets_individual": True,
                "hotkey_presets_path": outside_path,
            }

            loaded = self._load_keymap_set(root, keymap_set)

            self.assertEqual(loaded["hotkey_presets_path"], outside_path)

    def test_individual_presets_are_normalized_when_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            individual_path = "user/hotkey_presets/gaming.json"
            self._save_presets(
                root,
                individual_path,
                [
                    "garbage",
                    {"label": 1, "value": "ctrl+a"},
                    {"label": " Gaming ", "value": "CTRL+I"},
                    {"label": "bad", "value": 1},
                ],
            )

            loaded = self._load_keymap_set(
                root,
                {
                    "hotkey_presets_individual": True,
                    "hotkey_presets_path": individual_path,
                },
            )

            self.assertEqual(
                loaded["hotkey_presets"],
                [{"label": "Gaming", "value": "ctrl+i"}],
            )

    def test_missing_global_path_uses_default_presets_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            expected_presets = [{"label": "Default", "value": "ctrl+d"}]
            self.service.repository.save_json(os.path.join(root, "config.json"), {})
            self._save_presets(
                root,
                self.service.HOTKEY_PRESETS_RELATIVE_PATH,
                expected_presets,
            )

            loaded = self._load_keymap_set(root, {})

            self.assertEqual(loaded["hotkey_presets"], expected_presets)

    def test_unreadable_global_presets_file_keeps_builtin_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            config_path = os.path.join(root, "config.json")
            self.service.repository.save_json(
                config_path,
                {"hotkey_presets_path": global_path},
            )

            for name, content in (("missing", None), ("invalid", "{")):
                with self.subTest(name=name):
                    presets_path = os.path.join(root, global_path)
                    if content is not None:
                        Path(presets_path).parent.mkdir(parents=True, exist_ok=True)
                        Path(presets_path).write_text(content, encoding="utf-8")

                    loaded = self._load_keymap_set(root, {})

                    self.assertEqual(loaded["hotkey_presets"], build_base_config()["hotkey_presets"])
                    if content is not None:
                        os.remove(presets_path)

    def test_legacy_keymap_set_presets_path_keeps_builtin_defaults_when_global_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            legacy_path = "user/hotkey_presets/legacy.json"
            self.service.repository.save_json(os.path.join(root, "config.json"), {})

            loaded = self._load_keymap_set(root, {"hotkey_presets_path": legacy_path})

            self.assertEqual(loaded["hotkey_presets"], build_base_config()["hotkey_presets"])

    def test_legacy_default_presets_file_is_not_read_without_configured_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            legacy_path = os.path.join("user", "hotkey_presets", "default.json")
            legacy_presets = [{"label": "Legacy", "value": "ctrl+l"}]
            self.service.repository.save_json(os.path.join(root, "config.json"), {})
            self._save_presets(root, legacy_path, legacy_presets)

            loaded = self._load_keymap_set(root, {})

            self.assertEqual(loaded["hotkey_presets"], build_base_config()["hotkey_presets"])

    def test_load_global_hotkey_presets_distinguishes_readable_and_unreadable_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            presets_path = os.path.join(root, global_path)
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )

            cases = (
                ("readable_empty", {"hotkey_presets": []}, []),
                ("missing", None, None),
                ("invalid", "{", None),
                ("non_dict", [], None),
                ("non_list_root", {"hotkey_presets": {}}, None),
            )
            for name, content, expected in cases:
                with self.subTest(name=name):
                    if os.path.exists(presets_path):
                        os.remove(presets_path)
                    if isinstance(content, str):
                        Path(presets_path).parent.mkdir(parents=True, exist_ok=True)
                        Path(presets_path).write_text(content, encoding="utf-8")
                    elif content is not None:
                        self.service.repository.save_json(presets_path, content)

                    self.assertEqual(
                        hotkey_presets_files.load_global_hotkey_presets(self.service, config_root=root),
                        expected,
                    )

    def test_global_presets_are_normalized_consistently_for_injection_and_split_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            raw_presets = [{"label": "  A  ", "value": "CTRL+A"}, "garbage"]
            expected_presets = [{"label": "A", "value": "ctrl+a"}]
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, raw_presets)

            injected_runtime = {"hotkey_presets": [{"label": "Old", "value": "ctrl+o"}]}
            self.service.apply_global_defaults(injected_runtime, config_root=root)
            loaded_runtime = self._load_keymap_set(root, {})

            self.assertEqual(injected_runtime["hotkey_presets"], expected_presets)
            self.assertEqual(loaded_runtime["hotkey_presets"], expected_presets)

    def test_empty_data_keeps_default_presets_when_global_file_is_unreadable(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = self.service.new_empty_data()

            self.service.apply_global_defaults(runtime, config_root=root)

            self.assertEqual(runtime["hotkey_presets"], build_base_config()["hotkey_presets"])

    def test_empty_data_respects_readable_empty_global_presets(self):
        with tempfile.TemporaryDirectory() as root:
            self._save_presets(
                root,
                ConfigService.HOTKEY_PRESETS_RELATIVE_PATH,
                [],
            )
            runtime = self.service.new_empty_data()

            self.service.apply_global_defaults(runtime, config_root=root)

            self.assertEqual(runtime["hotkey_presets"], [])

    def test_load_global_hotkey_presets_returns_empty_list_after_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, ["garbage"])

            self.assertEqual(
                hotkey_presets_files.load_global_hotkey_presets(self.service, config_root=root),
                [],
            )

    def test_build_runtime_data_from_split_drops_non_string_preset_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(
                root,
                global_path,
                [
                    {"label": 1, "value": "ctrl+a"},
                    {"label": "ok", "value": "CTRL+B"},
                ],
            )

            runtime = split_loading.build_runtime_data_from_split(
                self.service,
                {},
                config_root=root,
            )

            self.assertEqual(runtime["hotkey_presets"], [{"label": "ok", "value": "ctrl+b"}])

    def test_split_loading_adopts_empty_global_presets_and_keeps_builtins_when_unreadable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            global_path = "user/hotkey_presets/global.json"
            presets_path = os.path.join(root, global_path)
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": global_path},
            )
            self._save_presets(root, global_path, [])

            self.assertEqual(self._load_keymap_set(root, {})["hotkey_presets"], [])

            os.remove(presets_path)
            self.assertEqual(
                self._load_keymap_set(root, {})["hotkey_presets"],
                build_base_config()["hotkey_presets"],
            )


class ApplyGlobalHookKeyDefaultsTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_off_runtime_is_updated_and_on_runtime_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hook_stop_key": "f11", "hook_toggle_key": "f12"},
            )
            off_runtime = {"hook_keys_individual": False, "hook_stop_key": "", "hook_toggle_key": ""}
            on_runtime = {"hook_keys_individual": True, "hook_stop_key": "f3", "hook_toggle_key": "f4"}

            self.assertIs(
                self.service.apply_global_hook_key_defaults(off_runtime, config_root=root),
                off_runtime,
            )
            self.service.apply_global_hook_key_defaults(on_runtime, config_root=root)

            self.assertEqual(off_runtime["hook_stop_key"], "f11")
            self.assertEqual(off_runtime["hook_toggle_key"], "f12")
            self.assertEqual(on_runtime, {"hook_keys_individual": True, "hook_stop_key": "f3", "hook_toggle_key": "f4"})

    def test_apply_global_hook_key_defaults_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hook_stop_key": "f11", "hook_toggle_key": "f12"},
            )
            runtime = {"hook_keys_individual": False, "hook_stop_key": "", "hook_toggle_key": ""}

            self.service.apply_global_hook_key_defaults(runtime, config_root=root)
            once_applied = dict(runtime)
            self.service.apply_global_hook_key_defaults(runtime, config_root=root)

            self.assertEqual(runtime, once_applied)

    def test_missing_individual_flag_defaults_off_without_baking_global_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hook_stop_key": "f11", "hook_toggle_key": "f12"},
            )
            runtime = {"hook_stop_key": "", "hook_toggle_key": ""}

            self.service.apply_global_hook_key_defaults(runtime, config_root=root)
            payload = split_payloads.build_keymap_set_payload(
                self.service,
                runtime,
                {},
                config_root=root,
                trigger_set_path="",
            )

            self.assertFalse(runtime["hook_keys_individual"])
            self.assertEqual(runtime["hook_stop_key"], "f11")
            self.assertEqual(runtime["hook_toggle_key"], "f12")
            self.assertEqual(payload["hook_stop_key"], "")
            self.assertEqual(payload["hook_toggle_key"], "")
            self.assertFalse(payload["hook_keys_individual"])

    def test_apply_global_hook_key_defaults_with_empty_root_uses_empty_keys(self):
        runtime = {"hook_keys_individual": False, "hook_stop_key": "f3", "hook_toggle_key": "f4"}

        self.service.apply_global_hook_key_defaults(runtime, config_root="")

        self.assertEqual(runtime["hook_stop_key"], "")
        self.assertEqual(runtime["hook_toggle_key"], "")


class ApplyGlobalDefaultsTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def _save_global_presets(self, root, presets):
        global_path = "user/hotkey_presets/global.json"
        self.service.repository.save_json(
            os.path.join(root, "config.json"),
            {"hotkey_presets_path": global_path, "hook_stop_key": "f11", "hook_toggle_key": "f12"},
        )
        self.service.repository.save_json(
            os.path.join(root, global_path),
            {"hotkey_presets": presets},
        )

    def test_replaces_hotkey_presets_when_global_file_is_readable_including_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            for presets in ([], [{"label": "Global", "value": "ctrl+g"}]):
                with self.subTest(presets=presets):
                    self._save_global_presets(root, presets)
                    runtime = {"hook_keys_individual": True, "hotkey_presets": [{"label": "Old"}]}

                    self.assertIs(self.service.apply_global_defaults(runtime, config_root=root), runtime)

                    self.assertEqual(runtime["hotkey_presets"], presets)

    def test_keeps_runtime_hotkey_presets_when_global_file_is_unreadable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.repository.save_json(
                os.path.join(root, "config.json"),
                {"hotkey_presets_path": "user/hotkey_presets/missing.json"},
            )
            runtime = {"hook_keys_individual": True, "hotkey_presets": [{"label": "Edited"}]}

            self.service.apply_global_defaults(runtime, config_root=root)

            self.assertEqual(runtime["hotkey_presets"], [{"label": "Edited"}])

    def test_apply_global_defaults_drops_non_string_preset_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_presets(
                root,
                [
                    {"label": 1, "value": "ctrl+a"},
                    {"label": "ok", "value": "CTRL+B"},
                ],
            )
            runtime = {"hotkey_presets": [{"label": "Old", "value": "ctrl+o"}]}

            self.service.apply_global_defaults(runtime, config_root=root)

            self.assertEqual(runtime["hotkey_presets"], [{"label": "ok", "value": "ctrl+b"}])

    def test_injects_global_hook_keys_only_for_individual_off_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_presets(root, [])
            off_runtime = {"hook_keys_individual": False, "hook_stop_key": "", "hook_toggle_key": ""}
            on_runtime = {"hook_keys_individual": True, "hook_stop_key": "f3", "hook_toggle_key": "f4"}

            self.service.apply_global_defaults(off_runtime, config_root=root)
            self.service.apply_global_defaults(on_runtime, config_root=root)

            self.assertEqual((off_runtime["hook_stop_key"], off_runtime["hook_toggle_key"]), ("f11", "f12"))
            self.assertEqual((on_runtime["hook_stop_key"], on_runtime["hook_toggle_key"]), ("f3", "f4"))

    def test_apply_global_defaults_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self._save_global_presets(root, [{"label": "Global", "value": "ctrl+g"}])
            runtime = {"hook_keys_individual": False, "hook_stop_key": "", "hook_toggle_key": ""}

            self.service.apply_global_defaults(runtime, config_root=root)
            once_applied = safe_deepcopy(runtime)
            self.service.apply_global_defaults(runtime, config_root=root)

            self.assertEqual(runtime, once_applied)


class SplitPathFieldCoercionTest(unittest.TestCase):
    def test_non_string_switch_key_does_not_leak_repr_for_valid_keymap(self):
        with tempfile.TemporaryDirectory() as root:
            repository = JsonRepository()
            service = ConfigService(repository)
            repository.save_json(os.path.join(root, "Map.json"), {"id": "km1", "mappings": {}})
            for value in (None, 0, False, [], {}, 123, True, ["a"], {"a": 1}):
                with self.subTest(value=value):
                    runtime = split_loading.build_runtime_data_from_split(
                        service, {"keymaps": [{"path": "Map.json", "switch_key": value}]},
                        config_root=root,
                    )
                    self.assertEqual([item["id"] for item in runtime["keymaps"]], ["km1"])
                    self.assertEqual(runtime["keymap_switch_keys"], {})

    def test_non_string_split_paths_behave_as_unspecified(self):
        with tempfile.TemporaryDirectory() as root:
            service = ConfigService(JsonRepository())
            with patch.object(
                service, "_resolve_config_relative_path", wraps=service._resolve_config_relative_path,
            ) as resolve:
                baseline = split_loading.build_runtime_data_from_split(service, {}, config_root=root)
                baseline_calls = list(resolve.call_args_list)
                for value in (None, 0, False, [], {}, 123, True, ["a"], {"a": 1}):
                    with self.subTest(value=value):
                        resolve.reset_mock()
                        runtime = split_loading.build_runtime_data_from_split(
                            service, {
                                "trigger_set_path": value,
                                "active_keymap_path": value,
                                "keymaps": [{"path": value}, value],
                                "external_keyboard_layouts": [{"path": value}, value],
                            }, config_root=root,
                        )
                        self.assertEqual(runtime, baseline)
                        self.assertEqual(resolve.call_args_list, baseline_calls)

    def test_valid_relative_and_absolute_paths_preserve_case_and_resolution(self):
        with tempfile.TemporaryDirectory() as root:
            repository = JsonRepository()
            service = ConfigService(repository)
            relative_path = "User/Keymaps/A.json"
            absolute_path = os.path.join(root, "User", "Keymaps", "A.json")
            os.makedirs(os.path.dirname(absolute_path))
            repository.save_json(absolute_path, {"id": "km1", "mappings": {}})
            for path in (relative_path, absolute_path):
                with self.subTest(path=path):
                    padded = f"  {path}  "
                    expected = service._resolve_config_relative_path(path, root)
                    for entry in ({"path": padded, "switch_key": "  F1  "}, padded):
                        loaded = split_loading.load_keymap_entry(
                            service, entry, config_root=root, used_keymap_ids=set(),
                        )
                        self.assertIsNotNone(loaded)
                        self.assertEqual(loaded["resolved_path"], expected)
                        self.assertEqual(loaded["keymap"][service.INTERNAL_KEYMAP_SOURCE_PATH], path)
                        self.assertEqual(loaded["switch_key"], "f1" if isinstance(entry, dict) else "")
                    runtime = split_loading.build_runtime_data_from_split(
                        service, {"active_keymap_path": padded, "trigger_set_path": padded},
                        config_root=root,
                    )
                    self.assertEqual(runtime["active_keymap_id"], "km1")
                    self.assertEqual(runtime["keymaps"][0][service.INTERNAL_TRIGGER_SET_SOURCE_PATH], path)
                    with patch.object(service, "_load_optional_json", return_value=None) as load:
                        split_loading.load_trigger_set(service, padded, config_root=root)
                        load.assert_called_once_with(expected)
                    layouts = split_loading.normalize_external_keyboard_layouts(
                        service, [{"path": padded}, padded], config_root=root,
                    )
                    expected_layout = service.to_config_relative_or_absolute(expected, root)
                    self.assertEqual(layouts, [{"path": expected_layout}] * 2)

    def test_external_layout_paths_use_config_root_and_are_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())

            for path in (r"user\keylayout\jis.json", "user/keylayout/jis.json"):
                with self.subTest(path=path):
                    registrations = [{"path": path}]
                    for _ in range(3):
                        registrations = split_loading.normalize_external_keyboard_layouts(
                            service, registrations, config_root=root,
                        )
                    self.assertEqual(registrations, [{"path": "user/keylayout/jis.json"}])

            outside_path = os.path.join(tmp, "outside", "jis.json")
            outside = split_loading.normalize_external_keyboard_layouts(
                service, [{"path": outside_path}], config_root=root,
            )
            self.assertEqual(outside, [{"path": outside_path.replace("\\", "/")}])

    def test_external_layout_paths_with_relative_config_root_are_idempotent(self):
        service = ConfigService(JsonRepository())

        for root in ("config", "./config"):
            with self.subTest(config_root=root):
                registrations = [{"path": "user/keylayout/jis.json"}]
                for _ in range(3):
                    registrations = split_loading.normalize_external_keyboard_layouts(
                        service, registrations, config_root=root,
                    )
                self.assertEqual(registrations, [{"path": "user/keylayout/jis.json"}])


class KeymapFileIoTest(unittest.TestCase):
    def test_split_loading_coerces_referenced_keymap_non_string_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            repository.save_json(
                os.path.join(tmp, "map.json"),
                {"label": ["a"], "mappings": {"a": "b"}},
            )
            keymap_set = {"keymaps": [{"path": "map.json"}]}

            runtime = split_loading.build_runtime_data_from_split(
                service, keymap_set, config_root=tmp,
            )

            self.assertEqual(len(runtime["keymaps"]), 1)
            self.assertEqual(runtime["keymaps"][0]["label"], "")

    def test_non_string_ids_use_filename_stem_and_labels_become_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "My_Map.json")
            for value in (None, 0, False, [], {}, 123, ["a"], {"a": 1}):
                with self.subTest(value=value):
                    repository.save_json(path, {"id": value, "label": value})
                    loaded = service.load_keymap_file(path)
                    self.assertEqual(loaded["id"], "my_map")
                    self.assertEqual(loaded["label"], "")

    def test_non_string_mapping_targets_are_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "map.json")
            for value in (None, 0, False, [], {}, 123, ["a"], {"x": 1}):
                with self.subTest(value=value):
                    repository.save_json(path, {"mappings": {"a": value, "b": "c"}})
                    self.assertEqual(service.load_keymap_file(path)["mappings"], {"b": "c"})

    def test_save_and_load_keymap_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "my_map.json")
            saved = service.save_keymap_file(
                path, {"id": "km1", "label": "Main", "mappings": {"A": "B"}}
            )
            self.assertEqual(saved["_keymap_source_path"], path)
            self.assertFalse(saved["_keymap_imported"])
            self.assertFalse(saved["_keymap_dirty"])

            payload = JsonRepository().load_json(path)
            self.assertEqual(payload, {"id": "km1", "trigger_set_path": "", "label": "Main", "mappings": {"a": "B"}})

            loaded = service.load_keymap_file(path, used_keymap_ids=set(), imported=True)
            self.assertEqual(loaded["id"], "km1")
            self.assertEqual(loaded["mappings"], {"a": "B"})
            self.assertEqual(loaded["_keymap_source_path"], path)
            self.assertTrue(loaded["_keymap_imported"])

    def test_grid_round_trips_individual_file_and_absent_grid_is_not_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "grid_map.json")
            grid = {"enabled": True, "sub": {"rows": 1, "cols": 2, "keys": ["F1", "F2"]}}
            service.repository.save_json(path, {"id": "grid_map", "mappings": {}, "grid": grid})
            loaded = service.load_keymap_file(path, used_keymap_ids=set())
            self.assertEqual(loaded["grid"]["sub"]["keys"], ["f1", "f2"])
            service.save_keymap_file(path, loaded)
            saved = service.repository.load_json(path)
            self.assertEqual(saved["grid"], loaded["grid"])

            plain = service.save_keymap_file(os.path.join(tmp, "plain.json"), {
                "id": "plain", "mappings": {},
            })
            self.assertNotIn("grid", plain)
            self.assertNotIn("grid", service.repository.load_json(os.path.join(tmp, "plain.json")))

    def test_split_loading_preserves_grid_and_invalid_grid_does_not_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "map.json")
            raw_grid = {"sub": "bad"}
            service.repository.save_json(path, {"id": "km", "mappings": {}, "grid": raw_grid})
            loaded = split_loading.load_keymap_entry(
                service, "map.json", config_root=tmp, used_keymap_ids=set(),
            )
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["keymap"]["grid"], raw_grid)
            self.assertIsNot(loaded["keymap"]["grid"], raw_grid)
            runtime = split_loading.build_runtime_data_from_split(
                service, {"keymaps": ["map.json"]}, config_root=tmp,
            )
            self.assertEqual(runtime["keymaps"][0]["grid"]["sub"], {
                "rows": 3, "cols": 3, "keys": list("qweasdzxc")
            })

    def test_single_json_export_keeps_grid_after_compatibility_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "config.json")
            service.export_runtime_data(path, {"keymaps": [{
                "id": "km", "grid": {"enabled": True},
            }]})
            payload = service.repository.load_json(path)
            self.assertEqual(payload["keymaps"][0]["grid"], {
                "enabled": True, "monitors": {},
                "sub": {"rows": 3, "cols": 3, "keys": list("qweasdzxc")},
            })

    def test_load_keymap_file_preserves_ascii_uppercase_mapping_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "map.json")
            service.repository.save_json(path, {"mappings": {"X": "A", "Y": "b", "Z": "F2"}})
            loaded = service.load_keymap_file(path, used_keymap_ids=set())
            self.assertEqual(loaded["mappings"], {"x": "A", "y": "b", "z": "f2"})


class SequenceFileIoTest(unittest.TestCase):
    def test_load_sequence_file_coerces_non_string_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "seq.json")
            for value in (None, 0, False, [], {}, 123, ["a"], {"a": 1}):
                with self.subTest(value=value):
                    repository.save_json(path, {
                        "label": value, "actions": [{"type": "text", "label": value}],
                    })
                    loaded = service.load_sequence_file(path)
                    self.assertEqual(loaded["label"], "")
                    self.assertEqual(loaded["actions"], [{"type": "text", "label": ""}])

    def test_normalize_sequence_payload_delegates_actions(self):
        service = ConfigService(JsonRepository())
        for sequence in ({}, {"actions": None}, {"actions": "x"}, {"actions": ["bad"]}):
            with self.subTest(sequence=sequence):
                with patch("keyseq.application.config_service.normalize_actions") as normalize:
                    normalize.return_value = [{"type": "text", "label": "normalized"}]
                    normalized = service._normalize_sequence_payload(sequence)
                    normalize.assert_called_once_with(sequence.get("actions"))
                    self.assertIs(normalized["actions"], normalize.return_value)

    def test_load_sequence_file_removes_non_dict_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = Path(tmp) / "seq.json"
            path.write_text(
                '{"actions": [{"type": "hotkey", "value": "ctrl+c"}, "bad", 5]}',
                encoding="utf-8",
            )
            loaded = service.load_sequence_file(str(path))
            self.assertEqual(
                loaded["actions"],
                [{"type": "hotkey", "value": "ctrl+c", "label": ""}],
            )

    def test_save_and_load_sequence_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "seq.json")
            trigger = {
                "key": "f1",
                "label": "copy",
                "run_to_end": True,
                "run_to_end_delay_ms": "abc",  # 不正値は 300 に矯正される
                "actions": [{"type": "hotkey", "value": "ctrl+c"}],
            }
            saved = service.save_sequence_file(path, trigger)
            self.assertEqual(saved["run_to_end_delay_ms"], 300)
            self.assertEqual(saved["_sequence_source_path"], path)

            loaded = service.load_sequence_file(path, imported=True)
            self.assertEqual(loaded["label"], "copy")
            self.assertTrue(loaded["run_to_end"])
            self.assertEqual(loaded["actions"], [{"type": "hotkey", "value": "ctrl+c", "label": ""}])
            self.assertEqual(loaded["_sequence_source_path"], path)
            self.assertTrue(loaded["_sequence_imported"])

    def test_system_and_file_line_actions_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            service = ConfigService(JsonRepository())
            path = os.path.join(tmp, "sequence.json")
            actions = [
                {"type": "system", "op": "loop_start", "count": 3, "infinite": False, "label": "finite"},
                {"type": "system", "op": "loop_start", "count": 9, "infinite": True, "label": "forever"},
                {"type": "system", "op": "loop_end", "label": "end"},
                {"type": "system", "op": "counter_inc", "counter": "n", "label": "increment"},
                {"type": "system", "op": "counter_reset", "counter": "n", "label": "reset"},
                {"type": "system", "op": "wait", "ms": 500, "label": "pause"},
                {"type": "system", "op": "back", "label": "undo"},
                {"type": "system", "op": "rewind", "label": "start"},
                {
                    "type": "file_line", "path": "lines.txt", "counter": "line_no",
                    "encoding": "utf-8", "out_of_range": "empty", "label": "line",
                },
            ]
            saved = service.save_sequence_file(path, {"key": "f1", "actions": actions})
            loaded = service.load_sequence_file(path)

            self.assertEqual(saved["actions"], loaded["actions"])
            self.assertEqual(len(loaded["actions"]), len(actions))
            self.assertEqual(loaded["actions"][-1]["path"], "lines.txt")
            self.assertEqual(loaded["actions"][-1]["counter"], "line_no")
            self.assertEqual(loaded["actions"][-1]["encoding"], "utf-8")
            self.assertEqual(loaded["actions"][-1]["out_of_range"], "empty")
            self.assertTrue(loaded["actions"][1]["infinite"])


class TriggerSetTypeNormalizationTest(unittest.TestCase):
    def test_load_trigger_set_coerces_non_string_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "triggers.json")
            repository.save_json(path, {"triggers": [{
                "key": {"a": 1}, "label": ["a"],
                "actions": [{"type": "text", "label": 123}],
            }]})
            trigger = service.load_trigger_set_file(path, config_root=tmp)[0]
            self.assertEqual(trigger["key"], "")
            self.assertEqual(trigger["label"], "")
            self.assertEqual(trigger["actions"], [{"type": "text", "label": ""}])

    def test_non_string_sequence_paths_do_not_load_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "triggers.json")
            for value in (None, 0, False, [], {}, 123, ["a"], {"a": 1}):
                with self.subTest(value=value):
                    repository.save_json(path, {"triggers": [{
                        "key": " F1 ", "label": " Keep ", "sequence_path": value,
                    }]})
                    with patch.object(service, "_load_optional_json") as load_reference:
                        trigger = service.load_trigger_set_file(path, config_root=tmp)[0]
                    load_reference.assert_not_called()
                    self.assertEqual(trigger["key"], "f1")
                    self.assertEqual(trigger["label"], "Keep")
                    self.assertNotIn(service.INTERNAL_SEQUENCE_SOURCE_PATH, trigger)

    def test_referenced_sequence_non_string_label_does_not_leak_repr(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = JsonRepository()
            service = ConfigService(repository)
            path = os.path.join(tmp, "triggers.json")
            repository.save_json(os.path.join(tmp, "seq.json"), {"label": {"a": 1}})
            repository.save_json(path, {"triggers": [{
                "key": "f1", "label": "original", "sequence_path": "seq.json",
            }]})
            trigger = service.load_trigger_set_file(path, config_root=tmp)[0]
            self.assertEqual(trigger["label"], "")
            self.assertIn(service.INTERNAL_SEQUENCE_SOURCE_PATH, trigger)


class IndividualSavePathTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_relative_individual_save_paths_use_config_root_and_keep_stored_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            elsewhere = os.path.join(tmp, "elsewhere")
            keymap_path = "user/keymaps/main.json"
            sequence_path = "user/sequences/copy.json"
            trigger_set_path = "user/trigger_sets/main.json"
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            previous_cwd = os.getcwd()
            os.makedirs(elsewhere)
            try:
                os.chdir(elsewhere)
                keymap = self.service.save_keymap_file(
                    keymap_path,
                    {"id": "km1", "label": "Main", "mappings": {"a": "b"}},
                    parent_ref=keymap_set_path,
                    config_root=root,
                )
                sequence = self.service.save_sequence_file(
                    sequence_path,
                    {"key": "f1", "label": "Copy", "actions": []},
                    parent_ref=os.path.join(root, trigger_set_path),
                    config_root=root,
                )
                triggers, trigger_payload = self.service.save_trigger_set_file(
                    trigger_set_path,
                    {"keymaps": [{"id": "km1", "triggers": [{"key": "f2", "label": "Paste", "actions": []}]}], "active_keymap_id": "km1"},
                    parent_ref=keymap_set_path,
                    config_root=root,
                )
            finally:
                os.chdir(previous_cwd)

            self.assertTrue(os.path.exists(os.path.join(root, keymap_path)))
            self.assertTrue(os.path.exists(os.path.join(root, sequence_path)))
            self.assertTrue(os.path.exists(os.path.join(root, trigger_set_path)))
            self.assertFalse(os.path.exists(os.path.join(elsewhere, "user")))
            self.assertEqual(
                keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH], keymap_path
            )
            self.assertEqual(
                sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH], sequence_path
            )
            self.assertEqual(
                triggers[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
                "user/sequences/Paste.json",
            )
            self.assertEqual(
                trigger_payload["triggers"][0]["sequence_path"],
                "user/sequences/Paste.json",
            )
            self.assertEqual(
                JsonRepository().load_json(os.path.join(root, keymap_path))["_parent_refs"],
                ["user/keymap_sets/main.json"],
            )
            self.assertEqual(
                JsonRepository().load_json(os.path.join(root, sequence_path))["_parent_refs"],
                ["user/trigger_sets/main.json"],
            )
            self.assertEqual(
                trigger_payload["_parent_refs"], ["user/keymap_sets/main.json"]
            )

    def test_absolute_individual_save_paths_remain_external(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            external = os.path.join(tmp, "external")
            keymap_path = os.path.join(external, "main.json")
            sequence_path = os.path.join(external, "copy.json")
            trigger_set_path = os.path.join(external, "triggers.json")

            keymap = self.service.save_keymap_file(
                keymap_path,
                {"id": "km1", "label": "Main", "mappings": {}},
                config_root=root,
            )
            sequence = self.service.save_sequence_file(
                sequence_path,
                {"key": "f1", "label": "Copy", "actions": []},
                config_root=root,
            )
            self.service.save_trigger_set_file(
                trigger_set_path,
                {"triggers": []},
                config_root=root,
            )

            self.assertTrue(os.path.exists(keymap_path))
            self.assertTrue(os.path.exists(sequence_path))
            self.assertTrue(os.path.exists(trigger_set_path))
            self.assertEqual(
                keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH],
                keymap_path.replace("\\", "/"),
            )
            self.assertEqual(
                sequence[self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
                sequence_path.replace("\\", "/"),
            )


class TriggerSetSavePlanTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_skip_plan_preserves_sequence_file_and_none_still_writes_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            trigger_set_path = "user/trigger_sets/main.json"
            old_sequence_path = os.path.join(root, "user", "sequences", "old.json")
            self.service.repository.save_json(old_sequence_path, {"label": "old", "actions": []})
            old_bytes = Path(old_sequence_path).read_bytes()
            data = {
                "active_keymap_id": "keymap_1", "triggers": [],
                "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": [
                    {
                        "key": "f1",
                        "label": "Old",
                        "actions": [{"type": "text", "value": "changed", "label": ""}],
                        self.service.INTERNAL_SEQUENCE_SOURCE_PATH: "user/sequences/old.json",
                        self.service.INTERNAL_SEQUENCE_PARENT_REFS: ["legacy.json"],
                        self.service.INTERNAL_SEQUENCE_DIRTY: True,
                    },
                    {
                        "key": "f2",
                        "label": "New",
                        "actions": [],
                    },
                ]}]
            }
            plan = SavePlan(
                entries=(
                    ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SKIP),
                    ChildSaveEntry(CHILD_SEQUENCE, "f2", ACTION_SAVE),
                )
            )

            triggers, trigger_payload = self.service.save_trigger_set_file(
                trigger_set_path,
                data,
                config_root=root,
                save_plan=plan,
            )

            self.assertEqual(Path(old_sequence_path).read_bytes(), old_bytes)
            self.assertTrue(
                os.path.exists(os.path.join(root, trigger_set_path))
            )
            self.assertEqual(
                trigger_payload["triggers"][0]["sequence_path"],
                "user/sequences/old.json",
            )
            self.assertEqual(
                triggers[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
                "user/sequences/old.json",
            )
            self.assertTrue(triggers[0][self.service.INTERNAL_SEQUENCE_DIRTY])
            self.assertEqual(
                triggers[0][self.service.INTERNAL_SEQUENCE_PARENT_REFS],
                ["legacy.json"],
            )
            self.assertTrue(
                os.path.exists(os.path.join(root, "user", "sequences", "New.json"))
            )

            self.service.save_trigger_set_file(
                "user/trigger_sets/all.json",
                data,
                config_root=root,
            )

            self.assertNotEqual(Path(old_sequence_path).read_bytes(), old_bytes)

    def test_save_as_plan_writes_target_and_indexes_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            sequence_path = os.path.join(root, "user", "sequences", "renamed.json")
            data = {
                "active_keymap_id": "keymap_1", "triggers": [],
                "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": [
                    {
                        "key": "f1",
                        "label": "Copy",
                        "actions": [{"type": "text", "value": "copied", "label": ""}],
                    }
                ]}]
            }
            plan = SavePlan(
                entries=(
                    ChildSaveEntry(CHILD_SEQUENCE, "f1", ACTION_SAVE_AS, sequence_path),
                )
            )

            triggers, trigger_payload = self.service.save_trigger_set_file(
                "user/trigger_sets/main.json",
                data,
                config_root=root,
                save_plan=plan,
            )

            self.assertTrue(os.path.exists(sequence_path))
            self.assertEqual(
                trigger_payload["triggers"][0]["sequence_path"],
                "user/sequences/renamed.json",
            )
            self.assertEqual(
                triggers[0][self.service.INTERNAL_SEQUENCE_SOURCE_PATH],
                "user/sequences/renamed.json",
            )


class ParentRefsSchemaTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_normalize_parent_refs_preserves_unknown_and_known_empty(self):
        self.assertIsNone(self.service._normalize_parent_refs(None))
        self.assertEqual(self.service._normalize_parent_refs([]), [])
        self.assertEqual(
            self.service._normalize_parent_refs(["a", "a", "b"]),
            ["a", "b"],
        )
        for value in ("x", {}, None):
            self.assertIsNone(self.service._normalize_parent_refs(value))
        self.assertEqual(
            self.service._normalize_parent_refs([" ", 1, " a ", "a"]),
            ["a"],
        )

    @unittest.skipUnless(sys.platform == "win32", "Windows のパス区切りと大文字小文字の同一視を検証する（暫定 57 §7）")
    def test_merge_parent_ref_normalizes_and_deduplicates_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            inside = os.path.join(root, "user", "keymap_sets", "main.json")
            outside = os.path.join(tmp, "outside.json")
            self.assertEqual(
                self.service._merge_parent_ref(None, inside, config_root=root),
                ["user/keymap_sets/main.json"],
            )
            self.assertEqual(
                self.service._merge_parent_ref(
                    ["user\\keymap_sets\\main.json"],
                    inside,
                    config_root=root,
                ),
                ["user\\keymap_sets\\main.json"],
            )
            self.assertEqual(
                self.service._merge_parent_ref(None, "", config_root=root),
                [],
            )
            self.assertEqual(
                self.service._merge_parent_ref(None, outside, config_root=root),
                [os.path.abspath(outside).replace("\\", "/")],
            )

    def test_merge_parent_ref_deduplicates_absolute_and_relative_paths_by_identity(self):
        with patch("keyseq.application.config_service.os.path", ntpath):
            root = r"c:\config"
            absolute_parent = r"C:\CONFIG\user\keymap_sets\main.json"
            self.assertEqual(
                self.service._merge_parent_ref(
                    [absolute_parent],
                    r"c:\config\user\keymap_sets\main.json",
                    config_root=root,
                ),
                [absolute_parent],
            )

    def test_save_keymap_file_records_parent_only_when_provided(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            path = os.path.join(root, "user", "keymaps", "main.json")
            parent_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.service.save_keymap_file(
                path,
                {"id": "km1", "label": "Main", "mappings": {"a": "b"}},
                parent_ref=parent_path,
                config_root=root,
            )
            self.assertEqual(
                JsonRepository().load_json(path)["_parent_refs"],
                ["user/keymap_sets/main.json"],
            )

            no_parent_path = os.path.join(root, "user", "keymaps", "no_parent.json")
            self.service.save_keymap_file(
                no_parent_path,
                {"id": "km2", "label": "No parent", "mappings": {"a": "b"}},
            )
            self.assertNotIn("_parent_refs", JsonRepository().load_json(no_parent_path))

    def test_keymap_and_sequence_round_trip_parent_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_path = os.path.join(root, "keymap.json")
            sequence_path = os.path.join(root, "sequence.json")
            JsonRepository().save_json(
                keymap_path,
                {"label": "Main", "mappings": {"a": "b"}, "_parent_refs": ["parent.json"]},
            )
            JsonRepository().save_json(
                sequence_path,
                {
                    "label": "copy",
                    "run_to_end": False,
                    "run_to_end_delay_ms": 300,
                    "actions": [],
                    "_parent_refs": ["trigger_set.json"],
                },
            )

            keymap = self.service.load_keymap_file(keymap_path, used_keymap_ids=set())
            sequence = self.service.load_sequence_file(sequence_path)
            self.service.save_keymap_file(keymap_path, keymap)
            self.service.save_sequence_file(sequence_path, sequence)

            self.assertEqual(JsonRepository().load_json(keymap_path)["_parent_refs"], ["parent.json"])
            self.assertEqual(
                JsonRepository().load_json(sequence_path)["_parent_refs"],
                ["trigger_set.json"],
            )

    def test_existing_files_without_parent_refs_remain_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            keymap_path = os.path.join(tmp, "keymap.json")
            sequence_path = os.path.join(tmp, "sequence.json")
            JsonRepository().save_json(keymap_path, {"label": "Main", "mappings": {}})
            JsonRepository().save_json(
                sequence_path,
                {"label": "copy", "run_to_end": False, "run_to_end_delay_ms": 300, "actions": []},
            )

            keymap = self.service.load_keymap_file(keymap_path, used_keymap_ids=set())
            sequence = self.service.load_sequence_file(sequence_path)
            self.assertNotIn(self.service.INTERNAL_KEYMAP_PARENT_REFS, keymap)
            self.assertNotIn(self.service.INTERNAL_SEQUENCE_PARENT_REFS, sequence)

    def test_legacy_children_without_parent_refs_load_and_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.service.save_runtime_data(
                keymap_set_path,
                make_runtime_data(),
                config_root=root,
                startup_data={},
            )
            child_paths = (
                os.path.join(root, "user", "keymaps", "Main.json"),
                os.path.join(root, "user", "trigger_sets", "Main.json"),
                os.path.join(root, "user", "sequences", "copy.json"),
            )
            legacy_bytes = {}
            for child_path in child_paths:
                payload = JsonRepository().load_json(child_path)
                payload.pop("_parent_refs")
                JsonRepository().save_json(child_path, payload)
                legacy_bytes[child_path] = open(child_path, "rb").read()

            loaded = self.service.load_runtime_data_from_keymap_set_path(
                keymap_set_path,
                config_root=root,
            )
            self.service.save_runtime_data(
                keymap_set_path,
                loaded,
                config_root=root,
                startup_data={},
            )

            for child_path in child_paths:
                self.assertNotEqual(open(child_path, "rb").read(), legacy_bytes[child_path])
                self.assertIn("_parent_refs", JsonRepository().load_json(child_path))

    def test_save_runtime_data_records_all_parent_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.service.save_runtime_data(
                keymap_set_path,
                make_runtime_data(),
                config_root=root,
                startup_data={},
            )

            keymap = JsonRepository().load_json(os.path.join(root, "user", "keymaps", "Main.json"))
            trigger_set = JsonRepository().load_json(
                os.path.join(root, "user", "trigger_sets", "Main.json")
            )
            sequence = JsonRepository().load_json(
                os.path.join(root, "user", "sequences", "copy.json")
            )
            self.assertEqual(keymap["_parent_refs"], ["user/keymap_sets/main.json"])
            self.assertEqual(trigger_set["_parent_refs"], ["user/keymaps/Main.json"])
            self.assertEqual(sequence["_parent_refs"], ["user/trigger_sets/Main.json"])

    def test_save_as_merges_existing_parent_refs_for_all_child_kinds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
            target_paths = {
                CHILD_KEYMAP: os.path.join(root, "user", "keymaps", "alias.json"),
                CHILD_TRIGGER_SET: os.path.join(root, "user", "trigger_sets", "alias.json"),
                CHILD_SEQUENCE: os.path.join(root, "user", "sequences", "alias.json"),
            }
            for target_path, parent_ref in zip(target_paths.values(), ("other-keymap", "other-trigger", "other-sequence")):
                os.makedirs(os.path.dirname(target_path), exist_ok=True)
                JsonRepository().save_json(target_path, {"_parent_refs": [parent_ref]})
            plan = SavePlan(
                entries=(
                    ChildSaveEntry(CHILD_KEYMAP, "km1", ACTION_SAVE_AS, target_paths[CHILD_KEYMAP]),
                    ChildSaveEntry(CHILD_TRIGGER_SET, "km1", ACTION_SAVE_AS, target_paths[CHILD_TRIGGER_SET]),
                    ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("km1", "f1"), ACTION_SAVE_AS, target_paths[CHILD_SEQUENCE]),
                )
            )

            self.service.save_runtime_data(
                keymap_set_path,
                make_runtime_data(),
                config_root=root,
                startup_data={},
                save_plan=plan,
            )

            self.assertEqual(
                JsonRepository().load_json(target_paths[CHILD_KEYMAP])["_parent_refs"],
                ["other-keymap", "user/keymap_sets/main.json"],
            )
            self.assertEqual(
                JsonRepository().load_json(target_paths[CHILD_TRIGGER_SET])["_parent_refs"],
                ["other-trigger", "user/keymaps/alias.json"],
            )
            self.assertEqual(
                JsonRepository().load_json(target_paths[CHILD_SEQUENCE])["_parent_refs"],
                ["other-sequence", "user/trigger_sets/alias.json"],
            )

    def test_export_does_not_leak_parent_ref_runtime_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "export.json")
            data = make_runtime_data()
            data["keymaps"][0][self.service.INTERNAL_TRIGGER_SET_PARENT_REFS] = ["keymap_set.json"]
            data["keymaps"][0][self.service.INTERNAL_KEYMAP_PARENT_REFS] = ["keymap_set.json"]
            get_active_triggers(data)[0][self.service.INTERNAL_SEQUENCE_PARENT_REFS] = ["trigger_set.json"]

            sanitized = self.service._sanitize_runtime_for_storage(data)
            self.assertNotIn(self.service.INTERNAL_TRIGGER_SET_PARENT_REFS, sanitized["keymaps"][0])
            self.assertNotIn(self.service.INTERNAL_KEYMAP_PARENT_REFS, sanitized["keymaps"][0])
            self.assertNotIn(self.service.INTERNAL_SEQUENCE_PARENT_REFS, get_active_triggers(sanitized)[0])

            self.service.export_runtime_data(path, data)
            exported = JsonRepository().load_json(path)
            self.assertNotIn(self.service.INTERNAL_TRIGGER_SET_PARENT_REFS, exported["keymaps"][0])
            self.assertNotIn(self.service.INTERNAL_KEYMAP_PARENT_REFS, exported["keymaps"][0])
            self.assertNotIn(self.service.INTERNAL_SEQUENCE_PARENT_REFS, get_active_triggers(exported)[0])


class TriggerSetDefaultPathTest(unittest.TestCase):
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_keymap_stem_names_trigger_set_and_keeps_sequences_in_default_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            keymap_set_path = os.path.join(root, "user", "keymap_sets", "gaming.json")
            self.service.save_runtime_data(
                keymap_set_path,
                make_runtime_data(),
                config_root=root,
                startup_data={},
            )

            trigger_set_path = os.path.join(root, "user", "trigger_sets", "Main.json")
            self.assertTrue(os.path.exists(trigger_set_path))
            self.assertTrue(os.path.exists(os.path.join(root, "user", "sequences", "copy.json")))
            keymap_set = JsonRepository().load_json(keymap_set_path)
            trigger_set = JsonRepository().load_json(trigger_set_path)
            self.assertEqual(keymap_set["trigger_set_path"], "")
            self.assertEqual(JsonRepository().load_json(os.path.join(root, "user", "keymaps", "Main.json"))["trigger_set_path"], "user/trigger_sets/Main.json")
            self.assertEqual(trigger_set["triggers"][0]["sequence_path"], "user/sequences/copy.json")

    def test_default_keymap_set_uses_keymap_stem(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            self.service.save_runtime_data("", make_runtime_data(), config_root=root, startup_data={})

            self.assertTrue(
                os.path.exists(os.path.join(root, "user", "trigger_sets", "Main.json"))
            )

    def test_multiple_keymap_sets_do_not_share_default_trigger_set_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            paths = [
                os.path.join(root, "user", "keymap_sets", "gaming.json"),
                os.path.join(root, "user", "keymap_sets", "coding.json"),
            ]
            gaming_data = make_runtime_data()
            coding_data = make_runtime_data()
            get_active_triggers(coding_data)[0]["key"] = "f2"
            gaming_data["keymaps"][0]["_keymap_source_path"] = "user/keymaps/gaming.json"
            coding_data["keymaps"][0]["_keymap_source_path"] = "user/keymaps/coding.json"
            for path, data in zip(paths, (gaming_data, coding_data)):
                self.service.save_runtime_data(path, data, config_root=root, startup_data={})

            for stem, path, key in zip(("gaming", "coding"), paths, ("f1", "f2")):
                trigger_set_path = os.path.join(root, "user", "trigger_sets", f"{stem}.json")
                self.assertTrue(os.path.exists(trigger_set_path))
                keymap_set = JsonRepository().load_json(path)
                trigger_set = JsonRepository().load_json(trigger_set_path)
                self.assertEqual(keymap_set["trigger_set_path"], "")
                self.assertEqual(JsonRepository().load_json(os.path.join(root, "user", "keymaps", f"{stem}.json"))["trigger_set_path"], f"user/trigger_sets/{stem}.json")
                self.assertEqual(trigger_set["triggers"][0]["key"], key)

    def test_empty_keymap_set_stem_falls_back_to_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            path = save_path_resolution.default_trigger_set_path(
                self.service,
                parent_keymap_path=os.path.join(root, "user", "keymaps", "..."),
                config_root=root,
                split_base_dir="",
            )

            self.assertEqual(path, os.path.join(root, "user", "trigger_sets", "default.json"))

    def test_split_base_dir_uses_keymap_stem_for_trigger_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            split_base_dir = os.path.join(tmp, "sets")
            keymap_set_path = os.path.join(split_base_dir, "gaming.json")
            self.service.save_runtime_data(
                keymap_set_path,
                make_runtime_data(),
                config_root=root,
                startup_data={},
                split_base_dir=split_base_dir,
            )

            self.assertTrue(
                os.path.exists(os.path.join(split_base_dir, "trigger_sets", "Main.json"))
            )

    @unittest.skipUnless(sys.platform == "win32", "Windows canonical identity integration")
    def test_case_variant_config_root_keeps_split_paths_relative_and_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            alternate_root = root.swapcase()
            keymap_set_path = os.path.join(
                alternate_root,
                "user",
                "keymap_sets",
                "main.json",
            )
            keymap_path = os.path.join(alternate_root, "user", "keymaps", "km1.json")
            os.makedirs(os.path.dirname(keymap_path), exist_ok=True)
            existing_parent_ref = os.path.join(
                alternate_root,
                "user",
                "keymap_sets",
                "main.json",
            )
            JsonRepository().save_json(
                keymap_path,
                {"label": "Main", "mappings": {}, "_parent_refs": [existing_parent_ref]},
            )
            data = make_runtime_data()
            data["keymaps"][0][self.service.INTERNAL_KEYMAP_SOURCE_PATH] = keymap_path

            _saved, startup = self.service.save_runtime_data(
                keymap_set_path,
                data,
                config_root=root,
                startup_data={},
            )

            trigger_set_path = os.path.join(root, "user", "trigger_sets", "km1.json")
            sequence_path = os.path.join(root, "user", "sequences", "copy.json")
            self.assertTrue(self.service.is_path_within(keymap_set_path, root, root))
            self.assertEqual(startup["keymap_set_path"], "user/keymap_sets/main.json")
            self.assertEqual(
                JsonRepository().load_json(keymap_set_path)["trigger_set_path"],
                "",
            )
            self.assertEqual(
                JsonRepository().load_json(trigger_set_path)["_parent_refs"],
                [self.service.to_config_relative_or_absolute(keymap_path, root)],
            )
            self.assertEqual(
                JsonRepository().load_json(keymap_path)["_parent_refs"],
                [existing_parent_ref],
            )
            self.assertTrue(
                save_path_resolution.is_default_trigger_set_area(
                    self.service,
                    trigger_set_path.swapcase(),
                    root,
                )
            )
            self.assertTrue(os.path.exists(sequence_path))


class PathHelperTest(unittest.TestCase):
    # 注意: R14 でメソッドが公開名に変わったら、このテストの呼び出しも新名に更新する
    def setUp(self):
        self.service = ConfigService(JsonRepository())

    def test_public_slug_generation(self):
        self.assertEqual(self.service.slugify_file_stem("a/b:c"), "a_b_c")
        self.assertEqual(self.service.slugify_file_stem("con"), "con_")
        self.assertEqual(self.service.slugify_file_stem("  "), "")
        self.assertEqual(self.service.slugify_file_stem("..name.."), "name")

    def test_public_config_relative_or_absolute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            inside = os.path.join(root, "user", "x.json")
            outside = os.path.join(tmp, "outside.json")
            self.assertEqual(
                self.service.to_config_relative_or_absolute(inside, root), "user/x.json"
            )
            self.assertEqual(
                self.service.to_config_relative_or_absolute(outside, root),
                os.path.abspath(outside).replace("\\", "/"),
            )

    def test_canonical_path_and_containment_use_windows_identity(self):
        with patch("keyseq.application.config_service.os.path", ntpath):
            root = r"C:\Config"
            self.assertEqual(self.service.canonical_path("", root), "")
            self.assertEqual(
                self.service.canonical_path(r"user\Maps\Main.json", root),
                r"c:\config\user\maps\main.json",
            )
            self.assertTrue(
                self.service.is_path_within(r"c:\CONFIG\user\Maps\Main.json", root, root)
            )
            self.assertFalse(
                self.service.is_path_within(r"C:\Configx\main.json", root, root)
            )
            self.assertFalse(
                self.service.is_path_within(r"D:\Config\main.json", root, root)
            )


class EnsureSplitConfigDirsTest(unittest.TestCase):
    def test_creates_all_directories_and_allows_existing_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "config")
            service = ConfigService(JsonRepository())

            service.ensure_split_config_dirs(root)
            service.ensure_split_config_dirs(root)

            for relative_path in (
                "",
                "user",
                os.path.join("user", "keymap_sets"),
                os.path.join("user", "keymaps"),
                os.path.join("user", "trigger_sets"),
                os.path.join("user", "hotkey_presets"),
                os.path.join("user", "hotkey_presets", "global"),
                os.path.join("user", "sequences"),
                os.path.join("user", "exports"),
            ):
                self.assertTrue(os.path.isdir(os.path.join(root, relative_path)))


class KeymapSetHistoryPersistenceTest(unittest.TestCase):
    def setUp(self) -> None:
        from keyseq.application.config_service import contracts
        from keyseq.domain import keymap_set_history

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = os.path.join(temporary.name, "config")
        self.file = Path(self.root) / "keymap_set_history.json"
        self.service = ConfigService(JsonRepository())
        self.contracts = contracts
        self.domain = keymap_set_history
        self.empty = {"recent": [], "categories": []}

    def _write_corrupt(self, content: bytes = b"{") -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_bytes(content)

    def _backup(self, suffix: str = "") -> Path:
        return self.file.with_name(f"keymap_set_history.broken{suffix}.json")

    def test_missing_does_not_create_file_or_directory(self) -> None:
        self.assertEqual(
            self.service.load_keymap_set_history(config_root=self.root),
            (self.empty, self.contracts.HISTORY_OK),
        )
        self.assertFalse(self.file.exists())
        self.assertFalse(self.file.parent.exists())

    def test_save_and_load_normalize_history(self) -> None:
        raw = {
            "recent": [{"path": " a.json ", "unknown": True}, {}, None],
            "categories": [{"name": " Work ", "entries": [{"path": " b.json "}]}],
            "unknown": True,
        }
        expected = self.domain.normalize_history(raw)
        self.assertEqual(
            self.service.save_keymap_set_history(raw, config_root=self.root), (True, ""),
        )
        self.assertEqual(self.service.repository.load_json(str(self.file)), expected)
        # 読み込み側も、未正規化の dict を独立に正規化する。
        self.service.repository.save_json(str(self.file), raw)
        self.assertEqual(
            self.service.load_keymap_set_history(config_root=self.root),
            (expected, self.contracts.HISTORY_OK),
        )

    def test_corrupt_json_is_preserved_without_recreation(self) -> None:
        content = b"{\r\n"
        self._write_corrupt(content)
        self.assertEqual(
            self.service.load_keymap_set_history(config_root=self.root),
            (self.empty, self.contracts.HISTORY_RECOVERED),
        )
        self.assertEqual(self._backup().read_bytes(), content)
        self.assertFalse(self.file.exists())

    def test_backup_uses_first_available_number(self) -> None:
        self._write_corrupt()
        self._backup().write_bytes(b"original backup")
        self.assertEqual(
            self.service.load_keymap_set_history(config_root=self.root)[1],
            self.contracts.HISTORY_RECOVERED,
        )
        self.assertEqual(self._backup().read_bytes(), b"original backup")
        self.assertEqual(self._backup("2").read_bytes(), b"{")
        self.assertFalse(self.file.exists())

    def test_full_backups_prohibit_record_without_moving_or_writing(self) -> None:
        self._write_corrupt()
        for suffix in ("", "2", "3", "4", "5"):
            self._backup(suffix).write_bytes(b"keep")
        with patch("keyseq.application.config_service.keymap_set_history.os.replace") as move:
            with patch.object(self.service.repository, "save_json") as save:
                self.assertEqual(
                    self.service.load_keymap_set_history(config_root=self.root),
                    (self.empty, self.contracts.HISTORY_READ_ONLY),
                )
                success, reason = self.service.record_keymap_set_history(
                    "new.json", config_root=self.root,
                )
                self.assertFalse(success)
                self.assertTrue(reason)
                save.assert_not_called()
            move.assert_not_called()
        self.assertEqual(self.file.read_bytes(), b"{")
        for suffix in ("", "2", "3", "4", "5"):
            self.assertEqual(self._backup(suffix).read_bytes(), b"keep")

    def test_backup_failure_prohibits_record(self) -> None:
        self._write_corrupt()
        with patch(
            "keyseq.application.config_service.keymap_set_history.os.replace",
            side_effect=OSError("move denied"),
        ):
            self.assertEqual(
                self.service.load_keymap_set_history(config_root=self.root),
                (self.empty, self.contracts.HISTORY_READ_ONLY),
            )
            with patch.object(self.service.repository, "save_json") as save:
                success, reason = self.service.record_keymap_set_history(
                    "new.json", config_root=self.root,
                )
                self.assertFalse(success)
                self.assertTrue(reason)
                save.assert_not_called()
        self.assertEqual(self.file.read_bytes(), b"{")
        self.assertFalse(self._backup().exists())

    def test_non_dict_json_is_recovered(self) -> None:
        self._write_corrupt(b"[]")
        self.assertEqual(
            self.service.load_keymap_set_history(config_root=self.root),
            (self.empty, self.contracts.HISTORY_RECOVERED),
        )
        self.assertEqual(self._backup().read_bytes(), b"[]")
        self.assertFalse(self.file.exists())

    def test_repository_read_exception_is_recovered(self) -> None:
        self._write_corrupt(b"{}")
        with patch.object(self.service.repository, "load_json", side_effect=OSError("denied")):
            self.assertEqual(
                self.service.load_keymap_set_history(config_root=self.root),
                (self.empty, self.contracts.HISTORY_RECOVERED),
            )
        self.assertEqual(self._backup().read_bytes(), b"{}")

    def test_record_creates_history_and_same_head_is_noop(self) -> None:
        self.assertEqual(
            self.service.record_keymap_set_history("new.json", config_root=self.root),
            (True, ""),
        )
        self.assertEqual(
            self.service.repository.load_json(str(self.file)),
            {"recent": [{"path": "new.json"}], "categories": []},
        )
        with patch.object(self.service.repository, "save_json") as save:
            self.assertEqual(
                self.service.record_keymap_set_history("new.json", config_root=self.root),
                (True, ""),
            )
            save.assert_not_called()

    def test_record_recovers_before_creating_history(self) -> None:
        self._write_corrupt()
        self.assertEqual(
            self.service.record_keymap_set_history("new.json", config_root=self.root),
            (True, ""),
        )
        self.assertEqual(self._backup().read_bytes(), b"{")
        self.assertEqual(
            self.service.repository.load_json(str(self.file))["recent"],
            [{"path": "new.json"}],
        )

    def test_relative_and_absolute_paths_use_canonical_comparison(self) -> None:
        self.service.record_keymap_set_history("Set.json", config_root=self.root)
        absolute = os.path.join(self.root, "Set.json")
        with patch.object(self.service, "canonical_path", wraps=self.service.canonical_path) as canonical:
            with patch.object(self.service.repository, "save_json") as save:
                self.assertEqual(
                    self.service.record_keymap_set_history(absolute, config_root=self.root),
                    (True, ""),
                )
                save.assert_not_called()
            canonical.assert_any_call("Set.json", self.root)
        self.assertEqual(len(self.service.repository.load_json(str(self.file))["recent"]), 1)

    @unittest.skipUnless(os.name == "nt", "Windows normcase semantics")
    def test_case_variants_deduplicate_and_preserve_stored_case(self) -> None:
        self.service.record_keymap_set_history("Set.json", config_root=self.root)
        with patch.object(self.service.repository, "save_json") as save:
            self.assertEqual(
                self.service.record_keymap_set_history(
                    os.path.join(self.root, "SET.JSON"), config_root=self.root,
                ), (True, ""),
            )
            save.assert_not_called()
        self.assertEqual(
            self.service.repository.load_json(str(self.file))["recent"],
            [{"path": "Set.json"}],
        )

    def test_record_stores_inside_relative_and_outside_absolute(self) -> None:
        inside = os.path.join(self.root, "user", "Set.json")
        outside = os.path.join(os.path.dirname(self.root), "Outside.json")
        for path in (inside, outside):
            self.assertEqual(
                self.service.record_keymap_set_history(path, config_root=self.root),
                (True, ""),
            )
        self.assertEqual(
            self.service.repository.load_json(str(self.file))["recent"],
            [{"path": outside.replace("\\", "/")}, {"path": "user/Set.json"}],
        )

    def test_record_moves_all_duplicates_to_head_and_preserves_categories(self) -> None:
        history = {
            "recent": [{"path": "other.json"}, {"path": "a.json"}, {"path": "a.json"}],
            "categories": [{"name": "Work", "entries": [{"path": "a.json"}]}],
        }
        self.service.save_keymap_set_history(history, config_root=self.root)
        self.assertEqual(
            self.service.record_keymap_set_history("a.json", config_root=self.root),
            (True, ""),
        )
        stored = self.service.repository.load_json(str(self.file))
        self.assertEqual(stored["recent"], [{"path": "a.json"}, {"path": "other.json"}])
        self.assertEqual(stored["categories"], history["categories"])

    def test_record_twenty_first_drops_oldest(self) -> None:
        for index in range(21):
            self.assertEqual(
                self.service.record_keymap_set_history(f"{index}.json", config_root=self.root),
                (True, ""),
            )
        self.assertEqual(
            self.service.repository.load_json(str(self.file))["recent"],
            [{"path": f"{index}.json"} for index in range(20, 0, -1)],
        )

    def test_blank_record_does_not_write(self) -> None:
        with patch.object(self.service.repository, "save_json") as save:
            success, reason = self.service.record_keymap_set_history(" \t ", config_root=self.root)
            self.assertFalse(success)
            self.assertTrue(reason)
            save.assert_not_called()
        self.assertFalse(self.file.exists())

    def test_save_and_record_return_write_failure_reason(self) -> None:
        with patch.object(self.service.repository, "save_json", side_effect=OSError("disk full")):
            for result in (
                self.service.save_keymap_set_history(self.empty, config_root=self.root),
                self.service.record_keymap_set_history("new.json", config_root=self.root),
            ):
                self.assertFalse(result[0])
                self.assertIn("disk full", result[1])
        self.assertFalse(self.file.exists())


if __name__ == "__main__":
    unittest.main()
