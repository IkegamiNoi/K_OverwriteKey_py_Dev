import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_TRIGGER_SET
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from keyseq.domain.keymap_triggers import INTERNAL_TRIGGER_SET_DIRTY
from keyseq.shared.i18n import fix_language, tr, tr_in

fix_language("ja")


class DeferredParentConfirmTest(unittest.TestCase):
    def setUp(self):
        self.parent = {"id": "a", "label": "Alpha", "_keymap_dirty": True,
                       "_keymap_source_path": "user/keymaps/a.json"}
        service = SimpleNamespace(
            INTERNAL_KEYMAP_DIRTY="_keymap_dirty", INTERNAL_KEYMAP_SOURCE_PATH="_keymap_source_path",
            INTERNAL_TRIGGER_SET_SOURCE_PATH="_trigger_set_source_path",
            to_config_relative_or_absolute=lambda path, root: path,
        )
        self.app = SimpleNamespace(
            data={"keymaps": [self.parent]}, config_service=service, config_root="/cfg",
            keymap_set_path="set.json", dirty_tracker=SimpleNamespace(has_unsaved_changes=Mock(return_value=True)),
            _set_flash_message=Mock(),
        )
        self.io = KeymapSetIo(self.app)
        self.io._deferred._deferred_parents[(CHILD_KEYMAP, "a")] = ()

    def tearDown(self):
        self.io._deferred._deferred_parents.clear()

    def test_abort_replays_flash_and_keeps_unresolved_parent(self):
        self.io._deferred._deferred_flash = ("Saved\nNotice", True, None)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort") as ask:
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        self.assertIn((CHILD_KEYMAP, "a"), self.io._deferred._deferred_parents)
        ask.assert_called_once()
        self.app._set_flash_message.assert_called_once_with("Saved\nNotice", auto_clear=True)

    def test_resolved_parent_is_removed_before_confirmation(self):
        self.parent["_keymap_dirty"] = False
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_continue_confirms_and_returns_true(self):
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="continue") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_called_once()
        self.assertIn("Alpha", ask.call_args.kwargs["message"])

    def test_deferred_parent_carries_to_next_save_confirmation(self):
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="continue") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
            self.assertTrue(self.io.confirm_save_if_dirty("Import"))
        self.assertEqual(ask.call_count, 2)

    def test_no_and_cancel_do_not_show_deferred_confirmation(self):
        for response in (False, None):
            with self.subTest(response=response), \
                 patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=response), \
                 patch.object(self.io, "save_keymap_set") as save, \
                 patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
                self.assertEqual(self.io.confirm_save_if_dirty("Open"), response is False)
            save.assert_not_called()
            ask.assert_not_called()

    def test_failed_save_and_no_deferred_parent_do_not_confirm(self):
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=False), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()
        self.io._deferred._deferred_parents.clear()
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()

    def test_deleted_parent_is_resolved(self):
        self.app.data["keymaps"].clear()
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_loaded_data_and_new_data_clear_deferred_parents(self):
        self.io._deferred._deferred_parents.clear()
        self.io._deferred._deferred_parents[(CHILD_KEYMAP, "a")] = ()
        # 偽の App（SimpleNamespace）には属性が無いので、patch ではなく Mock を直に置く。
        for name in (
            "sync_trigger_set_source_path_from_data", "clear_individual_dirty_flags",
            "set_dirty", "mark_migrated_keymap_dirty",
        ):
            setattr(self.app.dirty_tracker, name, Mock())
        for name in ("discard_retained_hook_keys", "_sync_control_vars_from_data", "_refresh_key_overlap_report"):
            setattr(self.app, name, Mock())
        self.io.apply_loaded_data_to_ui()
        self.assertFalse(self.io._deferred._deferred_parents)
        self.app.config_service.new_base_data = Mock(return_value={"keymaps": []})
        self.app.config_service.apply_global_defaults = Mock()
        self.app.config_service.normalize_runtime_data = Mock(return_value={"keymaps": []})
        self.app.replace_runtime_data = Mock()
        self.app.dirty_tracker.reset_trigger_set_state = Mock()
        self.app.keymap_set_path = "path"
        self.app.discard_retained_hook_keys = Mock()
        self.app._sync_control_vars_from_data = Mock()
        self.app.state = SimpleNamespace(reset_indices=Mock())
        self.app.trigger_panel = SimpleNamespace(refresh_triggers=Mock(), refresh_actions=Mock())
        self.io._deferred._deferred_parents[(CHILD_KEYMAP, "a")] = ()
        self.io._start_new_data()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_parent_rows_use_keymap_and_trigger_set_names_and_empty_path(self):
        keymap_b = {"id": "b", "label": "Alpha", "_keymap_dirty": True,
                    "_keymap_source_path": "user/keymaps/b.json"}
        shared = []
        self.parent["triggers"] = shared
        keymap_b["triggers"] = shared
        self.parent["_trigger_set_dirty"] = True
        self.parent["_trigger_set_source_path"] = "user/trigger_sets/a.json"
        self.app.data["keymaps"].append(keymap_b)
        self.io._deferred._remember_deferred_parent(CHILD_TRIGGER_SET, "a")
        rows = [self.io._deferred._deferred_parent_name((CHILD_KEYMAP, "a")),
                self.io._deferred._deferred_parent_name((CHILD_KEYMAP, "b")),
                self.io._deferred._deferred_parent_name((CHILD_TRIGGER_SET, "a"))]
        self.assertEqual(len(rows), 3)
        self.assertIn("Alpha", rows[0])
        self.assertIn("Alpha", rows[1])
        self.assertIn("a.json", rows[2])
        self.parent.pop("_keymap_source_path")
        self.assertEqual(self.io._deferred._deferred_parent_name((CHILD_KEYMAP, "a")), "Alpha")

    def test_trigger_set_name_uses_representative_keymap_label(self):
        shared = []
        self.parent["triggers"] = shared
        self.parent["label"] = "Representative"
        self.parent[INTERNAL_TRIGGER_SET_DIRTY] = True
        second = {"id": "b", "label": "Other", "triggers": shared, INTERNAL_TRIGGER_SET_DIRTY: True}
        self.app.data["keymaps"].append(second)
        self.io._deferred._remember_deferred_parent(CHILD_TRIGGER_SET, "a")
        row = self.io._deferred._deferred_parent_name((CHILD_TRIGGER_SET, "a"))
        self.assertIn("Representative", row)
        self.assertNotIn("Other", row)

    def test_restore_default_clears_deferred_parents(self):
        self.app.dirty_tracker.reset_trigger_set_state = Mock()
        self.app.dirty_tracker.set_dirty = Mock()
        self.app.dirty_tracker.mark_keymap_dirty = Mock()
        self.app.dirty_tracker.mark_sequence_dirty = Mock()
        self.app.dirty_tracker.mark_trigger_set_dirty = Mock()
        self.app.config_service.new_default_data = Mock(return_value={"keymaps": []})
        self.app.config_service.apply_global_defaults = Mock()
        self.app.replace_runtime_data = lambda data: setattr(self.app, "data", data)
        self.app.discard_retained_hook_keys = Mock()
        self.app._sync_control_vars_from_data = Mock()
        self.app.state = SimpleNamespace(reset_indices=Mock())
        self.app.trigger_panel = SimpleNamespace(refresh_triggers=Mock(), refresh_actions=Mock())
        with patch.object(self.io, "confirm_save_if_dirty", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesno", return_value=True):
            self.io.restore_default()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_trigger_set_with_clean_first_member_is_resolved(self):
        self.parent["triggers"] = []
        self.parent[INTERNAL_TRIGGER_SET_DIRTY] = False
        self.io._deferred._deferred_parents.clear()
        self.io._deferred._deferred_parents[(CHILD_TRIGGER_SET, "a")] = ("a",)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_trigger_set_without_members_is_resolved(self):
        self.parent["triggers"] = []
        self.io._deferred._deferred_parents.clear()
        self.io._deferred._deferred_parents[(CHILD_TRIGGER_SET, "a")] = ("a",)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io.confirm_save_if_dirty("Open"))
        ask.assert_not_called()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_same_label_keymaps_are_separate_prompt_rows_by_save_path(self):
        self.parent["_keymap_source_path"] = "user/keymaps/first.json"
        second = {"id": "b", "label": "Alpha", "_keymap_dirty": True,
                  "_keymap_source_path": "user/keymaps/second.json", "triggers": []}
        self.app.data["keymaps"].append(second)
        self.io._deferred._deferred_parents.clear()
        self.io._deferred._deferred_parents[(CHILD_KEYMAP, "a")] = ()
        self.io._deferred._deferred_parents[(CHILD_KEYMAP, "b")] = ()
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort") as ask:
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        message = ask.call_args.kwargs["message"]
        self.assertEqual(message.count("Alpha"), 2)
        first_path = message.index("user/keymaps/first.json")
        second_path = message.index("user/keymaps/second.json")
        self.assertLess(first_path, second_path)

    def test_shared_trigger_set_survives_deleted_representative_and_deduplicates(self):
        shared = []
        self.parent["triggers"] = shared
        self.parent[INTERNAL_TRIGGER_SET_DIRTY] = True
        second = {"id": "b", "label": "Beta", "triggers": shared,
                  INTERNAL_TRIGGER_SET_DIRTY: True, "_trigger_set_source_path": "sets/shared.json"}
        self.app.data["keymaps"].append(second)
        self.io._deferred._deferred_parents.clear()
        self.io._deferred._remember_deferred_parent(CHILD_TRIGGER_SET, "a")
        self.assertEqual(self.io._deferred._deferred_parents[(CHILD_TRIGGER_SET, "a")], ("a", "b"))
        self.app.data["keymaps"].remove(self.parent)
        self.io._deferred._remember_deferred_parent(CHILD_TRIGGER_SET, "b")
        self.assertEqual(len(self.io._deferred._deferred_parents), 1)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort") as ask:
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        ask.assert_called_once()
        self.assertIn("Beta", ask.call_args.kwargs["message"])
        self.assertIn("sets/shared.json", ask.call_args.kwargs["message"])
        self.assertNotIn("Alpha", ask.call_args.kwargs["message"])
        self.app.data["keymaps"].clear()
        self.io._deferred._remove_resolved_deferred_parents()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_abort_adds_carried_notice_for_remaining_parent_kinds(self):
        for trigger_only in (False, True):
            with self.subTest(trigger_only=trigger_only):
                self.io._deferred._deferred_parents.clear()
                kind = CHILD_TRIGGER_SET if trigger_only else CHILD_KEYMAP
                self.parent["triggers"] = []
                self.parent[INTERNAL_TRIGGER_SET_DIRTY] = True
                self.io._deferred._remember_deferred_parent(kind, "a")
                self.io._deferred._deferred_flash = ("Saved", False, None)
                self.app._set_flash_message.reset_mock()
                with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
                     patch.object(self.io, "save_keymap_set", return_value=True), \
                     patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort"):
                    self.assertFalse(self.io.confirm_save_if_dirty("Open"))
                notice_key = ("config_io.keymap_set.deferred_trigger_set_notice" if trigger_only
                              else "config_io.keymap_set.deferred_child_files_notice")
                self.app._set_flash_message.assert_called_once_with("Saved\n" + tr(notice_key), auto_clear=True)

    def test_abort_does_not_duplicate_current_save_notice(self):
        notice = tr("config_io.keymap_set.deferred_child_files_notice")
        self.io._deferred._deferred_flash = ("Saved\n" + notice, True, None)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort"):
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        self.app._set_flash_message.assert_called_once_with("Saved\n" + notice, auto_clear=True)

    def test_deferred_confirmation_defaults_and_cancels_to_abort(self):
        with patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.askyesnocancel", return_value=True), \
             patch.object(self.io, "save_keymap_set", return_value=True), \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice", return_value="abort") as ask:
            self.assertFalse(self.io.confirm_save_if_dirty("Open"))
        ask.assert_called_once()
        self.assertEqual(ask.call_args.kwargs["default"], "abort")
        self.assertEqual(ask.call_args.kwargs["cancel"], "abort")

    def test_remember_prunes_resolved_parents_before_adding(self):
        self.parent["_keymap_dirty"] = False
        second = {"id": "b", "_keymap_dirty": True}
        self.app.data["keymaps"].append(second)
        self.io.remember_unrecorded_parent(CHILD_KEYMAP, "b")
        self.assertEqual(self.io._deferred._deferred_parents, {(CHILD_KEYMAP, "b"): ()})

    def test_pruned_parent_does_not_reappear_after_edit(self):
        self.io.remember_unrecorded_parent(CHILD_KEYMAP, "a")
        self.parent["_keymap_dirty"] = False
        self.io.prune_unresolved_parents()
        self.parent["_keymap_dirty"] = True
        with patch.object(self.io._deferred, "confirm_continue", wraps=self.io._deferred.confirm_continue) as confirm, \
             patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice") as ask:
            self.assertTrue(self.io._deferred.confirm_continue("Open"))
        confirm.assert_called_once_with("Open")
        ask.assert_not_called()

    def test_shared_trigger_set_uses_remaining_dirty_members_list(self):
        self.io._deferred.clear()
        shared = []
        self.parent.update(triggers=shared, _trigger_set_dirty=True)
        second = {"id": "b", "label": "Beta", "triggers": shared,
                  INTERNAL_TRIGGER_SET_DIRTY: True, "_trigger_set_source_path": "sets/b.json"}
        self.app.data["keymaps"].append(second)
        self.io.remember_unrecorded_parent(CHILD_TRIGGER_SET, "a")
        self.parent.update(triggers=[], _trigger_set_dirty=False)
        with patch("keyseq.presentation.controllers.config_io.keymap_set_deferred_parents.choice_dialog.ask_choice",
                   return_value="abort") as ask:
            self.assertFalse(self.io._deferred.confirm_continue("Open"))
        ask.assert_called_once()
        message = ask.call_args.kwargs["message"]
        self.assertIn("Beta", message)
        self.assertIn("sets/b.json", message)
        self.assertNotIn("Alpha", message)
        second["label"] = ""
        row = self.io._deferred._deferred_parent_name((CHILD_TRIGGER_SET, "a"))
        self.assertIn(tr("config_io.child_save.name.trigger_set", name="b"), row)
        second[INTERNAL_TRIGGER_SET_DIRTY] = False
        self.io.prune_unresolved_parents()
        self.assertFalse(self.io._deferred._deferred_parents)

    def test_deferred_prompt_preserves_placeholders_in_all_languages(self):
        for language in ("ja", "en", "de"):
            with self.subTest(language=language):
                text = tr_in(language, "config_io.keymap_set.deferred_parent_confirm_prompt")
                self.assertIn("{action}", text)
                self.assertIn("{parents}", text)

    def test_joined_member_keeps_shared_deferred_parent_unresolved_after_old_members_leave(self):
        shared = []
        self.parent.update(triggers=shared, _trigger_set_dirty=True)
        peer = {"id": "b", "triggers": shared, INTERNAL_TRIGGER_SET_DIRTY: True}
        self.app.data["keymaps"].append(peer)
        self.io._deferred._remember_deferred_parent(CHILD_TRIGGER_SET, "a")
        joined = {"id": "c", "triggers": shared, INTERNAL_TRIGGER_SET_DIRTY: True}
        self.app.data["keymaps"].append(joined)
        self.io._deferred.add_trigger_set_member("a", "c")
        self.parent["triggers"] = []
        peer["triggers"] = []
        self.io.prune_unresolved_parents()
        self.assertEqual(self.io._deferred._deferred_parents[(CHILD_TRIGGER_SET, "a")], ("a", "b", "c"))
        self.assertIsNotNone(self.io._deferred._unresolved_trigger_set_member((CHILD_TRIGGER_SET, "a")))

    def test_resolved_trigger_set_name_does_not_raise(self):
        self.io._deferred._deferred_parents[(CHILD_TRIGGER_SET, "a")] = ("missing",)
        self.assertEqual(self.io._deferred._deferred_parent_name((CHILD_TRIGGER_SET, "a")), "")
