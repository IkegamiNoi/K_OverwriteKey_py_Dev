"""Tests for bundled help content parsing and validation."""

import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import call, patch

import keyseq
from keyseq.presentation.help.help_targets import DIALOG_TARGETS
from keyseq.presentation.bundled_paths import (
    bundled_root,
    help_content_dir,
    help_content_path,
    license_path,
    third_party_dir,
)
from keyseq.presentation.help.help_content import (
    HelpBlock,
    HelpCategory,
    HelpContent,
    HelpItem,
    find_text_issues,
    item_plain_text,
    load_help_content,
    parse_help_content,
)
from keyseq.shared.i18n import (
    available_languages, current_language, fix_language, reset_for_tests,
)

fix_language("ja")


GUIDE_IDS = [
    "intro", "keymap_set", "keymap", "trigger", "sequence", "hook",
    "view_mode", "keyboard_ui", "screen_grid", "preset", "cleanup",
]
GUIDE_TITLES = [
    "はじめに", "構成セットとファイル", "キーマップ", "トリガー", "出力シーケンス",
    "フック", "表示の切替", "キーボードUI", "カーソルグリッド", "プリセット", "ファイルの整理",
]
FAQ_IDS = ["trouble", "limits", "save_files", "key_input"]


def valid_data() -> dict[str, object]:
    return {"format": 1, "tabs": {"guide": [], "faq": []}}


def category(identifier: str = "guide", *, items: list[object] | None = None) -> dict[str, object]:
    return {"id": identifier, "title": "見出し", "items": items or []}


def has_kana(value: str) -> bool:
    """Return whether display text contains hiragana or katakana."""
    return re.search(r"[\u3040-\u30fa\u30fd-\u30ff\u31f0-\u31ff\uff66-\uff9f]", value) is not None


def empty_help_strings(content: HelpContent) -> list[str]:
    """Return locations whose title, paragraph, or list text is empty or whitespace."""
    issues: list[str] = []
    for tab_name, groups in (("guide", content.guide), ("faq", content.faq)):
        for group in groups:
            if not group.title.strip():
                issues.append(f"{tab_name}.{group.id}.title")
            for item in group.items:
                item_path = f"{tab_name}.{group.id}.{item.id}"
                if not item.title.strip():
                    issues.append(f"{item_path}.title")
                for index, block in enumerate(item.body):
                    if block.kind == "p" and not block.text.strip():
                        issues.append(f"{item_path}.body[{index}].text")
                    if block.kind == "list":
                        for entry_index, text in enumerate(block.items):
                            if not text.strip():
                                issues.append(
                                    f"{item_path}.body[{index}].items[{entry_index}]"
                                )
    return issues


class HelpContentTest(unittest.TestCase):
    def test_dialog_targets_exist_in_bundled_guide(self) -> None:
        result = load_help_content()
        self.assertIsNotNone(result.content, result.error)
        assert result.content is not None
        identifiers = {category.id for category in result.content.guide}
        identifiers.update(item.id for category in result.content.guide
                           for item in category.items)
        for target in DIALOG_TARGETS:
            with self.subTest(target=target):
                self.assertIn(target, identifiers)

    def test_bundled_content_loads_with_expected_outline(self) -> None:
        result = load_help_content()
        self.assertIsNotNone(result.content)
        self.assertEqual(result.error, "")
        assert result.content is not None
        self.assertEqual(find_text_issues(result.content), [])
        self.assertEqual([item.id for item in result.content.guide], GUIDE_IDS)
        self.assertEqual([item.title for item in result.content.guide], GUIDE_TITLES)
        self.assertEqual([item.id for item in result.content.faq], FAQ_IDS)
        self.assertTrue(all(group.items for group in (*result.content.guide, *result.content.faq)))

    def test_bundled_english_content_loads_without_text_issues(self) -> None:
        result = load_help_content(help_content_path("en"))
        self.assertEqual(result.error, "")
        self.assertIsNotNone(result.content)
        assert result.content is not None
        self.assertEqual(find_text_issues(result.content), [])
        self.assertEqual(result.content.guide[0].title, "Getting started")

    def test_english_record_button_references_use_short_label(self) -> None:
        result = load_help_content(help_content_path("en"))
        self.assertIsNotNone(result.content, result.error)
        assert result.content is not None
        items = {item.id: item for group in (*result.content.guide, *result.content.faq)
                 for item in group.items}
        for identifier in ("intro.first_steps", "trigger.add", "key_input.record"):
            with self.subTest(identifier=identifier):
                text = item_plain_text(items[identifier])
                self.assertIn("Record key", text)
                self.assertNotIn("Record by pressing a key", text)

    def test_english_special_key_limits_explain_general_behavior_before_jis_examples(self) -> None:
        result = load_help_content(help_content_path("en"))
        self.assertIsNotNone(result.content, result.error)
        assert result.content is not None
        items = {item.id: item for group in result.content.faq for item in group.items}
        make_only = items["limits.make_only"]
        self.assertEqual(make_only.title, "Some special keys do not repeat")
        text = item_plain_text(make_only)
        self.assertIn("some special keys send only a key-down event", text)
        self.assertIn("do not repeat when held down", text)
        self.assertIn("a Trigger or Key Remap runs only once", text)
        self.assertIn("release and press the key again immediately", text)
        self.assertLess(text.index("may not take effect"), text.index("For example, JIS"))
        for term in ("Muhenkan (無変換)", "Henkan (変換)"):
            self.assertIn(term, text)
        layout_text = item_plain_text(items["limits.layout_names"])
        self.assertIn("only when you select the layout that defines them", layout_text)
        self.assertLess(layout_text.index("Keyboard-specific keys"), layout_text.index("For example"))
        for term in ("jis.json", "Muhenkan (無変換)", "Henkan (変換)",
                     "Hankaku / Zenkaku (半角 / 全角)"):
            self.assertIn(term, layout_text)
        self.assertIn("cannot be sent with the built-in US TKL layout", layout_text)

    def test_english_display_strings_contain_no_japanese(self) -> None:
        result = load_help_content(help_content_path("en"))
        self.assertIsNotNone(result.content, result.error)
        assert result.content is not None
        allowed_terms = ["無変換", "変換", "半角 / 全角"]
        all_values = []
        for group in (*result.content.guide, *result.content.faq):
            values = [group.title]
            for item in group.items:
                values.append(item.title)
                for block in item.body:
                    values.extend((block.text,) if block.kind == "p" else block.items)
            for value in values:
                all_values.append(value)
                checked_value = value
                # These Japanese terms match the key names shown in the UI.
                for term in allowed_terms:
                    checked_value = checked_value.replace(term, "")
                with self.subTest(category=group.id, text=value):
                    self.assertNotRegex(
                        checked_value,
                        r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff"
                        r"\uf900-\ufaff\uff66-\uff9f\U0001b000-\U0001b16f"
                        r"\U00020000-\U000323af]",
                    )
        for term in allowed_terms:
            with self.subTest(allowed_term=term):
                self.assertTrue(any(term in value for value in all_values), f"unused allowed term: {term}")

    def test_current_english_language_loads_bundled_english_content(self) -> None:
        previous_language = current_language()
        try:
            reset_for_tests()
            fix_language("en")
            result = load_help_content()
            expected = load_help_content(help_content_path("en"))
            self.assertEqual(result.error, "")
            self.assertIsNotNone(result.content)
            self.assertEqual(result.content, expected.content)
            assert result.content is not None
            self.assertEqual(result.content.guide[0].title, "Getting started")
        finally:
            reset_for_tests()
            fix_language(previous_language)

    def test_version_and_bundled_paths(self) -> None:
        root = bundled_root()
        self.assertEqual(keyseq.__version__, "0.1.0")
        self.assertTrue(license_path().is_file())
        self.assertTrue(help_content_path().is_file())
        self.assertTrue(help_content_dir().is_relative_to(root))
        self.assertTrue(help_content_path().is_relative_to(root))
        self.assertTrue(license_path().is_relative_to(root))
        self.assertTrue(third_party_dir().is_relative_to(root))

    def test_parse_rejects_invalid_root_format_and_tabs(self) -> None:
        for data in ([], {"format": 2, "tabs": {}}, {"format": True, "tabs": {}},
                     {"format": 1}, {"format": 1, "tabs": {"guide": "bad", "faq": []}}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_help_content(data)

    def test_validation_errors_keep_exact_japanese_text(self) -> None:
        invalid_id = valid_data()
        invalid_id["tabs"] = {
            "guide": [category(items=[{
                "id": "other.item", "title": "項目", "body": [],
            }])],
            "faq": [],
        }
        cases = (
            ([], "ルート は object でなければなりません"),
            ({"format": 2, "tabs": {}}, "format は整数の 1 でなければなりません"),
            ({"format": 1, "tabs": {}}, "tabs に guide と faq が必要です"),
            (invalid_id,
             'tabs.guide[0].items[0].id は "guide.名前" の形式でなければなりません'),
        )
        for data, expected in cases:
            with self.subTest(expected=expected), self.assertRaises(ValueError) as raised:
                parse_help_content(data)
            self.assertEqual(str(raised.exception), expected)

    def test_io_error_prefixes_keep_exact_japanese_text(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            bad_json = base / "bad.json"
            bad_json.write_text("{", encoding="utf-8")
            bad_utf8 = base / "utf8.json"
            bad_utf8.write_bytes(b"\xff")
            self.assertTrue(load_help_content(base / "missing.json").error.startswith(
                "ファイルを読み込めません: "
            ))
            self.assertTrue(load_help_content(bad_json).error.startswith(
                "JSON の形式が不正です: "
            ))
            self.assertTrue(load_help_content(bad_utf8).error.startswith(
                "UTF-8 として読み込めません: "
            ))

    def test_parse_rejects_empty_ids_bad_prefix_and_duplicates_across_tabs(self) -> None:
        cases = []
        data = valid_data()
        data["tabs"] = {"guide": [category("")], "faq": []}
        cases.append(data)
        data = valid_data()
        data["tabs"] = {"guide": [category(items=[{"id": "else.name", "title": "x", "body": []}])], "faq": []}
        cases.append(data)
        data = valid_data()
        data["tabs"] = {"guide": [category("same")], "faq": [category("same")]}
        cases.append(data)
        data = valid_data()
        duplicate_item = {"id": "guide.same", "title": "x", "body": []}
        data["tabs"] = {"guide": [category(items=[duplicate_item, duplicate_item])], "faq": []}
        cases.append(data)
        for data in cases:
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_help_content(data)

    def test_parse_rejects_bad_body_type_and_list_items(self) -> None:
        for body in ([{"type": "image"}], [{"type": "list", "items": []}],
                     [{"type": "list", "items": ["ok", 3]}]):
            data = valid_data()
            data["tabs"] = {"guide": [category(items=[{"id": "guide.one", "title": "x", "body": body}])], "faq": []}
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_help_content(data)

    def test_parse_builds_dataclasses_and_ignores_unknown_keys(self) -> None:
        data = {"format": 1, "unknown": True, "tabs": {
            "guide": [{"id": "guide", "title": "見出し", "items": [{
                "id": "guide.one", "title": "項目", "body": [
                    {"type": "p", "text": "段落", "unused": 1},
                    {"type": "list", "items": ["一", "二"]},
                ], "unused": "ignored",
            }]}], "faq": [], "unused": []}}
        result = parse_help_content(data)
        self.assertEqual(result.guide[0].items[0], HelpItem(
            "guide.one", "項目", (HelpBlock("p", "段落"), HelpBlock("list", items=("一", "二")))
        ))
        self.assertEqual(result.guide[0], HelpCategory("guide", "見出し", result.guide[0].items))
        self.assertEqual(result.faq, ())

    def test_load_returns_reason_for_io_json_utf8_and_schema_failures(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            missing = base / "missing.json"
            bad_json = base / "bad.json"
            bad_utf8 = base / "utf8.json"
            bad_schema = base / "schema.json"
            bad_json.write_text("{", encoding="utf-8")
            bad_utf8.write_bytes(b"\xff")
            bad_schema.write_text(json.dumps({"format": 9}), encoding="utf-8")
            for path in (missing, bad_json, bad_utf8, bad_schema):
                with self.subTest(path=path):
                    result = load_help_content(path)
                    self.assertIsNone(result.content)
                    self.assertTrue(result.error)

    def test_default_path_falls_back_in_language_order(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            source = base / "en.json"
            source.write_text(json.dumps(valid_data()), encoding="utf-8")
            with patch("keyseq.presentation.help.help_content.current_language", return_value="fr"), \
                    patch("keyseq.presentation.help.help_content.help_content_path",
                          side_effect=lambda lang: base / f"{lang}.json") as paths:
                self.assertIsNotNone(load_help_content().content)
                self.assertEqual(paths.call_args_list, [call("fr"), call("en")])
                source.write_text("{}", encoding="utf-8")
                (base / "ja.json").write_text(json.dumps(valid_data()), encoding="utf-8")
                paths.reset_mock()
                self.assertIsNotNone(load_help_content().content)
                self.assertEqual(paths.call_args_list, [call("fr"), call("en"), call("ja")])

    def test_all_fail_returns_first_reason_and_deduplicates_languages(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            for language, expected in (("fr", ["fr", "en", "ja"]),
                                       ("ja", ["ja", "en"]), ("en", ["en", "ja"])):
                with self.subTest(language=language), \
                        patch("keyseq.presentation.help.help_content.current_language", return_value=language), \
                        patch("keyseq.presentation.help.help_content.help_content_path",
                              side_effect=lambda lang: base / f"{lang}.json") as paths:
                    result = load_help_content()
                    self.assertIsNone(result.content)
                    self.assertEqual(result.error, load_help_content(base / f"{language}.json").error)
                    self.assertEqual(paths.call_args_list, [call(lang) for lang in expected])

    def test_explicit_path_does_not_fall_back(self) -> None:
        with tempfile.TemporaryDirectory() as folder, \
                patch("keyseq.presentation.help.help_content.help_content_path") as paths:
            result = load_help_content(Path(folder) / "missing.json")
            self.assertIsNone(result.content)
            paths.assert_not_called()

    def test_item_plain_text_joins_blocks_and_list_entries(self) -> None:
        item = HelpItem("guide.one", "題", (
            HelpBlock("p", "段落"), HelpBlock("list", items=("一", "二")), HelpBlock("p", "末尾")
        ))
        self.assertEqual(item_plain_text(item), "段落\n一\n二\n末尾")

    def test_text_issue_detection(self) -> None:
        def content(text: str) -> HelpContent:
            return HelpContent((HelpCategory("g", text, (
                HelpItem("g.x", "項目", (HelpBlock("p", text),)),
            )),), ())

        for invalid in ("が", "ｶﾞ", "\u3099"):
            with self.subTest(invalid=invalid):
                self.assertTrue(find_text_issues(content(invalid)))
        self.assertEqual(find_text_issues(content("日本語 ß ㍿")), [])

    def test_bundled_help_languages_match_catalog_languages(self) -> None:
        root = Path(__file__).resolve().parents[1]
        locale_codes = {path.stem for path in (root / "keyseq/shared/i18n/locales").glob("*.json")}
        help_codes = {
            path.stem.removeprefix("help_")
            for path in help_content_dir().glob("help_*.json")
        }
        self.assertEqual(help_codes, locale_codes)

    def test_non_japanese_content_preserves_japanese_structure(self) -> None:
        japanese = json.loads(help_content_path("ja").read_text(encoding="utf-8"))

        def compare(source: object, translated: object, key: str = "") -> None:
            if isinstance(source, dict):
                self.assertIsInstance(translated, dict)
                self.assertEqual(list(source), list(translated))
                for name, value in source.items():
                    child_key = f"{key}.{name}" if key else name
                    with self.subTest(key=child_key):
                        compare(value, translated[name], child_key)
            elif isinstance(source, list):
                self.assertIsInstance(translated, list)
                self.assertEqual(len(source), len(translated))
                for index, (original, translation) in enumerate(zip(source, translated)):
                    child_key = f"{key}[{index}]"
                    with self.subTest(key=child_key):
                        compare(original, translation, child_key)
            elif key.rsplit(".", 1)[-1].split("[", 1)[0] in ("title", "text", "items"):
                self.assertIsInstance(translated, str)
            else:
                self.assertEqual(source, translated)

        for language, _ in available_languages():
            if language == "ja":
                continue
            with self.subTest(language=language):
                translated = json.loads(help_content_path(language).read_text(encoding="utf-8"))
                compare(japanese, translated)

    def test_all_bundled_help_has_no_text_issues_or_kana_in_translations(self) -> None:
        for language, _ in available_languages():
            with self.subTest(language=language):
                result = load_help_content(help_content_path(language))
                self.assertEqual(result.error, "")
                self.assertIsNotNone(result.content)
                assert result.content is not None
                self.assertEqual(find_text_issues(result.content), [])
                if language == "ja":
                    continue
                values = []
                for group in (*result.content.guide, *result.content.faq):
                    values.append(group.title)
                    for item in group.items:
                        values.append(item.title)
                        for block in item.body:
                            values.extend((block.text,) if block.kind == "p" else block.items)
                for value in values:
                    with self.subTest(language=language, text=value):
                        self.assertFalse(has_kana(value))

    def test_kana_check_detects_small_invalid_text(self) -> None:
        self.assertTrue(has_kana("ほぞん"))
        self.assertFalse(has_kana("保存・终止"))

    def test_all_bundled_help_strings_are_nonempty(self) -> None:
        for language, _ in available_languages():
            with self.subTest(language=language):
                result = load_help_content(help_content_path(language))
                self.assertEqual(result.error, "")
                self.assertIsNotNone(result.content)
                assert result.content is not None
                self.assertEqual(empty_help_strings(result.content), [])

    def test_empty_help_string_check_detects_paragraph_and_list_blanks(self) -> None:
        def content(block: HelpBlock) -> HelpContent:
            return HelpContent((HelpCategory("g", "見出し", (
                HelpItem("g.x", "項目", (block,)),
            )),), ())

        self.assertEqual(
            empty_help_strings(content(HelpBlock("p", "  "))),
            ["guide.g.g.x.body[0].text"],
        )
        self.assertEqual(
            empty_help_strings(content(HelpBlock("list", items=("記載", "\t")))),
            ["guide.g.g.x.body[0].items[1]"],
        )


if __name__ == "__main__":
    unittest.main()
