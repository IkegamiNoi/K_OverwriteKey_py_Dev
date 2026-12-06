"""Only sequence rows reach the individual trigger-set overwrite dialog."""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    ChildSaveEntry, SavePlan, compose_sequence_key, sequence_row_token,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.controllers.config_io.child_save_rows import ChildSaveRow, SHARE_UNKNOWN
from keyseq.presentation.controllers.config_io.individual_save_recheck import (
    confirm_recalculated_overwrites,
)
from keyseq.presentation.controllers.config_io.trigger_set_file_io import TriggerSetFileIo
from keyseq.shared.i18n import fix_language


class TriggerSetRecheckKeymapRowsTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = temporary.name
        self.service = ConfigService(JsonRepository())
        self.app = SimpleNamespace(
            data={}, config_root=self.root,
            keymap_set_path=os.path.join(self.root, "user", "keymap_sets", "main.json"),
            config_service=self.service,
            child_save_dialog=SimpleNamespace(confirm_recalculated_overwrite=Mock(return_value={})),
        )
        self.io = TriggerSetFileIo(self.app)

    def row(self, kind, key):
        return ChildSaveRow(
            kind=kind, key=key, display_name=key,
            target_path=os.path.join(self.root, "existing.json"),
            share_state=SHARE_UNKNOWN, share_text="unknown", default_action=ACTION_SAVE,
        )

    def test_mixed_rows_pass_only_sequence_rows_and_restore_composite_choices(self):
        key = compose_sequence_key("map1", "f1", 2)
        sequence = self.row(CHILD_SEQUENCE, key)
        dialog = self.app.child_save_dialog.confirm_recalculated_overwrite
        dialog.return_value = {(CHILD_SEQUENCE, sequence_row_token("f1", 2)): (ACTION_SAVE, "")}
        result = self.io._confirm_sequence_overwrites("map1", [
            self.row(CHILD_KEYMAP, "map1"), sequence,
        ])
        dialog.assert_called_once()
        rows = dialog.call_args.args[0]
        self.assertEqual([(row.kind, row.key, row.target_path) for row in rows], [
            (CHILD_SEQUENCE, sequence_row_token("f1", 2), sequence.target_path),
        ])
        self.assertEqual(result, {(CHILD_SEQUENCE, key): (ACTION_SAVE, "")})

    def test_keymap_only_recheck_does_not_show_dialog(self):
        with patch.object(self.io, "_confirm_sequence_overwrites",
                          wraps=self.io._confirm_sequence_overwrites) as confirm:
            self.assertEqual(confirm("map1", [self.row(CHILD_KEYMAP, "map1")]), {})
        confirm.assert_called_once()
        self.app.child_save_dialog.confirm_recalculated_overwrite.assert_not_called()

    def test_sequence_dialog_cancellation_is_preserved(self):
        dialog = self.app.child_save_dialog.confirm_recalculated_overwrite
        dialog.return_value = None
        self.assertIsNone(self.io._confirm_sequence_overwrites("map1", [
            self.row(CHILD_KEYMAP, "map1"),
            self.row(CHILD_SEQUENCE, compose_sequence_key("map1", "f1")),
        ]))
        dialog.assert_called_once()

    def test_unlisted_keymap_shift_is_ignored_but_unlisted_sequence_is_confirmed(self):
        for include_sequence in (False, True):
            with self.subTest(include_sequence=include_sequence):
                self._assert_unlisted_recheck(include_sequence)

    def _assert_unlisted_recheck(self, include_sequence):
        owner = {"id": "map1", "label": "Owner", "mappings": {}, "triggers": [
            {"key": "f1", "label": "New", "actions": []},
            {"key": "f2", "label": "Alias", "actions": []},
        ]}
        data = {"keymaps": [owner], "active_keymap_id": "map1"}
        self.app.data = data
        # The trigger-set explicit destination displaces the implicit keymap.
        trigger_path = os.path.join(self.root, "user", "keymaps", "Owner.json")
        sequence_path = os.path.join(self.root, "user", "keymaps", "sequences", "New.json")
        plan = SavePlan((
            ChildSaveEntry(CHILD_KEYMAP, "map1", ACTION_SAVE),
            ChildSaveEntry(CHILD_TRIGGER_SET, "map1", ACTION_SAVE_AS, trigger_path),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("map1", "f1"), ACTION_SAVE),
            ChildSaveEntry(CHILD_SEQUENCE, compose_sequence_key("map1", "f2"), ACTION_SAVE_AS,
                           sequence_path if include_sequence else sequence_path + ".alias.json"),
        ))
        targets = self.service.resolve_child_save_targets(
            data, config_root=self.root, keymap_set_path=self.app.keymap_set_path,
            save_plan=plan, reservation_runtime=data,
        )
        keymap_target = targets[(CHILD_KEYMAP, "map1")]
        self.assertEqual(os.path.basename(keymap_target), "Owner_2.json")
        self.service.repository.save_json(keymap_target, {"external": "keymap"})
        sequence_target = targets[(CHILD_SEQUENCE, compose_sequence_key("map1", "f1"))]
        if include_sequence:
            self.assertEqual(os.path.basename(sequence_target), "New_2.json")
            self.service.repository.save_json(sequence_target, {"external": "sequence"})
        dialog = self.app.child_save_dialog.confirm_recalculated_overwrite
        dialog.reset_mock()
        dialog.return_value = {}
        with patch.object(self.service, "resolve_child_save_targets",
                          wraps=self.service.resolve_child_save_targets) as resolve, patch.object(
            self.io, "_confirm_sequence_overwrites", wraps=self.io._confirm_sequence_overwrites,
        ) as confirm:
            result = confirm_recalculated_overwrites(
                self.app, data, [], {}, lambda choices: plan,
                lambda rows: self.io._confirm_sequence_overwrites("map1", rows),
            )
        self.assertEqual(result, plan)
        self.assertGreater(resolve.call_count, 0)
        self.assertGreater(confirm.call_count, 0)
        self.assertIn(CHILD_KEYMAP, [row.kind for row in confirm.call_args_list[0].args[1]])
        if include_sequence:
            dialog.assert_called_once()
            self.assertEqual([(row.kind, row.key, row.target_path)
                              for row in dialog.call_args.args[0]],
                             [(CHILD_SEQUENCE, "f1", sequence_target)])
        else:
            dialog.assert_not_called()

    def test_keymap_only_recheck_rebuild_ignores_keymap_row(self):
        from keyseq.presentation.controllers.config_io import trigger_set_file_io
        from keyseq.presentation.controllers.config_io import individual_save_recheck

        owner = {"id": "map1", "label": "Owner", "mappings": {}, "triggers": [
            {"key": "f1", "label": "New", "actions": []},
        ]}
        data = {"keymaps": [owner], "active_keymap_id": "map1"}
        self.app.data = data
        sequence_key = compose_sequence_key("map1", "f1")
        keymap_path = os.path.join(self.root, "user", "keymaps", "Owner_2.json")
        sequence_path = os.path.join(self.root, "user", "keymaps", "sequences", "New.json")
        self.service.repository.save_json(keymap_path, {"external": "keymap"})
        targets = {
            (CHILD_KEYMAP, "map1"): keymap_path,
            (CHILD_TRIGGER_SET, "map1"): os.path.join(self.root, "sets", "Owner.json"),
            (CHILD_SEQUENCE, sequence_key): sequence_path,
        }
        # The keymap's original file is missing, so the plan saves it; its target already exists.
        missing_sources = {(CHILD_KEYMAP, "map1"): os.path.join(self.root, "user", "keymaps", "Owner.json")}
        self.app.dirty_tracker = SimpleNamespace()
        self.app.child_save_dialog.ask_child_save_actions = Mock(return_value={
            (CHILD_SEQUENCE, "f1"): (ACTION_SAVE, ""),
        })
        with patch.object(trigger_set_file_io, "resolve_targets", return_value=targets), patch.object(
            individual_save_recheck, "resolve_targets", return_value=targets,
        ), patch.object(trigger_set_file_io, "original_source_paths", return_value=missing_sources), patch.object(
            individual_save_recheck, "original_source_paths", return_value=missing_sources,
        ), patch.object(self.io, "_confirm_sequence_overwrites",
                        wraps=self.io._confirm_sequence_overwrites) as confirm:
            result = self.io._collect_sequence_save_plan(os.path.join(self.root, "sets", "Owner.json"))
        self.assertIsInstance(result, SavePlan)
        self.assertTrue(any(
            row.kind == CHILD_KEYMAP
            for call in confirm.call_args_list for row in call.args[1]
        ))
        self.assertEqual([(entry.kind, entry.key) for entry in result.entries], [
            (CHILD_SEQUENCE, "f1"),
        ])
        self.app.child_save_dialog.confirm_recalculated_overwrite.assert_not_called()
