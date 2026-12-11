"""Catalog behavior without an App or a real user configuration."""

import ast
from concurrent.futures import ThreadPoolExecutor
import json
from string import Formatter
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from keyseq.shared.i18n import (
    available_languages, current_language, fix_language, reset_for_tests,
    resolve_language, set_language, tr, tr_in,
)

fix_language("ja")


def catalog_translation_issues(
    source: dict[str, object], translated: dict[str, object],
    japanese_allowed: set[str],
) -> list[tuple[str, str]]:
    """Return key-specific problems in a translated bundled catalog."""
    issues: list[tuple[str, str]] = []
    if source.keys() != translated.keys():
        issues.append(("_keys", "catalog keys differ"))
    if list(source) != list(translated):
        issues.append(("_keys", "catalog key order differs"))

    formatter = Formatter()
    for key in source.keys() & translated.keys() - {"_meta"}:
        source_value = source[key]
        translated_value = translated[key]
        if not isinstance(source_value, str) or not isinstance(translated_value, str):
            issues.append((key, "catalog value is not a string"))
            continue
        if not translated_value.strip():
            issues.append((key, "catalog value is empty"))
        try:
            source_fields = {
                (name, conversion, spec)
                for _, name, spec, conversion in formatter.parse(source_value)
                if name is not None
            }
            translated_fields = {
                (name, conversion, spec)
                for _, name, spec, conversion in formatter.parse(translated_value)
                if name is not None
            }
        except ValueError:
            issues.append((key, "catalog placeholder is malformed"))
        else:
            if source_fields != translated_fields:
                issues.append((key, "catalog placeholders differ"))
        if ("…" in source_value) != ("…" in translated_value):
            issues.append((key, "ellipsis presence differs"))
        if key not in japanese_allowed and re.search(
            r"[\u3040-\u30fa\u30fd-\u30ff\u31f0-\u31ff\uff66-\uff9f]", translated_value,
        ):
            issues.append((key, "translated value contains kana"))
    return issues


class I18nTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.locales = Path(folder.name)
        reset_for_tests(self.locales)
        self.addCleanup(self.restore_language)
        self.write("ja", {"both": "JA", "ja_only": "Japanese", "bad": "valid"})
        self.write("en", {"both": "EN", "en_only": "English", "bad": 42})
        self.write("fr", {"both": "FR"})

    @staticmethod
    def restore_language() -> None:
        reset_for_tests()
        fix_language("ja")

    def write(self, code: str, values: dict, name: object = "Name") -> None:
        data = {"_meta": {"name": name}, **values}
        (self.locales / f"{code}.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8",
        )

    def test_default_before_language_selection_is_ja(self) -> None:
        self.assertEqual(current_language(), "ja")
        self.assertEqual(tr("both"), "JA")

    def test_selected_then_en_then_ja_then_key(self) -> None:
        set_language("fr")
        self.assertEqual(tr("both"), "FR")
        self.assertEqual(tr("en_only"), "English")
        self.assertEqual(tr("ja_only"), "Japanese")
        with self.assertLogs(level="WARNING"):
            self.assertEqual(tr("unknown"), "unknown")

    def test_ja_takes_priority_over_en(self) -> None:
        set_language("ja")
        self.assertEqual(tr("both"), "JA")
        self.assertEqual(tr("en_only"), "English")

    def test_missing_key_warns_once_across_languages(self) -> None:
        with patch("logging.warning") as warning:
            self.assertEqual(tr("missing"), "missing")
            self.assertEqual(tr_in("en", "missing"), "missing")
            warning.assert_called_once()
        reset_for_tests(self.locales)
        with patch("logging.warning") as warning:
            tr("missing")
            warning.assert_called_once()

    def test_formatting_and_positional_only_names(self) -> None:
        self.write("ja", {
            "greeting": "Hello {name}", "key_param": "{key}",
            "lang_param": "{lang}", "brace": "literal {", "broken": "{name",
        })
        self.write("en", {"lang_param": "{lang}"})
        self.assertEqual(tr("greeting", name="Alice"), "Hello Alice")
        self.assertEqual(tr("key_param", key="x"), "x")
        self.assertEqual(tr_in("en", "lang_param", lang="x"), "x")
        self.assertEqual(tr("brace"), "literal {")
        for key in ("greeting", "broken"):
            with self.subTest(key=key), self.assertLogs(level="WARNING"):
                self.assertEqual(tr(key, unused="x"), self.read_ja()[key])

    def read_ja(self) -> dict:
        return json.loads((self.locales / "ja.json").read_text(encoding="utf-8"))

    def test_nonstring_value_falls_back_for_that_key_only(self) -> None:
        set_language("en")
        self.assertEqual(tr("bad"), "valid")
        self.assertEqual(tr("both"), "EN")

    def test_fix_blocks_set_and_tr_in_does_not_change_language(self) -> None:
        fix_language("ja")
        set_language("en")
        self.assertEqual(tr_in("en", "both"), "EN")
        self.assertEqual(current_language(), "ja")
        self.assertEqual(tr("both"), "JA")
        reset_for_tests(self.locales)
        set_language("en")
        self.assertEqual(current_language(), "en")

    def test_available_languages_order_and_validation(self) -> None:
        self.write("pt-br", {}, "Portuguese")
        self.write("aa", {}, "First")
        for code in ("UPPER", "_hidden", "a--b", "-bad", "bad-"):
            self.write(code, {})
        self.write("bad-meta", {}, 3)
        for code, contents in (("broken", "{"), ("array", "[]"),
                               ("no-meta", "{}"), ("meta-array", '{"_meta": []}')):
            (self.locales / f"{code}.json").write_text(contents, encoding="utf-8")
        (self.locales / "utf8.json").write_bytes(b"\xff")
        with self.assertLogs(level="WARNING"):
            self.assertEqual(available_languages(), [
                ("ja", "Name"), ("en", "Name"), ("aa", "First"),
                ("fr", "Name"), ("pt-br", "Portuguese"),
            ])

    def test_invalid_catalog_is_excluded_from_translation(self) -> None:
        self.write("fr", {"both": "invalid catalog"}, None)
        with self.assertLogs(level="WARNING"):
            self.assertEqual(tr_in("fr", "both"), "EN")

    def test_missing_en_and_invalid_ja_return_key(self) -> None:
        (self.locales / "en.json").unlink()
        (self.locales / "ja.json").write_text("[]", encoding="utf-8")
        with self.assertLogs(level="WARNING"):
            self.assertEqual(tr_in("en", "both"), "both")

    def test_resolve_saved_values(self) -> None:
        for value in (None, 1, True, [], {}, "unknown", "JA", ""):
            with self.subTest(value=value):
                self.assertEqual(resolve_language(value), "en")
        for value in ("ja", "en", "fr"):
            self.assertEqual(resolve_language(value), value)
        self.assertEqual(current_language(), "ja")

    def test_loads_lazily_and_caches_per_language(self) -> None:
        self.write("ja", {"both": "before first use"})
        self.assertEqual(tr("both"), "before first use")
        self.write("ja", {"both": "after first use"})
        self.assertEqual(tr("both"), "before first use")
        self.assertEqual(tr_in("en", "both"), "EN")

    def test_concurrent_first_reads(self) -> None:
        with ThreadPoolExecutor(max_workers=8) as executor:
            values = list(executor.map(lambda _: tr("both"), range(32)))
        self.assertEqual(values, ["JA"] * 32)

    def test_bundled_catalogs_have_valid_keys_placeholders_and_names(self) -> None:
        reset_for_tests()
        languages = available_languages()
        self.assertEqual(languages[:2], [("ja", "日本語"), ("en", "English")])
        root = Path(__file__).resolve().parents[1] / "keyseq/shared/i18n/locales"
        self.assertEqual(
            {code for code, _ in languages},
            {path.stem for path in root.glob("*.json")},
        )
        ja = json.loads((root / "ja.json").read_text(encoding="utf-8"))
        # Keep the bilingual language selector and the author's copyright credit.
        japanese_allowed = {"help.license.header", "help.version.content"}
        formatter = Formatter()
        catalogs = {
            code: json.loads((root / f"{code}.json").read_text(encoding="utf-8"))
            for code, _ in languages
        }
        for code, catalog in catalogs.items():
            with self.subTest(language=code):
                self.assertIsInstance(catalog["_meta"]["name"], str)
                self.assertTrue(all(isinstance(value, str) for key, value in catalog.items()
                                    if key != "_meta"))
            if code != "ja":
                issues = catalog_translation_issues(ja, catalog, japanese_allowed)
                for key, issue in issues:
                    with self.subTest(language=code, key=key, issue=issue):
                        self.fail(issue)
                for key in catalog.keys() & ja.keys() - {"_meta"}:
                    with self.subTest(language=code, key=key):
                        if code == "en" and key not in japanese_allowed:
                            self.assertNotRegex(
                                catalog[key], r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]",
                            )
                        self.assertEqual("…" in ja[key], "…" in catalog[key])
        for key, value in ja.items():
            if key == "_meta":
                continue
            with self.subTest(key=key):
                params = {name: "VALUE" for _, name, _, _ in formatter.parse(value)
                          if name is not None}
                self.assertEqual(tr(key, **params), value.format_map(params))

    def test_bundled_english_feature_names_and_capture_labels(self) -> None:
        reset_for_tests()
        expected = {
            "hook_button.capture_idle": "Record key",
            "hook_button.capture_active": "Recording… (Esc)",
            "menu.settings.preset_edit": "Edit Presets…",
            "preset_manager.delete.one": "Delete the selected Preset?",
            "preset_manager.individual": "Use as a Profile Preset",
            "keymap_edit.grid_enabled": "Use Cursor Grid",
            "view.sequence.title": "Output Sequence (selected Trigger contents)",
            "view.display.always_on_top": "Always on Top",
            "quarantine_manage.delete_irreversible": "This action cannot be undone.",
            "application.save_plan_execution.action_invalid": "Invalid save action: x:y.",
        }
        for key, text in expected.items():
            with self.subTest(key=key):
                self.assertEqual(tr_in("en", key, kind="x", key="y"), text)

    def test_shared_imports_only_standard_library_or_relative_modules(self) -> None:
        root = Path(__file__).resolve().parents[1] / "keyseq/shared/i18n"
        for path in root.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    with self.subTest(path=path, module=name):
                        self.assertFalse(name == "keyseq" or name.startswith("keyseq."))

    def test_catalog_translation_checks_detect_small_invalid_catalogs(self) -> None:
        source = {"_meta": {"name": "日本語"}, "text": "値 {name}", "plain": "保存"}
        cases = (
            ({"_meta": {"name": "Test"}, "plain": "Save"}, "_keys", "catalog keys differ"),
            ({"_meta": {"name": "Test"}, "text": "Value", "plain": "Save"},
             "text", "catalog placeholders differ"),
            ({"_meta": {"name": "Test"}, "text": "Value {name}", "plain": "ほぞん"},
             "plain", "translated value contains kana"),
        )
        for translated, expected_key, expected_issue in cases:
            with self.subTest(key=expected_key):
                self.assertIn(
                    (expected_key, expected_issue),
                    catalog_translation_issues(source, translated, set()),
                )

    def test_bundled_language_menu_label_is_english_in_every_language(self) -> None:
        reset_for_tests()
        for language, _ in available_languages():
            with self.subTest(language=language):
                self.assertEqual(tr_in(language, "menu.settings.language"), "Language")


if __name__ == "__main__":
    unittest.main()
