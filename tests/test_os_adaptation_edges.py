from dataclasses import FrozenInstanceError
import unittest

from keyseq.domain.os_adaptation import (
    AdaptationDecision,
    ItemLocation,
    OS_MACOS,
    OS_WINDOWS,
    SkippedItem,
    adapt_runtime,
)


class OSAdaptationEdgeTest(unittest.TestCase):
    @staticmethod
    def adapt(source_os, current_os, actions):
        runtime = {"keymaps": [{"id": "km", "triggers": [{"key": "x", "actions": actions}]}]}
        return adapt_runtime(runtime, AdaptationDecision(source_os, "all", False), current_os)

    def test_all_hotkey_exception_rows_in_both_directions(self):
        windows_to_mac = (
            ("alt+tab", "command+tab"),
            ("alt+f4", "command+q"),
            ("windows+s", "command+space"),
            ("windows+l", "ctrl+command+q"),
            ("windows+e", "option+command+space"),
        )
        mac_to_windows = (
            ("command+tab", "alt+tab"),
            ("command+q", "alt+f4"),
            ("command+space", "windows+s"),
            ("ctrl+command+q", "windows+l"),
            ("option+command+space", "windows+e"),
        )
        for source, current, pairs in (
            (OS_WINDOWS, OS_MACOS, windows_to_mac),
            (OS_MACOS, OS_WINDOWS, mac_to_windows),
        ):
            actions = [{"type": "hotkey", "value": source_value} for source_value, _ in pairs]
            with self.subTest(source=source):
                adapted, report = self.adapt(source, current, actions)
                actual = [item["value"] for item in adapted["keymaps"][0]["triggers"][0]["actions"]]
                self.assertEqual(actual, [expected for _, expected in pairs])
                self.assertEqual(report.converted_keys, len(pairs))
                self.assertEqual(report.skipped, ())

    def test_hotkey_exception_requires_exact_match(self):
        adapted, _ = self.adapt(OS_WINDOWS, OS_MACOS, [
            {"type": "hotkey", "value": "shift+alt+tab"},
        ])
        self.assertEqual(
            adapted["keymaps"][0]["triggers"][0]["actions"][0]["value"],
            "shift+option+tab",
        )

    def test_unmapped_hotkey_and_key_leave_the_entire_hotkey_unchanged(self):
        actions = [
            {"type": "hotkey", "value": "windows+d"},
            {"type": "hotkey", "value": "ctrl+alt gr+x"},
        ]
        adapted, report = self.adapt(OS_WINDOWS, OS_MACOS, actions)
        actual = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual([item["value"] for item in actual], ["windows+d", "ctrl+alt gr+x"])
        self.assertEqual([item.reason for item in report.skipped], ["unmapped", "unmapped"])

    def test_alias_duplicate_in_one_list_rolls_back_colliding_mapping_pairs(self):
        runtime = {"keymaps": [{"mappings": {"win": "a", "windows": "b"}}]}
        adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        self.assertEqual(list(adapted["keymaps"][0]["mappings"].items()),
                         [("win", "a"), ("windows", "b")])
        self.assertEqual([item.reason for item in report.skipped], ["overlap", "overlap"])

    def test_aliases_and_sided_names_are_normalized_when_changed(self):
        runtime = {"keymaps": [{"id": "km", "mappings": {"left_win": "right_menu"},
            "triggers": [{"key": "left_win", "actions": [
                {"type": "hotkey", "value": "left_ctrl+right_alt+x"},
            ]}]}]}
        adapted, _ = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        keymap = adapted["keymaps"][0]
        self.assertEqual(keymap["mappings"], {"left command": "right option"})
        self.assertEqual(keymap["triggers"][0]["key"], "left command")
        self.assertEqual(keymap["triggers"][0]["actions"][0]["value"],
                         "left command+right option+x")

    def test_foreign_only_converts_only_foreign_hotkey_values_and_leaves_paths(self):
        runtime = {"keymaps": [{"id": "km", "triggers": [{"key": "x", "actions": [
            {"type": "hotkey", "value": "ctrl+a"},
            {"type": "hotkey", "value": "cmd+a"},
            {"type": "file_line", "path": r"data\lines.txt"},
        ]}]}], "external_keyboard_layouts": [{"path": r"layouts\custom.json"}]}
        decision = AdaptationDecision(OS_MACOS, "foreign_only", True)
        adapted, report = adapt_runtime(runtime, decision, OS_WINDOWS)
        actions = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actions[0]["value"], "ctrl+a")
        self.assertEqual(actions[1]["value"], "ctrl+a")
        self.assertEqual(actions[2]["path"], r"data\lines.txt")
        self.assertEqual(adapted["external_keyboard_layouts"], runtime["external_keyboard_layouts"])
        self.assertEqual(report.converted_keys, 1)
        self.assertEqual(report.converted_paths, 0)

    def test_key_hold_rows_are_parsed_and_exception_does_not_cross_rows(self):
        actions = [
            {"type": "key_hold", "edge": "down", "value": "alt"},
            {"type": "hotkey", "value": "tab"},
            {"type": "key_hold", "edge": "down", "button": "left", "value": "alt"},
            {"type": "key_hold", "edge": "invalid", "value": "alt"},
        ]
        adapted, _ = self.adapt(OS_WINDOWS, OS_MACOS, actions)
        actual = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actual[0]["value"], "option")
        self.assertEqual(actual[1]["value"], "tab")
        self.assertEqual(actual[2]["value"], "alt")
        self.assertEqual(actual[3]["value"], "alt")

    def test_action_types_are_trimmed_and_case_insensitive(self):
        actions = [
            {"type": " HOTKEY ", "value": "ctrl+x"},
            {"type": " KEY_HOLD ", "edge": "down", "value": "ctrl"},
            {"type": " FILE_LINE ", "path": r"data\rows.txt"},
        ]
        adapted, report = self.adapt(OS_WINDOWS, OS_MACOS, actions)
        actual = adapted["keymaps"][0]["triggers"][0]["actions"]
        self.assertEqual(actual[0]["value"], "command+x")
        self.assertEqual(actual[1]["value"], "command")
        self.assertEqual(actual[2]["path"], "data/rows.txt")
        self.assertEqual(report.converted_keys, 2)
        self.assertEqual(report.converted_paths, 1)

    def test_back_and_rewind_targets_follow_only_matching_triggers(self):
        runtime = {"keymaps": [
            {"id": "one", "triggers": [{"key": "windows", "actions": [
                {"type": "system", "op": " BACK ", "target": " WINDOWS "},
                {"type": "system", "op": "ReWiNd", "target": "windows"},
                {"type": "system", "op": "call", "target": "missing"},
            ]}]},
            {"id": "two", "triggers": [{"key": "x", "actions": [
                {"type": "system", "op": "back", "target": "windows"},
            ]}]},
        ]}
        adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        first = adapted["keymaps"][0]["triggers"][0]["actions"]
        second = adapted["keymaps"][1]["triggers"][0]["actions"]
        self.assertEqual(first[0]["target"], "command")
        self.assertEqual(first[1]["target"], "command")
        self.assertEqual(first[2]["target"], "missing")
        self.assertEqual(second[0]["target"], "windows")
        self.assertFalse(any(item.location.kind == "action" and item.value == "missing"
                             for item in report.skipped))

    def test_unchanged_values_keep_original_whitespace_and_casing(self):
        runtime = {"keymaps": [{"mappings": {"x": " Ctrl "}, "triggers": [
            {"key": " TAB ", "actions": [{"type": "hotkey", "value": "  tab  "}]},
        ]}]}
        adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        keymap = adapted["keymaps"][0]
        self.assertEqual(keymap["mappings"], {"x": " Ctrl "})
        self.assertEqual(keymap["triggers"][0]["key"], " TAB ")
        self.assertEqual(keymap["triggers"][0]["actions"][0]["value"], "  tab  ")
        self.assertEqual(report.converted_keys, 0)

    def test_collisions_are_local_to_each_list(self):
        runtime = {"keymaps": [{"mappings": {"windows": "x"}, "triggers": [
            {"key": "command", "actions": []},
        ]}], "keymap_switch_keys": {"command": "km"}}
        adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        self.assertEqual(adapted["keymaps"][0]["mappings"], {"command": "x"})
        self.assertEqual(adapted["keymaps"][0]["triggers"][0]["key"], "command")
        self.assertEqual(adapted["keymap_switch_keys"], {"command": "km"})
        self.assertFalse(any(item.reason == "overlap" for item in report.skipped))

    def test_malformed_or_missing_collections_are_tolerated(self):
        for runtime in ({}, {"keymaps": "invalid", "keymap_switch_keys": [],
                           "external_keyboard_layouts": "invalid"},
                        {"keymaps": [{"triggers": "invalid", "mappings": []}]}):
            with self.subTest(runtime=runtime):
                adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
                self.assertEqual(adapted, runtime)
                self.assertEqual(report.converted_keys, 0)
                self.assertEqual(report.converted_paths, 0)
                self.assertEqual(report.skipped, ())

    def test_empty_and_non_string_values_are_untouched_and_unreported(self):
        runtime = {
            "keymaps": [{"mappings": {"": 3, "x": 12}, "triggers": [{"key": "", "actions": [
                {"type": "hotkey", "value": "   "},
                {"type": "hotkey", "value": 12},
                {"type": "key_hold", "edge": "down", "value": 12},
                {"type": "system", "op": "call", "target": 12},
            ]}]}],
            "hook_keys_individual": True, "hook_stop_key": None, "hook_toggle_key": "",
        }
        adapted, report = adapt_runtime(runtime, AdaptationDecision(OS_WINDOWS, "all", False), OS_MACOS)
        self.assertEqual(adapted, runtime)
        self.assertEqual(report.converted_keys, 0)
        self.assertEqual(report.converted_paths, 0)
        self.assertEqual(report.skipped, ())

    def test_result_dataclasses_are_frozen(self):
        decision = AdaptationDecision(OS_WINDOWS, "all", False)
        location = ItemLocation("mapping")
        skipped = SkippedItem(location, "x", "unmapped")
        _, report = self.adapt(OS_WINDOWS, OS_MACOS, [])
        for instance, attribute, replacement in (
            (decision, "source_os", OS_MACOS),
            (location, "kind", "trigger"),
            (skipped, "value", "y"),
            (report, "converted_keys", 1),
        ):
            with self.subTest(instance=type(instance).__name__):
                with self.assertRaises(FrozenInstanceError):
                    setattr(instance, attribute, replacement)

    def test_exception_matches_unordered_aliases_and_collapsed_sides(self):
        for source, current, value, expected in (
            (OS_WINDOWS, OS_MACOS, "TAB+left_menu", "command+tab"),
            (OS_MACOS, OS_WINDOWS, "Q+right_cmd+left_control", "windows+l"),
        ):
            with self.subTest(value=value):
                adapted, report = self.adapt(source, current, [{"type": "hotkey", "value": value}])
                self.assertEqual(adapted["keymaps"][0]["triggers"][0]["actions"][0]["value"], expected)
                self.assertEqual(report.skipped, ())

    def test_each_unmapped_key_preserves_the_entire_value(self):
        for source, current, names in (
            (OS_WINDOWS, OS_MACOS, ("alt gr", "menu", "caps lock")),
            (OS_MACOS, OS_WINDOWS, ("fn", "left fn", "right fn")),
        ):
            for name in names:
                with self.subTest(source=source, name=name):
                    value = "ctrl+" + name + "+x"
                    adapted, report = self.adapt(source, current, [{"type": "hotkey", "value": value}])
                    actual = adapted["keymaps"][0]["triggers"][0]["actions"][0]["value"]
                    self.assertEqual(actual, value)
                    self.assertEqual([item.reason for item in report.skipped], ["unmapped"])


if __name__ == "__main__":
    unittest.main()
