"""First-launch window choices, translation preview, and child help lifecycle."""

import tkinter as tk
import unittest
from dataclasses import replace
from unittest.mock import patch

from keyseq.infrastructure.os_backend import get_backend
from keyseq.presentation.help.help_content import HelpContent, HelpLoadResult
from keyseq.presentation.modal import grab_modal
from keyseq.presentation.welcome.first_launch import run_first_launch_welcome
from keyseq.presentation.welcome.welcome_result import (
    LANGUAGE_LAYOUT_IDS, WELCOME_LAYOUTS, WelcomeLayout, WelcomeResult,
    estimate_layout_id, welcome_layouts,
)
from keyseq.presentation.welcome.welcome_window import WelcomeWindow
from keyseq.shared.i18n import catalog, current_language, fix_language, tr_in
from tests_ui.escape_delivery import send_escape

fix_language("ja")


class WelcomeWindowUiTest(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(catalog, "_language", "en")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def _window(self, language="ja"):
        window = WelcomeWindow(self.root, language=language)
        self.root.update()
        self.addCleanup(lambda: window.destroy() if window.winfo_exists() else None)
        return window

    def _language(self, window, language):
        codes = [code for code, _ in window._languages]
        window.language_combo.current(codes.index(language))
        window.language_combo.event_generate("<<ComboboxSelected>>")
        self.root.update()

    def _layout(self, window, layout_id):
        window.layout_combo.current([code for code, _ in window._layouts].index(layout_id))
        window.layout_combo.event_generate("<<ComboboxSelected>>")
        self.root.update()

    def _reopen(self, language="ja"):
        self.root.deiconify()
        window = WelcomeWindow(self.root, language=language, reopen=True)
        self.root.update()
        self.addCleanup(lambda: window.destroy() if window.winfo_exists() else None)
        return window

    def test_initial_choices_and_modal_visibility_with_withdrawn_root(self):
        for language in ("ja", "en"):
            with self.subTest(language=language):
                window = self._window(language)
                self.assertEqual(window.language, language)
                self.assertEqual(window.layout_var.get(),
                                 estimate_layout_id(language, get_backend().platform_key))
                self.assertEqual(window.layout_combo.get(), "JIS" if language == "ja" else "US TKL")
                self.assertEqual(str(window.layout_combo.cget("state")), "readonly")
                choices = tuple(window.layout_combo.cget("values"))
                self.assertEqual(choices, tuple(
                    layout.display_name for layout in welcome_layouts(get_backend().platform_key)
                ))
                self.assertEqual(choices[:2], ("US TKL", "JIS"))
                self.assertEqual(window.start_var.get(), "sample")
                self.assertEqual(window.language_combo.get(), dict(window._languages)[language])
                self.assertEqual(str(window.transient()), "")
                self.assertTrue(window.winfo_viewable())
                self.assertIs(window.grab_current(), window)
                window.start_button.invoke()

    def test_language_preview_updates_all_text_without_changing_global_language(self):
        window = self._window()
        window.start_choices["empty"].invoke()
        for language in ("en", "ja"):
            self._language(window, language)
            with self.subTest(language=language):
                self.assertEqual(current_language(), "en")
                self.assertEqual(window.title(), tr_in(language, "welcome.title"))
                widgets = (
                    (window.layout_section, "layout"), (window.usage_section, "usage"),
                    (window.start_section, "start"), (window.help_button, "open_help"),
                    (window.start_button, "begin"),
                    (window.sample_description, "sample_description"),
                    (window.start_choices["sample"], "start.sample"),
                    (window.start_choices["empty"], "start.empty"),
                )
                for widget, key in widgets:
                    self.assertEqual(widget.cget("text"), tr_in(language, f"welcome.{key}"))
                for label, key in zip(window.usage_labels, ("trigger", "sequence", "hook")):
                    self.assertEqual(label.cget("text"), tr_in(language, f"welcome.usage.{key}"))
                self.assertEqual(window.start_var.get(), "empty")

    def test_layout_follows_language_until_user_touches_it(self):
        window = self._window()
        self._language(window, "en")
        self.assertEqual(window.layout_var.get(), "us_tkl")
        self.assertEqual(window.layout_combo.get(), "US TKL")
        self._language(window, "ja")
        self.assertEqual(window.layout_var.get(), "jis")
        self.assertEqual(window.layout_combo.get(), "JIS")
        # Even selecting the already selected layout counts as touching it.
        self._layout(window, "jis")
        self._language(window, "en")
        self.assertEqual(window.layout_var.get(), "jis")
        self.assertEqual(window.layout_combo.get(), "JIS")
        self._layout(window, "us_tkl")
        self._language(window, "ja")
        self.assertEqual(window.layout_var.get(), "us_tkl")
        self.assertEqual(window.layout_combo.get(), "US TKL")

    def test_all_close_routes_confirm_current_choices(self):
        for close in ("button", "protocol", "escape"):
            with self.subTest(close=close):
                window = self._window()
                self._language(window, "en")
                self._layout(window, "jis")
                window.start_choices["empty"].invoke()
                if close == "button":
                    window.start_button.invoke()
                elif close == "protocol":
                    window.tk.call(window.protocol("WM_DELETE_WINDOW"))
                else:
                    send_escape(self, self.root, window)
                self.assertFalse(window.winfo_exists())
                self.assertEqual(window.result, WelcomeResult("en", "jis", "empty"))

    def test_help_is_single_child_on_guide_tab_and_closes_with_welcome(self):
        content = HelpLoadResult(HelpContent(guide=(), faq=()))
        window = self._window()
        # grab の受け渡し（macOS・phase 83）は test_help_grab_handoff で確かめる。ここでは無効にして OS によらず見る。
        with patch("keyseq.presentation.welcome.welcome_window.load_help_content",
                   return_value=content) as load, \
                patch.object(get_backend().window, "hands_grab_to_active_child_window", return_value=False):
            window.help_button.invoke()
            self.root.update()
            help_window = window._help_window
            self.assertIs(help_window.master, window)
            self.assertIs(window.grab_current(), window)
            self.assertEqual(help_window.notebook.select(), str(help_window.tabs["guide"]))
            self.assertEqual(help_window.title(), tr_in("en", "help.window.title"))
            help_window.select_tab("faq")
            window.help_button.invoke()
            self.assertIs(window._help_window, help_window)
            load.assert_called_once_with()
            self.assertEqual(help_window.notebook.select(), str(help_window.tabs["guide"]))
            window.start_button.invoke()
            self.assertFalse(help_window.winfo_exists())

    def test_visible_help_is_not_deiconified_when_reopened(self):
        window = self._window()
        window.help_button.invoke()
        help_window = window._help_window
        with patch.object(help_window, "deiconify", wraps=help_window.deiconify) as deiconify:
            window.help_button.invoke()
        deiconify.assert_not_called()
        self.assertEqual(help_window.wm_state(), "normal")
        self.assertEqual(help_window.notebook.select(), str(help_window.tabs["guide"]))

    def test_minimized_help_reopens_by_platform(self):
        content = HelpLoadResult(HelpContent(guide=(), faq=()))
        window = self._window()
        with patch("keyseq.presentation.welcome.welcome_window.load_help_content", return_value=content):
            window.help_button.invoke()
            old_window = window._help_window
            old_window.iconify()
            self.root.update()
            with patch("keyseq.presentation.welcome.welcome_window.tk_platform.is_aqua", return_value=False), \
                    patch.object(old_window, "deiconify", side_effect=lambda: old_window.wm_state("normal")) as deiconify:
                window.help_button.invoke()
            deiconify.assert_called_once_with()
            self.assertIs(window._help_window, old_window)
            self.assertEqual(old_window.wm_state(), "normal")

            old_window.iconify()
            self.root.update()
            with patch("keyseq.presentation.welcome.welcome_window.tk_platform.is_aqua", return_value=True):
                window.help_button.invoke()
            new_window = window._help_window
            self.assertIsNot(new_window, old_window)
            self.assertFalse(old_window.winfo_exists())
            self.assertEqual(new_window.wm_state(), "normal")
            self.assertEqual(sum(isinstance(child, type(new_window)) for child in window.winfo_children()), 1)
            self.assertEqual(new_window.notebook.select(), str(new_window.tabs["guide"]))

    def test_help_can_reopen_after_being_closed(self):
        content = HelpLoadResult(HelpContent(guide=(), faq=()))
        window = self._window()
        with patch("keyseq.presentation.welcome.welcome_window.load_help_content",
                   return_value=content):
            window.help_button.invoke()
            first = window._help_window
            first.destroy()
            window.help_button.invoke()
            self.assertIsNot(window._help_window, first)
            self.assertTrue(window._help_window.winfo_exists())

    def test_runner_waits_and_returns_window_result(self):
        failures = []

        def choose():
            try:
                window = next(child for child in self.root.winfo_children()
                              if isinstance(child, WelcomeWindow))
                self._language(window, "ja")
                self._layout(window, "us_tkl")
                window.start_choices["empty"].invoke()
                window.start_button.invoke()
            except Exception as exc:
                failures.append(exc)
                for child in self.root.winfo_children():
                    child.destroy()

        self.root.after(0, choose)
        result = run_first_launch_welcome(self.root)
        self.assertEqual(failures, [])
        self.assertEqual(result, WelcomeResult("ja", "us_tkl", "empty"))

    def test_reopen_window_hides_first_launch_sections(self):
        window = self._reopen()
        self.assertEqual(str(window.transient()), str(self.root))
        self.assertTrue(window.winfo_viewable())
        self.assertIs(window.grab_current(), window)
        self.assertFalse(hasattr(window, "layout_section"))
        self.assertFalse(hasattr(window, "language_combo"))
        self.assertFalse(hasattr(window, "start_section"))
        self.assertTrue(window.usage_section.winfo_exists())
        self.assertFalse(hasattr(window, "sample_restore_notice"))
        window.destroy()
        for language in ("ja", "en"):
            window = self._reopen(language)
            self.assertEqual(window.start_button.cget("text"), tr_in(language, "welcome.close"))
            self.assertEqual(window.usage_section.cget("text"), tr_in(language, "welcome.usage"))
            self.assertEqual(window.sample_settings_section.cget("text"),
                             tr_in(language, "welcome.sample_settings"))
            self.assertEqual(window.sample_description.cget("text"),
                             tr_in(language, "welcome.sample_description"))
            self.assertEqual(window.sample_description.cget("wraplength"), 520)
            self.assertEqual(window.restore_sample_button.cget("text"),
                             tr_in(language, "menu.file.restore_sample"))
            window.destroy()
        initial = self._window("ja")
        self.assertTrue(hasattr(initial, "language_combo"))
        self.assertTrue(hasattr(initial, "layout_section"))
        self.assertTrue(hasattr(initial, "start_section"))

    def test_restore_sample_keeps_welcome_open_and_recovers_released_grab(self):
        self.root.deiconify()
        self.root.update()
        self.root.grab_set()
        window = self._reopen()
        with patch.object(self.root, "keymap_set_io", create=True) as controller:
            controller.restore_default.side_effect = lambda **_kwargs: window.grab_release()
            window.restore_sample_button.invoke()
        controller.restore_default.assert_called_once_with(parent=window)
        self.assertTrue(window.winfo_exists())
        self.assertIs(window.grab_current(), window)
        window.destroy()
        self.assertIs(self.root.grab_current(), self.root)
        self.root.grab_release()

    def test_restore_sample_recovers_grab_after_error(self):
        window = self._reopen()

        def fail(**_kwargs):
            window.grab_release()
            raise RuntimeError("restore failed")

        with patch.object(self.root, "keymap_set_io", create=True) as controller:
            controller.restore_default.side_effect = fail
            with self.assertRaisesRegex(RuntimeError, "restore failed"):
                window._restore_sample()
        self.assertTrue(window.winfo_exists())
        self.assertIs(window.grab_current(), window)

    def test_restore_sample_preserves_nested_modal_grab(self):
        window = self._reopen()
        child = tk.Toplevel(window)
        self.root.update()
        with patch.object(self.root, "keymap_set_io", create=True) as controller:
            controller.restore_default.side_effect = lambda **_kwargs: grab_modal(child, window)
            window.restore_sample_button.invoke()
        self.assertIs(window.grab_current(), child)
        child.destroy()
        self.assertIs(window.grab_current(), window)

    def test_reopen_help_uses_app_controller(self):
        window = WelcomeWindow(self.root, language="ja", reopen=True)
        with patch.object(self.root, "help", create=True) as help_controller:
            window._open_help()
        help_controller.open_for_dialog.assert_called_once_with(window, "guide", "")

    @patch("keyseq.presentation.welcome.first_launch.WelcomeWindow")
    def test_open_welcome_again_never_saves_language_and_resumes_hook(self, _window_class):
        from keyseq.presentation.welcome.first_launch import open_welcome_again

        app = unittest.mock.Mock()
        app.hook = unittest.mock.Mock()

        def wait_window(window):
            window.result = WelcomeResult("en", "jis", "empty")

        app.wait_window.side_effect = wait_window
        with patch("keyseq.presentation.welcome.first_launch.current_language", return_value="ja"):
            open_welcome_again(app)
        app.hook.suspend_hook_for_dialog.assert_called_once_with()
        app.hook.resume_hook_after_dialog.assert_called_once_with()
        app.set_ui_language.assert_not_called()

    @patch("keyseq.presentation.welcome.first_launch.WelcomeWindow")
    def test_open_welcome_again_resumes_hook_after_window_error(self, _window_class):
        from keyseq.presentation.welcome.first_launch import open_welcome_again

        app = unittest.mock.Mock()
        app.hook = unittest.mock.Mock()
        app.wait_window.side_effect = RuntimeError("window failure")
        with patch("keyseq.presentation.welcome.first_launch.current_language", return_value="ja"):
            with self.assertRaises(RuntimeError):
                open_welcome_again(app)
        app.hook.resume_hook_after_dialog.assert_called_once_with()

    def test_usage_terms_match_existing_catalog_labels(self):
        for language in ("ja", "en"):
            with self.subTest(language=language):
                for suffix, existing in (("trigger", "trigger_dialog.trigger"),
                                         ("sequence", "child_kind.sequence"),
                                         ("hook", "hook_button.start")):
                    self.assertIn(tr_in(language, existing),
                                  tr_in(language, f"welcome.usage.{suffix}"))
                self.assertIn(tr_in(language, "hook_button.start"),
                              tr_in(language, "welcome.sample_description"))

    def test_windows_only_layout_choices_and_language_estimate_follow_platform(self):
        windows_layout = WelcomeLayout("windows_only", "Windows only", platforms=("win32",))
        layouts = (*WELCOME_LAYOUTS, windows_layout)
        mappings = {**LANGUAGE_LAYOUT_IDS, "ja": windows_layout.layout_id}
        backend = get_backend()
        with patch("keyseq.presentation.welcome.welcome_result.WELCOME_LAYOUTS", layouts), \
                patch("keyseq.presentation.welcome.welcome_result.LANGUAGE_LAYOUT_IDS", mappings):
            for platform_key in ("darwin", "win32"):
                with self.subTest(platform_key=platform_key), patch(
                    "keyseq.presentation.welcome.welcome_window.get_backend",
                    return_value=replace(backend, platform_key=platform_key),
                ) as get_window_backend:
                    window = self._window("en")
                    expected_layouts = layouts if platform_key == "win32" else WELCOME_LAYOUTS
                    self.assertEqual(tuple(window.layout_combo.cget("values")),
                                     tuple(row.display_name for row in expected_layouts))
                    self.assertEqual(window.layout_var.get(), "us_tkl")
                    self._language(window, "ja")
                    expected_id = windows_layout.layout_id if platform_key == "win32" else "us_tkl"
                    self.assertEqual(window.layout_var.get(), expected_id)
                    self.assertEqual(tuple(window.layout_combo.cget("values")),
                                     tuple(row.display_name for row in expected_layouts))
                    get_window_backend.assert_called_once_with()
                    window.destroy()
