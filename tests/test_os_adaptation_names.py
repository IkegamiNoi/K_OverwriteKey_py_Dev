import unittest

from keyseq.domain.os_adaptation import (
    HOTKEY_EXCEPTIONS,
    MAC_ONLY_MODIFIER_NAMES,
    OS_MACOS,
    OS_WINDOWS,
    OUTPUT_KEY_TABLES,
    PRESS_KEY_TABLES,
    UNMAPPED_HOTKEYS,
    UNMAPPED_KEYS,
    WINDOWS_ONLY_MODIFIER_NAMES,
    canonical_key_name,
    collapse_key_side,
    foreign_key_names,
    other_os,
    parse_source_os,
)


class OSAdaptationNamesTest(unittest.TestCase):
    def test_parse_source_os(self):
        for value, expected in (
            (" WINDOWS ", OS_WINDOWS),
            ("MacOS", OS_MACOS),
            ("macos", OS_MACOS),
            ("linux", None),
            (None, None),
            (1, None),
        ):
            with self.subTest(value=value):
                self.assertEqual(parse_source_os(value), expected)

    def test_other_os(self):
        self.assertEqual(other_os(OS_WINDOWS), OS_MACOS)
        self.assertEqual(other_os(OS_MACOS), OS_WINDOWS)

    def test_canonical_aliases_and_normalization(self):
        expected = {
            "win": "windows",
            "left_win": "left windows",
            "right win": "right windows",
            "left menu": "left alt",
            "right_menu": "right alt",
            "cmd": "command",
            "left_cmd": "left command",
            "right cmd": "right command",
            "control": "ctrl",
            "left_control": "left ctrl",
            "right control": "right ctrl",
            "altgr": "alt gr",
            "  LEFT_WINDOWS  ": "left windows",
        }
        for original, canonical in expected.items():
            with self.subTest(original=original):
                self.assertEqual(canonical_key_name(original), canonical)

    def test_press_tables_are_bidirectional(self):
        self.assertEqual(
            PRESS_KEY_TABLES[OS_WINDOWS],
            {
                "windows": "command",
                "left windows": "left command",
                "right windows": "right command",
                "alt": "option",
                "left alt": "left option",
                "right alt": "right option",
            },
        )
        self.assertEqual(
            PRESS_KEY_TABLES[OS_MACOS],
            {
                "command": "windows",
                "left command": "left windows",
                "right command": "right windows",
                "option": "alt",
                "left option": "left alt",
                "right option": "right alt",
            },
        )

    def test_output_tables_preserve_mac_ctrl_asymmetry(self):
        self.assertEqual(
            OUTPUT_KEY_TABLES[OS_WINDOWS],
            {
                "ctrl": "command",
                "left ctrl": "left command",
                "right ctrl": "right command",
                "alt": "option",
                "left alt": "left option",
                "right alt": "right option",
                "windows": "ctrl",
                "left windows": "left ctrl",
                "right windows": "right ctrl",
            },
        )
        self.assertEqual(
            OUTPUT_KEY_TABLES[OS_MACOS],
            {
                "command": "ctrl",
                "left command": "left ctrl",
                "right command": "right ctrl",
                "option": "alt",
                "left option": "left alt",
                "right option": "right alt",
            },
        )

    def test_hotkey_exception_rows_and_unmapped_combinations(self):
        self.assertEqual(
            HOTKEY_EXCEPTIONS[OS_WINDOWS],
            {
                frozenset(("alt", "tab")): "command+tab",
                frozenset(("alt", "f4")): "command+q",
                frozenset(("windows", "s")): "command+space",
                frozenset(("windows", "l")): "ctrl+command+q",
                frozenset(("windows", "e")): "option+command+space",
            },
        )
        self.assertEqual(
            HOTKEY_EXCEPTIONS[OS_MACOS],
            {
                frozenset(("command", "tab")): "alt+tab",
                frozenset(("command", "q")): "alt+f4",
                frozenset(("command", "space")): "windows+s",
                frozenset(("ctrl", "command", "q")): "windows+l",
                frozenset(("option", "command", "space")): "windows+e",
            },
        )
        self.assertEqual(UNMAPPED_HOTKEYS[OS_WINDOWS], frozenset({frozenset(("windows", "d"))}))
        self.assertEqual(UNMAPPED_HOTKEYS[OS_MACOS], frozenset())

    def test_unmapped_key_sets(self):
        self.assertEqual(UNMAPPED_KEYS[OS_WINDOWS], frozenset({"alt gr", "menu", "caps lock"}))
        self.assertEqual(
            UNMAPPED_KEYS[OS_MACOS],
            frozenset({"fn", "left fn", "right fn"}),
        )

    def test_backend_rejection_sets_match_historical_values(self):
        self.assertEqual(
            MAC_ONLY_MODIFIER_NAMES,
            frozenset(
                {
                    "command", "left command", "right command", "cmd", "option",
                    "left option", "right option",
                }
            ),
        )
        self.assertEqual(
            WINDOWS_ONLY_MODIFIER_NAMES,
            frozenset(
                {
                    "windows", "left windows", "right windows", "win", "left win",
                    "right win", "alt", "left alt", "right alt", "left menu",
                }
            ),
        )
        self.assertEqual(foreign_key_names(OS_WINDOWS), MAC_ONLY_MODIFIER_NAMES)
        self.assertEqual(foreign_key_names(OS_MACOS), WINDOWS_ONLY_MODIFIER_NAMES)

    def test_collapse_key_side(self):
        self.assertEqual(collapse_key_side("left ctrl"), "ctrl")
        self.assertEqual(collapse_key_side("right_option"), "option")
        self.assertEqual(collapse_key_side("TAB"), "tab")


if __name__ == "__main__":
    unittest.main()
