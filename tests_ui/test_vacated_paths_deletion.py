"""Deletion flows record vacated paths without constructing a Tk window."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.application.config_service.vacated_paths import vacated_entries
from keyseq.application.keymap_service import KeymapService
from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.controllers.keymap_panel.keymap_panel_controller import KeymapPanelController
from keyseq.presentation.controllers.trigger_panel.trigger_list_edit import TriggerListEditFlow
from keyseq.presentation.controllers.trigger_panel.trigger_row_edit import TriggerRowEditFlow


class VacatedPathsDeletionTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.service = ConfigService(JsonRepository())
        self.app = SimpleNamespace(
            config_service=self.service, config_root=directory.name,
            keymap_set_path="set.json", keymap_service=KeymapService(),
            sequence_runner=Mock(), state=Mock(), dirty_tracker=Mock(),
            hook=SimpleNamespace(hook_active=False), _indices={},
            _active_trigger_set_id=Mock(return_value="km1"),
        )
        self.app.sequence_runner.has_active_execution.return_value = False
        self.app.sequence_runner.discard_paused.return_value = ()
        self.app.state.loop_frames_for.return_value = {}
        self.app.dirty_tracker.trigger_set_source_path = "triggers.json"

    def _runtime(self, shared=False):
        rows = [{"key": f"f{index}", self.service.INTERNAL_SEQUENCE_SOURCE_PATH: f"s{index}.json"}
                for index in range(1, 4)]
        first = {"id": "km1", "triggers": rows,
                 self.service.INTERNAL_KEYMAP_SOURCE_PATH: "map1.json",
                 self.service.INTERNAL_TRIGGER_SET_SOURCE_PATH: "triggers.json"}
        second = {"id": "km2", "triggers": rows if shared else [],
                  self.service.INTERNAL_KEYMAP_SOURCE_PATH: "map2.json"}
        self.app.data = {"keymaps": [first, second], "active_keymap_id": "km1"}
        return first, rows

    def _triples(self):
        return {(os.path.basename(item.path), item.kind, os.path.basename(item.parent_path))
                for item in vacated_entries(self.service, self.app.data)}

    def _panel(self, bounds):
        panel = SimpleNamespace(
            _app=self.app, selected_trigger_index=Mock(return_value=0),
            refresh_triggers=Mock(), refresh_actions=Mock(),
        )
        panel._trigger_edit = TriggerListEditFlow(panel)
        panel._trigger_edit.selection_bounds = Mock(return_value=bounds)
        return panel

    def test_keymap_deletion_records_parent_link_even_when_set_is_shared(self):
        for shared in (False, True):
            with self.subTest(shared=shared):
                first, _ = self._runtime(shared)
                panel = KeymapPanelController.__new__(KeymapPanelController)
                panel._app = self.app
                deleted, _, _ = panel._delete_keymap_confirmed(first)
                self.assertTrue(deleted)
                self.assertEqual([item["id"] for item in self.app.data["keymaps"]], ["km2"])
                triples = self._triples()
                self.assertIn(("map1.json", CHILD_KEYMAP, "set.json"), triples)
                self.assertIn(("triggers.json", CHILD_TRIGGER_SET, "map1.json"), triples)
                self.assertIn(("triggers.json", CHILD_TRIGGER_SET, "set.json"), triples)
                sequence_entries = {entry for entry in triples if entry[1] == CHILD_SEQUENCE}
                expected = set() if shared else {
                    (f"s{index}.json", CHILD_SEQUENCE, "triggers.json") for index in range(1, 4)
                }
                self.assertEqual(sequence_entries, expected)

    def test_single_and_range_trigger_deletion_record_removed_sequence_paths(self):
        for bounds, removed in (((0, 0), {"s1.json"}), ((0, 1), {"s1.json", "s2.json"})):
            with self.subTest(bounds=bounds):
                keymap, rows = self._runtime()
                panel = self._panel(bounds)
                with patch(
                    "keyseq.presentation.message_box.askyesno", return_value=True,
                ) as confirm:
                    TriggerRowEditFlow(panel).delete_trigger()
                confirm.assert_called_once()
                self.assertIs(keymap["triggers"], rows)
                self.assertEqual(len(rows), 3 - len(removed))
                self.assertEqual(self._triples(), {
                    (path, CHILD_SEQUENCE, "triggers.json") for path in removed
                })

    def test_deleting_one_row_keeps_shared_sequence_source_out_of_records(self):
        _, rows = self._runtime()
        rows[1][self.service.INTERNAL_SEQUENCE_SOURCE_PATH] = "s1.json"
        panel = self._panel((0, 0))
        with patch("keyseq.presentation.message_box.askyesno", return_value=True) as confirm:
            TriggerRowEditFlow(panel).delete_trigger()
        confirm.assert_called_once()
        self.assertEqual(len(rows), 2)
        panel.refresh_triggers.assert_called_once()
        self.assertEqual(vacated_entries(self.service, self.app.data), ())


if __name__ == "__main__":
    unittest.main()
