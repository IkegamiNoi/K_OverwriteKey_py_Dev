"""Compact-view keymap list synchronization and selection tests."""

import re
import tkinter as tk
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from keyseq.application.config_service import ConfigService, contracts
from keyseq.presentation import app as app_module
from keyseq.presentation import startup_settings as startup_settings_module
from keyseq.presentation.app import App
from keyseq.presentation.controllers.config_io.startup_io import StartupIo
from keyseq.presentation.tk_platform import primary_modifier
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


def make_runtime():
    return {
        "keymaps": [
            {
                "id": f"km{number}",
                "label": label,
                "mappings": {f"source{number}": f"target{number}"},
                "triggers": [{"key": f"f{number}", "label": "Trigger", "actions": []}],
            }
            for number, label in enumerate(("Map", "Map (2)", "Other"), start=1)
        ],
        "active_keymap_id": "km1",
        "keymap_switch_keys": {"f7": "km1", "f8": "km2", "f9": "km3"},
        "hook_stop_key": "f12",
        "hook_toggle_key": "f11",
    }


class CompactKeymapListTest(unittest.TestCase):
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

    @classmethod
    def _destroy_app(cls):
        cls.app.compact_window.cancel_save()
        cls.app.destroy()

    def setUp(self):
        self.app = type(self).app
        if self.app._compact_mode:
            self.app.show_full_view()
        self.app.data = self.app.config_service.normalize_runtime_data(make_runtime())
        self.app.state.reset_indices()
        self.app.dirty_tracker.set_dirty(False)
        self.panel = self.app.keymap_panel
        self.full_list = self.app.full_view.keymap_box.keymap_listbox
        self.compact_list = self.app.compact_view.keymap_frame.keymap_listbox
        if not self.app.compact_header.open["keymap"]:
            self.app.compact_header.toggle("keymap")
        self.panel.refresh_keymap_list_ui()
        self.app.show_compact_view()
        self.app.update()
        self.addCleanup(self._restore_app)

    def _restore_app(self):
        if self.app._compact_mode:
            self.app.show_full_view()
        self.app.data = self.app.config_service.normalize_runtime_data(make_runtime())
        self.app.state.reset_indices()
        self.app.dirty_tracker.set_dirty(False)
        self.panel.refresh_keymap_list_ui()
        if self.app.compact_header.open["keymap"]:
            self.app.compact_header.toggle("keymap")

    def _rows(self, listbox):
        return tuple(listbox.get(index) for index in range(listbox.size()))

    def _select_compact(self, index):
        self.compact_list.selection_clear(0, tk.END)
        self.compact_list.selection_set(index)
        self.compact_list.event_generate("<<ListboxSelect>>")
        self.app.update_idletasks()

    def _invoke_registered_binding(self, sequence):
        script = self.compact_list.bind(sequence)
        match = re.search(r"\[([^\s\]]+)\s+([^\]]*)\]", script)
        self.assertIsNotNone(match, f"missing Tcl callback for {sequence}")
        command, substitutions = match.groups()
        args = [self.compact_list._w if token == "%W" else "0"
                for token in substitutions.split()]
        return self.compact_list.tk.call(command, *args)

    def test_refresh_keeps_both_lists_identical_after_activation_add_and_delete(self):
        self.assertEqual(self._rows(self.compact_list), self._rows(self.full_list))
        self._select_compact(1)
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), "km2")
        self.assertEqual(self._rows(self.compact_list), self._rows(self.full_list))
        self.assertEqual(tuple(self.compact_list.curselection()), (1,))

        added = {
            "id": "km4", "label": "Added", "mappings": {},
            "triggers": [{"key": "f4", "label": "Trigger", "actions": []}],
        }
        self.app.data["keymaps"].append(added)
        self.app.data["keymap_switch_keys"]["f10"] = "km4"
        self.panel.refresh_keymap_list_ui()
        self.assertEqual(self._rows(self.compact_list), self._rows(self.full_list))
        self.assertEqual(len(self._rows(self.compact_list)), 4)
        self.assertEqual(tuple(self.compact_list.curselection()), (1,))

        self.app.data["keymaps"].pop()
        self.app.data["keymap_switch_keys"].pop("f10")
        self.panel.refresh_keymap_list_ui()
        self.assertEqual(self._rows(self.compact_list), self._rows(self.full_list))
        self.assertEqual(len(self._rows(self.compact_list)), 3)
        self.assertEqual(tuple(self.compact_list.curselection()), (1,))

    def test_selection_activates_another_keymap_without_marking_set_dirty(self):
        self._select_compact(1)
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), "km2")
        self.assertFalse(self.app.dirty_tracker.is_dirty)
        self.assertFalse(self.app.dirty_tracker.config_dirty)
        self.assertEqual(tuple(self.compact_list.curselection()), (1,))

    def test_rejected_selection_keeps_active_keymap_and_restores_row(self):
        with patch.object(self.app.state, "can_switch_keymap", return_value=False) as can_switch:
            self._select_compact(2)

        can_switch.assert_called_once_with("km3", "km1")
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), "km1")
        self.assertEqual(tuple(self.compact_list.curselection()), (0,))

    def test_active_selection_and_out_of_range_selection_do_not_activate(self):
        with patch.object(self.panel, "activate_keymap_by_id") as activate, patch.object(
            self.panel, "on_compact_keymap_list_select",
            wraps=self.panel.on_compact_keymap_list_select,
        ) as select:
            self.panel.on_compact_keymap_list_select()
            self.compact_list.selection_clear(0, tk.END)
            self.panel.on_compact_keymap_list_select()
            with patch.object(self.compact_list, "curselection", return_value=(99,)):
                self.panel.on_compact_keymap_list_select()
            self.assertEqual(select.call_count, 3)
        activate.assert_not_called()
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), "km1")

    def test_empty_keymap_list_draws_empty_row_without_selection(self):
        with patch.object(self.app.keymap_service, "get_keymaps", return_value=[]):
            self.panel.refresh_keymap_list_ui()

        self.assertEqual(self._rows(self.compact_list), (tr("keymap_panel.empty"),))
        self.assertEqual(tuple(self.compact_list.curselection()), ())

    def test_compact_refresh_survives_missing_or_failing_full_list(self):
        keymap_box = self.app.full_view.keymap_box
        expected_rows = self._rows(self.compact_list)
        self.assertTrue(expected_rows)
        self.app.full_view.keymap_box = None
        try:
            self.compact_list.delete(0, tk.END)
            self.panel.refresh_keymap_list_ui()
            self.assertEqual(self._rows(self.compact_list), expected_rows)
        finally:
            self.app.full_view.keymap_box = keymap_box

        self.compact_list.delete(0, tk.END)
        with patch.object(self.full_list, "delete", side_effect=tk.TclError("destroyed")) as delete:
            self.panel.refresh_keymap_list_ui()
        delete.assert_called_once_with(0, tk.END)
        self.assertEqual(self._rows(self.compact_list), tuple(
            self.panel.format_keymap_list_entry(index, item)
            for index, item in enumerate(self.app.data["keymaps"])
        ))

    def test_conflict_row_color_matches_full_list(self):
        self.app.data["keymap_switch_keys"].pop("f7")
        self.app.data["keymap_switch_keys"]["f11"] = "km1"
        self.panel.refresh_keymap_list_ui()
        self.assertEqual(self.compact_list.itemcget(0, "foreground"), "#888888")
        self.assertEqual(self._rows(self.compact_list), self._rows(self.full_list))
        for index in range(self.compact_list.size()):
            self.assertEqual(
                self.compact_list.itemcget(index, "foreground"),
                self.full_list.itemcget(index, "foreground"),
            )

    def test_copy_and_double_click_do_not_change_keymap_state(self):
        before_ids = [item["id"] for item in self.app.data["keymaps"]]
        before_active = self.app.keymap_service.get_active_keymap_id(self.app.data)
        modifier = primary_modifier(self.app)
        for sequence in (
            f"<{modifier}-c>", f"<{modifier}-C>",
            f"<{modifier}-v>", f"<{modifier}-V>",
            "<Double-Button-1>", "<B1-Motion>", "<Shift-Button-1>",
            "<Control-Button-1>", "<Delete>",
        ):
            with self.subTest(sequence=sequence):
                self.assertEqual(self._invoke_registered_binding(sequence), "break")

        self.assertEqual([item["id"] for item in self.app.data["keymaps"]], before_ids)
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), before_active)

    def test_compact_selection_ignores_full_preferred_index_and_range(self):
        with patch.object(self.app, "_compact_mode", False):
            self.panel.refresh_keymap_list_ui(preferred_index=2, select=(0, 2))
        self.assertEqual(tuple(self.full_list.curselection()), (0, 1, 2))
        self.assertEqual(tuple(self.compact_list.curselection()), (0,))

    def test_refresh_without_compact_view_still_draws_full_list(self):
        self.full_list.delete(0, tk.END)
        with patch.object(self.app, "compact_view", None):
            self.panel.refresh_keymap_list_ui()
        self.assertEqual(self._rows(self.full_list), self._rows(self.compact_list))

    def test_empty_placeholder_selection_does_not_activate(self):
        with patch.object(self.app.keymap_service, "get_keymaps", return_value=[]):
            self.panel.refresh_keymap_list_ui()
            with patch.object(self.panel, "activate_keymap_by_id") as activate, patch.object(
                self.panel, "on_compact_keymap_list_select",
                wraps=self.panel.on_compact_keymap_list_select,
            ) as select:
                self.compact_list.selection_set(0)
                self.panel.on_compact_keymap_list_select()
                select.assert_called_once_with()
                activate.assert_not_called()

    def test_b1_leave_does_not_change_active_keymap(self):
        self.compact_list.event_generate("<Button-1>", x=8, y=8)
        self.compact_list.event_generate("<B1-Leave>", x=8, y=8, state=0x100)
        self.app.update_idletasks()
        self.assertEqual(self.app.keymap_service.get_active_keymap_id(self.app.data), "km1")

    def test_rejected_click_release_restores_active_row_as_active_index(self):
        with patch.object(self.app.state, "can_switch_keymap", return_value=False):
            self.compact_list.event_generate("<Button-1>", x=8, y=45)
            self.compact_list.event_generate("<ButtonRelease-1>", x=8, y=45)
            self.app.update()
        self.assertEqual(self.compact_list.index("active"), 0)


if __name__ == "__main__":
    unittest.main()
