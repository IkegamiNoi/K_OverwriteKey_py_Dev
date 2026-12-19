from __future__ import annotations

import copy
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import Mock, patch
from tests_ui.escape_delivery import send_escape
from tests_ui.hook_resume_wait import wait_for_hook_pause_count

from keyseq.application.config_service.contracts import (
    KIND_KEYMAP, ORPHAN_CANDIDATE, ORPHAN_PROTECTED, ORPHAN_REFERENCED,
    OrphanEntry, OrphanScanResult,
)
from keyseq.application.config_service.contracts import QuarantineResult
from keyseq.application.config_service.contracts import SOURCE_UNREADABLE
from keyseq.application.save_plan import SavePlan
from keyseq.presentation import app as app_module
from keyseq.presentation.controllers.config_io import orphan_sweep_io as sweep_module
from keyseq.presentation.dialogs import orphan_sweep_dialog
from keyseq.presentation.dialogs.reference_cleanup_dialog import ReferenceCleanupDialog
from keyseq.presentation.orphan_sweep_text import (
    format_orphan_notice, format_orphan_plan, format_quarantine_result,
)
from keyseq.presentation.views.menu_bar import build_menu_bar
from keyseq.shared.i18n import fix_language

fix_language("ja")


class OrphanSweepFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app_module.App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        # 破棄前に保留中の after(0) を流し、後続モジュールへ持ち越さない。
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        self._patch(self.app, "keymap_set_path", "saved.json")
        self._patch(self.app, "_startup_settings", {"keymap_set_path": " startup.json "})
        self.dirty = self._patch(self.app.dirty_tracker, "has_unsaved_changes", return_value=False)
        self.ask = self._patch(sweep_module.messagebox, "askyesno", return_value=False)
        self.info = self._patch(sweep_module.messagebox, "showinfo")
        self.save = self._patch(self.app.keymap_set_io, "save_keymap_set", return_value=True)
        self.save_as = self._patch(self.app.keymap_set_io, "save_as", return_value=True)
        self._patch(self.app.keymap_set_io, "confirm_save_if_dirty",
                    side_effect=AssertionError("逆の確認フローを呼んではならない"))
        self._patch(sweep_module.messagebox, "askyesnocancel",
                    side_effect=AssertionError("保存する / 中止する以外の選択肢"))
        self.dialog = Mock(result=True)
        self.dialog_dirs = None
        self.open_dialog = self._patch(sweep_module, "OrphanSweepDialog",
                                       side_effect=self._open_dialog)
        self.confirm = Mock(result=False)
        self.open_confirm = self._patch(sweep_module, "ReferenceCleanupDialog",
                                        return_value=self.confirm)
        self.quarantine = self._patch(self.app.config_service, "quarantine_orphans",
                                      return_value=self._quarantine_result())

    def _open_dialog(self, parent, *, scan_dirs, initial_dir):
        self.dialog.scan_dirs = scan_dirs if self.dialog_dirs is None else self.dialog_dirs
        return self.dialog

    def _patch(self, target, name, *args, **kwargs):
        patcher = patch.object(target, name, *args, **kwargs)
        value = patcher.start()
        self.addCleanup(patcher.stop)
        return value

    @staticmethod
    def _result(state=None, *, unreadable=False):
        entries = () if state is None else (OrphanEntry(KIND_KEYMAP, "user/keymaps/child.json", state),)
        sources = (("broken.json", SOURCE_UNREADABLE),) if unreadable else ()
        return OrphanScanResult(entries, sources, (), ())

    @staticmethod
    def _quarantine_result(**overrides):
        fields = dict(unit_id="20260906_101500", moved=(), failed=(),
                      dropped_paths=(), newly_orphan_count=0, aborted_reason="")
        fields.update(overrides)
        return QuarantineResult(**fields)

    def test_unsaved_no_stops_before_save_collection_and_scan(self):
        self.dirty.return_value = True
        with patch.object(self.app.config_service, "collect_protected_paths") as collect, patch.object(
            self.app.config_service, "scan_orphans",
        ) as scan:
            self.app.orphan_sweep_io.run_sweep()
        self.ask.assert_called_once_with("未使用ファイルの整理", "整理の前に保存が必要です。保存しますか？")
        self.save.assert_not_called()
        self.save_as.assert_not_called()
        collect.assert_not_called()
        scan.assert_not_called()
        self.info.assert_not_called()

    def test_unsaved_yes_saves_existing_set_before_collection_and_scan(self):
        self.dirty.return_value = self.ask.return_value = True
        events = []
        self.save.side_effect = lambda **kwargs: events.append("save") or True
        with patch.object(self.app.config_service, "collect_protected_paths",
                          side_effect=lambda *args, **kwargs: events.append("collect") or ()):
            with patch.object(self.app.config_service, "scan_orphans",
                              side_effect=lambda **kwargs: events.append("scan") or self._result()):
                self.app.orphan_sweep_io.run_sweep()
        self.assertEqual(events, ["save", "collect", "scan"])
        self.save.assert_called_once_with(show_success_dialog=False)
        self.save_as.assert_not_called()

    def test_save_as_success_uses_updated_runtime_and_path(self):
        self.app.keymap_set_path = ""
        self.dirty.return_value = self.ask.return_value = True
        self._patch(self.app, "data", {})

        def save_as(**kwargs):
            self.app.keymap_set_path = "newly-saved.json"
            self.app.data = {"hotkey_presets_path": "new-presets.json"}
            return True

        self.save_as.side_effect = save_as
        with patch.object(self.app.config_service, "collect_protected_paths", return_value=()) as collect:
            with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                self.app.orphan_sweep_io.run_sweep()
        self.save_as.assert_called_once_with(show_success_dialog=False)
        self.save.assert_not_called()
        collect.assert_called_once_with({"hotkey_presets_path": "new-presets.json"},
                                        keymap_set_path="newly-saved.json")
        self.assertEqual(scan.call_args.kwargs["current_keymap_set_path"], "newly-saved.json")

    def test_save_failure_or_save_as_cancel_stops_collection_and_scan(self):
        self.dirty.return_value = self.ask.return_value = True
        self.save.return_value = self.save_as.return_value = False
        for source in ("saved.json", ""):
            with self.subTest(source=source):
                self.app.keymap_set_path = source
                with patch.object(self.app.config_service, "collect_protected_paths") as collect:
                    with patch.object(self.app.config_service, "scan_orphans") as scan:
                        self.app.orphan_sweep_io.run_sweep()
                collect.assert_not_called()
                scan.assert_not_called()
        self.save.assert_called_once_with(show_success_dialog=False)
        self.save_as.assert_called_once_with(show_success_dialog=False)
        self.info.assert_not_called()

    def test_clean_runtime_scans_without_save_confirmation(self):
        with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
            self.app.orphan_sweep_io.run_sweep()
        scan.assert_called_once()
        self.ask.assert_not_called()
        self.save.assert_not_called()
        self.save_as.assert_not_called()

    def test_zero_candidates_only_notifies_without_opening_dialog(self):
        for state in (None, ORPHAN_PROTECTED):
            with self.subTest(state=state):
                result = self._result(state, unreadable=True)
                self.info.reset_mock()
                with patch.object(self.app.config_service, "scan_orphans", return_value=result):
                    with patch.object(tk.Toplevel, "__init__", side_effect=AssertionError("unexpected dialog")):
                        self.app.orphan_sweep_io.run_sweep()
                self.info.assert_called_once_with("未使用ファイルの整理", "\n".join(format_orphan_notice(result)))
                self.open_confirm.assert_not_called()
                self.quarantine.assert_not_called()
        self.ask.assert_not_called()

    def test_candidates_are_presented_with_warning_first_in_confirmation_dialog(self):
        result = self._result(ORPHAN_CANDIDATE, unreadable=True)
        with patch.object(self.app.config_service, "scan_orphans", return_value=result):
            self.app.orphan_sweep_io.run_sweep()
        self.open_confirm.assert_called_once_with(
            self.app, title="未使用ファイルの整理", lines=format_orphan_plan(result),
            header="退避する未使用の候補を確認してください。", run_label="退避する",
        )
        self.confirm.wait_window.assert_called_once_with()
        self.assertTrue(self.open_confirm.call_args.kwargs["lines"][0].startswith("警告:"))
        self.ask.assert_not_called()

    def test_confirmation_cancel_does_not_quarantine_or_notify(self):
        self.confirm.result = False
        with patch.object(self.app.config_service, "scan_orphans",
                          return_value=self._result(ORPHAN_CANDIDATE)):
            self.app.orphan_sweep_io.run_sweep()
        self.open_confirm.assert_called_once()
        self.quarantine.assert_not_called()
        self.info.assert_not_called()

    def test_quarantine_receives_only_candidate_paths_and_the_scan_arguments(self):
        self.confirm.result = True
        entries = (
            OrphanEntry(KIND_KEYMAP, "user/keymaps/candidate.json", ORPHAN_CANDIDATE),
            OrphanEntry(KIND_KEYMAP, "user/keymaps/referenced.json", ORPHAN_REFERENCED),
            OrphanEntry(KIND_KEYMAP, "user/keymaps/protected.json", ORPHAN_PROTECTED),
        )
        result = OrphanScanResult(entries, (), (), ())
        quarantined = self._quarantine_result(moved=((KIND_KEYMAP, "user/keymaps/candidate.json"),))
        self.quarantine.return_value = quarantined
        with patch.object(self.app.config_service, "scan_orphans", return_value=result) as scan:
            self.app.orphan_sweep_io.run_sweep()
        self.quarantine.assert_called_once_with(
            ["user/keymaps/candidate.json"], **scan.call_args.kwargs,
        )
        self.info.assert_called_once_with(
            "未使用ファイルの整理", "\n".join(format_quarantine_result(quarantined)),
        )

    def test_unreadable_sources_do_not_block_quarantine(self):
        self.confirm.result = True
        result = self._result(ORPHAN_CANDIDATE, unreadable=True)
        with patch.object(self.app.config_service, "scan_orphans", return_value=result):
            self.app.orphan_sweep_io.run_sweep()
        self.quarantine.assert_called_once()
        self.assertEqual(self.quarantine.call_args.args[0], ["user/keymaps/child.json"])
        self.ask.assert_not_called()

    def test_quarantine_flow_does_not_touch_dirty_state_or_runtime(self):
        self.confirm.result = True
        self._patch(self.app, "data", {"keymaps": [{"name": "one"}]})
        runtime = copy.deepcopy(self.app.data)
        self._patch(self.app.dirty_tracker, "set_dirty",
                    side_effect=AssertionError("dirty 状態を変えてはならない"))
        self._patch(self.app.dirty_tracker, "sync_dirty_state",
                    side_effect=AssertionError("dirty 状態を変えてはならない"))
        with patch.object(self.app.config_service, "scan_orphans",
                          return_value=self._result(ORPHAN_CANDIDATE)):
            self.app.orphan_sweep_io.run_sweep()
        self.quarantine.assert_called_once()
        self.assertEqual(self.app.data, runtime)

    def test_scan_arguments_use_config_root_startup_current_and_protected_paths(self):
        protected = ("saved.json", "user/keymaps/runtime.json")
        with patch.object(self.app.config_service, "collect_protected_paths", return_value=protected) as collect:
            with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                self.app.orphan_sweep_io.run_sweep()
        collect.assert_called_once_with(self.app.data, keymap_set_path=self.app.keymap_set_path)
        self.assertTrue(self.app.config_root)
        scan.assert_called_once_with(config_root=self.app.config_root, scan_dirs=[],
                                     startup_keymap_set_path="startup.json",
                                     current_keymap_set_path=self.app.keymap_set_path,
                                     protected_paths=protected)

    def _invoke_settings_command(self, label):
        menubar = self.app.menubar
        for top_index in range(menubar.index("end") + 1):
            if menubar.type(top_index) != "cascade" or menubar.entrycget(top_index, "label") != "設定":
                continue
            submenu = self.app.nametowidget(menubar.entrycget(top_index, "menu"))
            for index in range(submenu.index("end") + 1):
                if submenu.type(index) == "command" and submenu.entrycget(index, "label") == label:
                    submenu.invoke(index)
                    self.app.update()
                    return True
        return False

    def test_settings_menu_runs_sweep(self):
        self.addCleanup(build_menu_bar, self.app)
        with patch.object(self.app.orphan_sweep_io, "run_sweep") as run:
            build_menu_bar(self.app)
            invoked = self._invoke_settings_command("未使用ファイルの整理…")
        self.assertTrue(invoked, "未使用ファイルの整理… メニューが見つかりません")
        run.assert_called_once()

    @staticmethod
    def _snapshot(root):
        return {
            path.relative_to(root).as_posix(): (
                None if path.is_dir() else (path.read_bytes(), path.stat().st_mtime_ns)
            )
            for path in root.rglob("*")
        }

    def test_real_sweep_does_not_write_files_or_change_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = root / "user" / "keymaps" / "unused.json"
            child.parent.mkdir(parents=True)
            child.write_bytes(b'{"mappings": {}}')
            before = self._snapshot(root)
            with patch.object(self.app, "config_root", str(root)), patch.object(
                self.app, "keymap_set_path", "",
            ), patch.object(self.app, "_startup_settings", {}), patch.object(self.app, "data", {}):
                runtime = copy.deepcopy(self.app.data)
                self.app.orphan_sweep_io.run_sweep()
                self.assertEqual(self.app.data, runtime)
            self.assertEqual(self._snapshot(root), before)
        self.assertIn("キーマップ: user/keymaps/unused.json",
                      self.open_confirm.call_args.kwargs["lines"])
        self.quarantine.assert_not_called()
        self.info.assert_not_called()
        self.save.assert_not_called()
        self.save_as.assert_not_called()
        self.ask.assert_not_called()


    def test_stored_scan_dirs_are_normalized_for_dialog_and_scan(self):
        root = Path(self.app.config_root)
        self.app._startup_settings[sweep_module.SCAN_DIRS_KEY] = [
            " extra ", str(root / "extra"), "other",
        ]
        with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
            self.app.orphan_sweep_io.run_sweep()
        self.open_dialog.assert_called_once_with(
            self.app, scan_dirs=("extra", "other"), initial_dir=self.app.config_root,
        )
        self.dialog.wait_window.assert_called_once_with()
        self.assertEqual(scan.call_args.kwargs["scan_dirs"], ["extra", "other"])

    def test_broken_scan_dir_settings_do_not_stop_scan(self):
        for value, expected in ((None, []), ("extra", []), ({}, []),
                                ([None, 1, {}, [], "extra", " "], ["extra"])):
            with self.subTest(value=value):
                self.app._startup_settings[sweep_module.SCAN_DIRS_KEY] = value
                with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                    self.app.orphan_sweep_io.run_sweep()
                self.assertEqual(scan.call_args.kwargs["scan_dirs"], expected)

    def test_dialog_run_scans_and_close_does_not_scan(self):
        for result in (True, False):
            with self.subTest(result=result):
                self.dialog.result = result
                with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                    self.app.orphan_sweep_io.run_sweep()
                self.assertEqual(scan.call_count, int(result))

    def test_changed_settings_are_saved_even_when_dialog_is_closed(self):
        self.dialog_dirs = (" extra ", str(Path(self.app.config_root) / "extra"), "other")
        for result in (True, False):
            with self.subTest(result=result):
                self.dialog.result = result
                with patch.object(self.app.startup_io, "write_startup", return_value=True) as write:
                    with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                        self.app.orphan_sweep_io.run_sweep()
                write.assert_called_once_with({sweep_module.SCAN_DIRS_KEY: ["extra", "other"]})
                self.assertEqual(scan.call_count, int(result))

    def test_unchanged_normalized_settings_are_not_written(self):
        self.app._startup_settings[sweep_module.SCAN_DIRS_KEY] = ["extra"]
        self.dialog_dirs = (str(Path(self.app.config_root) / "extra"), "extra")
        with patch.object(self.app.startup_io, "write_startup") as write:
            with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()):
                self.app.orphan_sweep_io.run_sweep()
        write.assert_not_called()

    def test_failed_settings_write_does_not_stop_scan(self):
        self.dialog_dirs = ("extra",)
        with patch.object(self.app.startup_io, "write_startup", return_value=False) as write:
            with patch.object(self.app.config_service, "scan_orphans", return_value=self._result()) as scan:
                self.app.orphan_sweep_io.run_sweep()
        write.assert_called_once_with({sweep_module.SCAN_DIRS_KEY: ["extra"]})
        self.assertEqual(scan.call_args.kwargs["scan_dirs"], ["extra"])

    def test_settings_save_only_uses_startup_io(self):
        self.dialog.result = False
        self.dialog_dirs = ("extra",)
        with patch.object(self.app.startup_io, "write_startup", return_value=True) as write:
            with patch.object(self.app.config_service, "save_startup") as save_startup:
                self.app.orphan_sweep_io.run_sweep()
        write.assert_called_once_with({sweep_module.SCAN_DIRS_KEY: ["extra"]})
        save_startup.assert_not_called()
        with patch.object(self.app.config_service, "save_startup") as save_startup:
            self.assertTrue(self.app.startup_io.write_startup({sweep_module.SCAN_DIRS_KEY: ["extra"]}))
        save_startup.assert_called_once()
        self.assertEqual(save_startup.call_args.args[1][sweep_module.SCAN_DIRS_KEY], ["extra"])

    def _prepare_real_keymap_save(self, root):
        path = str(root / "user" / "keymap_sets" / "saved.json")
        self._patch(self.app, "config_root", str(root))
        self._patch(self.app, "startup_path", str(root / "config.json"))
        self._patch(self.app, "data", self.app.config_service.new_default_data())
        self._patch(self.app.paths, "preferred_startup_path", return_value=str(root / "config.json"))
        self._patch(self.app.paths, "normalize_keymap_set_save_path", return_value=path)
        self._patch(self.app.keymap_set_io, "ask_save_location", return_value="default")
        self._patch(self.app.keymap_set_io._child_save, "_collect_child_save_plan", return_value=(SavePlan(), "", False))
        self._patch(self.app.keymap_set_io, "_clear_saved_child_dirty_flags")
        self._patch(self.app.dirty_tracker, "sync_trigger_set_source_path_from_data")
        self._patch(self.app.dirty_tracker, "set_dirty")
        self._patch(self.app.dirty_tracker, "sync_dirty_state")
        self._patch(self.app, "_set_flash_message")
        return path

    def test_scan_dirs_and_existing_settings_survive_real_keymap_set_save(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = self._prepare_real_keymap_save(root)
            self.app._startup_settings = {"ui_font_delta_pt": 2, "custom_setting": {"keep": True}}
            self.dialog.result = False
            self.dialog_dirs = ("extra",)
            self.app.orphan_sweep_io.run_sweep()
            startup_path = root / "config.json"
            before = json.loads(startup_path.read_text(encoding="utf-8"))
            self.assertEqual(before[sweep_module.SCAN_DIRS_KEY], ["extra"])
            self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                path, flash_message="保存しました。", show_success_dialog=False,
            ))
            self.assertTrue(Path(path).is_file())
            after = json.loads(startup_path.read_text(encoding="utf-8"))
            for key in (sweep_module.SCAN_DIRS_KEY, "ui_font_delta_pt", "custom_setting"):
                self.assertEqual(after[key], before[key])

    def test_missing_scan_dirs_are_retained_and_reported_without_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = {sweep_module.SCAN_DIRS_KEY: ["missing"]}
            self._patch(self.app, "config_root", directory)
            self._patch(self.app, "keymap_set_path", "")
            self._patch(self.app, "_startup_settings", settings)
            self._patch(self.app, "data", {})
            before = self._snapshot(root)
            with patch.object(self.app.startup_io, "write_startup") as write:
                with patch.object(self.app.config_service, "scan_orphans",
                                  wraps=self.app.config_service.scan_orphans) as scan:
                    self.app.orphan_sweep_io.run_sweep()
            self.assertEqual(self.app._startup_settings, settings)
            write.assert_not_called()
            self.assertEqual(self._snapshot(root), before)
            result = self.app.config_service.scan_orphans(**scan.call_args.kwargs)
            # A-4: 既定ディレクトリの不在は「見つからなかった指定ディレクトリ」に含めない（§3-5-1）。
            self.assertEqual(result.missing_scan_dirs, ("missing",))
        message = self.info.call_args.args[1]
        self.assertIn("見つからなかった探索フォルダ: 1件", message)
        for path in result.missing_scan_dirs:
            self.assertIn(f"  {path}", message)
        self.assertNotIn("警告", message)


class ReferenceCleanupDialogLabelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app_module.App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        # 破棄前に保留中の after(0) を流し、後続モジュールへ持ち越さない。
        cls.app.update()
        cls.app.destroy()

    def _dialog(self, **overrides):
        dialog = ReferenceCleanupDialog(self.app, title="確認", lines=("one",), **overrides)
        self.addCleanup(lambda: dialog.destroy() if dialog.winfo_exists() else None)
        return dialog

    @staticmethod
    def _texts(widget, kind):
        texts = []
        for child in widget.winfo_children():
            if isinstance(child, kind):
                texts.append(child.cget("text"))
            texts.extend(ReferenceCleanupDialogLabelTest._texts(child, kind))
        return texts

    def test_default_header_and_run_label_are_unchanged(self):
        dialog = self._dialog()
        self.assertEqual(self._texts(dialog, ttk.Label), ["除去する参照元を確認してください。"])
        self.assertEqual(self._texts(dialog, ttk.Button), ["?", "実行", "キャンセル"])
        dialog.destroy()

    def test_quarantine_labels_replace_only_header_and_run_button(self):
        dialog = self._dialog(header="退避する未使用の候補を確認してください。", run_label="退避する")
        self.assertEqual(self._texts(dialog, ttk.Label), ["退避する未使用の候補を確認してください。"])
        self.assertEqual(self._texts(dialog, ttk.Button), ["?", "退避する", "キャンセル"])
        self.assertFalse(dialog.result)
        dialog._run()
        self.assertTrue(dialog.result)
        self.assertFalse(dialog.winfo_exists())


class OrphanSweepDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = app_module.App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        # 破棄前に保留中の after(0) を流し、後続モジュールへ持ち越さない。
        cls.app.update()
        cls.app.destroy()

    def _dialog(self, scan_dirs=("one", "two")):
        dialog = orphan_sweep_dialog.OrphanSweepDialog(
            self.app, scan_dirs=scan_dirs, initial_dir=self.app.config_root,
        )
        self.addCleanup(lambda: dialog.destroy() if dialog.winfo_exists() else None)
        return dialog

    def test_initial_list_and_scan_dirs_match_input(self):
        dialog = self._dialog()
        self.assertEqual(dialog.listbox.get(0, tk.END), ("one", "two"))
        self.assertEqual(dialog.scan_dirs, ("one", "two"))
        self.assertFalse(dialog.result)
        dialog.destroy()
        self.assertEqual(dialog.scan_dirs, ("one", "two"))

    def test_add_directory_cancel_and_duplicate(self):
        dialog = self._dialog()
        with patch.object(orphan_sweep_dialog.file_dialog, "askdirectory",
                          side_effect=["three", "", "three"]) as ask:
            for _ in range(3):
                dialog._add()
        self.assertEqual(dialog.listbox.get(0, tk.END), ("one", "two", "three"))
        self.assertEqual(ask.call_count, 3)
        ask.assert_called_with(parent=dialog, initialdir=self.app.config_root)
        dialog.destroy()
        self.assertEqual(dialog.scan_dirs, ("one", "two", "three"))

    def test_remove_selection_without_confirmation_and_ignore_no_selection(self):
        dialog = self._dialog()
        with patch.object(sweep_module.messagebox, "askyesno") as ask:
            dialog.listbox.selection_clear(0, tk.END)
            dialog._remove()
            self.assertEqual(dialog.listbox.get(0, tk.END), ("one", "two"))
            dialog.listbox.selection_set(0)
            dialog._remove()
        ask.assert_not_called()
        self.assertEqual(dialog.listbox.get(0, tk.END), ("two",))
        dialog.destroy()
        self.assertEqual(dialog.scan_dirs, ("two",))

    def test_run_empty_list_sets_result_and_resumes_hook(self):
        wait_for_hook_pause_count(self, self.app, 0)  # 先行テストが残した解除予約を流す
        dialog = self._dialog(())
        self.assertEqual(self.app.hook.get_hook_pause_count(), 1)
        self.assertFalse(dialog.result)
        dialog._run()
        self.assertTrue(dialog.result)
        self.assertEqual(dialog.scan_dirs, ())
        wait_for_hook_pause_count(self, self.app, 0)

    def test_escape_and_window_close_keep_result_false(self):
        for close in ("escape", "window"):
            with self.subTest(close=close):
                dialog = self._dialog()
                if close == "escape":
                    self.assertTrue(dialog.bind("<Escape>"))
                    dialog.deiconify()
                    dialog.update_idletasks()
                    send_escape(self, self.app, dialog)
                else:
                    dialog.tk.call(dialog.protocol("WM_DELETE_WINDOW"))
                self.assertFalse(dialog.winfo_exists())
                self.assertFalse(dialog.result)
                self.assertEqual(dialog.scan_dirs, ("one", "two"))

    def test_failed_suspend_destroys_partial_dialog(self):
        wait_for_hook_pause_count(self, self.app, 0)
        failure = RuntimeError("stop failed")
        with patch.object(self.app.hook, "hook_active", True), \
                patch.object(self.app.hook, "stop_hook", side_effect=failure) as stop, \
                patch.object(self.app, "report_callback_exception") as callback_error:
            with self.assertRaises(RuntimeError) as raised:
                self._dialog()
            self.app.update()
        stop.assert_called_once_with(reset_custom_input_mode=False)
        self.assertIs(raised.exception, failure)
        self.assertFalse(any(
            isinstance(child, orphan_sweep_dialog.OrphanSweepDialog)
            for child in self.app.winfo_children()
        ))
        self.assertEqual(self.app.hook.get_hook_pause_count(), 0)
        callback_error.assert_not_called()


if __name__ == "__main__":
    unittest.main()
