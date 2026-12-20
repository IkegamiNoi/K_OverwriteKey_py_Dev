"""UI coverage for compact keymap list height fitting and resizing."""

import tkinter as tk
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.application.config_service import ConfigService, contracts
from keyseq.presentation import app as app_module
from keyseq.presentation import startup_settings as startup_settings_module
from keyseq.presentation.app import App
from keyseq.presentation.compact_keymap_view import (
    COMPACT_KEYMAP_VIEW_KEY,
    fit_keymap_list_height,
)
from keyseq.presentation.controllers.config_io.startup_io import StartupIo
from keyseq.presentation.views.full_view.call_view_frame import list_minimum_height
from keyseq.shared.i18n import fix_language

fix_language("ja")


def _two_row_height(listing):
    chrome = 2 * sum(
        listing.winfo_pixels(str(listing.cget(option)))
        for option in ("borderwidth", "highlightthickness")
    )
    row_height = (listing.winfo_reqheight() - chrome) // int(listing.cget("height"))
    return 2 * row_height + chrome


class CompactKeymapHeightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        stack.enter_context(patch.object(app_module.JsonRepository, "save_json"))
        stack.enter_context(patch.object(ConfigService, "ensure_split_config_dirs"))
        stack.enter_context(patch.object(startup_settings_module, "load_startup_settings", return_value={}))
        stack.enter_context(patch.object(StartupIo, "load_startup_and_config"))
        stack.enter_context(patch.object(StartupIo, "write_startup", return_value=True))
        stack.enter_context(patch.object(
            ConfigService, "load_keymap_set_history",
            return_value=({"recent": [], "categories": []}, contracts.HISTORY_OK),
        ))
        try:
            cls.app = App()
        except tk.TclError as error:
            raise unittest.SkipTest(f"Tk display is unavailable: {error}")
        cls.addClassCleanup(cls._destroy_app)
        cls.app.update_idletasks()

    @classmethod
    def _destroy_app(cls):
        cls.app.compact_window.cancel_save()
        cls.app.destroy()

    def setUp(self):
        self.app = type(self).app
        if self.app._compact_mode:
            self.app.show_full_view()
        self.app.compact_window.cancel_save()
        self.saved = {
            "geometry": self.app.geometry(),
            "minsize": self.app.wm_minsize(),
            "startup": dict(self.app._startup_settings),
            "desired": self.app.compact_keymap_layout.desired_height,
            "keymap_open": self.app.compact_header.open["keymap"],
            "sequence_open": self.app.compact_sequence.is_open,
        }
        self.addCleanup(self._restore)
        self.app._startup_settings = {}
        self.app.compact_keymap_layout.desired_height = None
        if self.app.compact_header.open["keymap"]:
            self.app.compact_header.toggle("keymap")
        self.app.geometry("500x900")
        self.app.show_compact_view()
        self.app.update()
        self.view = self.app.compact_view
        self.layout = self.app.compact_keymap_layout

    def _restore(self):
        self.app.compact_window.cancel_save()
        if self.app._compact_mode:
            self.app.show_full_view()
        self.app._startup_settings = self.saved["startup"]
        self.app.compact_keymap_layout.desired_height = self.saved["desired"]
        if self.app.compact_header.open["keymap"] != self.saved["keymap_open"]:
            self.app.compact_header.toggle("keymap")
        if self.app.compact_sequence.is_open != self.saved["sequence_open"]:
            self.app.compact_sequence.on_heading_click()
        self.app.minsize(*self.saved["minsize"])
        self.app.geometry(self.saved["geometry"])
        self.app.update()

    def _open(self, desired_height=None):
        if self.app.compact_header.open["keymap"]:
            self.app.compact_header.toggle("keymap")
        self.layout.desired_height = desired_height
        self.app.compact_header.toggle("keymap")
        self.app.update_idletasks()
        return self.view.keymap_frame

    def _drag(self, frame, delta):
        sash = frame.sash
        x = max(1, sash.winfo_width() // 2)
        y = max(1, sash.winfo_height() // 2)
        root_x = sash.winfo_rootx() + x
        root_y = sash.winfo_rooty() + y
        sash.event_generate("<Button-1>", x=x, y=y, rootx=root_x, rooty=root_y)
        self.app.update_idletasks()
        sash.event_generate(
            "<B1-Motion>", x=x, y=y + delta, rootx=root_x,
            rooty=root_y + delta, state=0x100,
        )
        self.app.update_idletasks()
        sash.event_generate(
            "<ButtonRelease-1>", x=x, y=y + delta, rootx=root_x,
            rooty=root_y + delta,
        )
        self.app.update_idletasks()

    def test_open_uses_four_rows_by_default_or_the_saved_desired_height(self):
        frame = self._open()
        self.assertEqual(self.layout.desired_height, None)
        self.assertEqual(frame.list_area.winfo_height(), self.layout.default_height())

        self.app.compact_header.toggle("keymap")
        self.app.update_idletasks()
        frame = self._open(220)
        self.assertEqual(frame.list_area.winfo_height(), 220)
        self.assertEqual(self.layout.desired_height, 220)

    def test_drag_expands_keymap_and_shrinks_trigger_area_without_resizing_window(self):
        frame = self._open()
        self.app.update()
        before_window = self.app.winfo_width(), self.app.winfo_height()
        panes = self.view.trigger_box.trigger_panes
        before_list = frame.list_area.winfo_height()
        before_panes = panes.winfo_height()
        self.app.compact_window.cancel_save()

        with patch.object(self.app.startup_io, "write_startup", return_value=True) as write:
            self._drag(frame, 32)
            after_list = frame.list_area.winfo_height()
            after_panes = panes.winfo_height()
            after_window = self.app.winfo_width(), self.app.winfo_height()

        self.assertGreater(after_list, before_list)
        self.assertLess(after_panes, before_panes)
        self.assertEqual(after_window, before_window)
        self.assertEqual(before_list - after_list, after_panes - before_panes)
        write.assert_called_once_with({COMPACT_KEYMAP_VIEW_KEY: {"height": after_list}})

    def test_release_without_movement_does_not_save(self):
        frame = self._open()
        self.app.update_idletasks()
        self.app.compact_window.cancel_save()
        root_y = frame.sash.winfo_rooty() + max(1, frame.sash.winfo_height() // 2)

        with patch.object(self.app.startup_io, "write_startup", return_value=True) as write:
            with patch.object(
                self.layout, "on_sash_press", wraps=self.layout.on_sash_press,
            ) as press, patch.object(
                self.layout, "on_sash_release", wraps=self.layout.on_sash_release,
            ) as release:
                self.layout.on_sash_press(SimpleNamespace(y_root=root_y))
                self.layout.on_sash_release(SimpleNamespace(y_root=root_y))

        self.assertEqual(frame.list_area.winfo_height(), self.layout.default_height())
        press.assert_called_once()
        release.assert_called_once()
        write.assert_not_called()

    def test_list_stays_above_two_rows_and_trigger_list_keeps_its_minimum(self):
        if self.app.compact_sequence.is_open:
            self.app.compact_sequence.on_heading_click()
        frame = self._open(1)
        self.assertEqual(frame.list_area.winfo_height(), self.layout.minimum_height())
        self._drag(frame, -100_000)
        self.assertEqual(frame.list_area.winfo_height(), self.layout.minimum_height())

        frame = self._open(100_000)
        minimum = self.layout.minimum_height()
        maximum = minimum + max(
            0, self.app.winfo_height() - self.app.compact_window.minimum_height,
        )
        expected = fit_keymap_list_height(100_000, minimum, maximum)
        self.assertEqual(frame.list_area.winfo_height(), expected)
        self._drag(frame, 100_000)
        self.assertEqual(frame.list_area.winfo_height(), expected)
        trigger_box = self.view.trigger_box
        self.assertGreaterEqual(
            trigger_box.trigger_list.winfo_height(),
            list_minimum_height(trigger_box.trigger_list),
        )

    def test_short_window_shrinks_display_only_and_retains_desired_height(self):
        desired = 260
        frame = self._open(desired)
        self.app.update()
        minimum = self.layout.minimum_height()
        app_height = self.app.compact_window.minimum_height
        before_window_height = self.app.winfo_height()
        self.app.compact_window.cancel_save()

        with patch.object(self.app.startup_io, "write_startup", return_value=True) as write:
            self.app.geometry(f"{self.app.winfo_width()}x{app_height}")
            self.app.update()
            self.app.update_idletasks()

        self.assertEqual(frame.list_area.winfo_height(), minimum)
        self.assertEqual(self.layout.desired_height, desired)
        self.assertLess(self.app.winfo_height(), before_window_height)
        write.assert_not_called()

    def test_open_keymap_minimum_counts_heading_and_two_rows_not_four(self):
        closed_minimum = self.app.compact_window._measure()
        frame = self._open()
        open_minimum = self.app.compact_window._measure()
        expected_addition = (
            frame.winfo_reqheight() - frame.list_area.winfo_reqheight()
            + self.layout.minimum_height() - self.view.keymap_heading.winfo_reqheight()
        )
        self.assertEqual(
            self.layout.minimum_height(), _two_row_height(frame.keymap_listbox),
        )
        self.assertEqual(open_minimum - closed_minimum, expected_addition)
        self.assertLess(expected_addition, frame.winfo_reqheight())

    def test_closed_or_full_view_apply_does_not_change_list_area(self):
        frame = self.view.keymap_frame
        original = frame.list_area.winfo_height()
        self.layout.desired_height = 300
        with patch.object(self.layout, "apply", wraps=self.layout.apply) as apply:
            self.layout.apply()
            apply.assert_called_once()
        self.app.update_idletasks()
        self.assertEqual(frame.list_area.winfo_height(), original)

        self.app.show_compact_view()
        self.app.update_idletasks()
        self._open(300)
        self.app.show_full_view()
        original = frame.list_area.winfo_height()
        with patch.object(self.layout, "apply", wraps=self.layout.apply) as apply:
            self.layout.apply()
            apply.assert_called_once()
        self.app.update_idletasks()
        self.assertEqual(frame.list_area.winfo_height(), original)

    def test_reopening_after_short_window_restores_desired_height(self):
        desired = 250
        frame = self._open(desired)
        self.app.update()
        self.app.compact_window.cancel_save()
        self.app.geometry(f"{self.app.winfo_width()}x{self.app.compact_window.minimum_height}")
        self.app.update()
        self.assertEqual(frame.list_area.winfo_height(), self.layout.minimum_height())
        self.assertEqual(self.layout.desired_height, desired)

        self.app.geometry("500x900")
        self.app.update()
        self.assertEqual(frame.list_area.winfo_height(), desired)
        self.assertEqual(self.layout.desired_height, desired)

    def test_startup_saved_height_is_parsed_and_open_minimum_uses_two_rows(self):
        saved_height = self.layout.default_height() + 20
        startup = {
            "compact_header_view": {"hook": True, "display": True, "keymap": True},
            COMPACT_KEYMAP_VIEW_KEY: {"height": saved_height},
        }
        with patch.object(startup_settings_module, "load_startup_settings", return_value=startup):
            app = App()
        try:
            self.assertEqual(app.compact_keymap_layout.desired_height, saved_height)
            app.geometry("500x900")
            with patch.object(app.startup_io, "write_startup", return_value=True) as write:
                app.show_compact_view()
                app.update()
                write.assert_not_called()
            frame = app.compact_view.keymap_frame
            layout = app.compact_keymap_layout
            self.assertTrue(app.compact_header.open["keymap"])
            self.assertEqual(frame.list_area.winfo_height(), saved_height)
            self.assertEqual(layout.minimum_height(), _two_row_height(frame.keymap_listbox))
            self.assertEqual(app.compact_window.minimum_height, app.compact_window._measure())
        finally:
            app.compact_window.cancel_save()
            app.destroy()

    def test_open_keymap_font_change_from_full_view_keeps_minimum_height(self):
        frame = self._open()
        self.app.show_full_view()
        original_delta = self.app._ui_font_delta_pt
        # 後のテストへ大きいフォントを持ち越さない（最小の高さが変わる）。
        self.addCleanup(self.app._apply_font_delta, original_delta)
        self.app._apply_font_delta(original_delta + 8)
        self.app.show_compact_view()
        self.app.update_idletasks()
        self.assertEqual(
            self.app.compact_window.minimum_height,
            self.app.compact_window._measure(),
        )
        self.assertGreaterEqual(
            self.app.winfo_height(), self.app.compact_window.minimum_height,
        )

    def test_measure_is_independent_of_keymap_list_height(self):
        frame = self._open()
        minimum = self.layout.minimum_height()
        frame.list_area.configure(height=minimum)
        self.app.update_idletasks()
        two_row_measure = self.app.compact_window._measure()
        frame.list_area.configure(height=minimum * 2)
        self.app.update_idletasks()
        four_row_measure = self.app.compact_window._measure()
        self.assertEqual(two_row_measure, four_row_measure)

    def test_opening_hook_refits_keymap_list_without_breaking_trigger_minimum(self):
        frame = self._open()
        self.app.compact_header.toggle("hook")  # 閉じた状態から開く
        self.app.update_idletasks()
        # 一覧が既定の 4 行でちょうど入る高さにする（フックを開くと空きが足りなくなる）。
        slack = self.layout.default_height() - self.layout.minimum_height()
        self.app.geometry(f"500x{self.app.compact_window.minimum_height + slack}")
        self.app.update_idletasks()
        before = frame.list_area.winfo_height()
        self.assertEqual(before, self.layout.default_height())
        self.app.compact_header.toggle("hook")
        self.app.update_idletasks()
        from keyseq.presentation.views.full_view.call_view_frame import list_minimum_height
        self.assertLess(frame.list_area.winfo_height(), before)
        self.assertGreaterEqual(
            self.view.trigger_box.trigger_list.winfo_height(),
            list_minimum_height(self.view.trigger_box.trigger_list),
        )


if __name__ == "__main__":
    unittest.main()
