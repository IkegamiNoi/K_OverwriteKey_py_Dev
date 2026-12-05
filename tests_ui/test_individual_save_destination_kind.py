import os
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation import config_paths
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import choice_dialog, destination_kind_confirm
from keyseq.presentation.controllers.config_io.io_dialogs import IoDialogs
from keyseq.presentation.controllers.config_io.keymap_file_io import KeymapFileIo
from keyseq.presentation.controllers.config_io.sequence_file_io import SequenceFileIo
from keyseq.presentation.controllers.config_io.trigger_set_file_io import TriggerSetFileIo
from tkinter import filedialog


class IndividualSaveDestinationKindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = self.tmp.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        for name in ("keymaps", "trigger_sets", "sequences"):
            os.makedirs(os.path.join(self.user_root, name))
        self.other = os.path.join(self.base_dir, "other")
        os.makedirs(self.other)
        self.keymap_set_dir = os.path.join(self.base_dir, "open-set")
        os.makedirs(os.path.join(self.keymap_set_dir, "sequences"))
        service = ConfigService(JsonRepository())
        paths = ConfigPaths(
            base_dir=self.base_dir,
            config_root=self.config_root,
            user_root=self.user_root,
            config_service=service,
        )
        self.keymap = {"id": "keymap", "label": "keymap"}
        self.sequence = {"key": "trigger", "label": "sequence"}
        self.app = types.SimpleNamespace(
            paths=paths,
            keymap_set_path=os.path.join(self.keymap_set_dir, "set.json"),
            config_root=self.config_root,
            user_root=self.user_root,
            base_dir=self.base_dir,
            data={},
            config_service=service,
            dirty_tracker=types.SimpleNamespace(trigger_set_source_path=""),
            keymap_panel=types.SimpleNamespace(selected_keymap_list_index=lambda: 0),
            keymap_service=types.SimpleNamespace(get_keymaps=lambda data: [self.keymap]),
            trigger_panel=types.SimpleNamespace(selected_trigger=lambda: self.sequence),
            _set_flash_message=Mock(),
        )
        self.app.io_dialogs = IoDialogs(self.app)
        self.keymap_io = KeymapFileIo(self.app)
        self.trigger_io = TriggerSetFileIo(self.app)
        self.sequence_io = SequenceFileIo(self.app)

    def tearDown(self):
        self.tmp.cleanup()

    def _case(self, io, method_name, save_name, kind, other_folder, *, links_label=False):
        path = os.path.join(self.user_root, other_folder, "x.json")
        method = getattr(io, method_name)
        link_patch = patch.object(self.app.io_dialogs, "ask_link_label_to_filename", return_value=False)
        with link_patch as ask_link, \
                patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask, \
                patch.object(io, save_name) as save:
            self.assertFalse(method())
        ask.assert_called_once()
        save.assert_not_called()
        if links_label:
            ask_link.assert_not_called()

        with patch.object(self.app.io_dialogs, "ask_link_label_to_filename", return_value=False), \
                patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="save") as ask, \
                patch.object(io, save_name, return_value=True) as save:
            self.assertTrue(method())
        ask.assert_called_once()
        save.assert_called_once()

        folder_name = {
            config_paths.FOLDER_KIND_KEYMAP: "keymaps",
            config_paths.FOLDER_KIND_TRIGGER_SET: "trigger_sets",
            config_paths.FOLDER_KIND_SEQUENCE: "sequences",
        }[kind]
        for folder in (os.path.join(self.user_root, folder_name), self.other):
            candidate = os.path.join(folder, "same-or-any.json")
            with self.subTest(candidate=candidate), \
                    patch.object(self.app.io_dialogs, "ask_link_label_to_filename", return_value=False), \
                    patch.object(filedialog, "asksaveasfilename", return_value=candidate), \
                    patch.object(choice_dialog, "ask_choice") as ask, \
                    patch.object(io, save_name, return_value=True) as save:
                self.assertTrue(method())
                ask.assert_not_called()
                save.assert_called_once()

    def test_e4_keymap_save_as_destination_kind(self):
        self._case(
            self.keymap_io, "save_selected_keymap_as", "save_keymap_to_path",
            config_paths.FOLDER_KIND_KEYMAP, "sequences", links_label=True,
        )

    def test_e5_trigger_set_save_as_destination_kind(self):
        self._case(
            self.trigger_io, "save_trigger_set_file_as", "save_trigger_set_to_path",
            config_paths.FOLDER_KIND_TRIGGER_SET, "keymaps",
        )

    def test_e6_sequence_save_as_destination_kind(self):
        self._case(
            self.sequence_io, "save_selected_sequence_as", "save_sequence_to_path",
            config_paths.FOLDER_KIND_SEQUENCE, "keymaps", links_label=True,
        )

    def test_e4_open_keymap_set_nearby_folder_is_another_kind(self):
        path = os.path.join(self.keymap_set_dir, "sequences", "x.json")
        with patch.object(self.app.io_dialogs, "ask_link_label_to_filename", return_value=False), \
                patch.object(filedialog, "asksaveasfilename", return_value=path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask, \
                patch.object(self.keymap_io, "save_keymap_to_path") as save:
            self.assertFalse(self.keymap_io.save_selected_keymap_as())
        ask.assert_called_once()
        save.assert_not_called()

    def test_e7_save_as_confirms_after_collision_choice(self):
        suggested = os.path.join(self.other, "existing.json")
        open(suggested, "w").close()
        chosen = os.path.join(self.user_root, "sequences", "chosen.json")
        with patch.object(choice_dialog, "ask_choice", side_effect=["save_as", "cancel"]) as ask, \
                patch.object(filedialog, "asksaveasfilename", return_value=chosen) as save_as:
            calls = Mock()
            calls.attach_mock(ask, "choice")
            calls.attach_mock(save_as, "file")
            result = self.app.io_dialogs.choose_save_path_with_collision(
                title="Save", suggested_path=suggested, kind=config_paths.FOLDER_KIND_KEYMAP
            )
        self.assertEqual(result, "")
        self.assertEqual(ask.call_count, 2)
        self.assertEqual(save_as.call_count, 1)
        self.assertEqual([call[0] for call in calls.mock_calls], ["choice", "file", "choice"])
        self.assertEqual([key for key, _ in ask.call_args_list[0].kwargs["choices"]], ["overwrite", "save_as", "cancel"])
        self.assertEqual([key for key, _ in ask.call_args_list[1].kwargs["choices"]], ["save", "cancel"])

    def test_e7_overwrite_cancelled_file_picker_and_noncollision_skip_confirmation(self):
        suggested = os.path.join(self.other, "existing.json")
        open(suggested, "w").close()
        with patch.object(choice_dialog, "ask_choice", return_value="overwrite") as ask, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertEqual(self.app.io_dialogs.choose_save_path_with_collision(
                title="Save", suggested_path=suggested, kind=config_paths.FOLDER_KIND_KEYMAP
            ), suggested)
        ask.assert_called_once()
        confirm.assert_not_called()

        with patch.object(choice_dialog, "ask_choice", return_value="save_as") as ask, \
                patch.object(filedialog, "asksaveasfilename", return_value="") as save_as, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertEqual(self.app.io_dialogs.choose_save_path_with_collision(
                title="Save", suggested_path=suggested, kind=config_paths.FOLDER_KIND_KEYMAP
            ), "")
        self.assertEqual(ask.call_count, 1)
        save_as.assert_called_once()
        confirm.assert_not_called()

        fresh = os.path.join(self.other, "fresh.json")
        with patch.object(choice_dialog, "ask_choice") as ask, \
                patch.object(os.path, "exists", return_value=False) as exists, \
                patch.object(destination_kind_confirm, "confirm_save_destination") as confirm:
            self.assertEqual(self.app.io_dialogs.choose_save_path_with_collision(
                title="Save", suggested_path=fresh, kind=config_paths.FOLDER_KIND_KEYMAP
            ), fresh)
        ask.assert_not_called()
        exists.assert_called_once_with(fresh)
        confirm.assert_not_called()

    def test_e7_callers_pass_the_matching_kind(self):
        cases = (
            (self.keymap_io, "save_selected_keymap", config_paths.FOLDER_KIND_KEYMAP),
            (self.trigger_io, "save_trigger_set_file", config_paths.FOLDER_KIND_TRIGGER_SET),
            (self.sequence_io, "save_selected_sequence", config_paths.FOLDER_KIND_SEQUENCE),
        )
        for io, method_name, kind in cases:
            with self.subTest(kind=kind), \
                    patch.object(self.app.paths, "suggest_json_path", return_value=os.path.join(self.other, "x.json")), \
                    patch.object(self.app.io_dialogs, "choose_save_path_with_collision", return_value="") as choose:
                self.assertFalse(getattr(io, method_name)())
                choose.assert_called_once()
                self.assertEqual(choose.call_args.kwargs.get("kind"), kind)
