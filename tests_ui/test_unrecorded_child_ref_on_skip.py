import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_TRIGGER_SET, SavePlan
from keyseq.presentation.controllers.config_io.keymap_file_io import KeymapFileIo
from keyseq.presentation.controllers.config_io.sequence_file_io import SequenceFileIo
from keyseq.presentation.controllers.config_io.trigger_set_file_io import TriggerSetFileIo
from keyseq.shared.i18n import fix_language


fix_language("ja")


class UnrecordedParentCallerTest(unittest.TestCase):
    def setUp(self):
        self.config = ConfigService(Mock())
        self.root = "/config"

    def test_sequence_save_remembers_only_when_source_path_changes(self):
        for previous, saved, expected in (
            ("/config/old.json", "/config/new.json", True),
            ("/config/old.json", "/config/old.json", False),
        ):
            with self.subTest(previous=previous, saved=saved):
                trigger = {"key": "f1", self.config.INTERNAL_SEQUENCE_SOURCE_PATH: previous}
                app = SimpleNamespace(
                    config_service=self.config, config_root=self.root, keymap_set_path="",
                    data={"active_keymap_id": "map-a"},
                    dirty_tracker=Mock(), trigger_panel=Mock(), keymap_set_io=Mock(),
                    _set_flash_message=Mock(),
                )
                app.config_service.save_sequence_file = Mock(return_value={
                    self.config.INTERNAL_SEQUENCE_SOURCE_PATH: saved,
                })
                with patch("keyseq.presentation.controllers.config_io.sequence_file_io.messagebox.showinfo"), \
                        patch("keyseq.presentation.controllers.config_io.sequence_file_io.messagebox.showerror") as showerror:
                    self.assertTrue(SequenceFileIo(app).save_sequence_to_path(trigger, saved))
                app.config_service.save_sequence_file.assert_called_once()
                showerror.assert_not_called()
                if expected:
                    app.keymap_set_io.remember_unrecorded_parent.assert_called_once_with(
                        CHILD_TRIGGER_SET, "map-a"
                    )
                else:
                    app.keymap_set_io.remember_unrecorded_parent.assert_not_called()

    def test_sequence_load_uses_loaded_path_and_empty_previous_path_is_changed(self):
        for previous, loaded, expected in (
            ("", "/config/new.json", True),
            ("/config/same.json", "/config/same.json", False),
            ("/config/old.json", None, True),
        ):
            with self.subTest(previous=previous, loaded=loaded):
                trigger = {"key": "f1", "actions": [], self.config.INTERNAL_SEQUENCE_SOURCE_PATH: previous}
                data = {"active_keymap_id": "map-a", "keymaps": [{"id": "map-a", "triggers": [trigger]}]}
                app = SimpleNamespace(
                    config_service=self.config, config_root=self.root, keymap_set_path="", data=data,
                    dirty_tracker=Mock(), trigger_panel=Mock(), keymap_set_io=Mock(),
                    _set_flash_message=Mock(), paths=Mock(),
                )
                app.trigger_panel.selected_trigger.return_value = trigger
                loaded_sequence = {"actions": []}
                if loaded is not None:
                    loaded_sequence[self.config.INTERNAL_SEQUENCE_SOURCE_PATH] = loaded
                app.config_service.load_sequence_file = Mock(return_value=loaded_sequence)
                app.config_service.record_vacated_rows_leaving = Mock()
                with patch(
                    "keyseq.presentation.controllers.config_io.sequence_file_io.file_dialog.askopenfilename",
                    return_value="/config/chosen.json",
                ), patch("keyseq.presentation.controllers.config_io.sequence_file_io.messagebox.showinfo"), \
                        patch("keyseq.presentation.controllers.config_io.sequence_file_io.messagebox.showerror") as showerror:
                    SequenceFileIo(app).load_sequence_file()
                app.config_service.load_sequence_file.assert_called_once()
                showerror.assert_not_called()
                if expected:
                    app.keymap_set_io.remember_unrecorded_parent.assert_called_once_with(
                        CHILD_TRIGGER_SET, "map-a"
                    )
                else:
                    app.keymap_set_io.remember_unrecorded_parent.assert_not_called()

    def test_keymap_save_remembers_dirty_shared_peers_only_after_path_change(self):
        source_key = self.config.INTERNAL_TRIGGER_SET_SOURCE_PATH
        shared_triggers = []
        owner = {"id": "a", source_key: "/config/old-set.json", "triggers": shared_triggers,
                 self.config.INTERNAL_KEYMAP_SOURCE_PATH: "/config/a.json"}
        peer = {"id": "b", source_key: "/config/new-set.json",
                self.config.INTERNAL_KEYMAP_DIRTY: True, "triggers": shared_triggers}
        data = {"keymaps": [owner, peer]}
        app = SimpleNamespace(
            data=data, config_service=self.config, config_root=self.root,
            keymap_service=Mock(), keymap_set_io=Mock(),
            keymap_panel=Mock(), layout=Mock(), dirty_tracker=Mock(),
        )
        app.keymap_service.find_keymap.side_effect = lambda _data, key: next(
            (item for item in data["keymaps"] if item["id"] == key), None
        )
        app.config_service.merge_vacated_paths = Mock()
        io = KeymapFileIo(app)
        with patch.object(io, "_scope_for_keymap", return_value=data), \
                patch.object(io, "_collect_keymap_save_plan", return_value=object()), \
                patch.object(io, "_save_keymap_file", side_effect=lambda *args: owner.update({source_key: "/config/new-set.json"}) or {}), \
                patch.object(io, "_sync_saved_keymap"), patch.object(io, "_show_save_success"):
            self.assertTrue(io._perform_keymap_save(0, owner, "/config/new-a.json"))
        app.keymap_set_io.remember_unrecorded_parent.assert_called_once_with(CHILD_KEYMAP, "b")
        app.keymap_set_io.prune_unresolved_parents.assert_called_once_with()

    def test_trigger_set_save_same_path_prunes_without_remembering(self):
        data = {"active_keymap_id": "a", "keymaps": [{"id": "a", "triggers": []}]}
        app = SimpleNamespace(
            data=data, config_service=self.config, config_root=self.root, keymap_set_path="",
            dirty_tracker=SimpleNamespace(trigger_set_source_path="/config/same.json",
                                          mark_keymap_dirty=Mock(), set_dirty=Mock(), sync_dirty_state=Mock()),
            keymap_set_io=Mock(), trigger_panel=Mock(), _set_flash_message=Mock(),
        )
        app.config_service.save_trigger_set_file = Mock(return_value=([], {}))
        io = TriggerSetFileIo(app)
        with patch.object(io, "_apply_saved_trigger_set"), patch.object(io, "_show_save_success"):
            self.assertFalse(io._save_trigger_set("/config/same.json", SavePlan()))
        app.config_service.save_trigger_set_file.assert_called_once()
        app.keymap_set_io.remember_unrecorded_parent.assert_not_called()
        app.keymap_set_io.prune_unresolved_parents.assert_called_once_with()

    def test_trigger_set_load_same_path_does_not_remember(self):
        triggers = [{"key": "f1", "actions": []}]
        keymap = {"id": "a", self.config.INTERNAL_TRIGGER_SET_SOURCE_PATH: "same.json",
                  "triggers": triggers}
        data = {"active_keymap_id": "a", "keymaps": [keymap]}
        app = SimpleNamespace(
            data=data, config_service=self.config, config_root=self.root, keymap_set_path="",
            keymap_service=Mock(), dirty_tracker=Mock(), keymap_set_io=Mock(),
        )
        app.keymap_service.find_keymap.return_value = keymap
        app.config_service.record_vacated_trigger_set_replacement = Mock()
        io = TriggerSetFileIo(app)
        with patch.object(io, "_existing_trigger_set", return_value=(triggers, keymap)), \
                patch.object(io, "_load_or_reuse_trigger_set", return_value=triggers), \
                patch.object(io, "_apply_loaded_trigger_refs"), \
                patch.object(io, "_sync_loaded_trigger_set_state"), \
                patch.object(io, "_refresh_after_load"):
            io._apply_loaded_trigger_set("/config/same.json")
        app.config_service.record_vacated_trigger_set_replacement.assert_called_once()
        app.keymap_set_io.remember_unrecorded_parent.assert_not_called()

    def test_trigger_set_load_different_path_remembers_active_keymap(self):
        triggers = [{"key": "f1", "actions": []}]
        keymap = {"id": "a", self.config.INTERNAL_TRIGGER_SET_SOURCE_PATH: "old.json",
                  "triggers": triggers}
        data = {"active_keymap_id": "a", "keymaps": [keymap]}
        app = SimpleNamespace(
            data=data, config_service=self.config, config_root=self.root, keymap_set_path="",
            keymap_service=Mock(), dirty_tracker=Mock(), keymap_set_io=Mock(),
        )
        app.keymap_service.find_keymap.return_value = keymap
        app.config_service.record_vacated_trigger_set_replacement = Mock()
        app.config_service.read_parent_refs = Mock(return_value=None)
        io = TriggerSetFileIo(app)
        with patch.object(io, "_existing_trigger_set", return_value=None), \
                patch.object(io, "_load_or_reuse_trigger_set", return_value=triggers) as load, \
                patch.object(io, "_apply_loaded_trigger_refs"), \
                patch.object(io, "_sync_loaded_trigger_set_state"), \
                patch.object(io, "_refresh_after_load"):
            io._apply_loaded_trigger_set("/config/new.json")
        load.assert_called_once_with("/config/new.json", None)
        app.keymap_set_io.remember_unrecorded_parent.assert_called_once_with(CHILD_KEYMAP, "a")

    def test_keymap_save_unchanged_shared_source_prunes_without_remembering(self):
        source_key = self.config.INTERNAL_TRIGGER_SET_SOURCE_PATH
        shared_triggers = []
        owner = {"id": "a", source_key: "/config/same-set.json", "triggers": shared_triggers,
                 self.config.INTERNAL_KEYMAP_SOURCE_PATH: "/config/a.json"}
        peer = {"id": "b", source_key: "/config/same-set.json",
                self.config.INTERNAL_KEYMAP_DIRTY: True, "triggers": shared_triggers}
        data = {"keymaps": [owner, peer]}
        app = SimpleNamespace(
            data=data, config_service=self.config, config_root=self.root,
            keymap_service=Mock(), keymap_set_io=Mock(),
            keymap_panel=Mock(), layout=Mock(), dirty_tracker=Mock(),
        )
        app.keymap_service.find_keymap.side_effect = lambda _data, key: next(
            (item for item in data["keymaps"] if item["id"] == key), None
        )
        app.config_service.merge_vacated_paths = Mock()
        io = KeymapFileIo(app)
        with patch.object(io, "_scope_for_keymap", return_value=data), \
                patch.object(io, "_collect_keymap_save_plan", return_value=object()), \
                patch.object(io, "_save_keymap_file", return_value={}) as save, \
                patch.object(io, "_sync_saved_keymap"), patch.object(io, "_show_save_success"):
            self.assertTrue(io._perform_keymap_save(0, owner, "/config/a.json"))
        save.assert_called_once()
        app.keymap_set_io.remember_unrecorded_parent.assert_not_called()
        app.keymap_set_io.prune_unresolved_parents.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
