import ast
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import patch

from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.keyboard_layouts import load_layout_from_json
from keyseq.presentation.welcome import (
    LANGUAGE_LAYOUT_IDS, WELCOME_LAYOUTS, WelcomeResult, estimate_layout_id,
    external_layout_entries, is_first_launch, run_first_launch_welcome,
)
from keyseq.shared.i18n import available_languages


class FirstLaunchTest(unittest.TestCase):
    def test_estimate_layout_id(self):
        for language, expected in (("ja", "jis"), ("en", "us_tkl"), ("zz", "us_tkl")):
            with self.subTest(language=language):
                self.assertEqual(estimate_layout_id(language), expected)

    def test_first_launch_requires_both_startup_paths_to_be_absent(self):
        for existing in (None, "config/config.json", "settings/startup.json"):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as root:
                paths = ConfigPaths(
                    base_dir=root, config_root=str(Path(root) / "config"),
                    user_root=str(Path(root) / "config/user"), config_service=None,
                )
                if existing is not None:
                    target = Path(root) / existing
                    target.parent.mkdir(parents=True)
                    target.touch()
                self.assertEqual(is_first_launch(paths), existing is None)

    def test_run_waits_for_window_opened_in_current_language(self):
        # 窓（Tk）は作らずに、窓を今の言語で開き、閉じるまで待って結果を返すことを確かめる。
        for language in ("ja", "en"):
            expected = WelcomeResult(language, estimate_layout_id(language), "sample")
            opened = []

            class FakeWindow:
                def __init__(self, app, *, language):
                    opened.append((app, language))
                    self.result = expected

            class FakeApp:
                def __init__(self):
                    self.waited = []

                def wait_window(self, window):
                    self.waited.append(window)

            app = FakeApp()
            with self.subTest(language=language), patch(
                "keyseq.presentation.welcome.first_launch.current_language", return_value=language,
            ), patch("keyseq.presentation.welcome.first_launch.WelcomeWindow", FakeWindow):
                result = run_first_launch_welcome(app)
                self.assertEqual(opened, [(app, language)])
                self.assertEqual(len(app.waited), 1)
                self.assertIs(result, expected)
                with self.assertRaises(FrozenInstanceError):
                    result.start = "empty"

    def test_external_layout_entries_return_independent_registrations(self):
        for layout_id, expected in (
            ("jis", [{"path": "user/keylayout/jis.json"}]), ("us_tkl", []), ("unknown", []),
        ):
            with self.subTest(layout_id=layout_id):
                entries = external_layout_entries(layout_id)
                other = external_layout_entries(layout_id)
                self.assertEqual(entries, expected)
                self.assertIsNot(entries, other)
                if entries:
                    entries[0]["path"] = "changed"
                entries.append({"path": "extra"})
                self.assertEqual(other, expected)
                self.assertEqual(external_layout_entries(layout_id), expected)

    def test_welcome_layout_table_and_language_mappings_are_valid(self):
        layout_ids = [layout.layout_id for layout in WELCOME_LAYOUTS]
        self.assertEqual(len(layout_ids), len(set(layout_ids)))
        languages = dict(available_languages())
        for language, layout_id in LANGUAGE_LAYOUT_IDS.items():
            with self.subTest(language=language):
                self.assertIn(language, languages)
                self.assertIn(layout_id, layout_ids)
                self.assertEqual(estimate_layout_id(language), layout_id)
        for layout in WELCOME_LAYOUTS:
            with self.subTest(layout_id=layout.layout_id):
                with self.assertRaises(FrozenInstanceError):
                    layout.path = "changed"

    def test_external_welcome_layouts_match_files_and_packaging(self):
        root = Path(__file__).resolve().parents[1]
        config_root = (root / "config").resolve()
        welcome_keys = {
            "1", "2", "3", "q", "w", "e", "r", "t", "a", "s", "d",
            "f", "g", "z", "x", "c", "v", "b", "h", "f1", "f12",
        }
        packaged_names = {}
        for platform in ("windows", "macos"):
            spec = root / "packaging" / platform / "keyseq.spec"
            tree = ast.parse(spec.read_text(encoding="utf-8"))
            assignments = [
                node.value for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "layout_names"
                        for target in node.targets)
            ]
            self.assertEqual(len(assignments), 1, platform)
            packaged_names[platform] = ast.literal_eval(assignments[0])
        for row in WELCOME_LAYOUTS:
            if not row.path:
                continue
            with self.subTest(layout_id=row.layout_id):
                path = (config_root / row.path).resolve()
                self.assertTrue(path.is_relative_to(config_root))
                self.assertTrue(path.is_file())
                layout = load_layout_from_json(str(path))
                self.assertEqual(layout.layout_id, row.layout_id)
                self.assertEqual(layout.display_name, row.display_name)
                self.assertTrue(welcome_keys <= {key.id for key in layout.keys})
                for platform, names in packaged_names.items():
                    with self.subTest(platform=platform):
                        self.assertIn(path.name, names)
