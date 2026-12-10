import unittest

from keyseq.presentation.compact_header_view import (
    COMPACT_HEADER_VIEW_KEY,
    parse_compact_header_view,
)


class ParseCompactHeaderViewTests(unittest.TestCase):
    def test_constant_and_valid_values(self):
        self.assertEqual(COMPACT_HEADER_VIEW_KEY, "compact_header_view")
        self.assertEqual(
            parse_compact_header_view({"hook": False, "display": True}),
            {"hook": False, "display": True, "keymap": False},
        )
        self.assertEqual(
            parse_compact_header_view({"hook": False, "display": False}),
            {"hook": False, "display": False, "keymap": False},
        )

    def test_non_dictionary_values_open_hook_and_display_and_close_keymap(self):
        for raw in (None, [], "invalid"):
            with self.subTest(raw=raw):
                self.assertEqual(
                    parse_compact_header_view(raw),
                    {"hook": True, "display": True, "keymap": False},
                )

    def test_missing_and_invalid_values_default_independently(self):
        self.assertEqual(
            parse_compact_header_view({}),
            {"hook": True, "display": True, "keymap": False},
        )
        for invalid in ("x", 1, None):
            with self.subTest(invalid=invalid):
                self.assertEqual(
                    parse_compact_header_view({"hook": False, "display": invalid}),
                    {"hook": False, "display": True, "keymap": False},
                )
                self.assertEqual(
                    parse_compact_header_view({"hook": invalid, "display": False}),
                    {"hook": True, "display": False, "keymap": False},
                )

    def test_unknown_keys_are_ignored(self):
        self.assertEqual(
            parse_compact_header_view({"hook": False, "other": False}),
            {"hook": False, "display": True, "keymap": False},
        )

    def test_keymap_accepts_only_boolean_values_and_defaults_closed(self):
        self.assertEqual(
            parse_compact_header_view({"keymap": True}),
            {"hook": True, "display": True, "keymap": True},
        )
        self.assertEqual(
            parse_compact_header_view({"keymap": False}),
            {"hook": True, "display": True, "keymap": False},
        )
        for invalid in ("x", 1, None):
            with self.subTest(invalid=invalid):
                self.assertEqual(
                    parse_compact_header_view({"keymap": invalid}),
                    {"hook": True, "display": True, "keymap": False},
                )


if __name__ == "__main__":
    unittest.main()
