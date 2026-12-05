import os
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
from tkinter import filedialog

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE_AS,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    SavePlan,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation import config_paths
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import (
    choice_dialog,
    destination_kind_confirm,
)
from keyseq.presentation.controllers.config_io.child_save_dialog import ChildSaveDialog
from keyseq.presentation.controllers.config_io.child_save_rows import ChildSaveRow
from keyseq.presentation.controllers.config_io.io_dialogs import IoDialogs
from keyseq.presentation.controllers.config_io.keymap_file_io import KeymapFileIo
from keyseq.presentation.controllers.config_io.keymap_set_child_save_collection import (
    KeymapSetChildSaveCollector,
)
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo


class ChildSaveAsDestinationKindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = self.tmp.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        for name in ("keymap_sets", "keymaps", "trigger_sets", "sequences"):
            os.makedirs(os.path.join(self.user_root, name))
        self.other = os.path.join(self.base_dir, "other")
        os.makedirs(self.other)
        self.open_set_dir = os.path.join(self.base_dir, "open-set")
        os.makedirs(self.open_set_dir)
        self.open_set_path = os.path.join(self.open_set_dir, "set.json")
        self.service = ConfigService(JsonRepository())
        paths = ConfigPaths(
            base_dir=self.base_dir,
            config_root=self.config_root,
            user_root=self.user_root,
            config_service=self.service,
        )
        self.app = types.SimpleNamespace(
            paths=paths,
            keymap_set_path=self.open_set_path,
            config_root=self.config_root,
            user_root=self.user_root,
            base_dir=self.base_dir,
            data={},
            config_service=self.service,
            dirty_tracker=Mock(),
            hook=Mock(),
            _set_flash_message=Mock(),
        )
        self.dialog = ChildSaveDialog(self.app)
        self.app.child_save_dialog = self.dialog

    def tearDown(self):
        self.tmp.cleanup()

    def _row(self, kind=CHILD_SEQUENCE, target_path=None):
        return ChildSaveRow(
            kind=kind,
            key="row-1",
            display_name="Example",
            target_path=target_path or os.path.join(self.other, "example.json"),
            share_state="new",
            share_text="new",
            default_action=ACTION_SAVE_AS,
        )

    def test_ask_save_as_path_confirms_other_kind_and_skips_same_arbitrary_or_cancelled(self):
        folder_by_kind = {
            CHILD_KEYMAP: "keymaps",
            CHILD_TRIGGER_SET: "trigger_sets",
            CHILD_SEQUENCE: "sequences",
        }
        for kind, matching_folder in folder_by_kind.items():
            other_folder = next(folder for folder in folder_by_kind.values() if folder != matching_folder)
            other_path = os.path.join(self.user_root, other_folder, "example.json")
            row = self._row(kind)
            for answer, expected in (("cancel", ""), ("save", other_path)):
                with self.subTest(kind=kind, answer=answer), \
                        patch.object(filedialog, "asksaveasfilename", return_value=other_path) as picker, \
                        patch.object(choice_dialog, "ask_choice", return_value=answer) as ask:
                    self.assertEqual(self.dialog._ask_save_as_path(row), expected)
                    picker.assert_called_once()
                    ask.assert_called_once()

            same_kind_path = os.path.join(self.user_root, matching_folder, "same.json")
            arbitrary_path = os.path.join(self.other, "any.json")
            for path in (same_kind_path, arbitrary_path):
                with self.subTest(kind=kind, path=path), \
                        patch.object(filedialog, "asksaveasfilename", return_value=path) as picker, \
                        patch.object(choice_dialog, "ask_choice") as ask:
                    self.assertEqual(self.dialog._ask_save_as_path(row), path)
                    picker.assert_called_once()
                    ask.assert_not_called()

        with patch.object(filedialog, "asksaveasfilename", return_value="") as picker, \
                patch.object(choice_dialog, "ask_choice") as ask:
            self.assertEqual(self.dialog._ask_save_as_path(row), "")
            picker.assert_called_once()
            ask.assert_not_called()

    def test_base_keymap_set_path_falls_back_to_open_set_and_prefers_save_as_set(self):
        open_set_sequences = os.path.join(self.open_set_dir, "sequences")
        os.makedirs(open_set_sequences)
        chosen = os.path.join(open_set_sequences, "example.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen) as picker, \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.assertEqual(self.dialog._ask_save_as_path(self._row(CHILD_KEYMAP)), "")
        picker.assert_called_once()
        ask.assert_called_once()

        save_as_set_dir = os.path.join(self.base_dir, "save-as-set")
        save_as_sequences = os.path.join(save_as_set_dir, "sequences")
        os.makedirs(save_as_sequences)
        self.dialog.base_keymap_set_path = os.path.join(save_as_set_dir, "set.json")
        chosen = os.path.join(save_as_sequences, "example.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen) as picker, \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.assertEqual(self.dialog._ask_save_as_path(self._row(CHILD_KEYMAP)), "")
        picker.assert_called_once()
        ask.assert_called_once()

        chosen = os.path.join(open_set_sequences, "example.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen) as picker, \
                patch.object(choice_dialog, "ask_choice") as ask:
            self.assertEqual(self.dialog._ask_save_as_path(self._row(CHILD_KEYMAP)), chosen)
        picker.assert_called_once()
        ask.assert_not_called()

    def test_resolve_action_targets_returns_none_when_save_as_confirmation_is_cancelled(self):
        chosen = os.path.join(self.user_root, "keymaps", "example.json")
        row = self._row(CHILD_SEQUENCE)
        choice_vars = {(row.kind, row.key): types.SimpleNamespace(get=lambda: ACTION_SAVE_AS)}
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen) as picker, \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.assertIsNone(self.dialog._resolve_action_targets([row], choice_vars))
        picker.assert_called_once()
        ask.assert_called_once()

    def test_collector_cancelled_save_as_returns_cancel_tuple_without_writing(self):
        collector = KeymapSetChildSaveCollector(self.app)
        row = self._row(CHILD_SEQUENCE)
        chosen = os.path.join(self.user_root, "keymaps", "example.json")
        choice_vars = {(row.kind, row.key): types.SimpleNamespace(get=lambda: ACTION_SAVE_AS)}

        def resolve_rows(rows):
            return self.dialog._resolve_action_targets(rows, choice_vars)

        with patch.object(collector, "_collect_rows_and_targets", return_value=({}, [row])), \
                patch.object(self.dialog, "ask_child_save_actions", side_effect=resolve_rows) as ask_rows, \
                patch.object(filedialog, "asksaveasfilename", return_value=chosen) as picker, \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask_kind, \
                patch.object(self.service, "save_runtime_data") as write:
            result = collector._collect_child_save_plan(
                os.path.join(self.base_dir, "target-set.json"), self.base_dir
            )
        self.assertEqual(result, (None, "", False))
        self.assertEqual(self.dialog.base_keymap_set_path, "")
        ask_rows.assert_called_once_with([row])
        picker.assert_called_once()
        ask_kind.assert_called_once()
        write.assert_not_called()

    def test_collector_sets_base_path_during_collection_and_restores_after_success_or_exception(self):
        collector = KeymapSetChildSaveCollector(self.app)
        save_path = os.path.join(self.base_dir, "new-set", "set.json")
        observed = []

        def collect(*_args, **_kwargs):
            observed.append(self.dialog.base_keymap_set_path)
            return {}, []

        with patch.object(collector, "_collect_rows_and_targets", side_effect=collect), \
                patch.object(collector, "_build_plan", return_value=SavePlan()), \
                patch.object(collector, "_relocation_targets_changed", return_value=False), \
                patch.object(collector, "_blocked_parents", return_value={}):
            result = collector._collect_child_save_plan(save_path, self.base_dir)
        self.assertIsInstance(result[0], SavePlan)
        self.assertEqual(observed, [save_path])
        self.assertEqual(self.dialog.base_keymap_set_path, "")

        def fail(*_args, **_kwargs):
            observed.append(self.dialog.base_keymap_set_path)
            raise RuntimeError("collection failed")

        with patch.object(collector, "_collect_rows_and_targets", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "collection failed"):
                collector._collect_child_save_plan(save_path, self.base_dir)
        self.assertEqual(observed[-1], save_path)
        self.assertEqual(self.dialog.base_keymap_set_path, "")

    def test_non_picker_saves_do_not_confirm_destination_kind(self):
        keymap_set = KeymapSetIo(self.app)
        self.app.keymap_set_path = os.path.join(self.open_set_dir, "set.json")
        with patch.object(keymap_set, "save_keymap_set_to", return_value=True) as save_set, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertTrue(keymap_set.save_keymap_set())
        save_set.assert_called_once()
        confirm.assert_not_called()

        keymap = {"id": "keymap-1", "label": "Example"}
        keymap[self.service.INTERNAL_KEYMAP_SOURCE_PATH] = os.path.join(self.other, "original.json")
        self.app.data = {"keymaps": [keymap]}
        self.app.keymap_panel = types.SimpleNamespace(selected_keymap_list_index=lambda: 0)
        self.app.keymap_service = types.SimpleNamespace(get_keymaps=lambda _data: [keymap])
        with patch.object(KeymapFileIo, "save_keymap_to_path", return_value=True) as save_keymap, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertTrue(KeymapFileIo(self.app).save_selected_keymap())
        save_keymap.assert_called_once()
        confirm.assert_not_called()

        self.app.io_dialogs = IoDialogs(self.app)
        proposed = os.path.join(self.user_root, "keymaps", "new.json")
        with patch.object(self.app.io_dialogs, "choose_save_path_with_collision", wraps=self.app.io_dialogs.choose_save_path_with_collision) as choose, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertEqual(
                self.app.io_dialogs.choose_save_path_with_collision(
                    title="Save", suggested_path=proposed, kind=config_paths.FOLDER_KIND_KEYMAP
                ),
                proposed,
            )
        choose.assert_called_once()
        confirm.assert_not_called()
