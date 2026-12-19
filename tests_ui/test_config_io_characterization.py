"""ConfigIoController の個別 JSON IO と共有ダイアログの現行挙動を固定する。"""
from __future__ import annotations

import os
import tempfile
import tkinter
import unittest
from inspect import getclosurevars
from pathlib import Path
from unittest.mock import Mock, patch

from keyseq.domain.keymap_triggers import get_active_triggers, trigger_set_owner
from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    SavePlan,
)
from keyseq.application.config_service.vacated_paths import record_leave
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.presentation.config_paths import FOLDER_KIND_KEYMAP
from keyseq.presentation.controllers.config_io import child_save_dialog as child_save_dialog_module
from keyseq.presentation.controllers.config_io import choice_dialog as choice_dialog_module
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


def _unexpected_trigger_set_dependency(*_args, **_kwargs):
    raise AssertionError(
        "想定外の依存確認ダイアログ。期待するならテスト側で patch すること"
    )


def _unexpected_child_save_actions(*_args, **_kwargs):
    raise AssertionError(
        "想定外の子保存ダイアログ。期待するならテスト側で patch すること"
    )


def _unexpected_recalculated_overwrite(*_args, **_kwargs):
    raise AssertionError(
        "想定外の再計算後上書き確認。期待するならテスト側で patch すること"
    )


def _unexpected_showerror(_title, message, *_args, **_kwargs):
    raise AssertionError(f"想定外のエラーダイアログ: {message}")


def _unexpected_askyesno(*_args, **_kwargs):
    raise AssertionError("想定外の確認ダイアログ。期待するならテスト側で patch すること")


def _unexpected_ask_choice(*_args, **_kwargs):
    raise AssertionError("想定外の選択肢の確認ダイアログ。期待するならテスト側で patch すること")


def _expected_json_bytes(text: str) -> bytes:
    """config_service はテキストモードで書き出すため、改行はプラットフォーム依存になる。
    内容・キー順・インデントの変化は検出しつつ、改行差（LF/CRLF）だけを吸収する。"""
    return text.replace("\n", os.linesep).encode("utf-8")


def _dialog_io(app):
    return app.io_dialogs


def _keymap_io(app):
    return app.keymap_io


def _trigger_set_io(app):
    return app.trigger_set_io


def _sequence_io(app):
    return app.sequence_io


class _FakeDialog:
    def __init__(self, mode, buttons):
        self._mode = mode
        self._buttons = buttons
        self._protocols = {}
        self._bindings = {}
        self.destroyed = False
        self.title_value = None
        self.focus_set_calls = []

    def focus_set(self):
        self.focus_set_calls.append("focus_set")

    def title(self, value):
        self.title_value = value

    def resizable(self, _width, _height):
        pass

    def transient(self, _master):
        pass

    def grab_current(self):
        return None

    def grab_set(self):
        pass

    def bind(self, sequence, callback, add=None):
        # grab_modal は既存ハンドラを潰さないよう add="+" で結線する。
        self._bindings[sequence] = callback

    def protocol(self, name, command=None):
        if command is None:
            return self._protocols.get(name)
        self._protocols[name] = command

    def winfo_exists(self):
        return not self.destroyed

    def destroy(self):
        self.destroyed = True

    def wait_window(self):
        if self._mode == "ok":
            self._buttons["OK"]()
        elif self._mode == "cancel":
            self._buttons["キャンセル"]()
        else:
            self._protocols["WM_DELETE_WINDOW"]()


class _FakeWidget:
    def __init__(self, *, text=None):
        self.text = text

    def pack(self, **_kwargs):
        return self


class _FakeBoolVar:
    def __init__(self, *, value=False):
        self._value = value

    def get(self):
        return self._value


class ConfigIoCharacterizationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._load_startup_patch = patch.object(
            app_module.ConfigService,
            "load_startup",
            return_value={},
        )
        cls._makedirs_patch = patch.object(app_module.os, "makedirs")
        cls._load_startup_patch.start()
        cls._makedirs_patch.start()
        try:
            cls.app = app_module.App()
            cls.app.update_idletasks()
        finally:
            cls._makedirs_patch.stop()
            cls._load_startup_patch.stop()

    @classmethod
    def tearDownClass(cls):
        # 破棄前に保留中の after(0) を流し、後続モジュールへ持ち越さない。
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        menubar_patch = patch("keyseq.presentation.window_menubar.attach")
        menubar_patch.start()
        self.addCleanup(menubar_patch.stop)
        # Characterization of the save flows: keep message box calls as written (no parent filled in).
        parent_patch = patch.object(message_box_module, "_default_parent", return_value=None)
        parent_patch.start()
        self.addCleanup(parent_patch.stop)
        # _FakeDialog は本物の grab_modal を通るが <Destroy> が起きず台帳から外れないため、
        # テストごとに空の台帳へ差し替えて後続のモジュールへ残さない。
        for name, value in (
            ("_active_modals", []),
            ("_modal_help_follow", {}),
            ("_modal_last_inputs", {}),
        ):
            registry_patch = patch.object(modal_module.state, name, value)
            registry_patch.start()
            self.addCleanup(registry_patch.stop)
        self._history_record_patch = patch.object(
            app_module.ConfigService, "record_keymap_set_history", return_value=(True, "")
        )
        self._history_record_patch.start()
        self.addCleanup(self._history_record_patch.stop)
        self._dependency_confirm_guard = patch.object(
            child_save_dialog_module.ChildSaveDialog,
            "confirm_trigger_set_dependency",
            side_effect=_unexpected_trigger_set_dependency,
        )
        self._child_save_actions_guard = patch.object(
            child_save_dialog_module.ChildSaveDialog,
            "ask_child_save_actions",
            side_effect=_unexpected_child_save_actions,
        )
        self._recalculated_overwrite_guard = patch.object(
            child_save_dialog_module.ChildSaveDialog,
            "confirm_recalculated_overwrite",
            side_effect=_unexpected_recalculated_overwrite,
        )
        self._showerror_guard = patch.object(
            tkinter.messagebox,
            "showerror",
            side_effect=_unexpected_showerror,
        )
        self._askyesno_guard = patch.object(
            tkinter.messagebox,
            "askyesno",
            side_effect=_unexpected_askyesno,
        )
        self._ask_choice_guard = patch.object(
            choice_dialog_module,
            "ask_choice",
            side_effect=_unexpected_ask_choice,
        )
        self._dependency_confirm_guard.start()
        self._child_save_actions_guard.start()
        self._recalculated_overwrite_guard.start()
        self._showerror_guard.start()
        self._askyesno_guard.start()
        self._ask_choice_guard.start()
        self.addCleanup(self._dependency_confirm_guard.stop)
        self.addCleanup(self._child_save_actions_guard.stop)
        self.addCleanup(self._recalculated_overwrite_guard.stop)
        self.addCleanup(self._showerror_guard.stop)
        self.addCleanup(self._askyesno_guard.stop)
        self.addCleanup(self._ask_choice_guard.stop)
        self.app.data = {"keymaps": [], "triggers": [], "active_keymap_id": ""}
        # production のリセットと同じ 0 を入れる（setter は int 化するため None は不可）。
        # 「未選択」の再現は trigger_panel.selected_trigger / keymap_panel.selected_keymap_list_index の patch で行う。
        self.app._selected_trigger_idx = 0
        self.app.config_root = os.getcwd()
        self.app.keymap_set_path = ""
        self.app.dirty_tracker.set_trigger_set_source_path("")
        self.app.dirty_tracker.trigger_set_dirty = False
        self.app.dirty_tracker.is_dirty = False
        self.app.dirty_tracker.config_dirty = False

    def _ask_link_result(self, mode, checked):
        buttons = {}
        labels = []
        checkbuttons = []
        dialog = _FakeDialog(mode, buttons)

        def make_button(_master, *, text, command, **_kwargs):
            buttons[text] = command
            return _FakeWidget(text=text)

        def make_label(_master, *, text, **_kwargs):
            labels.append(text)
            return _FakeWidget(text=text)

        def make_checkbutton(_master, *, text, **_kwargs):
            checkbuttons.append(text)
            return _FakeWidget(text=text)

        with patch.object(tkinter, "Toplevel", return_value=dialog), patch.object(
            tkinter,
            "BooleanVar",
            return_value=_FakeBoolVar(value=checked),
        ), patch.object(tkinter.ttk, "Frame", return_value=_FakeWidget()), patch.object(
            tkinter.ttk,
            "Label",
            side_effect=make_label,
        ), patch.object(tkinter.ttk, "Checkbutton", side_effect=make_checkbutton), patch.object(
            tkinter.ttk,
            "Button",
            side_effect=make_button,
        ), patch.object(self.app.hook, "suspend_hook_for_dialog") as suspend, patch.object(
            self.app.hook,
            "resume_hook_after_dialog",
        ) as resume:
            if mode == "ok":
                actual = _dialog_io(self.app).ask_link_label_to_filename(
                    title="ラベル連動",
                    path="C:/tmp/linked.json",
                )
                self.assertEqual(actual, checked)
            else:
                with self.assertRaisesRegex(RuntimeError, "^キャンセルされました。$"):
                    _dialog_io(self.app).ask_link_label_to_filename(
                        title="ラベル連動",
                        path="C:/tmp/linked.json",
                    )
            self.assertEqual(dialog.title_value, "ラベル連動")
            self.assertEqual(labels, ["保存名: linked"])
            self.assertEqual(checkbuttons, ["ラベル名も保存名に合わせる"])
            self.assertEqual(suspend.call_count, resume.call_count)
            self.assertEqual(suspend.call_count, 1)

    # ---- 分割耐性のための境界 mock ヘルパ ----
    # save_X_to_path を内部メソッドとして直接 mock すると、分割でオブジェクト同一性が変わり
    # patch が外れる。代わりにその外部境界（config_service / refresh / messagebox）を無害化して
    # 実 save_X_to_path を走らせ、save_calls に保存呼び出しを記録して「どのパスへ保存したか」を固定する。
    def _keymap_save_patches(self, save_calls):
        def fake_save(
            path, keymap, *, parent_ref="", config_root="", runtime_data=None, save_plan=None,
            reservation_runtime=None,
        ):
            save_calls.append((path, keymap))
            # triggers の実体を保つ保存経路なので、同じ runtime 要素を返す。
            return keymap
        return (
            patch.object(self.app.config_service, "save_keymap_file", side_effect=fake_save),
            patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"),
            patch.object(self.app.layout, "refresh_keyboard_window"),
            patch.object(self.app.dirty_tracker, "sync_dirty_state"),
            patch.object(tkinter.messagebox, "showinfo"),
        )

    def _trigger_set_save_patches(self, save_calls):
        def fake_save(path, data, *, config_root, parent_ref="", parent_refs=None, save_plan=None, keymap_set_path=""):
            save_calls.append((path, get_active_triggers(data)))
            return list(get_active_triggers(data) or []), {}
        return (
            patch.object(self.app.config_service, "save_trigger_set_file", side_effect=fake_save),
            patch.object(self.app.trigger_panel, "refresh_triggers"),
            patch.object(self.app.trigger_panel, "refresh_actions"),
            patch.object(self.app.dirty_tracker, "sync_dirty_state"),
            patch.object(tkinter.messagebox, "showinfo"),
        )

    def _sequence_save_patches(self, save_calls):
        def fake_save(path, trigger, *, parent_ref="", config_root="", runtime_data=None, keymap_set_path=""):
            save_calls.append((path, trigger))
            return {}
        return (
            patch.object(self.app.config_service, "save_sequence_file", side_effect=fake_save),
            patch.object(self.app.dirty_tracker, "mark_trigger_set_dirty"),
            patch.object(self.app.trigger_panel, "refresh_triggers"),
            patch.object(self.app.trigger_panel, "refresh_actions"),
            patch.object(tkinter.messagebox, "showinfo"),
        )

    def _prepare_loaded_keymap_set(self, root):
        path = os.path.join(root, "user", "keymap_sets", "main.json")
        data = {
            "keymaps": [{"id": "km1", "label": "Main", "mappings": {"a": "b"},
                         "triggers": [{"key": "f1", "label": "Copy", "actions": []}]}],
            "triggers": [],
            "active_keymap_id": "km1",
        }
        self.app.config_root = root
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            path,
            data,
            config_root=root,
            startup_data={},
        )
        self.app.keymap_set_path = path
        self.app.keymap_set_io.apply_loaded_data_to_ui()
        return path

    def _reload_keymap_set(self, path, root):
        self.app.data = self.app.config_service.load_runtime_data_from_keymap_set_path(
            path,
            config_root=root,
        )
        self.app.keymap_set_io.apply_loaded_data_to_ui()

    def _prepare_shared_keymap_set(self, root):
        keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
        self.app.config_root = root
        self._write_shared_trigger_files(root)
        self._write_shared_keymap_files(root, keymap_set_path)
        self.app.keymap_set_path = keymap_set_path
        self._reload_keymap_set(keymap_set_path, root)
        return keymap_set_path

    def _write_shared_trigger_files(self, root):
        repository = self.app.config_service.repository
        repository.save_json(os.path.join(root, "user/sequences/shared.json"), {
            "actions": [{"type": "text", "value": "shared", "label": ""}],
            "_parent_refs": ["user/trigger_sets/shared.json"],
        })
        repository.save_json(os.path.join(root, "user/trigger_sets/shared.json"), {
            "triggers": [{"key": "f1", "label": "Shared", "sequence_path": "user/sequences/shared.json"}],
            "_parent_refs": ["user/keymaps/first.json", "user/keymaps/second.json"],
        })

    def _write_shared_keymap_files(self, root, keymap_set_path):
        repository = self.app.config_service.repository
        for map_path, keymap_id, label in (
            ("user/keymaps/first.json", "km1", "First"),
            ("user/keymaps/second.json", "km2", "Second"),
        ):
            repository.save_json(os.path.join(root, map_path), {
                "id": keymap_id,
                "label": label,
                "mappings": {},
                "trigger_set_path": "user/trigger_sets/shared.json",
                "_parent_refs": ["user/keymap_sets/main.json"],
            })
        repository.save_json(keymap_set_path, {
            "keymaps": [
                {"path": "user/keymaps/first.json"},
                {"path": "user/keymaps/second.json"},
            ],
            "active_keymap_path": "user/keymaps/first.json",
            "trigger_set_path": "",
        })

    def _prepare_keymap_without_trigger_set(self, root):
        keymap_set_path = os.path.join(root, "user", "keymap_sets", "main.json")
        keymap_path = "user/keymaps/map.json"
        self.app.config_root = root
        repository = self.app.config_service.repository
        repository.save_json(os.path.join(root, keymap_path), {
            "id": "map",
            "label": "Map",
            "mappings": {},
            "trigger_set_path": "",
        })
        repository.save_json(keymap_set_path, {
            "keymaps": [{"path": keymap_path}],
            "active_keymap_path": keymap_path,
            "trigger_set_path": "",
        })
        self.app.keymap_set_path = keymap_set_path
        self._reload_keymap_set(keymap_set_path, root)
        return keymap_set_path

    def _save_trigger_set_to_path(self, path):
        with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
            self.app.trigger_panel, "refresh_actions"
        ), patch.object(tkinter.messagebox, "showinfo"):
            return _trigger_set_io(self.app).save_trigger_set_to_path(path)

    def _load_trigger_set_path(self, path):
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), patch.object(
            tkinter.filedialog, "askopenfilename", return_value=path
        ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
            self.app.trigger_panel, "refresh_actions"
        ), patch.object(tkinter.messagebox, "showinfo"):
            _trigger_set_io(self.app).load_trigger_set_file()

    def _load_keymap_path(self, path):
        keymap_dialog = Mock(result=[
            {"key": "f8", "label": "Main"},
            {"key": "f7", "label": "Loaded"},
        ])
        with patch.object(tkinter.filedialog, "askopenfilename", return_value=path), patch(
            "keyseq.presentation.controllers.keymap_panel.keymap_add_flow.KeymapSwitchBatchDialog",
            return_value=keymap_dialog,
        ), patch.object(
            self.app.keymap_panel, "refresh_keymap_list_ui"
        ), patch.object(self.app.layout, "refresh_keyboard_window"), patch.object(
            tkinter.messagebox, "showinfo"
        ):
            _keymap_io(self.app).load_keymap_file()

    def _bulk_save_current_runtime(self, keymap_set_path, root):
        return self.app.config_service.save_runtime_data(
            keymap_set_path, self.app.data, config_root=root, startup_data={},
        )[0]

    # C: 共有ダイアログヘルパ
    def test_choose_save_path_with_collision_all_branches(self):
        with tempfile.TemporaryDirectory() as directory:
            suggested = os.path.join(directory, "suggested.json")
            with patch.object(choice_dialog_module, "ask_choice") as ask:
                self.assertEqual(
                    _dialog_io(self.app).choose_save_path_with_collision(
                        title="保存",
                        suggested_path=suggested,
                        kind=FOLDER_KIND_KEYMAP,
                    ),
                    suggested,
                )
                ask.assert_not_called()

            Path(suggested).touch()
            expected_kwargs = {
                "title": "保存先の確認",
                "message": f"同名ファイルがすでにあります。\n\n{suggested}\n\n上書きしますか？",
                "choices": [("overwrite", "上書き"), ("save_as", "別名保存…"), ("cancel", "キャンセル")],
                "default": "overwrite",
                "cancel": "cancel",
            }
            with patch.object(choice_dialog_module, "ask_choice", return_value="overwrite") as ask:
                self.assertEqual(
                    _dialog_io(self.app).choose_save_path_with_collision(
                        title="保存",
                        suggested_path=suggested,
                        kind=FOLDER_KIND_KEYMAP,
                    ),
                    suggested,
                )
                ask.assert_called_once_with(self.app, **expected_kwargs)

            chosen = os.path.join(directory, "chosen.json")
            with patch.object(choice_dialog_module, "ask_choice", return_value="save_as") as ask, patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                return_value=chosen,
            ) as ask_save:
                self.assertEqual(
                    _dialog_io(self.app).choose_save_path_with_collision(
                        title="保存",
                        suggested_path=suggested,
                        kind=FOLDER_KIND_KEYMAP,
                    ),
                    chosen,
                )
                ask.assert_called_once_with(self.app, **expected_kwargs)
                ask_save.assert_called_once_with(
                    title="保存",
                    initialdir=os.path.dirname(os.path.abspath(suggested)),
                    initialfile="suggested.json",
                    defaultextension=".json",
                    filetypes=[("JSON", "*.json"), ("All", "*.*")],
                )

            with patch.object(choice_dialog_module, "ask_choice", return_value="cancel") as ask:
                self.assertEqual(
                    _dialog_io(self.app).choose_save_path_with_collision(
                        title="保存",
                        suggested_path=suggested,
                        kind=FOLDER_KIND_KEYMAP,
                    ),
                    "",
                )
                ask.assert_called_once_with(self.app, **expected_kwargs)

    def test_ask_link_label_to_filename_all_branches_balance_hook(self):
        for mode, checked in (("ok", True), ("ok", False), ("cancel", False), ("close", False)):
            with self.subTest(mode=mode, checked=checked):
                self._ask_link_result(mode, checked)

    def test_link_label_escape_uses_on_cancel_and_keeps_result_false(self):
        def close(dialog):
            self.assertIn("<Escape>", dialog._bindings)
            handler = dialog._bindings["<Escape>"]
            # grab_modal が包む前の元の閉じ方（暫定 65 §3.3）と Escape が同じであること。
            on_cancel = modal_module.state._original_close_commands[dialog]
            self.assertIs(getclosurevars(handler).nonlocals["on_cancel"], on_cancel)
            result = getclosurevars(dialog._buttons["OK"]).nonlocals["result"]
            with patch.object(dialog, "destroy") as destroy:
                handler(None)
            destroy.assert_called_once_with()
            self.assertIs(result["ok"], False)

        with patch.object(_FakeDialog, "wait_window", close):
            self._ask_link_result("cancel", True)

    # D: keymap 個別 JSON IO
    def test_keymap_save_selected_no_selection_reports_and_returns_false(self):
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=None), patch.object(
            tkinter.messagebox,
            "showinfo",
        ) as showinfo:
            self.assertFalse(_keymap_io(self.app).save_selected_keymap())
        showinfo.assert_called_once_with("キーマップ", "対象のキーマップを選択してください。")

    def test_keymap_save_selected_imported_dirty_yes_no_and_missing_source(self):
        keymap = {"id": "map", "label": "Map", "mappings": {}}
        self.app.data["keymaps"] = [keymap]
        source = "C:/loaded/map.json"
        keymap.update(
            {
                self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH: source,
                self.app.config_service.INTERNAL_KEYMAP_IMPORTED: True,
                self.app.config_service.INTERNAL_KEYMAP_DIRTY: True,
            }
        )
        # imported+dirty+yes → save_selected_keymap_as 経由で別名パスへ保存される
        save_calls = []
        p = self._keymap_save_patches(save_calls)
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=0), patch.object(
            tkinter.messagebox, "askyesno", return_value=True
        ) as ask, patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/as/map.json"
        ), patch.object(_dialog_io(self.app), "ask_link_label_to_filename", return_value=False), p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_keymap_io(self.app).save_selected_keymap())
            ask.assert_called_once_with("保存", "読み込んだキーマップです。\n別名保存しますか？")
            self.assertEqual(save_calls, [("C:/as/map.json", keymap)])

        # imported+dirty+no → 既存 source パスへ保存
        save_calls = []
        p = self._keymap_save_patches(save_calls)
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=0), patch.object(
            tkinter.messagebox, "askyesno", return_value=False
        ) as ask, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_keymap_io(self.app).save_selected_keymap())
            ask.assert_called_once_with("保存", "読み込んだキーマップです。\n別名保存しますか？")
            self.assertEqual(save_calls, [(source, keymap)])

        # source なし → choose_save_path_with_collision の返すパスへ保存
        keymap.pop(self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH)
        save_calls = []
        p = self._keymap_save_patches(save_calls)
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=0), patch.object(
            _dialog_io(self.app), "choose_save_path_with_collision", return_value="C:/new/map.json"
        ) as choose, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_keymap_io(self.app).save_selected_keymap())
            self.assertEqual(choose.call_args.kwargs["title"], "キーマップを保存")
            self.assertEqual(save_calls, [("C:/new/map.json", keymap)])

    def test_keymap_save_as_links_label_and_cancel_does_not_save(self):
        keymap = {"id": "map", "label": "Before", "mappings": {}}
        self.app.data["keymaps"] = [keymap]
        save_calls = []
        p = self._keymap_save_patches(save_calls)
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=0), patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/new/After.json"
        ) as ask_save, patch.object(
            _dialog_io(self.app), "ask_link_label_to_filename", return_value=True
        ) as link, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_keymap_io(self.app).save_selected_keymap_as())
            self.assertEqual(ask_save.call_args.kwargs["title"], "キーマップを別名保存")
            link.assert_called_once_with(title="キーマップ名の連動", path="C:/new/After.json")
            self.assertEqual(keymap["label"], "After")
            self.assertEqual(save_calls, [("C:/new/After.json", keymap)])

        # ask_link がキャンセル（RuntimeError）→ 保存しない
        save_calls = []
        p = self._keymap_save_patches(save_calls)
        with patch.object(self.app.keymap_panel, "selected_keymap_list_index", return_value=0), patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/new/cancel.json"
        ), patch.object(
            _dialog_io(self.app),
            "ask_link_label_to_filename",
            side_effect=RuntimeError("キャンセルされました。"),
        ), p[0], p[1], p[2], p[3], p[4]:
            self.assertFalse(_keymap_io(self.app).save_selected_keymap_as())
            self.assertEqual(save_calls, [])

    def test_keymap_save_to_path_writes_bytes_refreshes_and_reports_in_order(self):
        keymap = {"id": "map", "label": "Map", "mappings": {}}
        self.app.data["keymaps"] = [keymap]
        calls = []
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "map.json")
            with patch.object(self.app.keymap_panel, "refresh_keymap_list_ui", side_effect=lambda **kw: calls.append(("refresh", kw))), patch.object(
                self.app.layout,
                "refresh_keyboard_window",
                side_effect=lambda: calls.append(("keyboard", {})),
            ), patch.object(self.app.dirty_tracker, "sync_dirty_state", side_effect=lambda: calls.append(("sync", {}))), patch.object(
                self.app,
                "_set_flash_message",
                side_effect=lambda message, **kw: calls.append(("flash", message, kw)),
            ), patch.object(tkinter.messagebox, "showinfo", side_effect=lambda *args, **kwargs: calls.append(("info", args))):
                self.assertTrue(_keymap_io(self.app).save_keymap_to_path(0, keymap, path))
            self.assertEqual(
                Path(path).read_bytes(),
                _expected_json_bytes('{\n  "id": "map",\n  "trigger_set_path": "",\n  "label": "Map",\n  "mappings": {}\n}'),
            )
        self.assertEqual(
            calls,
            [
                ("refresh", {"preferred_index": 0}),
                ("keyboard", {}),
                ("sync", {}),
                (
                    "flash",
                    "キーマップを保存しました。\n構成セットを保存すると、構成セットに記録されたこのキーマップの保存先も新しい場所に更新されます。",
                    {},
                ),
                (
                    "info",
                    (
                        "保存",
                        f"キーマップを保存しました:\n{path}\n構成セットを保存すると、構成セットに記録されたこのキーマップの保存先も新しい場所に更新されます。",
                    ),
                ),
            ],
        )

    def test_keymap_individual_save_inside_config_stores_relative_path_without_changing_json_bytes(self):
        expected = _expected_json_bytes(
            '{\n  "id": "map",\n  "trigger_set_path": "",\n  "label": "Map",\n  "mappings": {}\n}'
        )
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "config")
            inside_path = os.path.join(root, "user", "keymaps", "map.json")
            outside_path = os.path.join(directory, "external", "map.json")
            for path, expected_relative_source_path in (
                (inside_path, "user/keymaps/map.json"),
                (outside_path, ""),
            ):
                with self.subTest(path=path):
                    self.app.config_root = root
                    self.app.data = {
                        "keymaps": [{"id": "map", "label": "Map", "mappings": {}}],
                        "triggers": [],
                        "active_keymap_id": "map",
                    }
                    keymap = self.app.data["keymaps"][0]
                    with patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                        self.app.layout,
                        "refresh_keyboard_window",
                    ), patch.object(tkinter.messagebox, "showinfo"):
                        self.assertTrue(
                            _keymap_io(self.app).save_keymap_to_path(0, keymap, path)
                        )

                    saved_source_path = self.app.data["keymaps"][0][
                        self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH
                    ]
                    if expected_relative_source_path:
                        self.assertEqual(
                            saved_source_path,
                            expected_relative_source_path,
                        )
                    else:
                        self.assertTrue(os.path.isabs(saved_source_path))
                        self.assertEqual(
                            os.path.normcase(os.path.normpath(saved_source_path)),
                            os.path.normcase(os.path.normpath(path)),
                        )
                    self.assertTrue(os.path.exists(path))
                    self.assertEqual(Path(path).read_bytes(), expected)

    def test_keymap_save_to_path_exception_reports_failure(self):
        error = ValueError("disk full")
        with patch.object(self.app.config_service, "save_keymap_file", side_effect=error), patch.object(
            self.app,
            "_set_flash_message",
        ) as flash, patch.object(tkinter.messagebox, "showerror") as showerror:
            self.assertFalse(_keymap_io(self.app).save_keymap_to_path(0, {"id": "map"}, "C:/bad.json"))
        flash.assert_called_once_with("キーマップ保存失敗: disk full", auto_clear=False)
        showerror.assert_called_once_with("保存失敗", "disk full")

    def test_keymap_load_success_empty_and_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "load.json")
            Path(path).write_bytes(b'{"label": "Loaded", "mappings": {}}')
            with patch.object(tkinter.filedialog, "askopenfilename", return_value=path) as ask_open, patch.object(
                self.app.keymap_panel,
                "refresh_keymap_list_ui",
            ) as refresh, patch.object(self.app.layout, "refresh_keyboard_window") as keyboard, patch.object(
                self.app.dirty_tracker,
                "set_dirty",
            ) as set_dirty, patch.object(self.app, "_set_flash_message") as flash, patch.object(
                tkinter.messagebox,
                "showinfo",
            ) as showinfo:
                _keymap_io(self.app).load_keymap_file()
            self.assertEqual(ask_open.call_args.kwargs["title"], "キーマップを読み込む")
            self.assertEqual(self.app.data["keymaps"][-1]["label"], "Loaded")
            self.assertEqual(self.app.data["active_keymap_id"], "load")
            refresh.assert_called_once()
            self.assertEqual(set(refresh.call_args.kwargs), {"overlap"})
            keyboard.assert_called_once_with()
            set_dirty.assert_called_once_with(True)
            flash.assert_called_once_with("キーマップを読み込みました。")
            showinfo.assert_called_once_with("読込", f"キーマップを読み込みました:\n{path}")

        with patch.object(tkinter.filedialog, "askopenfilename", return_value=""), patch.object(
            self.app.config_service,
            "load_keymap_file",
        ) as load:
            self.assertIsNone(_keymap_io(self.app).load_keymap_file())
            load.assert_not_called()

        error = ValueError("bad keymap")
        with patch.object(tkinter.filedialog, "askopenfilename", return_value="C:/bad.json"), patch.object(
            self.app.config_service,
            "load_keymap_file",
            side_effect=error,
        ), patch.object(self.app, "_set_flash_message") as flash, patch.object(
            tkinter.messagebox,
            "showerror",
        ) as showerror:
            _keymap_io(self.app).load_keymap_file()
        flash.assert_called_once_with("キーマップ読込失敗: bad keymap", auto_clear=False)
        showerror.assert_called_once_with("読込失敗", "bad keymap")

    def test_keymap_individual_load_stores_config_relative_path_and_resaves_to_loaded_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config_root = os.path.join(directory, "config")
            inside_path = os.path.join(config_root, "user", "keymaps", "inside.json")
            outside_path = os.path.join(directory, "external", "outside.json")
            for path, expected_source_path in (
                (inside_path, "user/keymaps/inside.json"),
                (outside_path, self.app.config_service.to_config_relative_or_absolute(outside_path, config_root)),
            ):
                with self.subTest(path=path):
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                    original_bytes = b'{"label":"Loaded","mappings":{"a":"b"}}'
                    Path(path).write_bytes(original_bytes)
                    self.app.config_root = config_root
                    self.app.data = {"keymaps": [], "triggers": [], "active_keymap_id": ""}
                    with patch.object(tkinter.filedialog, "askopenfilename", return_value=path), patch.object(
                        self.app.keymap_panel, "refresh_keymap_list_ui"
                    ), patch.object(self.app.layout, "refresh_keyboard_window"), patch.object(
                        self.app.dirty_tracker, "set_dirty"
                    ), patch.object(self.app, "_set_flash_message"), patch.object(
                        tkinter.messagebox, "showinfo"
                    ):
                        _keymap_io(self.app).load_keymap_file()

                    keymap = self.app.data["keymaps"][0]
                    self.assertEqual(keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH], expected_source_path)
                    if path == outside_path:
                        self.assertTrue(
                            os.path.isabs(
                                keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
                            )
                        )
                    self.assertEqual(keymap["label"], "Loaded")
                    self.assertEqual(keymap["mappings"], {"a": "b"})
                    self.assertEqual(Path(path).read_bytes(), original_bytes)

                    with patch.object(
                        self.app.keymap_panel, "selected_keymap_list_index", return_value=0
                    ), patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                        self.app.layout, "refresh_keyboard_window"
                    ), patch.object(self.app.dirty_tracker, "sync_dirty_state"), patch.object(
                        self.app, "_set_flash_message"
                    ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                        self.app.config_service.repository, "save_json", wraps=self.app.config_service.repository.save_json
                    ) as save_json:
                        self.assertTrue(_keymap_io(self.app).save_selected_keymap())
                    # 書き込み先は「読込元と同じファイル」であればよい。config 外のパスは
                    # §5.7 により区切り文字が `/` へ正規化されるため、正規形で比較する。
                    self.assertEqual(
                        self.app.config_service.canonical_path(
                            save_json.call_args.args[0], config_root
                        ),
                        self.app.config_service.canonical_path(path, config_root),
                    )
                    self.assertEqual(
                        self.app.config_service.repository.load_json(path),
                        {"id": Path(path).stem, "trigger_set_path": "", "label": "Loaded", "mappings": {"a": "b"}},
                    )

    # E: trigger_set 個別 JSON IO
    def test_trigger_set_save_uses_dirty_tracker_source_path(self):
        self.app.data = {
            "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": []}],
            "triggers": [], "active_keymap_id": "keymap_1",
        }
        self.app.dirty_tracker.set_trigger_set_source_path("C:/loaded/triggers.json")
        self.app.dirty_tracker.trigger_set_dirty = True
        save_calls = []
        p = self._trigger_set_save_patches(save_calls)
        with patch.object(tkinter.messagebox, "askyesno") as ask, patch.object(
            _dialog_io(self.app), "choose_save_path_with_collision", return_value="C:/new/triggers.json"
        ) as choose, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            ask.assert_not_called()
            choose.assert_not_called()
            self.assertEqual([c[0] for c in save_calls], ["C:/loaded/triggers.json"])

        self.app.dirty_tracker.set_trigger_set_source_path("")
        save_calls = []
        p = self._trigger_set_save_patches(save_calls)
        with patch.object(tkinter.messagebox, "askyesno") as ask, patch.object(
            _dialog_io(self.app), "choose_save_path_with_collision", return_value="C:/new/triggers.json"
        ) as choose, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            ask.assert_not_called()
            self.assertEqual(choose.call_args.kwargs["title"], "トリガーセットを保存")
            self.assertEqual([c[0] for c in save_calls], ["C:/new/triggers.json"])

    def test_trigger_set_save_as_never_links_label_and_cancel_returns_false(self):
        save_calls = []
        p = self._trigger_set_save_patches(save_calls)
        with patch.object(tkinter.filedialog, "asksaveasfilename", return_value="C:/new/triggers.json") as ask_save, patch.object(
            _dialog_io(self.app), "ask_link_label_to_filename"
        ) as link, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file_as())
            self.assertEqual(ask_save.call_args.kwargs["title"], "トリガーセットを別名保存")
            link.assert_not_called()  # E: save_as はラベル連動を呼ばない
            self.assertEqual([c[0] for c in save_calls], ["C:/new/triggers.json"])

        # asksaveasfilename キャンセル → 保存しない
        save_calls = []
        p = self._trigger_set_save_patches(save_calls)
        with patch.object(tkinter.filedialog, "asksaveasfilename", return_value=""), p[0], p[1], p[2], p[3], p[4]:
            self.assertFalse(_trigger_set_io(self.app).save_trigger_set_file_as())
            self.assertEqual(save_calls, [])

    def test_trigger_set_save_as_uses_dirty_tracker_source_path_for_initial_values(self):
        self.app.data = {
            "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": []}],
            "triggers": [], "active_keymap_id": "keymap_1",
        }
        with tempfile.TemporaryDirectory() as directory:
            source_path = os.path.join(directory, "loaded", "triggers.json")
            os.makedirs(os.path.dirname(source_path))
            self.app.dirty_tracker.set_trigger_set_source_path(source_path)
            save_calls = []
            p = self._trigger_set_save_patches(save_calls)
            with patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                return_value=os.path.join(directory, "saved.json"),
            ) as ask_save, p[0], p[1], p[2], p[3], p[4]:
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file_as())

            self.assertEqual(ask_save.call_args.kwargs["initialdir"], os.path.dirname(source_path))
            self.assertEqual(ask_save.call_args.kwargs["initialfile"], "triggers.json")

    def test_loaded_keymap_set_syncs_trigger_set_source_path(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            loaded = self.app.config_service.load_runtime_data_from_keymap_set_path(
                path,
                config_root=root,
            )
            self.app.data = loaded
            self.app.keymap_set_io.apply_loaded_data_to_ui()

        self.assertEqual(
            self.app.dirty_tracker.trigger_set_source_path,
            trigger_set_owner(self.app.data)[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
        )

    def test_bulk_save_syncs_changed_trigger_set_source_path(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            saved_path = os.path.join(root, "user", "trigger_sets", "renamed.json")
            plan = SavePlan(
                entries=(ChildSaveEntry(CHILD_TRIGGER_SET, "km1", ACTION_SAVE_AS, saved_path),)
            )
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(self.app.keymap_set_io._child_save, "_collect_child_save_plan", return_value=(plan, "", False)), patch.object(
                tkinter.messagebox,
                "showinfo",
            ):
                self.assertTrue(
                    self.app.keymap_set_io.save_keymap_set_to(
                        path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )

        self.assertEqual(
            self.app.dirty_tracker.trigger_set_source_path,
            trigger_set_owner(self.app.data)[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
        )
        self.assertEqual(
            self.app.dirty_tracker.trigger_set_source_path,
            "user/trigger_sets/renamed.json",
        )

    def test_bulk_save_aborts_when_trigger_rows_change_in_child_dialog(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_loaded_keymap_set(root)
            triggers = get_active_triggers(self.app.data)
            triggers.append({"key": "f2", "label": "Paste", "actions": []})
            save_path = os.path.join(root, "changed-during-dialog.json")

            def reorder_rows(rows):
                triggers.reverse()
                return {
                    (row.kind, row.key): (ACTION_SAVE, "")
                    for row in rows
                }

            with patch.object(
                self.app.paths,
                "normalize_keymap_set_save_path",
                side_effect=lambda value: value,
            ), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=reorder_rows,
            ), patch.object(
                self.app.config_service,
                "save_runtime_data",
                wraps=self.app.config_service.save_runtime_data,
            ) as save_runtime, patch.object(
                self.app,
                "_set_flash_message",
            ) as flash, patch.object(tkinter.messagebox, "showwarning") as warning:
                self.assertFalse(
                    self.app.keymap_set_io.save_keymap_set_to(
                        save_path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )

            self.assertFalse(os.path.exists(save_path))
            save_runtime.assert_not_called()
            flash.assert_called_once_with(
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
                auto_clear=False,
            )
            warning.assert_called_once_with(
                "保存",
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
            )
    def test_bulk_save_shows_abort_when_plan_build_fails_after_rows_change(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_loaded_keymap_set(root)
            triggers = get_active_triggers(self.app.data)
            triggers.append({"key": "f2", "label": "Paste", "actions": []})
            save_path = os.path.join(root, "changed-during-dialog.json")

            def reorder_rows_with_stale_choices(rows):
                # 行を変えたうえで古い選択（行に答えない）を返し、計画の組み立てを例外にする。
                triggers.reverse()
                return {}

            with patch.object(
                self.app.paths,
                "normalize_keymap_set_save_path",
                side_effect=lambda value: value,
            ), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=reorder_rows_with_stale_choices,
            ), patch.object(
                self.app.config_service,
                "save_runtime_data",
                wraps=self.app.config_service.save_runtime_data,
            ) as save_runtime, patch.object(
                self.app,
                "_set_flash_message",
            ) as flash, patch.object(tkinter.messagebox, "showwarning") as warning, patch.object(
                tkinter.messagebox, "showerror"
            ) as showerror:
                self.assertFalse(
                    self.app.keymap_set_io.save_keymap_set_to(
                        save_path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )

            self.assertFalse(os.path.exists(save_path))
            save_runtime.assert_not_called()
            showerror.assert_not_called()
            flash.assert_called_once_with(
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
                auto_clear=False,
            )
            warning.assert_called_once_with(
                "保存",
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
            )

    def test_individual_trigger_save_aborts_when_active_set_changes_in_child_dialog(self):
        with tempfile.TemporaryDirectory() as root:
            first_rows = [{"key": "f1", "label": "First", "actions": []}]
            second_rows = [{"key": "f2", "label": "Second", "actions": []}]
            self.app.config_root = root
            self.app.data = {
                "keymaps": [
                    {"id": "km1", "label": "First", "mappings": {}, "triggers": first_rows},
                    {"id": "km2", "label": "Second", "mappings": {}, "triggers": second_rows},
                ],
                "active_keymap_id": "km1",
            }
            path = os.path.join(root, "must-not-be-written.json")

            def switch_active(_rows):
                self.app.data["active_keymap_id"] = "km2"
                return {(CHILD_SEQUENCE, "f1"): (ACTION_SAVE, "")}

            with patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=switch_active,
            ), patch.object(
                self.app.config_service,
                "save_trigger_set_file",
            ) as save_trigger_set, patch.object(
                self.app,
                "_set_flash_message",
            ) as flash, patch.object(tkinter.messagebox, "showwarning") as warning:
                self.assertFalse(_trigger_set_io(self.app).save_trigger_set_to_path(path))

            self.assertFalse(os.path.exists(path))
            self.assertEqual(first_rows, [{"key": "f1", "label": "First", "actions": []}])
            self.assertEqual(second_rows, [{"key": "f2", "label": "Second", "actions": []}])
            save_trigger_set.assert_not_called()
            flash.assert_called_once_with(
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
                auto_clear=False,
            )
            warning.assert_called_once_with(
                "保存",
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
            )

    def _assert_individual_trigger_save_cancels_on_path_dialog_switch(
        self, save_method_name, dialog_owner, dialog_method_name,
    ):
        with tempfile.TemporaryDirectory() as root:
            first_rows = [{"key": "f1", "label": "First", "actions": []}]
            second_rows = [{"key": "f2", "label": "Second", "actions": []}]
            self.app.config_root = root
            self.app.data = {
                "keymaps": [
                    {"id": "km1", "label": "First", "mappings": {}, "triggers": first_rows},
                    {"id": "km2", "label": "Second", "mappings": {}, "triggers": second_rows},
                ],
                "active_keymap_id": "km1",
            }
            path = os.path.join(root, "must-not-be-written.json")

            def switch_active(*_args, **_kwargs):
                self.app.data["active_keymap_id"] = "km2"
                return path

            with patch.object(
                dialog_owner, dialog_method_name, side_effect=switch_active
            ) as dialog, patch.object(
                self.app.config_service, "save_trigger_set_file"
            ) as save_trigger_set, patch.object(
                self.app, "_set_flash_message"
            ) as flash, patch.object(
                tkinter.messagebox, "showwarning"
            ) as warning, patch.object(tkinter.messagebox, "showerror") as showerror:
                self.assertFalse(getattr(_trigger_set_io(self.app), save_method_name)())

            dialog.assert_called_once()
            self.assertFalse(os.path.exists(path))
            self.assertIs(self.app.data["keymaps"][0]["triggers"], first_rows)
            self.assertIs(self.app.data["keymaps"][1]["triggers"], second_rows)
            self.assertEqual(first_rows, [{"key": "f1", "label": "First", "actions": []}])
            self.assertEqual(second_rows, [{"key": "f2", "label": "Second", "actions": []}])
            save_trigger_set.assert_not_called()
            showerror.assert_not_called()
            flash.assert_called_once_with(
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
                auto_clear=False,
            )
            warning.assert_called_once_with(
                "保存",
                "保存の準備中にトリガーセットが変わったため、保存を中止しました。もう一度保存してください。",
            )

    def test_individual_trigger_save_as_aborts_when_active_set_changes_in_path_dialog(self):
        self._assert_individual_trigger_save_cancels_on_path_dialog_switch(
            "save_trigger_set_file_as", tkinter.filedialog, "asksaveasfilename"
        )

    def test_individual_trigger_save_aborts_when_active_set_changes_in_path_dialog(self):
        self._assert_individual_trigger_save_cancels_on_path_dialog_switch(
            "save_trigger_set_file", _dialog_io(self.app), "choose_save_path_with_collision"
        )

    def test_individual_trigger_save_keeps_bulk_save_on_new_path(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            self._reload_keymap_set(path, root)
            old_path = self.app.config_service.resolve_child_save_targets(
                self.app.data,
                config_root=root,
                keymap_set_path=path,
            )[(CHILD_TRIGGER_SET, "km1")]
            old_bytes = Path(old_path).read_bytes()
            saved_path = os.path.join(root, "user", "trigger_sets", "renamed.json")
            with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_to_path(saved_path))
            self.assertEqual(
                self.app.dirty_tracker.trigger_set_source_path,
                trigger_set_owner(self.app.data)[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
            )
            get_active_triggers(self.app.data)[0]["actions"] = [{"type": "text", "value": "new", "label": ""}]
            self.app.dirty_tracker.mark_trigger_set_dirty()
            plan = SavePlan(entries=(ChildSaveEntry(CHILD_TRIGGER_SET, "km1", ACTION_SAVE),))
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(self.app.keymap_set_io._child_save, "_collect_child_save_plan", return_value=(plan, "", False)), patch.object(
                tkinter.messagebox,
                "showinfo",
            ):
                self.assertTrue(
                    self.app.keymap_set_io.save_keymap_set_to(
                        path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )

            self.assertEqual(Path(old_path).read_bytes(), old_bytes)
            self.assertEqual(
                self.app.dirty_tracker.trigger_set_source_path,
                trigger_set_owner(self.app.data)[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
            )
            # source_path は config_root 相対で保持されるため、読み出しは root と結合する
            sequence_path = get_active_triggers(self.app.data)[0][
                self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH
            ]
            if not os.path.isabs(sequence_path):
                sequence_path = os.path.join(root, sequence_path)
            self.assertIn("new", Path(sequence_path).read_text(encoding="utf-8"))

    def test_individual_trigger_save_from_relative_source_path_uses_config_root(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            self.app.data = self.app.config_service.load_runtime_data_from_keymap_set_path(
                path,
                config_root=root,
            )
            self.app.keymap_set_io.apply_loaded_data_to_ui()
            source_path = self.app.dirty_tracker.trigger_set_source_path
            cwd = os.path.join(root, "elsewhere")
            previous_cwd = os.getcwd()
            os.makedirs(cwd)
            try:
                os.chdir(cwd)
                with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                    self.app.trigger_panel,
                    "refresh_actions",
                ), patch.object(tkinter.messagebox, "showinfo") as showinfo, patch.object(
                    choice_dialog_module,
                    "ask_choice",
                    side_effect=AssertionError("想定外の保存先確認ダイアログ"),
                ), patch.object(
                    tkinter.filedialog,
                    "asksaveasfilename",
                    side_effect=AssertionError("想定外の別名保存ダイアログ"),
                ):
                    self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            finally:
                os.chdir(previous_cwd)

            self.assertFalse(os.path.isabs(source_path))
            self.assertTrue(os.path.exists(os.path.join(root, source_path)))
            self.assertFalse(os.path.exists(os.path.join(cwd, "user")))
            expected_info_message = f"トリガーセットを保存しました:\n{source_path}"
            showinfo.assert_called_once_with(
                "保存", expected_info_message
            )

    def test_individual_save_as_marks_keymap_set_dirty_and_updates_indexes_on_save(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_loaded_keymap_set(root)
            self._reload_keymap_set(keymap_set_path, root)
            trigger_set_path = os.path.join(root, "user", "trigger_sets", "renamed.json")
            with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                return_value=trigger_set_path,
            ), patch.object(tkinter.messagebox, "showinfo") as showinfo:
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file_as())

            self.assertTrue(self.app.dirty_tracker.has_unsaved_changes())
            self.assertIn(
                "キーマップを保存すると、キーマップに記録されたこのトリガーセットの保存先も新しい場所に更新されます。",
                showinfo.call_args.args[1],
            )
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(
                self.app.keymap_set_io._child_save,
                "_collect_child_save_plan",
                return_value=(SavePlan(), "", False),
            ):
                self.assertTrue(
                    self.app.keymap_set_io.save_keymap_set_to(
                        keymap_set_path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )
            self.assertEqual(
                self.app.config_service.repository.load_json(keymap_set_path)["trigger_set_path"],
                "",
            )
            parent_path = self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            self.assertEqual(
                self.app.config_service.repository.load_json(os.path.join(root, parent_path))["trigger_set_path"],
                "user/trigger_sets/renamed.json",
            )

        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_loaded_keymap_set(root)
            keymap_path = os.path.join(root, "user", "keymaps", "renamed.json")
            keymap = self.app.data["keymaps"][0]
            with patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                self.app.layout,
                "refresh_keyboard_window",
            ), patch.object(
                self.app.keymap_panel,
                "selected_keymap_list_index",
                return_value=0,
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                return_value=keymap_path,
            ), patch.object(
                self.app.io_dialogs,
                "ask_link_label_to_filename",
                return_value=False,
            ), patch.object(tkinter.messagebox, "showinfo") as showinfo:
                self.assertTrue(_keymap_io(self.app).save_selected_keymap_as())

            self.assertTrue(self.app.dirty_tracker.has_unsaved_changes())
            self.assertIn(
                "構成セットを保存すると、構成セットに記録されたこのキーマップの保存先も新しい場所に更新されます。",
                showinfo.call_args.args[1],
            )
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io,
                "ask_save_location",
                return_value="default",
            ), patch.object(
                self.app.keymap_set_io._child_save,
                "_collect_child_save_plan",
                return_value=(SavePlan(), "", False),
            ):
                self.assertTrue(
                    self.app.keymap_set_io.save_keymap_set_to(
                        keymap_set_path,
                        flash_message="保存しました。",
                        show_success_dialog=False,
                    )
                )
            self.assertEqual(
                self.app.config_service.repository.load_json(keymap_set_path)["keymaps"][0]["path"],
                "user/keymaps/renamed.json",
            )

    def test_individual_overwrite_only_marks_sequence_parent_dirty(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            self.app.data = self.app.config_service.load_runtime_data_from_keymap_set_path(
                path,
                config_root=root,
            )
            self.app.keymap_set_io.apply_loaded_data_to_ui()
            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ):
                keymap = self.app.data["keymaps"][0]
                keymap_path = keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
                self.app.dirty_tracker.set_dirty(False)
                with patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                    self.app.layout,
                    "refresh_keyboard_window",
                ), patch.object(tkinter.messagebox, "showinfo") as showinfo:
                    self.assertTrue(_keymap_io(self.app).save_keymap_to_path(0, keymap, keymap_path))
                self.assertFalse(self.app.dirty_tracker.has_unsaved_changes())
                showinfo.assert_called_once_with(
                    "保存", f"キーマップを保存しました:\n{keymap_path}"
                )

                trigger_set_path = self.app.dirty_tracker.trigger_set_source_path
                self.app.dirty_tracker.set_dirty(False)
                with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                    self.app.trigger_panel,
                    "refresh_actions",
                ), patch.object(tkinter.messagebox, "showinfo") as showinfo:
                    self.assertTrue(_trigger_set_io(self.app).save_trigger_set_to_path(trigger_set_path))
                self.assertFalse(self.app.dirty_tracker.has_unsaved_changes())
                showinfo.assert_called_once_with(
                    "保存", f"トリガーセットを保存しました:\n{trigger_set_path}"
                )

                trigger = get_active_triggers(self.app.data)[0]
                sequence_path = trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH]
                self.app.dirty_tracker.set_dirty(False)
                with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                    self.app.trigger_panel,
                    "refresh_actions",
                ), patch.object(tkinter.messagebox, "showinfo") as showinfo:
                    self.assertTrue(_sequence_io(self.app).save_sequence_to_path(trigger, sequence_path))
                self.assertTrue(self.app.dirty_tracker.trigger_set_dirty)
                showinfo.assert_called_once_with(
                    "保存", f"出力シーケンスを保存しました:\n{sequence_path}"
                )

    def test_sequence_save_uses_nonempty_trigger_set_parent_ref_after_individual_save(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_loaded_keymap_set(root)
            self._reload_keymap_set(keymap_set_path, root)
            trigger_path = os.path.join(root, "user", "trigger_sets", "renamed.json")
            sequence_path = os.path.join(root, "user", "sequences", "renamed.json")
            with patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_to_path(trigger_path))
                self.assertTrue(
                    _sequence_io(self.app).save_sequence_to_path(
                        get_active_triggers(self.app.data)[0],
                        sequence_path,
                    )
                )

            parent_refs = self.app.config_service.repository.load_json(sequence_path)["_parent_refs"]
            self.assertTrue(parent_refs)
            self.assertEqual(parent_refs[-1], "user/trigger_sets/renamed.json")

    def test_trigger_set_save_to_path_writes_bytes_updates_dirty_and_reports(self):
        trigger = {"key": "a", "label": "Run", "actions": []}
        self.app.data = {
            "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": [trigger]}],
            "active_keymap_id": "keymap_1", "triggers": [],
        }
        self.app.dirty_tracker.trigger_set_dirty = True
        calls = []
        with tempfile.TemporaryDirectory() as directory:
            self.app.config_root = directory
            path = os.path.join(directory, "triggers.json")
            expected = _expected_json_bytes(
                "{\n  \"triggers\": [\n    {\n      \"key\": \"a\",\n"
                "      \"suppress\": true,\n"
                "      \"sequence_path\": \"sequences/Run.json\"\n"
                "    }\n  ]\n}"
            )
            with patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                return_value={(CHILD_SEQUENCE, "a"): (ACTION_SAVE, "")},
            ) as ask, patch.object(self.app.trigger_panel, "refresh_triggers", side_effect=lambda: calls.append("triggers")), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
                side_effect=lambda: calls.append("actions"),
            ), patch.object(self.app.dirty_tracker, "sync_dirty_state", side_effect=lambda: calls.append("sync")), patch.object(
                self.app,
                "_set_flash_message",
                side_effect=lambda message, **kw: calls.append(("flash", message, kw)),
            ), patch.object(tkinter.messagebox, "showinfo", side_effect=lambda *args, **kwargs: calls.append(("info", args))):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_to_path(path))
            self.assertEqual(
                [(row.kind, row.key) for row in ask.call_args.args[0]],
                [(CHILD_SEQUENCE, "a")],
            )
            self.assertEqual(Path(path).read_bytes(), expected)
        self.assertEqual(self.app.dirty_tracker.trigger_set_source_path, "triggers.json")
        self.assertFalse(self.app.dirty_tracker.trigger_set_dirty)
        self.assertEqual(
            calls,
            [
                "triggers",
                "actions",
                "sync",
                (
                    "flash",
                    "トリガーセットを保存しました。\nキーマップを保存すると、キーマップに記録されたこのトリガーセットの保存先も新しい場所に更新されます。",
                    {},
                ),
                (
                    "info",
                    (
                        "保存",
                        f"トリガーセットを保存しました:\n{path}\nキーマップを保存すると、キーマップに記録されたこのトリガーセットの保存先も新しい場所に更新されます。",
                    ),
                ),
            ],
        )

    def test_trigger_set_individual_save_inside_config_stores_relative_tracker_path_without_changing_json_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "config")
            inside_path = os.path.join(root, "user", "trigger_sets", "triggers.json")
            outside_path = os.path.join(directory, "external", "triggers.json")
            outside_sequence_path = self.app.config_service.to_config_relative_or_absolute(
                os.path.join(directory, "external", "sequences", "Run.json"),
                root,
            )
            for path, expected_relative_source_path, expected_sequence_path in (
                (inside_path, "user/trigger_sets/triggers.json", "user/sequences/Run.json"),
                (outside_path, "", outside_sequence_path),
            ):
                with self.subTest(path=path):
                    self.app.config_root = root
                    self.app.data = {
                        "keymaps": [{"id": "keymap_1", "label": "", "mappings": {},
                                     "triggers": [{"key": "a", "label": "Run", "actions": []}]}],
                        "triggers": [],
                        "active_keymap_id": "keymap_1",
                    }
                    self.app.dirty_tracker.set_trigger_set_source_path("")
                    with patch.object(
                        self.app.child_save_dialog,
                        "ask_child_save_actions",
                        return_value={(CHILD_SEQUENCE, "a"): (ACTION_SAVE, "")},
                    ) as ask, patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                        self.app.trigger_panel,
                        "refresh_actions",
                    ), patch.object(tkinter.messagebox, "showinfo"):
                        self.assertTrue(
                            _trigger_set_io(self.app).save_trigger_set_to_path(path)
                        )
                    self.assertEqual(
                        [(row.kind, row.key) for row in ask.call_args.args[0]],
                        [(CHILD_SEQUENCE, "a")],
                    )

                    stored_source_path = self.app.dirty_tracker.trigger_set_source_path
                    if expected_relative_source_path:
                        self.assertEqual(
                            stored_source_path,
                            expected_relative_source_path,
                        )
                    else:
                        self.assertTrue(os.path.isabs(stored_source_path))
                        self.assertEqual(
                            os.path.normcase(os.path.normpath(stored_source_path)),
                            os.path.normcase(os.path.normpath(path)),
                        )
                    self.assertEqual(
                        trigger_set_owner(self.app.data)[
                            self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH
                        ],
                        stored_source_path,
                    )
                    self.assertTrue(os.path.exists(path))
                    self.assertEqual(
                        Path(path).read_bytes(),
                        _expected_json_bytes(
                            "{\n  \"triggers\": [\n    {\n      \"key\": \"a\",\n"
                            "      \"suppress\": true,\n"
                            f"      \"sequence_path\": \"{expected_sequence_path}\"\n"
                            "    }\n  ]\n}"
                        ),
                    )

    def test_trigger_set_save_to_path_exception_reports_failure(self):
        error = ValueError("disk full")
        with patch.object(self.app.config_service, "save_trigger_set_file", side_effect=error), patch.object(
            self.app,
            "_set_flash_message",
        ) as flash, patch.object(tkinter.messagebox, "showerror") as showerror:
            self.assertFalse(_trigger_set_io(self.app).save_trigger_set_to_path("C:/bad.json"))
        flash.assert_called_once_with("トリガーセット保存失敗: disk full", auto_clear=False)
        showerror.assert_called_once_with("保存失敗", "disk full")

    def test_trigger_set_load_confirms_first_then_success_empty_and_exception(self):
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=False) as confirm, patch.object(
            tkinter.filedialog,
            "askopenfilename",
        ) as ask_open:
            self.assertIsNone(_trigger_set_io(self.app).load_trigger_set_file())
            confirm.assert_called_once_with("トリガーセット読込")
            ask_open.assert_not_called()

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "triggers.json")
            Path(path).write_bytes(b'{"triggers": []}')
            with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), patch.object(
                tkinter.filedialog,
                "askopenfilename",
                return_value=path,
            ) as ask_open, patch.object(self.app.trigger_panel, "refresh_triggers") as refresh_triggers, patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ) as refresh_actions, patch.object(self.app.dirty_tracker, "set_dirty") as set_dirty, patch.object(
                self.app,
                "_set_flash_message",
            ) as flash, patch.object(tkinter.messagebox, "showinfo") as showinfo:
                _trigger_set_io(self.app).load_trigger_set_file()
            self.assertEqual(ask_open.call_args.kwargs["title"], "トリガーセットを読み込む")
            self.assertEqual(get_active_triggers(self.app.data), [])
            # 読込時も §5.7 の表記へ正規化される（config 外なので絶対のまま・区切りは `/`）。
            self.assertEqual(
                self.app.dirty_tracker.trigger_set_source_path,
                self.app.config_service.to_config_relative_or_absolute(
                    path, self.app.config_root
                ),
            )
            self.assertTrue(os.path.isabs(self.app.dirty_tracker.trigger_set_source_path))
            self.assertFalse(self.app.dirty_tracker.trigger_set_dirty)
            refresh_triggers.assert_called_once_with()
            refresh_actions.assert_called_once_with()
            self.assertEqual(set_dirty.call_count, 2)
            set_dirty.assert_any_call(True, config_dirty=False)
            set_dirty.assert_any_call(True)
            flash.assert_called_once_with("トリガーセットを読み込みました。")
            showinfo.assert_called_once_with("読込", f"トリガーセットを読み込みました:\n{path}")

        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), patch.object(
            tkinter.filedialog,
            "askopenfilename",
            return_value="",
        ), patch.object(self.app.config_service, "load_trigger_set_file") as load:
            _trigger_set_io(self.app).load_trigger_set_file()
            load.assert_not_called()

        error = ValueError("bad trigger set")
        with patch.object(self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True), patch.object(
            tkinter.filedialog,
            "askopenfilename",
            return_value="C:/bad.json",
        ), patch.object(self.app.config_service, "load_trigger_set_file", side_effect=error), patch.object(
            self.app,
            "_set_flash_message",
        ) as flash, patch.object(tkinter.messagebox, "showerror") as showerror:
            _trigger_set_io(self.app).load_trigger_set_file()
        flash.assert_called_once_with("トリガーセット読込失敗: bad trigger set", auto_clear=False)
        showerror.assert_called_once_with("読込失敗", "bad trigger set")

    def test_trigger_set_individual_load_stores_config_relative_paths_and_resaves_to_loaded_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config_root = os.path.join(directory, "config")
            inside_path = os.path.join(config_root, "user", "trigger_sets", "inside.json")
            outside_path = os.path.join(directory, "external", "outside.json")
            inside_sequence_path = os.path.join(config_root, "user", "sequences", "inside.json")
            outside_sequence_path = os.path.join(directory, "external", "sequences", "outside.json")
            for path, sequence_path, stored_sequence_path, expected_source_path in (
                (inside_path, inside_sequence_path, "user/sequences/inside.json", "user/trigger_sets/inside.json"),
                (
                    outside_path,
                    outside_sequence_path,
                    self.app.config_service.to_config_relative_or_absolute(outside_sequence_path, config_root),
                    self.app.config_service.to_config_relative_or_absolute(outside_path, config_root),
                ),
            ):
                with self.subTest(path=path):
                    Path(sequence_path).parent.mkdir(parents=True, exist_ok=True)
                    sequence_bytes = (
                        b'{"label":"Loaded","run_to_end":false,"run_to_end_delay_ms":3,"actions":[]}'
                    )
                    Path(sequence_path).write_bytes(sequence_bytes)
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                    trigger_set_bytes = (
                        ('{"triggers":[{"key":"a","suppress":true,"sequence_path":"'
                         + stored_sequence_path + '"}]}').encode("utf-8")
                    )
                    Path(path).write_bytes(trigger_set_bytes)
                    self.app.config_root = config_root
                    self.app.data = {"keymaps": [], "triggers": [], "active_keymap_id": ""}
                    self.app.dirty_tracker.set_trigger_set_source_path("")
                    with patch.object(
                        self.app.keymap_set_io, "confirm_save_if_dirty", return_value=True
                    ), patch.object(tkinter.filedialog, "askopenfilename", return_value=path), patch.object(
                        self.app.trigger_panel, "refresh_triggers"
                    ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                        self.app.dirty_tracker, "set_dirty"
                    ), patch.object(self.app, "_set_flash_message"), patch.object(
                        tkinter.messagebox, "showinfo"
                    ):
                        _trigger_set_io(self.app).load_trigger_set_file()

                    trigger = get_active_triggers(self.app.data)[0]
                    self.assertEqual(self.app.dirty_tracker.trigger_set_source_path, expected_source_path)
                    self.assertEqual(
                        trigger_set_owner(self.app.data)[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH],
                        expected_source_path,
                    )
                    self.assertEqual(trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH], stored_sequence_path)
                    if path == outside_path:
                        self.assertTrue(
                            os.path.isabs(self.app.dirty_tracker.trigger_set_source_path)
                        )
                        self.assertTrue(
                            os.path.isabs(
                                trigger[
                                    self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH
                                ]
                            )
                        )
                    self.assertEqual(trigger["label"], "Loaded")
                    self.assertEqual(trigger["run_to_end_delay_ms"], 3)
                    self.assertEqual(Path(path).read_bytes(), trigger_set_bytes)
                    self.assertEqual(Path(sequence_path).read_bytes(), sequence_bytes)

                    with patch.object(
                        _trigger_set_io(self.app), "_collect_sequence_save_plan", return_value=SavePlan()
                    ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                        self.app.trigger_panel, "refresh_actions"
                    ), patch.object(self.app.dirty_tracker, "sync_dirty_state"), patch.object(
                        self.app, "_set_flash_message"
                    ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                        self.app.config_service.repository, "save_json", wraps=self.app.config_service.repository.save_json
                    ) as save_json:
                        self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
                    # 書き込み先は「読込元と同じファイル」であればよい。config 外のパスは
                    # §5.7 により区切り文字が `/` へ正規化されるため、正規形で比較する。
                    self.assertEqual(
                        self.app.config_service.canonical_path(
                            save_json.call_args.args[0], config_root
                        ),
                        self.app.config_service.canonical_path(path, config_root),
                    )
                    self.assertEqual(
                        self.app.config_service.repository.load_json(path),
                        {"triggers": [{"key": "a", "suppress": True, "sequence_path": stored_sequence_path}]},
                    )

    # F: sequence 個別 JSON IO
    def test_sequence_save_selected_no_selection_reports_and_returns_false(self):
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=None), patch.object(
            tkinter.messagebox,
            "showinfo",
        ) as showinfo:
            self.assertFalse(_sequence_io(self.app).save_selected_sequence())
        showinfo.assert_called_once_with("出力シーケンス", "対象のトリガーを選択してください。")

    def test_sequence_save_selected_imported_dirty_yes_no_and_missing_source(self):
        trigger = {"key": "a", "label": "Run", "actions": []}
        source = "C:/loaded/run.json"
        trigger.update(
            {
                self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH: source,
                self.app.config_service.INTERNAL_SEQUENCE_IMPORTED: True,
                self.app.config_service.INTERNAL_SEQUENCE_DIRTY: True,
            }
        )
        # imported+dirty+yes → save_selected_sequence_as 経由で別名パスへ保存される
        save_calls = []
        p = self._sequence_save_patches(save_calls)
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.messagebox, "askyesno", return_value=True
        ) as ask, patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/as/run.json"
        ), patch.object(_dialog_io(self.app), "ask_link_label_to_filename", return_value=False), p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_sequence_io(self.app).save_selected_sequence())
            ask.assert_called_once_with("保存", "読み込んだ出力シーケンスです。\n別名保存しますか？")
            self.assertEqual(save_calls, [("C:/as/run.json", trigger)])

        # imported+dirty+no → 既存 source パスへ保存
        save_calls = []
        p = self._sequence_save_patches(save_calls)
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.messagebox, "askyesno", return_value=False
        ) as ask, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_sequence_io(self.app).save_selected_sequence())
            ask.assert_called_once_with("保存", "読み込んだ出力シーケンスです。\n別名保存しますか？")
            self.assertEqual(save_calls, [(source, trigger)])

        # source なし → choose_save_path_with_collision の返すパスへ保存
        trigger.pop(self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH)
        save_calls = []
        p = self._sequence_save_patches(save_calls)
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            _dialog_io(self.app), "choose_save_path_with_collision", return_value="C:/new/run.json"
        ) as choose, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_sequence_io(self.app).save_selected_sequence())
            self.assertEqual(choose.call_args.kwargs["title"], "出力シーケンスを保存")
            self.assertEqual(save_calls, [("C:/new/run.json", trigger)])

    def test_sequence_save_as_links_label_and_cancel_does_not_save(self):
        trigger = {"key": "a", "label": "Before", "actions": []}
        save_calls = []
        p = self._sequence_save_patches(save_calls)
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/new/After.json"
        ) as ask_save, patch.object(
            _dialog_io(self.app), "ask_link_label_to_filename", return_value=True
        ) as link, p[0], p[1], p[2], p[3], p[4]:
            self.assertTrue(_sequence_io(self.app).save_selected_sequence_as())
            self.assertEqual(ask_save.call_args.kwargs["title"], "出力シーケンスを別名保存")
            link.assert_called_once_with(title="出力シーケンス名の連動", path="C:/new/After.json")
            self.assertEqual(trigger["label"], "After")
            self.assertEqual(save_calls, [("C:/new/After.json", trigger)])

        # ask_link がキャンセル（RuntimeError）→ 保存しない
        save_calls = []
        p = self._sequence_save_patches(save_calls)
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.filedialog, "asksaveasfilename", return_value="C:/new/cancel.json"
        ), patch.object(
            _dialog_io(self.app),
            "ask_link_label_to_filename",
            side_effect=RuntimeError("キャンセルされました。"),
        ), p[0], p[1], p[2], p[3], p[4]:
            self.assertFalse(_sequence_io(self.app).save_selected_sequence_as())
            self.assertEqual(save_calls, [])

    def test_sequence_save_to_path_writes_bytes_updates_trigger_and_marks_dirty(self):
        trigger = {"key": "a", "label": "Run", "actions": []}
        calls = []
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "run.json")
            with patch.object(self.app.dirty_tracker, "mark_trigger_set_dirty", side_effect=lambda: calls.append("dirty")), patch.object(
                self.app.trigger_panel,
                "refresh_triggers",
                side_effect=lambda: calls.append("triggers"),
            ), patch.object(self.app.trigger_panel, "refresh_actions", side_effect=lambda: calls.append("actions")), patch.object(
                self.app,
                "_set_flash_message",
                side_effect=lambda message, **kw: calls.append(("flash", message, kw)),
            ), patch.object(tkinter.messagebox, "showinfo", side_effect=lambda *args, **kwargs: calls.append(("info", args))):
                self.assertTrue(_sequence_io(self.app).save_sequence_to_path(trigger, path))
            self.assertEqual(
                Path(path).read_bytes(),
                _expected_json_bytes(
                    '{\n  "label": "Run",\n  "run_to_end": false,\n  "select_before_run": false,\n'
                    '  "run_to_end_delay_ms": 300,\n  "actions": []\n}'
                ),
            )
        self.assertEqual(
            trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH],
            path.replace("\\", "/"),
        )
        self.assertFalse(trigger[self.app.config_service.INTERNAL_SEQUENCE_IMPORTED])
        self.assertFalse(trigger[self.app.config_service.INTERNAL_SEQUENCE_DIRTY])
        self.assertEqual(
            calls,
            [
                "dirty",
                "triggers",
                "actions",
                (
                    "flash",
                    "出力シーケンスを保存しました。\nトリガーセットを保存すると、トリガーセットに記録されたこの出力シーケンスの保存先も新しい場所に更新されます。",
                    {},
                ),
                (
                    "info",
                    (
                        "保存",
                        f"出力シーケンスを保存しました:\n{path}\nトリガーセットを保存すると、トリガーセットに記録されたこの出力シーケンスの保存先も新しい場所に更新されます。",
                    ),
                ),
            ],
        )

    def test_sequence_individual_save_inside_config_stores_relative_path_without_changing_json_bytes(self):
        expected = _expected_json_bytes(
            '{\n  "label": "Run",\n  "run_to_end": false,\n  "select_before_run": false,\n'
            '  "run_to_end_delay_ms": 300,\n  "actions": []\n}'
        )
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "config")
            inside_path = os.path.join(root, "user", "sequences", "run.json")
            outside_path = os.path.join(directory, "external", "run.json")
            for path, expected_relative_source_path in (
                (inside_path, "user/sequences/run.json"),
                (outside_path, ""),
            ):
                with self.subTest(path=path):
                    self.app.config_root = root
                    trigger = {"key": "a", "label": "Run", "actions": []}
                    with patch.object(
                        self.app.dirty_tracker,
                        "mark_trigger_set_dirty",
                    ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                        self.app.trigger_panel,
                        "refresh_actions",
                    ), patch.object(tkinter.messagebox, "showinfo"):
                        self.assertTrue(
                            _sequence_io(self.app).save_sequence_to_path(trigger, path)
                        )

                    saved_source_path = trigger[
                        self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH
                    ]
                    if expected_relative_source_path:
                        self.assertEqual(
                            saved_source_path,
                            expected_relative_source_path,
                        )
                    else:
                        self.assertTrue(os.path.isabs(saved_source_path))
                        self.assertEqual(
                            os.path.normcase(os.path.normpath(saved_source_path)),
                            os.path.normcase(os.path.normpath(path)),
                        )
                    self.assertTrue(os.path.exists(path))
                    self.assertEqual(Path(path).read_bytes(), expected)

    def test_sequence_save_to_path_exception_reports_failure(self):
        error = ValueError("disk full")
        with patch.object(self.app.config_service, "save_sequence_file", side_effect=error), patch.object(
            self.app,
            "_set_flash_message",
        ) as flash, patch.object(tkinter.messagebox, "showerror") as showerror:
            self.assertFalse(_sequence_io(self.app).save_sequence_to_path({"key": "a"}, "C:/bad.json"))
        flash.assert_called_once_with("出力シーケンス保存失敗: disk full", auto_clear=False)
        showerror.assert_called_once_with("保存失敗", "disk full")

    def test_sequence_load_no_selection_success_empty_and_exception(self):
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=None), patch.object(
            tkinter.messagebox,
            "showinfo",
        ) as showinfo:
            self.assertIsNone(_sequence_io(self.app).load_sequence_file())
        showinfo.assert_called_once_with("出力シーケンス", "読込先のトリガーを選択してください。")

        trigger = {"key": "a", "label": "Before", "actions": []}
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "run.json")
            Path(path).write_bytes(b'{"label": "Loaded", "run_to_end": true, "run_to_end_delay_ms": 3, "actions": []}')
            with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
                tkinter.filedialog,
                "askopenfilename",
                return_value=path,
            ) as ask_open, patch.object(self.app.dirty_tracker, "mark_trigger_set_dirty") as mark_dirty, patch.object(
                self.app.trigger_panel,
                "refresh_triggers",
            ) as refresh_triggers, patch.object(self.app.trigger_panel, "refresh_actions") as refresh_actions, patch.object(
                self.app,
                "_set_flash_message",
            ) as flash, patch.object(tkinter.messagebox, "showinfo") as showinfo:
                _sequence_io(self.app).load_sequence_file()
            self.assertEqual(ask_open.call_args.kwargs["title"], "出力シーケンスを読み込む")
            self.assertEqual(trigger["label"], "Loaded")
            mark_dirty.assert_called_once_with()
            refresh_triggers.assert_called_once_with()
            refresh_actions.assert_called_once_with()
            flash.assert_called_once_with("出力シーケンスを読み込みました。")
            showinfo.assert_called_once_with("読込", f"出力シーケンスを読み込みました:\n{path}")

        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.filedialog,
            "askopenfilename",
            return_value="",
        ), patch.object(self.app.config_service, "load_sequence_file") as load:
            _sequence_io(self.app).load_sequence_file()
            load.assert_not_called()

        error = ValueError("bad sequence")
        with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
            tkinter.filedialog,
            "askopenfilename",
            return_value="C:/bad.json",
        ), patch.object(self.app.config_service, "load_sequence_file", side_effect=error), patch.object(
            self.app,
            "_set_flash_message",
        ) as flash, patch.object(tkinter.messagebox, "showerror") as showerror:
            _sequence_io(self.app).load_sequence_file()
        flash.assert_called_once_with("出力シーケンス読込失敗: bad sequence", auto_clear=False)
        showerror.assert_called_once_with("読込失敗", "bad sequence")

    def test_sequence_individual_load_stores_config_relative_path_and_resaves_to_loaded_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config_root = os.path.join(directory, "config")
            inside_path = os.path.join(config_root, "user", "sequences", "inside.json")
            outside_path = os.path.join(directory, "external", "outside.json")
            for path, expected_source_path in (
                (inside_path, "user/sequences/inside.json"),
                (outside_path, self.app.config_service.to_config_relative_or_absolute(outside_path, config_root)),
            ):
                with self.subTest(path=path):
                    Path(path).parent.mkdir(parents=True, exist_ok=True)
                    original_bytes = (
                        b'{"label":"Loaded","run_to_end":true,"run_to_end_delay_ms":3,"actions":[]}'
                    )
                    Path(path).write_bytes(original_bytes)
                    self.app.config_root = config_root
                    trigger = {"key": "a", "label": "Before", "actions": []}
                    self.app.data = {
                        "keymaps": [{"id": "keymap_1", "label": "", "mappings": {}, "triggers": [trigger]}],
                        "active_keymap_id": "keymap_1", "triggers": [],
                    }
                    with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
                        tkinter.filedialog, "askopenfilename", return_value=path
                    ), patch.object(self.app.dirty_tracker, "mark_trigger_set_dirty"), patch.object(
                        self.app.trigger_panel, "refresh_triggers"
                    ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                        self.app, "_set_flash_message"
                    ), patch.object(tkinter.messagebox, "showinfo"):
                        _sequence_io(self.app).load_sequence_file()

                    self.assertEqual(trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH], expected_source_path)
                    if path == outside_path:
                        self.assertTrue(
                            os.path.isabs(
                                trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH]
                            )
                        )
                    self.assertEqual(trigger["label"], "Loaded")
                    self.assertTrue(trigger["run_to_end"])
                    self.assertEqual(trigger["run_to_end_delay_ms"], 3)
                    self.assertEqual(Path(path).read_bytes(), original_bytes)

                    with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
                        self.app.dirty_tracker, "mark_trigger_set_dirty"
                    ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                        self.app.trigger_panel, "refresh_actions"
                    ), patch.object(self.app, "_set_flash_message"), patch.object(
                        tkinter.messagebox, "showinfo"
                    ), patch.object(
                        self.app.config_service.repository, "save_json", wraps=self.app.config_service.repository.save_json
                    ) as save_json:
                        self.assertTrue(_sequence_io(self.app).save_selected_sequence())
                    # 書き込み先は「読込元と同じファイル」であればよい。config 外のパスは
                    # §5.7 により区切り文字が `/` へ正規化されるため、正規形で比較する。
                    self.assertEqual(
                        self.app.config_service.canonical_path(
                            save_json.call_args.args[0], config_root
                        ),
                        self.app.config_service.canonical_path(path, config_root),
                    )
                    self.assertEqual(
                        self.app.config_service.repository.load_json(path),
                        {
                            "label": "Loaded",
                            "run_to_end": True,
                            "select_before_run": False,
                            "run_to_end_delay_ms": 3,
                            "actions": [],
                        },
                    )

    def test_individual_trigger_save_collects_only_dirty_sequence_rows(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            self._reload_keymap_set(path, root)
            trigger = get_active_triggers(self.app.data)[0]
            self.app.dirty_tracker.mark_sequence_dirty(trigger)
            rows_seen = []

            def choose(rows):
                rows_seen.extend(rows)
                return {(CHILD_SEQUENCE, "f1"): (ACTION_SAVE, "")}

            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=choose,
            ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())

            self.assertEqual([(row.kind, row.key) for row in rows_seen], [(CHILD_SEQUENCE, "f1")])
            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ), patch.object(self.app.child_save_dialog, "ask_child_save_actions") as ask, patch.object(
                self.app.trigger_panel,
                "refresh_triggers",
            ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                tkinter.messagebox,
                "showinfo",
            ):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            ask.assert_not_called()

    def test_individual_trigger_save_cancel_preserves_trigger_set_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            path = self._prepare_loaded_keymap_set(root)
            self._reload_keymap_set(path, root)
            trigger_set_path = os.path.join(
                root,
                self.app.dirty_tracker.trigger_set_source_path,
            )
            original = Path(trigger_set_path).read_bytes()
            self.app.dirty_tracker.mark_sequence_dirty(get_active_triggers(self.app.data)[0])

            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                return_value=None,
            ), patch.object(self.app, "_set_flash_message") as flash, patch.object(
                tkinter.messagebox,
                "showinfo",
            ) as showinfo:
                self.assertFalse(_trigger_set_io(self.app).save_trigger_set_file())

            self.assertEqual(Path(trigger_set_path).read_bytes(), original)
            flash.assert_called_once_with("トリガーセットの保存を中止しました。")
            showinfo.assert_not_called()

    def test_individual_trigger_save_applies_sequence_choices_only(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "user", "keymap_sets", "main.json")
            self.app.config_root = root
            self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
                path,
                {
                    "keymaps": [{"id": "km1", "mappings": {}, "triggers": [
                        {"key": "f1", "label": "Skip", "actions": []},
                        {"key": "f2", "label": "Rename", "actions": []},
                        {"key": "f3", "label": "Unchanged", "actions": []},
                    ]}],
                    "active_keymap_id": "km1",
                },
                config_root=root,
                startup_data={},
            )
            self.app.keymap_set_path = path
            self._reload_keymap_set(path, root)
            triggers = {trigger["key"]: trigger for trigger in get_active_triggers(self.app.data)}
            skip_path = os.path.join(root, triggers["f1"][self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH])
            unchanged_path = os.path.join(root, triggers["f3"][self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH])
            skip_bytes = Path(skip_path).read_bytes()
            unchanged_bytes = Path(unchanged_path).read_bytes()
            unchanged_mtime = os.stat(unchanged_path).st_mtime_ns
            self.app.dirty_tracker.mark_sequence_dirty(triggers["f1"])
            self.app.dirty_tracker.mark_sequence_dirty(triggers["f2"])
            renamed_path = os.path.join(root, "user", "sequences", "renamed.json")
            choices = {
                (CHILD_SEQUENCE, "f1"): (ACTION_SKIP, ""),
                (CHILD_SEQUENCE, "f2"): (ACTION_SAVE_AS, renamed_path),
            }

            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                return_value=choices,
            ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel,
                "refresh_actions",
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())

            trigger_set = self.app.config_service.repository.load_json(
                os.path.join(root, self.app.dirty_tracker.trigger_set_source_path)
            )
            indexed_paths = {
                item["key"]: item["sequence_path"]
                for item in trigger_set["triggers"]
            }
            saved_triggers = {
                trigger["key"]: trigger for trigger in get_active_triggers(self.app.data)
            }
            self.assertEqual(Path(skip_path).read_bytes(), skip_bytes)
            self.assertEqual(indexed_paths["f1"], "user/sequences/Skip.json")
            self.assertTrue(
                saved_triggers["f1"][self.app.config_service.INTERNAL_SEQUENCE_DIRTY]
            )
            self.assertTrue(os.path.exists(renamed_path))
            self.assertEqual(indexed_paths["f2"], "user/sequences/renamed.json")
            self.assertFalse(
                saved_triggers["f2"][self.app.config_service.INTERNAL_SEQUENCE_DIRTY]
            )
            self.assertEqual(Path(unchanged_path).read_bytes(), unchanged_bytes)
            self.assertEqual(os.stat(unchanged_path).st_mtime_ns, unchanged_mtime)

    def test_individual_trigger_save_materializes_inline_legacy_sequences(self):
        with tempfile.TemporaryDirectory() as root:
            trigger_set_path = os.path.join(root, "legacy.json")
            self.app.config_root = root
            self.app.config_service.repository.save_json(
                trigger_set_path,
                {
                    "triggers": [
                        {
                            "key": "f1",
                            "suppress": True,
                            "label": "Legacy",
                            "actions": [{"type": "text", "value": "legacy", "label": ""}],
                        }
                    ]
                },
            )
            self.app.data = {
                "keymaps": [{"id": "keymap_1", "label": "", "mappings": {},
                             "triggers": self.app.config_service.load_trigger_set_file(
                    trigger_set_path,
                    config_root=root,
                )}],
                "triggers": [],
                "active_keymap_id": "keymap_1",
            }
            self.app.dirty_tracker.set_trigger_set_source_path(trigger_set_path)

            with patch.object(
                choice_dialog_module,
                "ask_choice",
                side_effect=AssertionError("想定外の保存先確認ダイアログ"),
            ), patch.object(
                tkinter.filedialog,
                "asksaveasfilename",
                side_effect=AssertionError("想定外の別名保存ダイアログ"),
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                return_value={(CHILD_SEQUENCE, "f1"): (ACTION_SAVE, "")},
            ) as ask, patch.object(
                self.app.trigger_panel,
                "refresh_triggers",
            ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                tkinter.messagebox,
                "showinfo",
            ):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            ask.assert_called_once()
            self.assertEqual(
                [(row.kind, row.key) for row in ask.call_args.args[0]],
                [(CHILD_SEQUENCE, "f1")],
            )

            saved_trigger_set = self.app.config_service.repository.load_json(trigger_set_path)
            sequence_path = saved_trigger_set["triggers"][0]["sequence_path"]
            self.assertTrue(os.path.exists(os.path.join(root, sequence_path)))
            reloaded = self.app.config_service.load_trigger_set_file(
                trigger_set_path,
                config_root=root,
            )
            self.assertEqual(reloaded[0]["label"], "Legacy")
            self.assertEqual(
                reloaded[0]["actions"],
                [{"type": "text", "value": "legacy", "label": ""}],
            )

    def test_individual_trigger_save_parent_refs_use_keymap_file(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_shared_keymap_set(root)
            parent, shared_parent = self.app.data["keymaps"]
            parent_path = parent[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            target = os.path.join(root, "user", "trigger_sets", "renamed.json")
            self.assertTrue(self._save_trigger_set_to_path(target))

            parent_refs = self.app.config_service.repository.load_json(target)["_parent_refs"]
            self.assertIn(parent_path, parent_refs)
            stored_keymap_set_path = self.app.config_service.to_config_relative_or_absolute(
                keymap_set_path, root
            )
            self.assertNotIn(stored_keymap_set_path, parent_refs)
            self.assertTrue(parent[self.app.config_service.INTERNAL_KEYMAP_DIRTY])
            self.assertTrue(shared_parent[self.app.config_service.INTERNAL_KEYMAP_DIRTY])

    def test_individual_trigger_new_save_marks_keymap_and_bulk_updates_index(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_keymap_without_trigger_set(root)
            target = os.path.join(root, "user", "trigger_sets", "created.json")
            self.assertTrue(self._save_trigger_set_to_path(target))
            self.assertTrue(
                self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY]
            )
            saved_data = self._bulk_save_current_runtime(keymap_set_path, root)
            keymap_path = saved_data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            self.assertEqual(
                self.app.config_service.repository.load_json(os.path.join(root, keymap_path))[
                    "trigger_set_path"
                ],
                "user/trigger_sets/created.json",
            )

    def test_individual_trigger_alias_save_marks_keymap_and_bulk_updates_index(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_loaded_keymap_set(root)
            target = os.path.join(root, "user", "trigger_sets", "alias.json")
            self.assertTrue(self._save_trigger_set_to_path(target))
            self.assertTrue(
                self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY]
            )
            saved_data = self._bulk_save_current_runtime(keymap_set_path, root)
            keymap_path = saved_data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            self.assertEqual(
                self.app.config_service.repository.load_json(os.path.join(root, keymap_path))[
                    "trigger_set_path"
                ],
                "user/trigger_sets/alias.json",
            )

    def test_save_confirmation_checks_skipped_keymap_after_trigger_alias_save(self):
        for action, expected, deferred_choice in (
            (ACTION_SKIP, False, "abort"), (ACTION_SAVE, True, "continue"),
        ):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as root:
                keymap_set_path = self._prepare_loaded_keymap_set(root)
                target = os.path.join(root, "user", "trigger_sets", "alias.json")
                self.assertTrue(self._save_trigger_set_to_path(target))
                self.app.dirty_tracker.set_dirty(True)
                def answer_child_rows(rows):
                    # 本物の一覧と同じく {(種類, キー): (操作, 保存先)} を返す。km1 だけ操作を決め、ほかの行は既定の操作。
                    return {
                        (row.kind, row.key): (
                            action if (row.kind, row.key) == (CHILD_KEYMAP, "km1") else row.default_action, "",
                        )
                        for row in rows
                    }

                def answer_choice(_app, *, choices, **_kwargs):
                    choice_ids = [choice_id for choice_id, _label in choices]
                    if "default" in choice_ids:
                        return "default"
                    if choice_ids == ["continue", "abort"]:
                        return deferred_choice
                    self.fail(f"予期しない選択肢: {choice_ids}")

                with patch.object(tkinter.messagebox, "askyesnocancel", return_value=True), \
                     patch.object(self.app.child_save_dialog, "ask_child_save_actions",
                                  side_effect=answer_child_rows) as child_rows, \
                     patch.object(choice_dialog_module, "ask_choice", side_effect=answer_choice) as ask:
                    self.assertEqual(self.app.keymap_set_io.confirm_save_if_dirty("Open"), expected)
                self.assertTrue(any(
                    (row.kind, row.key) == (CHILD_KEYMAP, "km1")
                    for call in child_rows.call_args_list for row in call.args[0]
                ))
                save_location_calls = [
                    call for call in ask.call_args_list
                    if "default" in [choice_id for choice_id, _label in call.kwargs["choices"]]
                ]
                self.assertGreaterEqual(len(save_location_calls), 1)
                if action == ACTION_SKIP:
                    deferred_calls = [
                        call for call in ask.call_args_list
                        if [choice_id for choice_id, _label in call.kwargs["choices"]]
                        == ["continue", "abort"]
                    ]
                    self.assertEqual(len(deferred_calls), 1)
                    deferred_call = deferred_calls[0]
                    self.assertEqual(deferred_call.kwargs["title"], tr("config_io.keymap_set.unsaved_title"))
                    self.assertIn("Main", deferred_call.kwargs["message"])
                else:
                    self.assertFalse(any(
                        [choice_id for choice_id, _label in call.kwargs["choices"]]
                        == ["continue", "abort"]
                        for call in ask.call_args_list
                    ))

    def test_individual_trigger_load_marks_keymap_and_bulk_updates_index(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_set_path = self._prepare_loaded_keymap_set(root)
            target = os.path.join(root, "user", "trigger_sets", "loaded.json")
            self.app.config_service.repository.save_json(target, {"triggers": []})
            self._load_trigger_set_path(target)
            self.assertTrue(
                self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY]
            )
            saved_data = self._bulk_save_current_runtime(keymap_set_path, root)
            keymap_path = saved_data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            self.assertEqual(
                self.app.config_service.repository.load_json(os.path.join(root, keymap_path))[
                    "trigger_set_path"
                ],
                "user/trigger_sets/loaded.json",
            )

    def test_individual_trigger_fallback_stem_uses_parent_keymap(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_loaded_keymap_set(root)
            self.app.dirty_tracker.reset_trigger_set_state()
            with patch.object(
                self.app.io_dialogs,
                "choose_save_path_with_collision",
                return_value=os.path.join(root, "user", "trigger_sets", "chosen.json"),
            ) as choose, patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel, "refresh_actions"
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            self.assertEqual(os.path.basename(choose.call_args.kwargs["suggested_path"]), "Main.json")

    def test_individual_trigger_fallback_stem_without_parent_file(self):
        with tempfile.TemporaryDirectory() as root:
            self.app.config_root = root
            self.app.data = {
                "keymaps": [{"id": "map", "label": "", "mappings": {}, "triggers": []}],
                "active_keymap_id": "map",
            }
            self.app.keymap_set_path = ""
            self.app.dirty_tracker.set_trigger_set_source_path("")
            with patch.object(
                self.app.io_dialogs,
                "choose_save_path_with_collision",
                return_value=os.path.join(root, "user", "trigger_sets", "chosen.json"),
            ) as choose, patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel, "refresh_actions"
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_trigger_set_io(self.app).save_trigger_set_file())
            self.assertEqual(os.path.basename(choose.call_args.kwargs["suggested_path"]), "trigger_set.json")

    def test_keymap_save_plan_lists_dirty_children_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_shared_keymap_set(root)
            keymap = self.app.data["keymaps"][0]
            keymap_path = keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            triggers = get_active_triggers(self.app.data)
            self.app.dirty_tracker.mark_trigger_set_dirty()
            self.app.dirty_tracker.mark_sequence_dirty(triggers[0])
            original_trigger_set = Path(os.path.join(root, "user", "trigger_sets", "shared.json")).read_bytes()
            rows_seen = []

            with patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=lambda rows: rows_seen.extend(rows) or None,
            ), patch.object(
                self.app.config_service.repository,
                "save_json",
                wraps=self.app.config_service.repository.save_json,
            ) as save_json, patch.object(self.app, "_set_flash_message"):
                self.assertFalse(_keymap_io(self.app).save_keymap_to_path(0, keymap, keymap_path))
            self.assertEqual({row.kind for row in rows_seen}, {CHILD_TRIGGER_SET, CHILD_SEQUENCE})
            save_json.assert_not_called()
            self.assertEqual(
                Path(os.path.join(root, "user", "trigger_sets", "shared.json")).read_bytes(),
                original_trigger_set,
            )
            self.assertIs(get_active_triggers(self.app.data), triggers)
            self.assertIs(self.app.data["keymaps"][1]["triggers"], triggers)

    def test_keymap_save_plan_preserves_trigger_list_and_sharing(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_shared_keymap_set(root)
            keymap = self.app.data["keymaps"][0]
            keymap_path = keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            triggers = get_active_triggers(self.app.data)
            self.app.dirty_tracker.mark_trigger_set_dirty()
            self.app.dirty_tracker.mark_sequence_dirty(triggers[0])
            with patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=lambda rows: {
                    (row.kind, row.key): (ACTION_SAVE, "") for row in rows
                },
            ), patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                self.app.layout, "refresh_keyboard_window"
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_keymap_io(self.app).save_keymap_to_path(0, keymap, keymap_path))
            self.assertIs(self.app.data["keymaps"][0], keymap)
            self.assertIs(get_active_triggers(self.app.data), triggers)
            self.assertIs(self.app.data["keymaps"][1]["triggers"], triggers)

    def test_keymap_individual_load_attaches_trigger_set_and_sequence(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_loaded_keymap_set(root)
            loaded_sequence = "user/sequences/loaded.json"
            loaded_set = "user/trigger_sets/loaded.json"
            loaded_keymap = os.path.join(root, "user", "keymaps", "loaded.json")
            repository = self.app.config_service.repository
            repository.save_json(os.path.join(root, loaded_sequence), {
                "actions": [{"type": "text", "value": "from child", "label": ""}],
            })
            repository.save_json(os.path.join(root, loaded_set), {
                "triggers": [{"key": "f2", "label": "Loaded", "sequence_path": loaded_sequence}],
            })
            repository.save_json(loaded_keymap, {
                "id": "loaded",
                "label": "Loaded map",
                "mappings": {},
                "trigger_set_path": loaded_set,
            })
            self._load_keymap_path(loaded_keymap)
            attached = self.app.data["keymaps"][1]
            self.assertEqual(attached["triggers"][0]["key"], "f2")
            self.assertEqual(
                attached["triggers"][0]["actions"],
                [{"type": "text", "value": "from child", "label": ""}],
            )
            self.assertEqual(self.app.data["active_keymap_id"], "km1")

    def test_keymap_individual_load_reuses_existing_same_path_instance(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_loaded_keymap_set(root)
            original_triggers = get_active_triggers(self.app.data)
            existing_keymap = os.path.join(root, "user", "keymaps", "existing.json")
            repository = self.app.config_service.repository
            base_trigger_path = self.app.data["keymaps"][0][
                self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH
            ]
            repository.save_json(existing_keymap, {
                "id": "existing",
                "label": "Existing reference",
                "mappings": {},
                "trigger_set_path": base_trigger_path,
            })
            self._load_keymap_path(existing_keymap)
            self.assertIs(self.app.data["keymaps"][0]["triggers"], original_triggers)
            self.assertIs(self.app.data["keymaps"][1]["triggers"], original_triggers)
            self.assertEqual(self.app.data["active_keymap_id"], "km1")

    def test_individual_trigger_load_detaches_active_and_reuses_existing_path_group(self):
        with tempfile.TemporaryDirectory() as root:
            self._prepare_shared_keymap_set(root)
            first, second = self.app.data["keymaps"]
            original = first["triggers"]
            new_path = os.path.join(root, "user", "trigger_sets", "new.json")
            self.app.config_service.repository.save_json(new_path, {"triggers": []})
            self._load_trigger_set_path(new_path)
            self.assertIsNot(first["triggers"], original)
            self.assertIs(second["triggers"], original)
            self.assertTrue(first[self.app.config_service.INTERNAL_KEYMAP_DIRTY])
            self.assertFalse(second.get(self.app.config_service.INTERNAL_KEYMAP_DIRTY, False))

            existing_path = second[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH]
            self._load_trigger_set_path(os.path.join(root, existing_path))
            self.assertIs(first["triggers"], second["triggers"])

    def test_sequence_path_departure_is_recorded_only_after_successful_save(self):
        with tempfile.TemporaryDirectory() as root:
            old_path = os.path.join(root, "old-sequence.json")
            new_path = os.path.join(root, "new-sequence.json")
            parent_path = os.path.join(root, "trigger-set.json")
            source_key = self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH
            trigger = {"key": "a", "label": "Run", "actions": [], source_key: old_path}
            self.app.config_root = root
            self.app.data = {
                "keymaps": [{"id": "km1", "triggers": [trigger],
                             self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH: parent_path}],
                "active_keymap_id": "km1",
                "triggers": [],
            }
            self.app.dirty_tracker.set_trigger_set_source_path(parent_path)
            with patch.object(
                self.app.config_service, "save_sequence_file",
                wraps=self.app.config_service.save_sequence_file,
            ) as save_sequence, patch.object(
                self.app.dirty_tracker, "mark_trigger_set_dirty",
            ), patch.object(
                self.app.trigger_panel, "refresh_triggers",
            ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                self.app, "_set_flash_message",
            ), patch.object(tkinter.messagebox, "showinfo"):
                self.assertTrue(_sequence_io(self.app).save_sequence_to_path(trigger, new_path))
            save_sequence.assert_called_once()

            entries = self.app.data[self.app.config_service.INTERNAL_VACATED_PATHS]
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["path"], self.app.config_service.resolve_config_path(old_path, root))
            self.assertEqual(entries[0]["kind"], CHILD_SEQUENCE)
            self.assertEqual(
                entries[0]["parent_path"],
                self.app.config_service.resolve_config_path(parent_path, root),
            )

            failed_trigger = {"key": "b", "label": "Failed", "actions": [], source_key: old_path}
            self.app.data.pop(self.app.config_service.INTERNAL_VACATED_PATHS)
            with patch.object(
                self.app.config_service, "save_sequence_file", side_effect=OSError("disk full"),
            ) as failed_save_sequence, patch.object(self.app, "_set_flash_message"), patch.object(
                tkinter.messagebox, "showerror",
            ):
                self.assertFalse(_sequence_io(self.app).save_sequence_to_path(failed_trigger, new_path))
            failed_save_sequence.assert_called_once()
            self.assertNotIn(self.app.config_service.INTERNAL_VACATED_PATHS, self.app.data)

    def test_trigger_set_save_records_shared_parents_and_moved_sequence(self):
        with tempfile.TemporaryDirectory() as root:
            keymap_paths = [os.path.join(root, name) for name in ("km1.json", "km2.json")]
            for path in keymap_paths:
                Path(path).touch()
            old_set_path = os.path.join(root, "old-set.json")
            new_set_path = os.path.join(root, "new-set.json")
            old_sequence_path = os.path.join(root, "old-sequence.json")
            new_sequence_path = os.path.join(root, "new-sequence.json")
            service = self.app.config_service
            shared_triggers = [{
                "key": "a", "label": "Run", "actions": [],
                service.INTERNAL_SEQUENCE_SOURCE_PATH: old_sequence_path,
            }]
            keymaps = [
                {"id": f"km{index}", "triggers": shared_triggers,
                 service.INTERNAL_KEYMAP_SOURCE_PATH: keymap_paths[index - 1],
                 service.INTERNAL_TRIGGER_SET_SOURCE_PATH: old_set_path}
                for index in (1, 2)
            ]
            self.app.data = {
                "keymaps": keymaps, "active_keymap_id": "km1", "triggers": [],
            }
            self.app.config_root = root
            self.app.keymap_set_path = os.path.join(root, "keymap-set.json")
            self.app.dirty_tracker.set_trigger_set_source_path(old_set_path)
            plan = SavePlan(entries=(
                ChildSaveEntry(CHILD_SEQUENCE, "a", ACTION_SAVE_AS, new_sequence_path),
            ))
            with patch.object(
                service, "save_trigger_set_file", wraps=service.save_trigger_set_file,
            ) as save_trigger_set, patch.object(self.app.dirty_tracker, "mark_keymap_dirty"), patch.object(
                self.app.dirty_tracker, "set_dirty",
            ), patch.object(self.app.dirty_tracker, "sync_dirty_state"), patch.object(
                self.app.trigger_panel, "refresh_triggers",
            ), patch.object(self.app.trigger_panel, "refresh_actions"):
                self.assertTrue(_trigger_set_io(self.app)._save_trigger_set(new_set_path, plan))
            save_trigger_set.assert_called_once()

            entries = self.app.data[service.INTERNAL_VACATED_PATHS]
            expected = {
                (service.resolve_config_path(old_set_path, root), CHILD_TRIGGER_SET,
                 service.resolve_config_path(path, root))
                for path in (*keymap_paths, self.app.keymap_set_path)
            }
            expected.add((service.resolve_config_path(old_sequence_path, root), CHILD_SEQUENCE,
                          service.resolve_config_path(old_set_path, root)))
            self.assertEqual(
                {(entry["path"], entry["kind"], entry["parent_path"]) for entry in entries},
                expected,
            )

    def test_sequence_load_records_previous_source_path(self):
        with tempfile.TemporaryDirectory() as root:
            old_path = os.path.join(root, "old-sequence.json")
            new_path = os.path.join(root, "loaded-sequence.json")
            parent_path = os.path.join(root, "trigger-set.json")
            service = self.app.config_service
            trigger = {
                "key": "a", "label": "Before", "actions": [],
                service.INTERNAL_SEQUENCE_SOURCE_PATH: old_path,
            }
            self.app.data = {
                "keymaps": [{"id": "km1", "triggers": [trigger]}],
                "active_keymap_id": "km1", "triggers": [],
            }
            self.app.config_root = root
            self.app.dirty_tracker.set_trigger_set_source_path(parent_path)
            with patch.object(self.app.trigger_panel, "selected_trigger", return_value=trigger), patch.object(
                tkinter.filedialog, "askopenfilename", return_value=new_path,
            ), patch.object(
                service,
                "load_sequence_file",
                return_value={service.INTERNAL_SEQUENCE_SOURCE_PATH: new_path, "actions": []},
            ), patch.object(self.app.dirty_tracker, "mark_trigger_set_dirty"), patch.object(
                self.app.trigger_panel, "refresh_triggers",
            ), patch.object(self.app.trigger_panel, "refresh_actions"), patch.object(
                self.app, "_set_flash_message",
            ), patch.object(tkinter.messagebox, "showinfo"):
                _sequence_io(self.app).load_sequence_file()

            entry = self.app.data[service.INTERNAL_VACATED_PATHS][0]
            self.assertEqual(entry["path"], service.resolve_config_path(old_path, root))
            self.assertEqual(entry["kind"], CHILD_SEQUENCE)
            self.assertEqual(entry["parent_path"], service.resolve_config_path(parent_path, root))

    def test_trigger_set_load_records_detached_trigger_set_and_sequence(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.app.config_service
            old_set_path = os.path.join(root, "old-set.json")
            new_set_path = os.path.join(root, "new-set.json")
            old_sequence_path = os.path.join(root, "old-sequence.json")
            keymap_path = os.path.join(root, "map.json")
            old_trigger = {
                "key": "a", "label": "Before", "actions": [],
                service.INTERNAL_SEQUENCE_SOURCE_PATH: old_sequence_path,
            }
            keymap = {
                "id": "km1", "triggers": [old_trigger],
                service.INTERNAL_KEYMAP_SOURCE_PATH: keymap_path,
                service.INTERNAL_TRIGGER_SET_SOURCE_PATH: old_set_path,
            }
            self.app.data = {"keymaps": [keymap], "active_keymap_id": "km1", "triggers": []}
            self.app.config_root = root
            self.app.keymap_set_path = os.path.join(root, "set.json")
            self.app.dirty_tracker.set_trigger_set_source_path(old_set_path)
            with patch.object(
                service, "load_trigger_set_file", return_value=[{"key": "b", "actions": []}],
            ), patch.object(_trigger_set_io(self.app), "_refresh_after_load"):
                _trigger_set_io(self.app)._apply_loaded_trigger_set(new_set_path)

            entries = self.app.data[service.INTERNAL_VACATED_PATHS]
            expected = {
                (service.resolve_config_path(old_set_path, root), CHILD_TRIGGER_SET,
                 service.resolve_config_path(keymap_path, root)),
                (service.resolve_config_path(old_set_path, root), CHILD_TRIGGER_SET,
                 service.resolve_config_path(self.app.keymap_set_path, root)),
                (service.resolve_config_path(old_sequence_path, root), CHILD_SEQUENCE,
                 service.resolve_config_path(old_set_path, root)),
            }
            self.assertEqual(
                {(entry["path"], entry["kind"], entry["parent_path"]) for entry in entries},
                expected,
            )

    def test_trigger_set_load_records_shared_detachment_without_orphaning_shared_rows(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.app.config_service
            old_set_path = os.path.join(root, "shared-old-set.json")
            new_set_path = os.path.join(root, "new-set.json")
            keymap_paths = [os.path.join(root, f"map{index}.json") for index in (1, 2)]
            old_trigger = {"key": "a", "actions": [],
                           service.INTERNAL_SEQUENCE_SOURCE_PATH: os.path.join(root, "sequence.json")}
            shared_rows = [old_trigger]
            self.app.data = {
                "keymaps": [
                    {"id": f"km{index}", "triggers": shared_rows,
                     service.INTERNAL_KEYMAP_SOURCE_PATH: keymap_paths[index - 1],
                     service.INTERNAL_TRIGGER_SET_SOURCE_PATH: old_set_path}
                    for index in (1, 2)
                ],
                "active_keymap_id": "km1", "triggers": [],
            }
            self.app.config_root = root
            self.app.keymap_set_path = os.path.join(root, "keymap-set.json")
            self.app.dirty_tracker.set_trigger_set_source_path(old_set_path)
            with patch.object(
                service, "load_trigger_set_file", return_value=[{"key": "b", "actions": []}],
            ), patch.object(_trigger_set_io(self.app), "_refresh_after_load"):
                _trigger_set_io(self.app)._apply_loaded_trigger_set(new_set_path)

            self.assertIs(self.app.data["keymaps"][1]["triggers"], shared_rows)
            entries = self.app.data[service.INTERNAL_VACATED_PATHS]
            expected = {
                (service.resolve_config_path(old_set_path, root), CHILD_TRIGGER_SET,
                 service.resolve_config_path(keymap_paths[0], root)),
                (service.resolve_config_path(old_set_path, root), CHILD_TRIGGER_SET,
                 service.resolve_config_path(self.app.keymap_set_path, root)),
            }
            self.assertEqual(
                {(entry["path"], entry["kind"], entry["parent_path"]) for entry in entries},
                expected,
            )

    def test_keymap_save_records_previous_keymap_source_path(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.app.config_service
            old_path = os.path.join(root, "old-map.json")
            new_path = os.path.join(root, "new-map.json")
            set_path = os.path.join(root, "set.json")
            child_path = os.path.join(root, "old-sequence.json")
            service.repository.save_json(set_path, {"keymaps": [{"path": old_path}]})
            keymap = {
                "id": "km1", "mappings": {},
                "triggers": [{"key": "a", service.INTERNAL_SEQUENCE_SOURCE_PATH: child_path}],
                service.INTERNAL_KEYMAP_SOURCE_PATH: old_path,
            }
            self.app.data = {"keymaps": [keymap], "active_keymap_id": "km1", "triggers": []}
            self.app.config_root = root
            self.app.keymap_set_path = set_path
            save_keymap_file = _keymap_io(self.app)._save_keymap_file
            def save_keymap(_path, _keymap, runtime_data, _save_plan):
                saved = save_keymap_file(_path, _keymap, runtime_data, _save_plan)
                record_leave(
                    service,
                    runtime_data,
                    path=child_path,
                    kind=CHILD_SEQUENCE,
                    parent_paths=(set_path,),
                    config_root=root,
                )
                return saved

            plan = SavePlan(entries=(ChildSaveEntry(CHILD_KEYMAP, "km1", ACTION_SAVE_AS, new_path),))
            with patch.object(_keymap_io(self.app), "_collect_keymap_save_plan", return_value=plan), patch.object(
                _keymap_io(self.app), "_save_keymap_file",
                side_effect=save_keymap,
            ) as save_keymap_mock, patch.object(self.app.keymap_panel, "refresh_keymap_list_ui"), patch.object(
                self.app.layout, "refresh_keyboard_window",
            ), patch.object(self.app.dirty_tracker, "sync_dirty_state"), patch.object(
                tkinter.messagebox, "showinfo",
            ):
                self.assertTrue(_keymap_io(self.app)._perform_keymap_save(0, keymap, new_path))
            save_keymap_mock.assert_called_once()

            entries = self.app.data[service.INTERNAL_VACATED_PATHS]
            expected = {
                (service.resolve_config_path(old_path, root), CHILD_KEYMAP,
                 service.resolve_config_path(set_path, root)),
                (service.resolve_config_path(child_path, root), CHILD_SEQUENCE,
                 service.resolve_config_path(set_path, root)),
            }
            self.assertEqual(
                {(entry["path"], entry["kind"], entry["parent_path"]) for entry in entries},
                expected,
            )

    def test_trigger_set_and_keymap_save_failures_do_not_record_vacated_paths(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.app.config_service
            set_path = os.path.join(root, "old-set.json")
            map_path = os.path.join(root, "old-map.json")
            triggers = [{"key": "a", "actions": []}]
            keymap = {
                "id": "km1", "mappings": {}, "triggers": triggers,
                service.INTERNAL_TRIGGER_SET_SOURCE_PATH: set_path,
                service.INTERNAL_KEYMAP_SOURCE_PATH: map_path,
            }
            self.app.data = {"keymaps": [keymap], "active_keymap_id": "km1", "triggers": []}
            self.app.config_root = root
            self.app.keymap_set_path = os.path.join(root, "keymap-set.json")
            self.app.dirty_tracker.set_trigger_set_source_path(set_path)
            with patch.object(
                service, "save_trigger_set_file", side_effect=OSError("disk full"),
            ) as failed_save_trigger_set:
                with self.assertRaises(OSError):
                    _trigger_set_io(self.app)._save_trigger_set(os.path.join(root, "new-set.json"), SavePlan())
            failed_save_trigger_set.assert_called_once()
            self.assertNotIn(service.INTERNAL_VACATED_PATHS, self.app.data)

            with patch.object(_keymap_io(self.app), "_collect_keymap_save_plan", return_value=SavePlan()), patch.object(
                _keymap_io(self.app), "_save_keymap_file", side_effect=OSError("disk full"),
            ) as failed_save_keymap, patch.object(self.app, "_set_flash_message"), patch.object(
                tkinter.messagebox, "showerror",
            ):
                self.assertFalse(_keymap_io(self.app).save_keymap_to_path(
                    0, keymap, os.path.join(root, "new-map.json"),
                ))
            failed_save_keymap.assert_called_once()
            self.assertNotIn(service.INTERNAL_VACATED_PATHS, self.app.data)

    def test_trigger_set_save_does_not_restore_application_pruned_departure(self):
        with tempfile.TemporaryDirectory() as root:
            service = self.app.config_service
            root_path = os.path.join(root, "main.json")
            old_path = os.path.join(root, "a-set.json")
            new_path = os.path.join(root, "a-new.json")
            service.repository.save_json(root_path, {"keymaps": []})
            self.app.config_root = root
            self.app.keymap_set_path = root_path
            self.app.data = {
                "keymaps": [{"id": "km1", "mappings": {},
                             "triggers": [{"key": "a", "actions": []}],
                             service.INTERNAL_TRIGGER_SET_SOURCE_PATH: old_path}],
                "active_keymap_id": "km1", "triggers": [],
            }
            self.app.dirty_tracker.set_trigger_set_source_path(old_path)
            with patch.object(
                service, "save_trigger_set_file", wraps=service.save_trigger_set_file,
            ) as save_trigger_set, patch.object(
                self.app.dirty_tracker, "mark_keymap_dirty",
            ), patch.object(self.app.dirty_tracker, "set_dirty"), patch.object(
                self.app.dirty_tracker, "sync_dirty_state",
            ), patch.object(self.app.trigger_panel, "refresh_triggers"), patch.object(
                self.app.trigger_panel, "refresh_actions",
            ):
                self.assertTrue(_trigger_set_io(self.app)._save_trigger_set(new_path, SavePlan()))
            save_trigger_set.assert_called_once()
            self.assertTrue(os.path.isfile(new_path))
            self.assertEqual(self.app.data.get(service.INTERNAL_VACATED_PATHS, []), [])


if __name__ == "__main__":
    unittest.main()
