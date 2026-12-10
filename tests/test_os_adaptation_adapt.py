import copy
import unittest

from keyseq.domain.os_adaptation import (
    AdaptationDecision,
    ItemLocation,
    OS_MACOS,
    OS_WINDOWS,
    REASON_ABSOLUTE_PATH,
    REASON_HOTKEY_SYNTAX,
    REASON_OVERLAP,
    REASON_UNMAPPED,
    adapt_runtime,
    decide_adaptation,
)


class OSAdaptationDecisionTest(unittest.TestCase):
    def test_decision_table(self):
        cases = (
            # source OS differs: adapt every eligible value
            ({"keymaps": [{"mappings": {"x": "y"}}]}, OS_WINDOWS, OS_MACOS,
             AdaptationDecision(OS_WINDOWS, "all", False)),
            # same source OS, but a foreign modifier is present
            ({"keymaps": [{"mappings": {"command": "x"}}]}, OS_WINDOWS, OS_WINDOWS,
             AdaptationDecision(OS_MACOS, "foreign_only", True)),
            # same source OS without foreign names: no adaptation
            ({"keymaps": [{"mappings": {"ctrl": "x"}}]}, OS_WINDOWS, OS_WINDOWS, None),
            # missing source with a foreign name: infer the other OS
            ({"keymaps": [{"mappings": {"command": "x"}}]}, None, OS_WINDOWS,
             AdaptationDecision(OS_MACOS, "foreign_only", True)),
            # missing source and no foreign names: no adaptation
            ({"keymaps": [{"mappings": {"ctrl": "x"}}]}, None, OS_WINDOWS, None),
        )
        for runtime, source_os, current_os, expected in cases:
            with self.subTest(source_os=source_os, current_os=current_os, runtime=runtime):
                self.assertEqual(decide_adaptation(runtime, source_os, current_os), expected)

    def test_invalid_os_values_and_current_os(self):
        runtime = {"keymaps": [{"mappings": {"command": "x"}}]}
        for source in ("linux", 3, [], object()):
            with self.subTest(source=source):
                self.assertEqual(decide_adaptation(runtime, source, OS_WINDOWS),
                                 AdaptationDecision(OS_MACOS, "foreign_only", True))
        for current_os in ("linux", None, [], 1):
            with self.subTest(current_os=current_os):
                self.assertIsNone(decide_adaptation(runtime, OS_MACOS, current_os))

    def test_detection_ignores_hotkey_presets_and_disabled_hook_values(self):
        runtime = {
            "hotkey_presets": {"command": "command"},
            "hook_keys_individual": False,
            "hook_stop_key": "command",
            "hook_toggle_key": "option",
        }
        self.assertIsNone(decide_adaptation(runtime, None, OS_WINDOWS))

    def test_detection_ignores_system_targets_and_mouse_key_hold_rows(self):
        runtime = {"keymaps": [{"triggers": [{"key": "x", "actions": [
            {"type": "system", "op": "call", "target": "command"},
            {"type": "key_hold", "edge": "down", "button": "left", "value": "command"},
        ]}]}]}
        self.assertIsNone(decide_adaptation(runtime, None, OS_WINDOWS))

    def test_enabled_individual_hook_keys_are_evidence(self):
        runtime = {"hook_keys_individual": True, "hook_stop_key": "command"}
        self.assertEqual(
            decide_adaptation(runtime, None, OS_WINDOWS),
            AdaptationDecision(OS_MACOS, "foreign_only", True),
        )

    def test_hook_flag_is_inferred_from_nonempty_key_when_absent(self):
        runtime = {"hook_stop_key": "windows"}
        self.assertEqual(
            decide_adaptation(runtime, None, OS_MACOS),
            AdaptationDecision(OS_WINDOWS, "foreign_only", True),
        )


class OSAdaptationApplyTest(unittest.TestCase):
    @staticmethod
    def decision(source_os=OS_WINDOWS, scope="all"):
        return AdaptationDecision(source_os=source_os, scope=scope, inferred=False)

    def test_converts_pressed_and_output_sides_and_tracks_counts(self):
        runtime = {
            "keymaps": [{
                "id": "km1", "label": "Main",
                "mappings": {"left windows": "right alt", "x": "y"},
                "triggers": [{
                    "key": "windows",
                    "actions": [
                        {"type": "hotkey", "value": "alt+tab"},
                        {"type": "hotkey", "value": "ctrl+x"},
                        {"type": "key_hold", "edge": "down", "value": "left ctrl"},
                        {"type": "system", "op": "call", "target": "windows"},
                    ],
                }],
            }],
            "keymap_switch_keys": {"right windows": "km1"},
            "hook_keys_individual": True,
            "hook_stop_key": "left windows",
            "hook_toggle_key": "right alt",
        }
        original = copy.deepcopy(runtime)

        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)

        self.assertEqual(runtime, original)
        self.assertEqual(adapted["keymaps"][0]["mappings"],
                         {"left command": "right option", "x": "y"})
        trigger = adapted["keymaps"][0]["triggers"][0]
        self.assertEqual(trigger["key"], "command")
        self.assertEqual(trigger["actions"][0]["value"], "command+tab")
        self.assertEqual(trigger["actions"][1]["value"], "command+x")
        self.assertEqual(trigger["actions"][2]["value"], "left command")
        self.assertEqual(trigger["actions"][3]["target"], "command")
        self.assertEqual(adapted["keymap_switch_keys"], {"right command": "km1"})
        self.assertEqual(adapted["hook_stop_key"], "left command")
        self.assertEqual(adapted["hook_toggle_key"], "right option")
        self.assertEqual(report.converted_keys, 10)
        self.assertEqual(report.converted_paths, 0)
        self.assertEqual(report.skipped, ())

    def test_foreign_only_scope_leaves_common_values_and_paths(self):
        runtime = {
            "keymaps": [{"id": "k", "mappings": {"ctrl+a": "windows"},
                         "triggers": [{"key": "ctrl+a", "actions": []}]}],
        }
        decision = AdaptationDecision(OS_MACOS, "foreign_only", True)
        adapted, report = adapt_runtime(runtime, decision, OS_WINDOWS)
        self.assertEqual(adapted["keymaps"][0]["mappings"], {"ctrl+a": "windows"})
        self.assertEqual(adapted["keymaps"][0]["triggers"][0]["key"], "ctrl+a")
        self.assertEqual(report.converted_keys, 0)

    def test_mac_to_windows_keeps_output_ctrl(self):
        runtime = {"keymaps": [{"triggers": [{"key": "x", "actions": [
            {"type": "hotkey", "value": "ctrl+x"},
            {"type": "hotkey", "value": "command+x"},
        ]}]}]}
        adapted, report = adapt_runtime(runtime, self.decision(OS_MACOS), OS_WINDOWS)
        actions = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actions[0]["value"], "ctrl+x")
        self.assertEqual(actions[1]["value"], "ctrl+x")
        self.assertEqual(report.converted_keys, 1)

    def test_target_follows_trigger_rewrite_or_trigger_overlap(self):
        runtime = {"keymaps": [{"id": "k", "label": "Map", "triggers": [
            {"key": "windows", "actions": [{"type": "system", "op": "call", "target": "WINDOWS"}]},
        ]}]}
        adapted, _ = adapt_runtime(runtime, self.decision(), OS_MACOS)
        trigger = adapted["keymaps"][0]["triggers"][0]
        self.assertEqual(trigger["key"], "command")
        self.assertEqual(trigger["actions"][0]["target"], "command")

        overlap_runtime = {"keymaps": [{"id": "k", "triggers": [
            {"key": "windows", "actions": [{"type": "system", "op": "call", "target": "windows"}]},
            {"key": "command", "actions": []},
        ]}]}
        adapted, report = adapt_runtime(overlap_runtime, self.decision(), OS_MACOS)
        triggers = adapted["keymaps"][0]["triggers"]
        self.assertEqual([item["key"] for item in triggers], ["windows", "command"])
        self.assertEqual(triggers[0]["actions"][0]["target"], "windows")
        self.assertTrue(any(item.reason == REASON_OVERLAP for item in report.skipped))

    def test_skips_unmapped_keys_hotkey_syntax_and_within_value_overlap(self):
        runtime = {"keymaps": [{"id": "k", "label": "Map", "triggers": [
            {"key": "fn", "actions": [
                {"type": "hotkey", "value": "ctrl++x"},
                {"type": "hotkey", "value": "ctrl+command+x"},
            ]},
        ]}]}
        adapted, report = adapt_runtime(runtime, self.decision(OS_MACOS), OS_WINDOWS)
        actions = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actions[0]["value"], "ctrl++x")
        self.assertEqual(actions[1]["value"], "ctrl+command+x")
        reasons = {item.reason for item in report.skipped}
        self.assertIn(REASON_UNMAPPED, reasons)
        self.assertIn(REASON_HOTKEY_SYNTAX, reasons)
        self.assertIn(REASON_OVERLAP, reasons)
        self.assertTrue(any(item.location == ItemLocation("action", "k", "Map", "fn", 1)
                            for item in report.skipped))

    def test_list_collisions_leave_all_members_unconverted(self):
        runtime = {
            "keymap_switch_keys": {"left windows": "a", "left command": "b"},
            "keymaps": [{"id": "k", "mappings": {"windows": "a", "command": "b"}, "triggers": [
                {"key": "windows", "actions": []}, {"key": "command", "actions": []},
            ]}],
        }
        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)
        self.assertEqual(list(adapted["keymaps"][0]["mappings"].items()),
                         [("windows", "a"), ("command", "b")])
        self.assertEqual(list(adapted["keymap_switch_keys"].items()),
                         [("left windows", "a"), ("left command", "b")])
        self.assertEqual([t["key"] for t in adapted["keymaps"][0]["triggers"]], ["windows", "command"])
        self.assertGreaterEqual(sum(item.reason == REASON_OVERLAP for item in report.skipped), 6)

    def test_paths_convert_and_absolute_paths_are_reported(self):
        runtime = {
            "keymaps": [{"id": "k", "triggers": [{"key": "x", "actions": [
                {"type": "file_line", "path": r"data\rows.txt"},
                {"type": "file_line", "path": "C:/data/rows.txt"},
            ]}]}],
            "external_keyboard_layouts": [{"path": r"layouts\custom.json"}, {"path": "~/custom.json"}],
        }
        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)
        actions = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actions[0]["path"], "data/rows.txt")
        self.assertEqual(actions[1]["path"], "C:/data/rows.txt")
        self.assertEqual(adapted["external_keyboard_layouts"][0]["path"], "layouts/custom.json")
        self.assertEqual(adapted["external_keyboard_layouts"][1]["path"], "~/custom.json")
        self.assertEqual(report.converted_paths, 2)
        self.assertEqual(sum(item.reason == REASON_ABSOLUTE_PATH for item in report.skipped), 2)

    def test_preserves_empty_non_string_and_unmapped_values_and_tolerates_incomplete_input(self):
        runtime = {
            "keymaps": [None, {"id": "k", "triggers": [
                None,
                {"key": 5, "actions": [None, {"type": "hotkey", "value": ""},
                                       {"type": "text", "value": 12}]},
            ]}],
            "keymap_switch_keys": {"x": None},
            "external_keyboard_layouts": [None, {"path": 4}],
        }
        original = copy.deepcopy(runtime)
        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)
        self.assertEqual(runtime, original)
        self.assertEqual(adapted, runtime)
        self.assertEqual(report.converted_keys, 0)
        self.assertEqual(report.converted_paths, 0)
        self.assertEqual(report.skipped, ())

    def test_unmapped_value_is_preserved_and_reported(self):
        runtime = {"keymaps": [{"mappings": {"altgr": "caps_lock"}}]}
        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)
        self.assertEqual(adapted["keymaps"][0]["mappings"], {"altgr": "caps_lock"})
        self.assertEqual([item.reason for item in report.skipped], [REASON_UNMAPPED, REASON_UNMAPPED])

    def test_unmapped_mapping_pair_remains_whole(self):
        runtime = {"keymaps": [{"mappings": {"windows": "caps lock"}}]}
        adapted, report = adapt_runtime(runtime, self.decision(), OS_MACOS)
        self.assertEqual(adapted["keymaps"][0]["mappings"], {"windows": "caps lock"})
        self.assertTrue(any(item.reason == REASON_UNMAPPED for item in report.skipped))


if __name__ == "__main__":
    unittest.main()
