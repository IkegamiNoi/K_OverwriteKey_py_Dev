"""Presentation formatting tests for import OS adaptation."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from keyseq.domain.os_adaptation import (
    AdaptationReport,
    AdaptationDecision,
    ItemLocation,
    SkippedItem,
    REASON_ABSOLUTE_PATH,
    REASON_HOTKEY_SYNTAX,
    REASON_OVERLAP,
    REASON_UNMAPPED,
)
from keyseq.presentation.controllers.config_io import import_os_adaptation
from keyseq.shared.i18n import fix_language, tr

fix_language("en")


class ImportOsAdaptationReportTests(unittest.TestCase):
    def test_current_os_name_uses_backend_platform_key(self):
        for platform_key, expected in (("win32", "windows"), ("darwin", "macos"), ("linux", "")):
            with self.subTest(platform=platform_key), patch.object(
                import_os_adaptation,
                "get_backend",
                return_value=SimpleNamespace(platform_key=platform_key),
            ):
                self.assertEqual(import_os_adaptation.current_os_name(), expected)

    def test_format_report_with_counts_only(self):
        report = AdaptationReport(converted_keys=4, converted_paths=2, skipped=())

        self.assertEqual(
            import_os_adaptation.format_adaptation_report(report),
            tr("config_io.import_os.counts", keys=4, paths=2),
        )

    def test_format_report_lists_locations_and_reasons(self):
        skipped = (
            SkippedItem(ItemLocation("mapping", "map-id", "Main"), "alt gr", REASON_UNMAPPED),
            SkippedItem(ItemLocation("trigger", "map-id", "Main", "f1"), "menu", REASON_UNMAPPED),
            SkippedItem(ItemLocation("action", "map-id", "Main", "f1", 2), "bad+", REASON_HOTKEY_SYNTAX),
            SkippedItem(ItemLocation("switch_key"), "windows", REASON_OVERLAP),
            SkippedItem(ItemLocation("stop_key"), "windows", REASON_UNMAPPED),
            SkippedItem(ItemLocation("toggle_key"), "windows", REASON_OVERLAP),
            SkippedItem(ItemLocation("action", "map-id", "Main", "f1", 3), "C:/file.txt", REASON_ABSOLUTE_PATH),
        )
        report = AdaptationReport(converted_keys=3, converted_paths=1, skipped=skipped)
        rendered = import_os_adaptation.format_adaptation_report(report)
        expected_locations = (
            tr("config_io.import_os.location.mapping", name="Main"),
            tr("config_io.import_os.location.trigger", name="Main", key="f1"),
            tr("config_io.import_os.location.action", name="Main", key="f1", line=2),
            tr("config_io.import_os.location.switch_key"),
            tr("config_io.import_os.location.stop_key"),
            tr("config_io.import_os.location.toggle_key"),
            tr("config_io.import_os.location.action", name="Main", key="f1", line=3),
        )
        expected_reasons = (
            tr("config_io.import_os.reason.unmapped"),
            tr("config_io.import_os.reason.unmapped"),
            tr("config_io.import_os.reason.hotkey_syntax"),
            tr("config_io.import_os.reason.overlap"),
            tr("config_io.import_os.reason.unmapped"),
            tr("config_io.import_os.reason.overlap"),
            tr("config_io.import_os.reason.absolute_path"),
        )

        self.assertIn(tr("config_io.import_os.counts", keys=3, paths=1), rendered)
        for item, location, reason in zip(skipped, expected_locations, expected_reasons):
            expected_line = tr(
                "config_io.import_os.skipped_item",
                location=location,
                value=item.value,
                reason=reason,
            )
            with self.subTest(location=item.location.kind, reason=item.reason):
                self.assertIn(expected_line, rendered)

    def test_format_report_uses_keymap_id_when_label_is_empty(self):
        item = SkippedItem(ItemLocation("mapping", "map-id"), "menu", REASON_UNMAPPED)
        report = AdaptationReport(converted_keys=0, converted_paths=0, skipped=(item,))

        expected_location = tr("config_io.import_os.location.mapping", name="map-id")
        expected_line = tr(
            "config_io.import_os.skipped_item",
            location=expected_location,
            value="menu",
            reason=tr("config_io.import_os.reason.unmapped"),
        )
        self.assertIn(expected_line, import_os_adaptation.format_adaptation_report(report))

    def test_format_report_limits_skipped_items_to_ten(self):
        skipped = tuple(
            SkippedItem(ItemLocation("switch_key"), f"key-{index}", REASON_UNMAPPED)
            for index in range(12)
        )
        report = AdaptationReport(converted_keys=0, converted_paths=0, skipped=skipped)
        rendered = import_os_adaptation.format_adaptation_report(report)

        self.assertIn(tr("config_io.import_os.more", count=2), rendered)
        self.assertEqual(len(rendered.splitlines()), 12)
        self.assertIn("key-9", rendered)
        self.assertNotIn("key-10", rendered)
        self.assertNotIn("key-11", rendered)

    def test_confirm_adaptation_prompts_for_created_and_inferred_source_os(self):
        title = tr("config_io.import_os.title")
        outcomes = (True, False, None)
        for inferred, prompt_key in ((False, "prompt_created"), (True, "prompt_inferred")):
            decision = AdaptationDecision("windows", "all", inferred)
            expected_message = tr(
                f"config_io.import_os.{prompt_key}",
                source_os=tr("config_io.import_os.os.windows"),
                current_os=tr("config_io.import_os.os.macos"),
            )
            for outcome in outcomes:
                with self.subTest(inferred=inferred, outcome=outcome), patch.object(
                    import_os_adaptation.messagebox, "askyesnocancel", return_value=outcome
                ) as ask:
                    self.assertIs(import_os_adaptation.confirm_adaptation(decision, "macos"), outcome)
                ask.assert_called_once_with(title, expected_message)

    def test_format_report_escapes_newlines_in_values_and_locations(self):
        skipped = (
            SkippedItem(ItemLocation("action", "map-id", "Main", "f1", 1), "/Users/a\nb.txt", REASON_ABSOLUTE_PATH),
            SkippedItem(ItemLocation("trigger", "map-id", "Main", "f1\nshift"), "menu", REASON_UNMAPPED),
        )
        report = AdaptationReport(converted_keys=0, converted_paths=0, skipped=skipped)

        rendered = import_os_adaptation.format_adaptation_report(report)

        self.assertEqual(len(rendered.splitlines()), 3)
        self.assertIn("\\n", rendered)


if __name__ == "__main__":
    unittest.main()
