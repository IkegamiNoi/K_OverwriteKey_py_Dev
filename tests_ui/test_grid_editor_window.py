"""偽のモニタを使って枠編集窓の操作を確認する。"""
import copy
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from keyseq.application.screen_grid_session import MonitorInfo
from keyseq.domain.screen_grid import (
    DEFAULT_OPS, GRID_OPS, GridCell, GridRow, TopLayout, default_top_layout,
    set_cell_key, top_layout_to_json,
)
from keyseq.presentation.dialogs.grid_editor_window import GridEditorWindow
from keyseq.shared.i18n import fix_language
from tests_ui.capture_tracker_stub import use_stub_capture_tracker

fix_language("ja")
use_stub_capture_tracker()


class GridEditorWindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.monitors = [
            MonitorInfo("primary", (0, 0, 100, 100), True),
            MonitorInfo("secondary", (100, 0, 200, 100), False),
        ]

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.addCleanup(self.__class__.root.update)
        self.root = self.__class__.root
        self.monitors = self.__class__.monitors

    def open_editor(self, *, grid=None, start="primary", reserved=None):
        return GridEditorWindow(
            self.root, grid=grid, monitors=self.monitors,
            start_monitor_id=start, reserved=set() if reserved is None else reserved,
        )

    @staticmethod
    def select_cell(editor, row=0, col=0):
        rect = editor.cell_rects()[row][col][0]
        editor.on_press(SimpleNamespace(
            x=(rect[0] + rect[2]) // 2, y=(rect[1] + rect[3]) // 2,
        ))

    @staticmethod
    def set_sub_keys(editor, keys):
        values = keys.split()
        cols = int(editor.panel.cols_var.get())
        editor.panel.sub_keys = values[:cols * int(editor.panel.rows_var.get())]
        for index, key in enumerate(editor.panel.sub_keys):
            editor.panel.sub_key_buttons[index].configure(text=key)

    def test_opens_on_start_monitor_and_switches_between_two_monitors(self):
        editor = self.open_editor(start="secondary")
        self.addCleanup(editor.destroy)
        self.assertEqual(editor.monitor.id, "secondary")
        self.assertEqual(editor.panel.monitor_combo.current(), 1)

        editor.panel.monitor_combo.current(0)
        editor.panel.monitor_combo.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertEqual(editor.monitor.id, "primary")
        self.assertEqual(editor.panel.monitor_combo.current(), 0)

    def test_selecting_cell_and_typing_assigns_its_key(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.select_cell(editor, 1, 2)
        self.assertEqual(editor.selected, (1, 2))

        editor.on_key(SimpleNamespace(keysym="y", char="y", state=0))
        self.assertEqual(editor.layout.rows[1].cells[2].key, "y")

    def test_escape_clears_selection_first_and_cancels_when_unselected(self):
        editor = self.open_editor()
        self.select_cell(editor)
        editor.on_escape()
        self.assertIsNone(editor.selected)
        self.assertTrue(editor.winfo_exists())
        self.assertIsNone(editor.result)

        editor.on_escape()
        self.root.update_idletasks()
        self.assertFalse(editor.winfo_exists())
        self.assertIsNone(editor.result)

    def test_panel_buttons_split_and_delete_selected_row_and_cell(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.select_cell(editor)

        editor.panel.buttons["段の追加"].invoke()
        self.assertEqual(len(editor.layout.rows), 4)
        editor.panel.buttons["列の追加"].invoke()
        self.assertEqual(len(editor.layout.rows[0].cells), 5)
        editor.panel.buttons["列の削除"].invoke()
        self.assertEqual(len(editor.layout.rows[0].cells), 4)
        editor.panel.buttons["段の削除"].invoke()
        self.assertEqual(len(editor.layout.rows), 3)

    def test_row_and_cell_boundaries_move_by_drag(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        original_rows = tuple(row.h for row in editor.layout.rows)
        editor.on_press(SimpleNamespace(x=50, y=33))
        self.assertEqual(editor._drag, ("row", 0))
        editor.on_drag(SimpleNamespace(x=50, y=44))
        self.assertNotEqual(tuple(row.h for row in editor.layout.rows), original_rows)
        editor.on_release()

        original_widths = tuple(cell.w for cell in editor.layout.rows[0].cells)
        editor.on_press(SimpleNamespace(x=25, y=10))
        self.assertEqual(editor._drag, ("cell", 0, 0))
        editor.on_drag(SimpleNamespace(x=34, y=10))
        self.assertNotEqual(tuple(cell.w for cell in editor.layout.rows[0].cells), original_widths)
        editor.on_release()

    @staticmethod
    def crosshair_centers(editor):
        """Return the crosshair lines and the centers where a horizontal and a vertical arm cross."""
        lines = editor.canvas.find_withtag("crosshair")
        horizontal, vertical = [], []
        for item in lines:
            x1, y1, x2, y2 = editor.canvas.coords(item)
            (horizontal if y1 == y2 else vertical).append((x1, y1, x2, y2))
        centers = {
            (int(vx1), int(hy1))
            for hx1, hy1, hx2, _hy2 in horizontal
            for vx1, vy1, _vx2, vy2 in vertical
            if hx1 <= vx1 <= hx2 and vy1 <= hy1 <= vy2
        }
        return lines, centers

    def assert_crosshair_centers(self, editor, cells):
        expected = {
            ((rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2)
            for row_index, col_index in cells
            for rect, _key in [editor.cell_rects()[row_index][col_index]]
        }
        lines, centers = self.crosshair_centers(editor)
        self.assertEqual(centers, expected)
        self.assertEqual(len(lines), len(expected) * 2)

    def test_row_boundary_crosshairs_follow_related_cells_and_disappear_on_release(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        rows = editor.cell_rects()
        boundary = rows[0][0][0][3]
        related = {(row, col) for row in (0, 1) for col in range(len(rows[row]))}
        editor.on_press(SimpleNamespace(x=50, y=boundary))
        self.assertEqual(editor._drag, ("row", 0))
        self.assert_crosshair_centers(editor, related)
        labels = {
            editor.canvas.itemcget(item, "text")
            for item in editor.canvas.find_all()
            if editor.canvas.type(item) == "text"
        }
        related_keys = {rows[row][col][1] for row, col in related}
        other_keys = {key for row in rows for _rect, key in row} - related_keys
        self.assertTrue(related_keys.isdisjoint(labels))
        self.assertTrue(other_keys.issubset(labels))

        # 境界を動かさずに離すと、関係した枠の文字が戻る（動かすと文字が収まらない枠が出るため先に確かめる）。
        editor.on_release()
        labels = {
            editor.canvas.itemcget(item, "text")
            for item in editor.canvas.find_all()
            if editor.canvas.type(item) == "text"
        }
        self.assertTrue(related_keys.issubset(labels))

        editor.on_press(SimpleNamespace(x=50, y=boundary))
        editor.on_drag(SimpleNamespace(x=50, y=boundary + 11))
        self.assert_crosshair_centers(editor, related)
        editor.on_release()
        self.assertEqual(len(editor.canvas.find_withtag("crosshair")), 0)

    def test_cell_boundary_crosshairs_follow_moved_cells(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        rect = editor.cell_rects()[0][0][0]
        x, y = rect[2], (rect[1] + rect[3]) // 2
        related = {(0, 0), (0, 1)}
        editor.on_press(SimpleNamespace(x=x, y=y))
        self.assertEqual(editor._drag, ("cell", 0, 0))
        self.assert_crosshair_centers(editor, related)

        editor.on_drag(SimpleNamespace(x=x + 10, y=y))
        self.assert_crosshair_centers(editor, related)
        editor.on_release()
        self.assertEqual(len(editor.canvas.find_withtag("crosshair")), 0)

    def test_left_top_labels_remain_during_drag_and_cell_selection_has_no_crosshair(self):
        editor = self.open_editor(grid={"label_position": "top_left"})
        self.addCleanup(editor.destroy)
        rows = editor.cell_rects()
        editor.on_press(SimpleNamespace(x=50, y=rows[0][0][0][3]))
        labels = {
            editor.canvas.itemcget(item, "text")
            for item in editor.canvas.find_all()
            if editor.canvas.type(item) == "text"
        }
        self.assertTrue({key for row in rows for _rect, key in row}.issubset(labels))
        self.assertGreater(len(editor.canvas.find_withtag("crosshair")), 0)
        editor.on_release()

        rect = editor.cell_rects()[0][0][0]
        editor.on_press(SimpleNamespace(x=(rect[0] + rect[2]) // 2,
                                        y=(rect[1] + rect[3]) // 2))
        self.assertIsNone(editor._drag)
        self.assertEqual(len(editor.canvas.find_withtag("crosshair")), 0)

    def test_switching_and_accepting_records_edited_monitor_only(self):
        original = {
            "monitors": {"primary": top_layout_to_json(default_top_layout())},
            "sub": {"rows": 2, "cols": 2, "keys": ["q", "w", "a", "s"]},
        }
        editor = self.open_editor(grid=original)
        editor.panel.monitor_combo.current(1)
        editor.panel.monitor_combo.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertEqual(editor.monitor.id, "secondary")
        self.select_cell(editor)
        editor.on_key(SimpleNamespace(keysym="y", char="y", state=0))
        editor.accept()

        self.assertIn("primary", editor.result["monitors"])
        self.assertEqual(editor.result["monitors"]["primary"], original["monitors"]["primary"])
        self.assertIn("secondary", editor.result["monitors"])
        self.assertEqual(editor.result["monitors"]["secondary"]["rows"][0]["cells"][0]["key"], "y")

    def test_reset_removes_monitor_record_and_accept_keeps_it_removed(self):
        grid = {"monitors": {
            "primary": top_layout_to_json(default_top_layout()),
            "secondary": top_layout_to_json(default_top_layout()),
        }}
        editor = self.open_editor(grid=grid, start="secondary")
        editor.reset_monitor()
        self.assertNotIn("secondary", editor._records)
        editor.accept()
        self.assertNotIn("secondary", editor.result["monitors"])
        self.assertIn("primary", editor.result["monitors"])

    def test_unedited_monitor_is_not_added_to_records(self):
        editor = self.open_editor(start="secondary")
        editor.accept()
        self.assertNotIn("secondary", editor.result["monitors"])

    def test_changing_subdivision_counts_rebuilds_key_buttons(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.panel.rows_var.set("2")
        self.assertEqual(len(editor.panel.sub_key_buttons), 6)
        editor.panel.cols_var.set("4")
        self.assertEqual(len(editor.panel.sub_key_buttons), 8)

    def test_one_by_one_subdivision_keeps_existing_key_arrangement(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.panel.rows_var.set("1")
        original_rows = editor.panel.sub_rows
        original_cols = editor.panel.sub_cols
        original_keys = list(editor.panel.sub_keys)
        original_buttons = list(editor.panel.sub_key_buttons)

        editor.panel.cols_var.set("1")

        self.assertEqual((editor.panel.sub_rows, editor.panel.sub_cols),
                         (original_rows, original_cols))
        self.assertEqual(editor.panel.sub_keys, original_keys)
        self.assertEqual(editor.panel.sub_key_buttons, original_buttons)
        with patch("keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror") as showerror:
            editor.accept()
        showerror.assert_called_once()
        self.assertTrue(editor.winfo_exists())
        self.assertIsNone(editor.result)

    def test_ok_rejects_reserved_and_duplicate_sub_keys_without_closing(self):
        cases = (("f9 w a s", {"f9"}), ("q q a s", set()))
        for keys, reserved in cases:
            with self.subTest(keys=keys):
                editor = self.open_editor(reserved=reserved)
                editor.panel.rows_var.set("2")
                editor.panel.cols_var.set("2")
                self.set_sub_keys(editor, keys)
                with patch(
                    "keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror"
                ) as showerror:
                    editor.accept()
                showerror.assert_called_once()
                self.assertTrue(editor.winfo_exists())
                self.assertIsNone(editor.result)
                editor.destroy()

    def test_ok_rejects_reserved_and_duplicate_top_keys_with_monitor_id(self):
        cases = (("reserved", {"y"}), ("duplicate", set()))
        for failure, reserved in cases:
            with self.subTest(failure=failure):
                editor = self.open_editor(reserved=reserved)
                key = "y" if failure == "reserved" else "a"
                editor._replace(set_cell_key(editor.layout, 0, 0, key))
                with patch(
                    "keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror"
                ) as showerror:
                    editor.accept()
                showerror.assert_called_once()
                self.assertIn("primary", showerror.call_args.args[1])
                self.assertTrue(editor.winfo_exists())
                editor.destroy()

    def test_ok_rejects_empty_top_key_without_closing(self):
        editor = self.open_editor()
        editor._replace(set_cell_key(editor.layout, 0, 0, ""))
        with patch(
            "keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror"
        ) as showerror:
            editor.accept()
        showerror.assert_called_once()
        self.assertTrue(editor.winfo_exists())
        self.assertIsNone(editor.result)
        editor.destroy()

    def test_initial_grid_is_deep_copied_until_accept(self):
        grid = {
            "monitors": {"primary": top_layout_to_json(default_top_layout())},
            "sub": {"rows": 2, "cols": 2, "keys": ["q", "w", "a", "s"]},
        }
        original = copy.deepcopy(grid)
        editor = self.open_editor(grid=grid)
        self.select_cell(editor)
        editor.on_key(SimpleNamespace(keysym="y", char="y", state=0))
        self.set_sub_keys(editor, "z x c v")

        self.assertEqual(grid, original)
        editor.destroy()

    def test_key_event_resolver_is_used_for_grid_keys(self):
        editor = GridEditorWindow(
            self.root, grid=None, monitors=self.monitors, start_monitor_id="primary",
            reserved=set(), key_name_from_event=lambda _event: ".",
        )
        self.addCleanup(editor.destroy)
        editor.on_key(SimpleNamespace(keysym="period", keycode=190, state=0))
        self.assertEqual(editor.layout.rows[0].cells[0].key, ".")

    def test_boundary_cursor_changes_for_row_and_cell_boundaries(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.on_motion(SimpleNamespace(x=50, y=33))
        self.assertEqual(editor.canvas.cget("cursor"), "sb_v_double_arrow")
        editor.on_motion(SimpleNamespace(x=25, y=10))
        self.assertEqual(editor.canvas.cget("cursor"), "sb_h_double_arrow")
        editor.on_motion(SimpleNamespace(x=5, y=5))
        self.assertEqual(editor.canvas.cget("cursor"), "")

    def test_editor_starts_with_top_left_cell_selected(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.assertEqual(editor.selected, (0, 0))
        self.assertEqual(str(editor.panel.buttons["段の追加"].cget("state")), "normal")
        self.assertIn("キーを押す", editor.panel.hint.cget("text"))

    def test_first_map_reapplies_monitor_geometry_once(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        with patch.object(editor, "after_idle", side_effect=lambda callback: callback()), patch.object(
            editor, "switch_monitor", wraps=editor.switch_monitor
        ) as switch_monitor, patch.object(editor, "attributes", wraps=editor.attributes) as attributes:
            editor._first_map_seen = False
            editor._on_first_map()
            editor._on_first_map()
        switch_monitor.assert_called_once_with("primary")
        attributes.assert_called_once_with("-alpha", 0.5)

    def test_label_position_check_redraws_and_is_saved_only_when_on(self):
        for initial, toggle, expected in ((None, True, "top_left"),
                                           ({"label_position": "top_left"}, False, "top_left"),
                                           ({"label_position": "top_left"}, True, "center")):
            with self.subTest(initial=initial, toggle=toggle):
                editor = self.open_editor(grid=initial)
                with patch("keyseq.presentation.dialogs.grid_editor_window.draw_cell_label") as draw:
                    if toggle:
                        editor.panel.label_position_check.invoke()
                    else:
                        editor.draw()
                self.assertEqual(editor.label_position, expected)
                self.assertTrue(draw.called)
                self.assertTrue(all(call.kwargs["position"] == expected for call in draw.call_args_list))
                editor.accept()
                if expected == "top_left":
                    self.assertEqual(editor.result["label_position"], expected)
                else:
                    self.assertNotIn("label_position", editor.result)

    def test_sub_buttons_capture_symbols_and_names_with_spaces_exclusively(self):
        editor = GridEditorWindow(
            self.root, grid=None, monitors=self.monitors, start_monitor_id="primary",
            reserved=set(), key_name_from_event=lambda event: event.name,
        )
        self.addCleanup(editor.destroy)
        for index, key in enumerate((".", "num 1")):
            editor.panel.sub_key_buttons[index].invoke()
            self.assertIsNone(editor.selected)
            self.assertEqual(editor.panel.sub_selected, index)
            self.assertEqual(editor.panel.sub_key_buttons[index].cget("relief"), tk.SUNKEN)
            editor.on_key(SimpleNamespace(name=key))
            self.assertEqual(editor.panel.sub_key_buttons[index].cget("text"), key)
        editor.on_key(SimpleNamespace(name="right shift"))
        self.assertEqual(editor.panel.sub_key_rows()[0][1], "num 1")
        editor.on_key(SimpleNamespace(name="esc"))
        self.assertIsNone(editor.panel.sub_selected)
        self.assertTrue(editor.winfo_exists())
        editor.panel.sub_key_buttons[0].invoke()
        self.select_cell(editor)
        self.assertIsNone(editor.panel.sub_selected)
        self.assertEqual(editor.selected, (0, 0))
        editor.accept()
        self.assertEqual(editor.result["sub"]["keys"][:2], [".", "num 1"])

    def test_sub_count_changes_replace_buttons_and_clear_sub_selection(self):
        from keyseq.domain.screen_grid import auto_fill_sub_keys

        editor = self.open_editor(reserved={"q"})
        self.addCleanup(editor.destroy)
        old_buttons = list(editor.panel.sub_key_buttons)
        old_buttons[0].invoke()
        editor.panel.rows_var.set("2")
        self.assertIsNone(editor.panel.sub_selected)
        self.assertEqual(len(editor.panel.sub_key_buttons), 6)
        self.assertTrue(all(not button.winfo_exists() for button in old_buttons))
        editor.panel.cols_var.set("4")
        self.assertEqual([button.cget("text") for button in editor.panel.sub_key_buttons],
                         list(auto_fill_sub_keys(2, 4, {"q"})))
        self.assertFalse(any(isinstance(child, tk.Entry)
                             for child in editor.panel.sub_keys_frame.winfo_children()))

    def test_count_spinbox_key_input_does_not_change_selected_grid_or_sub_key(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        top_key = editor.layout.rows[0].cells[0].key
        sub_key = editor.panel.sub_keys[0]
        for spinbox in editor.panel.count_spinboxes:
            spinbox.focus_force()
            spinbox.event_generate("<KeyPress>", keysym="x")
        self.assertEqual(editor.layout.rows[0].cells[0].key, top_key)
        self.assertEqual(editor.selected, (0, 0))
        editor.panel.sub_key_buttons[0].invoke()
        for spinbox in editor.panel.count_spinboxes:
            spinbox.focus_force()
            spinbox.event_generate("<KeyPress>", keysym="y")
        self.assertEqual(editor.panel.sub_keys[0], sub_key)

    def test_typing_sub_key_with_empty_column_count_uses_built_layout(self):
        editor = GridEditorWindow(
            self.root, grid=None, monitors=self.monitors, start_monitor_id="primary",
            reserved=set(), key_name_from_event=lambda event: event.name,
        )
        self.addCleanup(editor.destroy)
        editor.panel.sub_key_buttons[4].invoke()
        editor.panel.cols_var.set("")
        editor.on_key(SimpleNamespace(name="num 1"))
        self.assertEqual(editor.panel.sub_keys[4], "num 1")
        self.assertEqual(editor.panel.sub_key_buttons[4].cget("text"), "num 1")

    def test_switch_and_first_map_reapply_editor_then_panel_stacking(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        calls = []
        with patch.object(editor, "wm_attributes", side_effect=lambda *args: calls.append(("editor", args))), \
                patch.object(editor, "lift", side_effect=lambda: calls.append(("editor", "lift"))), \
                patch.object(editor.panel, "wm_attributes", side_effect=lambda *args: calls.append(("panel", args))), \
                patch.object(editor.panel, "lift", side_effect=lambda: calls.append(("panel", "lift"))), \
                patch.object(editor, "after_idle", side_effect=lambda callback: callback()):
            for action in (lambda: editor.switch_monitor("secondary"), editor._on_first_map):
                calls.clear()
                editor._first_map_seen = False
                action()
                self.assertEqual(calls, [("editor", ("-topmost", True)), ("editor", "lift"),
                                         ("panel", ("-topmost", True)), ("panel", "lift")])

    def test_subdivision_rows_require_column_count_and_accept_punctuation_keys(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.panel.rows_var.set("2")
        editor.panel.cols_var.set("2")
        editor.panel.sub_keys = ["a", ",", "x"]
        for index, key in enumerate(editor.panel.sub_keys):
            editor.panel.sub_key_buttons[index].configure(text=key)
        with patch("keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror") as showerror:
            editor.accept()
        self.assertIn("細分化・段2: キーは2個にしてください", showerror.call_args.args[1])
        self.assertTrue(editor.winfo_exists())
        editor.panel.sub_keys = ["a", ",", "/", "."]
        for index, key in enumerate(editor.panel.sub_keys):
            editor.panel.sub_key_buttons[index].configure(text=key)
        editor.accept()
        self.assertEqual(editor.result["sub"]["keys"], ["a", ",", "/", "."])


    def test_operation_buttons_show_default_and_customized_grid_values(self):
        editor = self.open_editor()
        self.assertEqual(tuple(editor.panel.op_key_buttons), GRID_OPS)
        self.assertEqual(
            {name: button.cget("text") for name, button in editor.panel.op_key_buttons.items()},
            dict(DEFAULT_OPS),
        )

        custom = {name: f"f{index + 1}" for index, name in enumerate(GRID_OPS)}
        editor.destroy()
        editor = self.open_editor(grid={"ops": custom})
        self.addCleanup(editor.destroy)
        self.assertEqual(
            {name: button.cget("text") for name, button in editor.panel.op_key_buttons.items()},
            custom,
        )

    def test_operation_key_selection_is_exclusive_and_kept_after_typing(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        original_top_key = editor.layout.rows[0].cells[0].key
        editor.panel.op_key_buttons["deepen"].invoke()
        self.assertIsNone(editor.selected)
        self.assertIsNone(editor.panel.sub_selected)
        self.assertEqual(editor.panel.op_selected, "deepen")
        editor.on_key(SimpleNamespace(keysym="g", char="g", state=0))
        self.assertEqual(editor.ops["deepen"], "g")
        self.assertEqual(editor.panel.op_key_buttons["deepen"].cget("text"), "g")
        self.assertEqual(editor.panel.op_selected, "deepen")
        self.assertEqual(editor.layout.rows[0].cells[0].key, original_top_key)

        editor.panel.sub_key_buttons[0].invoke()
        self.assertIsNone(editor.panel.op_selected)
        self.assertIsNone(editor.selected)
        editor.panel.op_key_buttons["back"].invoke()
        self.assertIsNone(editor.panel.sub_selected)
        self.select_cell(editor)
        self.assertIsNone(editor.panel.op_selected)
        self.assertIsNone(editor.panel.sub_selected)
        self.assertIsNotNone(editor.selected)

    def test_escape_clears_operation_selection_before_closing(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.panel.op_key_buttons["deepen"].invoke()

        editor.on_escape()

        self.assertIsNone(editor.panel.op_selected)
        self.assertTrue(editor.winfo_exists())
        self.assertIsNone(editor.result)

    def test_reset_operation_keys_restores_defaults_and_result_omits_defaults(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.ops["deepen"] = "g"
        editor.panel.update_op_buttons()
        editor.panel.op_key_buttons["deepen"].invoke()
        reset = next(child for child in editor.panel.ops_frame.winfo_children()
                     if isinstance(child, ttk.Button) and child.cget("text") == "操作キーを既定に戻す")
        reset.invoke()
        self.assertEqual(editor.ops, dict(DEFAULT_OPS))
        self.assertIsNone(editor.panel.op_selected)
        editor.accept()
        self.assertNotIn("ops", editor.result)

    def test_accept_saves_custom_operations_and_rejects_conflicts(self):
        custom = {name: f"f{index + 1}" for index, name in enumerate(GRID_OPS)}
        editor = self.open_editor()
        editor.ops = dict(custom)
        editor.accept()
        self.assertEqual(editor.result["ops"], custom)

        cases = (
            ("duplicate", "deepen", "f2", {"ops": custom}, set()),
            ("reserved", "deepen", "f9", None, {"f9"}),
            ("fixed esc", "deepen", "esc", None, set()),
            ("fixed num enter", "click", "num enter", None, set()),
            ("fixed esc on unselected connected monitor", "deepen", "space", {"monitors": {
                "secondary": top_layout_to_json(TopLayout((GridRow(1.0, (GridCell(1.0, "esc"),)),)))
            }}, set()),
            ("fixed num enter on unselected connected monitor", "deepen", "space", {"monitors": {
                "secondary": top_layout_to_json(TopLayout((GridRow(1.0, (GridCell(1.0, "num enter"),)),)))
            }}, set()),
            ("current frame", "deepen", "t", {"monitors": {"primary": top_layout_to_json(
                TopLayout((GridRow(1.0, (GridCell(1.0, "t"),)),)))}}, set()),
            ("default frame", "deepen", "r", {"monitors": {
                "primary": top_layout_to_json(TopLayout((GridRow(1.0, (GridCell(1.0, "g"),)),))),
                "secondary": top_layout_to_json(TopLayout((GridRow(1.0, (GridCell(1.0, "h"),)),))),
            }}, set()),
            ("subdivision", "deepen", "m", {"sub": {"rows": 2, "cols": 2,
                "keys": ["m", "n", "b", "v"]}}, set()),
        )
        for reason, operation, key, initial, reserved in cases:
            with self.subTest(reason=reason):
                editor = self.open_editor(grid=initial, reserved=reserved)
                editor.ops[operation] = key
                with patch("keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror") as showerror:
                    editor.accept()
                showerror.assert_called_once()
                self.assertTrue(editor.winfo_exists())
                self.assertIsNone(editor.result)
                editor.destroy()

        editor = self.open_editor()
        editor.ops["deepen"] = "h"
        editor._replace(set_cell_key(editor.layout, 0, 0, "h"))
        with patch("keyseq.presentation.dialogs.grid_editor_window.messagebox.showerror") as showerror:
            editor.accept()
        showerror.assert_called_once()
        self.assertTrue(editor.winfo_exists())
        editor.destroy()

    def test_split_and_refill_skip_custom_operation_keys_and_default_key_can_be_used(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        editor.ops["deepen"] = "t"
        editor.selected = (0, 0)
        editor.add_cell()
        self.assertNotIn("t", [cell.key for row in editor.layout.rows for cell in row.cells])
        editor.reassign()
        self.assertNotIn("t", [cell.key for row in editor.layout.rows for cell in row.cells])

        editor.panel.op_key_buttons["deepen"].invoke()
        editor.panel.rows_var.set("2")
        self.assertIsNone(editor.panel.op_selected)
        self.assertNotIn("t", editor.panel.sub_keys)
        editor.panel.op_key_buttons["deepen"].invoke()
        editor.switch_monitor("secondary")
        self.assertIsNone(editor.panel.op_selected)
        editor.panel.op_key_buttons["deepen"].invoke()
        editor.reset_monitor()
        self.assertIsNone(editor.panel.op_selected)
        editor.ops["deepen"] = "g"
        editor._replace(set_cell_key(editor.layout, 0, 0, "space"))
        editor.accept()
        self.assertEqual(editor.result["monitors"]["secondary"]["rows"][0]["cells"][0]["key"], "space")


    def test_panel_buttons_and_operation_keys_use_two_column_layout(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.root.update()

        button_columns = {button.grid_info()["column"] for button in editor.panel.buttons.values()}
        self.assertEqual(button_columns, {0, 1})
        for index, operation in enumerate(GRID_OPS):
            info = editor.panel.op_key_buttons[operation].grid_info()
            self.assertEqual(info["row"], index // 2)
            self.assertEqual(info["column"], (index % 2) * 2 + 1)

    def test_panel_scroll_area_respects_height_and_keeps_actions_visible(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        # 初回の表示で switch_monitor がやり直され上限が画面の高さから決まり直すので、表示が落ち着いてから設定する。
        self.root.update()
        editor.panel.set_max_height(200)
        self.root.update()

        self.assertTrue(editor.panel.scrollbar.winfo_ismapped())
        self.assertLessEqual(editor.panel.winfo_height(), 200)
        self.assertTrue(all(child.winfo_ismapped() for child in editor.panel.actions.winfo_children()))

    def test_panel_scrollbar_hides_when_content_fits(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        # 初回の表示で switch_monitor がやり直され上限が画面の高さから決まり直すので、表示が落ち着いてから設定する。
        self.root.update()
        editor.panel.set_max_height(2000)
        self.root.update()

        self.assertFalse(editor.panel.scrollbar.winfo_ismapped())

    def test_rebuilding_nine_subdivision_rows_remeasures_scroll_region(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        # 初回の表示で switch_monitor がやり直され上限が画面の高さから決まり直すので、表示が落ち着いてから設定する。
        self.root.update()
        editor.panel.set_max_height(200)
        self.root.update()
        before = editor.panel.canvas.bbox("all")
        before_height = before[3] - before[1]

        editor.panel.rows_var.set("9")
        self.root.update()
        after = editor.panel.canvas.bbox("all")
        after_height = after[3] - after[1]

        self.assertGreater(after_height, before_height)

    def test_nine_subdivision_columns_expand_scroll_area_width(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.root.update()
        before_width = editor.panel.canvas.winfo_reqwidth()

        editor.panel.cols_var.set("9")
        self.root.update()

        self.assertGreater(editor.panel.canvas.winfo_reqwidth(), before_width)

    def test_nine_by_nine_subdivision_shows_scrollbar_and_full_scrollregion(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        # 初回の表示で switch_monitor がやり直され上限が画面の高さから決まり直すので、表示が落ち着いてから設定する。
        self.root.update()
        editor.panel.set_max_height(200)
        editor.panel.rows_var.set("9")
        editor.panel.cols_var.set("9")
        self.root.update()

        self.assertTrue(editor.panel.scrollbar.winfo_ismapped())
        bounds = editor.panel.canvas.bbox("all")
        self.assertEqual(bounds[3] - bounds[1], editor.panel._scroll_content.winfo_reqheight())

    def test_scroll_measurement_does_not_loop_after_nine_by_nine_rebuild(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.root.update()

        with patch.object(
            editor.panel, "_measure_scroll_area", wraps=editor.panel._measure_scroll_area
        ) as measure:
            editor.panel.set_max_height(200)
            editor.panel.rows_var.set("9")
            editor.panel.cols_var.set("9")
            for _ in range(3):
                self.root.update()

            self.assertLessEqual(measure.call_count, 10)

    def test_operation_key_button_fits_page_down_text(self):
        editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.root.update()
        operation = GRID_OPS[0]
        editor.ops[operation] = "page down"
        editor.panel.update_op_buttons()
        self.root.update()
        button = editor.panel.op_key_buttons[operation]
        measured_text_width = tkfont.Font(
            root=button, font=button.cget("font")
        ).measure("page down")

        self.assertGreaterEqual(button.winfo_reqwidth(), measured_text_width)

    def test_aqua_key_buttons_select_with_label_appearance(self):
        from keyseq.presentation.screen_grid import grid_editor_panel

        with patch.object(grid_editor_panel, "is_aqua", return_value=True):
            editor = self.open_editor()
        self.addCleanup(editor.destroy)
        panel = editor.panel
        self.assertTrue(all(isinstance(button, grid_editor_panel._AquaKeyButton)
                            for button in panel.sub_key_buttons))
        self.assertTrue(all(isinstance(button, grid_editor_panel._AquaKeyButton)
                            for button in panel.op_key_buttons.values()))
        buttons = panel.sub_key_buttons
        buttons[0].invoke()
        self.assertEqual(buttons[0].cget("relief"), tk.SUNKEN)
        self.assertEqual(buttons[0].cget("background"), "#ffcc66")
        self.assertEqual(buttons[1].cget("relief"), tk.RAISED)
        self.assertEqual(buttons[1].cget("background"), "#e0e0e0")
        op_buttons = panel.op_key_buttons
        op_buttons["deepen"].invoke()
        self.assertEqual(op_buttons["deepen"].cget("relief"), tk.SUNKEN)
        self.assertEqual(op_buttons["deepen"].cget("background"), "#ffcc66")
        other = next(button for key, button in op_buttons.items() if key != "deepen")
        self.assertEqual(other.cget("relief"), tk.RAISED)
        self.assertEqual(other.cget("background"), "#e0e0e0")

    def test_aqua_key_button_release_invokes_command_only_on_label(self):
        from keyseq.presentation.screen_grid.grid_editor_panel import _AquaKeyButton

        calls = []
        button = _AquaKeyButton(self.root, text="x", command=lambda: calls.append("called"))
        self.addCleanup(button.destroy)
        # テストの root は表示しないため大きさを与える。
        patch.object(button, "winfo_width", return_value=40).start()
        patch.object(button, "winfo_height", return_value=20).start()
        self.addCleanup(patch.stopall)
        # 表示していないウィジェットには event_generate のクリックが届かないため、bind を確かめてハンドラを直接呼ぶ。
        self.assertTrue(button.bind("<ButtonRelease-1>"))
        button._on_release(SimpleNamespace(x=1, y=1))
        self.assertEqual(calls, ["called"])
        button._on_release(SimpleNamespace(x=45, y=1))
        self.assertEqual(calls, ["called"])

    def test_non_aqua_key_buttons_remain_tk_buttons(self):
        from keyseq.presentation.screen_grid import grid_editor_panel

        with patch.object(grid_editor_panel, "is_aqua", return_value=False):
            editor = self.open_editor()
        self.addCleanup(editor.destroy)
        self.assertTrue(all(type(button) is tk.Button for button in editor.panel.sub_key_buttons))
        self.assertTrue(all(type(button) is tk.Button
                            for button in editor.panel.op_key_buttons.values()))


class GridEditorWindowPointerFocusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError as error:
            raise unittest.SkipTest(f"Tk display is unavailable: {error}")

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.addCleanup(self.__class__.root.update)
        self.monitors = [MonitorInfo("primary", (0, 0, 100, 100), True)]

    def test_backend_capability_controls_global_grab_and_pointer_focus(self):
        from keyseq.infrastructure.os_backend import get_backend

        module = "keyseq.presentation.dialogs.grid_editor_window"
        for enabled in (True, False):
            with self.subTest(enabled=enabled), patch.object(
                get_backend().window, "hands_grab_to_active_child_window", return_value=enabled,
            ) as capability, patch(f"{module}.grab_modal") as grab, \
                    patch(f"{module}.install_pointer_focus") as install:
                order = []
                install.side_effect = lambda *args: order.append("install")
                grab.side_effect = lambda *args, **kwargs: order.append("grab")
                editor = GridEditorWindow(
                    self.root, grid=None, monitors=self.monitors,
                    start_monitor_id="primary", reserved=set(),
                )
                capability.assert_called_once_with()
                grab.assert_called_once_with(
                    editor, self.root, focus=editor.canvas,
                    help_follow=False, global_grab=enabled,
                )
                if enabled:
                    install.assert_called_once_with(editor, editor.panel)
                    self.assertEqual(order, ["install", "grab"])
                else:
                    install.assert_not_called()
                    self.assertEqual(order, ["grab"])
                editor.destroy()

    def test_unavailable_backend_capability_uses_local_grab(self):
        from keyseq.infrastructure.os_backend import get_backend

        module = "keyseq.presentation.dialogs.grid_editor_window"
        with patch.object(
            get_backend().window, "hands_grab_to_active_child_window", side_effect=OSError("unavailable"),
        ) as capability, patch(f"{module}.grab_modal") as grab, \
                patch(f"{module}.install_pointer_focus") as install:
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
            self.addCleanup(editor.destroy)
            capability.assert_called_once_with()
            grab.assert_called_once_with(
                editor, self.root, focus=editor.canvas, help_follow=False, global_grab=False,
            )
            install.assert_not_called()

    def test_global_grab_schedules_stacking_for_window_and_panel_maps(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        with patch(f"{module}.get_backend") as backend, patch(f"{module}.grab_modal"), \
                patch(f"{module}.install_pointer_focus"):
            backend.return_value.window.hands_grab_to_active_child_window.return_value = True
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        self.root.update()
        with patch.object(editor, "after_idle") as schedule:
            editor.event_generate("<Map>")
            self.root.update()
            self.assertTrue(schedule.called)
            schedule.reset_mock()

            editor.panel.event_generate("<Map>")
            self.root.update()
            self.assertTrue(schedule.called)

    def test_global_grab_does_not_schedule_for_child_map(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        with patch(f"{module}.get_backend") as backend, patch(f"{module}.grab_modal"), \
                patch(f"{module}.install_pointer_focus"):
            backend.return_value.window.hands_grab_to_active_child_window.return_value = True
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        self.root.update()
        with patch.object(editor, "after_idle") as schedule:
            editor.canvas.event_generate("<Map>")
            self.root.update()
            schedule.assert_not_called()

    def test_local_grab_does_not_schedule_for_window_or_panel_map(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        with patch(f"{module}.get_backend") as backend, patch(f"{module}.grab_modal"):
            backend.return_value.window.hands_grab_to_active_child_window.return_value = False
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        self.root.update()
        with patch.object(editor, "after_idle") as schedule:
            editor.event_generate("<Map>")
            self.root.update()
            editor.panel.event_generate("<Map>")
            self.root.update()
            schedule.assert_not_called()

    def test_non_aqua_does_not_create_command_key_handler(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        with patch(f"{module}.is_aqua", return_value=False), \
                patch(f"{module}.GridEditorCommandKeys") as command_keys, \
                patch(f"{module}.grab_modal"):
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        command_keys.assert_not_called()
        self.assertIsNone(editor._command_keys)

    def test_leftover_repeat_is_not_recorded(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        command_keys = SimpleNamespace(is_leftover_repeat=lambda _event: True)
        with patch(f"{module}.is_aqua", return_value=True), \
                patch(f"{module}.GridEditorCommandKeys", return_value=command_keys), \
                patch(f"{module}.grab_modal"):
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        selected = (0, 0)
        editor.selected = selected
        before = copy.deepcopy(editor.layout)
        event = SimpleNamespace(keysym="w", char="w", state=0, keycode=13)
        with patch.object(editor, "_record_key") as record:
            self.assertEqual(editor.on_key(event), "break")
        record.assert_not_called()
        self.assertEqual(editor.layout, before)
        self.assertEqual(editor.selected, selected)

    def test_leftover_repeat_escape_does_not_change_selection_or_close_window(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        command_keys = SimpleNamespace(is_leftover_repeat=lambda _event: True)
        with patch(f"{module}.is_aqua", return_value=True), \
                patch(f"{module}.GridEditorCommandKeys", return_value=command_keys), \
                patch(f"{module}.grab_modal"):
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        selected = (0, 0)
        editor.selected = selected
        event = SimpleNamespace(keysym="Escape", keycode=9)
        with patch.object(editor, "destroy") as destroy:
            self.assertEqual(editor.on_escape(event), "break")
        destroy.assert_not_called()
        self.assertEqual(editor.selected, selected)

    def test_escape_without_leftover_repeat_keeps_existing_behavior(self):
        module = "keyseq.presentation.dialogs.grid_editor_window"
        command_keys = SimpleNamespace(is_leftover_repeat=lambda _event: False)
        with patch(f"{module}.is_aqua", return_value=True), \
                patch(f"{module}.GridEditorCommandKeys", return_value=command_keys), \
                patch(f"{module}.grab_modal"):
            editor = GridEditorWindow(
                self.root, grid=None, monitors=self.monitors,
                start_monitor_id="primary", reserved=set(),
            )
        self.addCleanup(editor.destroy)
        selected = (0, 0)
        editor.selected = selected
        event = SimpleNamespace(keysym="Escape", keycode=9)
        self.assertEqual(editor.on_escape(event), "break")
        self.assertIsNone(editor.selected)


if __name__ == "__main__":
    unittest.main()
