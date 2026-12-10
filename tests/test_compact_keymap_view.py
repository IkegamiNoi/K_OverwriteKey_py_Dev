"""Validation and fitting tests for the compact keymap list height."""

import unittest

from keyseq.presentation.compact_keymap_view import (
    COMPACT_KEYMAP_VIEW_KEY,
    fit_keymap_list_height,
    parse_compact_keymap_view,
)


class CompactKeymapViewTests(unittest.TestCase):
    def test_key_and_valid_saved_heights(self):
        self.assertEqual(COMPACT_KEYMAP_VIEW_KEY, "compact_keymap_view")
        self.assertEqual(parse_compact_keymap_view({"height": 240}), 240)
        self.assertEqual(parse_compact_keymap_view({"height": 1}), 1)

    def test_invalid_saved_heights_use_default(self):
        for raw in (
            {"height": 0},
            {"height": -1},
            {"height": True},
            {"height": False},
            {"height": "240"},
            {},
            None,
            [],
            "invalid",
        ):
            with self.subTest(raw=raw):
                self.assertIsNone(parse_compact_keymap_view(raw))

    def test_fits_desired_height_inside_bounds(self):
        self.assertEqual(fit_keymap_list_height(200, 100, 300), 200)

    def test_clamps_below_minimum_and_above_maximum(self):
        self.assertEqual(fit_keymap_list_height(50, 100, 300), 100)
        self.assertEqual(fit_keymap_list_height(350, 100, 300), 300)

    def test_minimum_wins_when_maximum_is_below_it(self):
        self.assertEqual(fit_keymap_list_height(150, 200, 100), 200)


if __name__ == "__main__":
    unittest.main()
