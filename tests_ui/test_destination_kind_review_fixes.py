import os
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

from tkinter import filedialog

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SAVE_AS,
    CHILD_SEQUENCE,
    SavePlan,
)
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation import config_paths, modal
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.controllers.config_io import (
    choice_dialog,
    destination_kind_confirm,
    keymap_file_io as keymap_file_io_module,
    trigger_set_file_io as trigger_set_file_io_module,
)
from keyseq.presentation.controllers.config_io.child_save_dialog import (
    DEPENDENCY_ABORTED,
    ChildSaveDialog,
)
from keyseq.presentation.controllers.config_io.child_save_rows import ChildSaveRow
from keyseq.presentation.controllers.config_io.keymap_file_io import KeymapFileIo
from keyseq.presentation.controllers.config_io.keymap_set_io import KeymapSetIo
from keyseq.presentation.controllers.config_io.keymap_set_child_save_collection import (
    KeymapSetChildSaveCollector,
)
from keyseq.presentation.controllers.config_io.orphan_sweep_io import OrphanSweepIo
from keyseq.presentation.controllers.config_io.trigger_set_file_io import TriggerSetFileIo
from keyseq.shared.i18n import fix_language, tr


class DestinationKindReviewFixesTest(unittest.TestCase):
    def setUp(self):
        fix_language("ja")
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = self.tmp.name
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        for name in ("keymap_sets", "keymaps", "trigger_sets", "sequences"):
            os.makedirs(os.path.join(self.user_root, name))
        self.other = os.path.join(self.base_dir, "other")
        os.makedirs(self.other)
        self.service = ConfigService(JsonRepository())
        self.paths = ConfigPaths(
            base_dir=self.base_dir,
            config_root=self.config_root,
            user_root=self.user_root,
            config_service=self.service,
        )
        self.app = types.SimpleNamespace(
            paths=self.paths,
            keymap_set_path="",
            config_root=self.config_root,
            user_root=self.user_root,
            base_dir=self.base_dir,
            data={},
            config_service=self.service,
            dirty_tracker=Mock(),
            hook=Mock(),
            _set_flash_message=Mock(),
            suggest_keymap_set_dialog_path=lambda: "",
            suggest_keymap_set_dialog_dir=lambda: self.config_root,
            suggest_export_dialog_dir=self.paths.suggest_export_dialog_dir,
            suggest_export_filename=lambda now: self.paths.suggest_export_filename(self.app.keymap_set_path, now),
        )
        self.dialog = ChildSaveDialog(self.app)
        self.app.child_save_dialog = self.dialog

    def tearDown(self):
        try:
            self.tmp.cleanup()
        finally:
            fix_language("ja")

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

    def test_r7_startup_target_always_confirms_and_uses_startup_only_message(self):
        for saving_kind in (
            config_paths.FOLDER_KIND_KEYMAP_SET,
            config_paths.FOLDER_KIND_KEYMAP,
            config_paths.FOLDER_KIND_TRIGGER_SET,
            config_paths.FOLDER_KIND_SEQUENCE,
            config_paths.FOLDER_KIND_EXPORT,
        ):
            with self.subTest(saving_kind=saving_kind):
                self.assertTrue(config_paths.needs_kind_confirmation(
                    config_paths.SaveDestinationKind(False, (), True), saving_kind,
                ))

        startup_path = os.path.join(self.config_root, "config.json")
        target_path = os.path.join(self.other, "unclassified.json")
        with open(target_path, "w", encoding="utf-8") as target:
            target.write("{}")
        try:
            os.symlink(target_path, startup_path)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symbolic links unavailable: {exc}")

        with patch.object(filedialog, "asksaveasfilename", return_value=target_path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            KeymapSetIo(self.app).export_config()

        ask.assert_called_once()
        self.assertEqual(
            tr(
                "config_io.destination_kind.startup_only",
                path=target_path,
                saving=destination_kind_confirm.folder_kind_label(config_paths.FOLDER_KIND_EXPORT),
            ),
            ask.call_args.kwargs["message"],
        )

    def test_r6_startup_warning_is_added_for_keymap_save_as(self):
        startup_path = os.path.join(self.config_root, "config.json")
        with open(startup_path, "w", encoding="utf-8") as startup:
            startup.write("{}")
        keymap = {"id": "map-1", "label": "Example"}
        self.app.keymap_panel = types.SimpleNamespace(
            selected_keymap_list_index=lambda: 0,
            refresh_keymap_list_ui=Mock(),
        )
        self.app.keymap_service = types.SimpleNamespace(get_keymaps=lambda _data: [keymap])
        self.app.io_dialogs = types.SimpleNamespace(ask_link_label_to_filename=Mock(return_value=False))
        io = KeymapFileIo(self.app)

        with patch.object(filedialog, "asksaveasfilename", return_value=startup_path), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask, \
                patch.object(io, "save_keymap_to_path") as save:
            self.assertFalse(io.save_selected_keymap_as())

        ask.assert_called_once()
        self.assertEqual("abort", ask.call_args.kwargs["abort"])
        self.assertIn(
            tr("config_io.destination_kind.startup_file"),
            ask.call_args.kwargs["message"],
        )
        save.assert_not_called()

    def test_r8_abort_is_distinct_from_cancel_in_destination_api(self):
        self.app.paths.classify_save_destination = Mock(
            return_value=config_paths.SaveDestinationKind(False, (), True),
        )
        with patch.object(choice_dialog, "ask_choice", return_value="abort") as ask:
            self.assertEqual(
                destination_kind_confirm.SAVE_DESTINATION_ABORT,
                destination_kind_confirm.ask_save_destination(
                    self.app, "startup.json", config_paths.FOLDER_KIND_EXPORT,
                ),
            )
        ask.assert_called_once()
        self.assertEqual("abort", ask.call_args.kwargs["abort"])

        with patch.object(choice_dialog, "ask_choice", return_value="abort") as ask:
            self.assertFalse(destination_kind_confirm.confirm_save_destination(
                self.app, "startup.json", config_paths.FOLDER_KIND_EXPORT,
            ))
        ask.assert_called_once()
        self.assertEqual("abort", ask.call_args.kwargs["abort"])

    def test_e3b_save_as_abort_preserves_dependency_abort_and_cancel_stays_cancel(self):
        import keyseq.presentation.controllers.config_io.child_save_dialog as child_dialog_module

        fake_dialog = Mock()
        button_factory = Mock(side_effect=lambda *_args, **_kwargs: Mock())

        def trigger_save_as_button():
            for call in button_factory.call_args_list:
                if call.kwargs.get("text") == tr("common.save_as"):
                    call.kwargs["command"]()
                    return
            self.fail("save-as button was not created")

        fake_dialog.wait_window.side_effect = trigger_save_as_button
        patches = (
            patch.object(child_dialog_module.tk, "Toplevel", return_value=fake_dialog),
            patch.object(child_dialog_module.ttk, "Frame", side_effect=lambda *_a, **_k: Mock()),
            patch.object(child_dialog_module.ttk, "Label", side_effect=lambda *_a, **_k: Mock()),
            patch.object(child_dialog_module.ttk, "Button", button_factory),
            patch.object(child_dialog_module, "grab_modal"),
            patch.object(modal, "closed_unchosen", return_value=False),
        )
        with patches[0], patches[1], patches[2], patches[3], patches[4], patches[5]:
            for aborted, expected in ((True, DEPENDENCY_ABORTED), (False, "")):
                fake_dialog.reset_mock()
                button_factory.reset_mock()
                self.app.hook.reset_mock()

                answer = "abort" if aborted else "cancel"
                chosen = os.path.join(self.user_root, "keymaps", "example.json")
                with patch.object(filedialog, "asksaveasfilename", return_value=chosen), \
                        patch.object(choice_dialog, "ask_choice", return_value=answer) as ask:
                    result = self.dialog.confirm_trigger_set_dependency(
                        blocked_labels=["Dependent"], trigger_set_row=self._row("trigger_set"),
                    )
                self.assertEqual(expected, result)
                self.assertEqual(aborted, self.dialog.save_as_aborted)
                ask.assert_called_once()
                self.assertEqual("abort", ask.call_args.kwargs["abort"])
                fake_dialog.destroy.assert_called_once()
                self.app.hook.resume_hook_after_dialog.assert_called_once_with()

    def test_e3c_and_e3d_cancelled_destination_stop_recalculated_save_as(self):
        chosen = os.path.join(self.user_root, "keymaps", "example.json")
        row = self._row(CHILD_SEQUENCE)
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen), \
                patch.object(choice_dialog, "ask_choice", side_effect=["save_as", "cancel"]) as ask:
            self.assertIsNone(self.dialog.confirm_recalculated_overwrite([row]))
        self.assertEqual(2, ask.call_count)

        with patch.object(filedialog, "asksaveasfilename", return_value=chosen), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.assertIsNone(KeymapSetChildSaveCollector(self.app)._recalculated_save_as_choices([row]))
        ask.assert_called_once()

    def test_e3a_cancel_returns_to_action_dialog_and_individual_collectors_stop(self):
        row = self._row(CHILD_SEQUENCE)
        choice_vars = {(row.kind, row.key): types.SimpleNamespace(get=lambda: "save_as")}
        result = {"choices": "unchanged"}
        dialog = Mock()
        chosen = os.path.join(self.user_root, "keymaps", "example.json")
        with patch.object(filedialog, "asksaveasfilename", return_value=chosen), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask:
            self.dialog._confirm_actions(dialog, [row], choice_vars, result)
        ask.assert_called_once()
        dialog.destroy.assert_not_called()
        self.assertEqual({"choices": "unchanged"}, result)

        keymap_io = KeymapFileIo(self.app)
        keymap = {"id": "map-1", "label": "Example"}
        with patch.object(keymap_io, "_scope_for_keymap", return_value={}), \
                patch.object(keymap_io, "_initial_keymap_save_plan", return_value=SavePlan()), \
                patch.object(keymap_io, "_keymap_child_rows", return_value=[row]), \
                patch.object(keymap_file_io_module, "resolve_targets", return_value={}), \
                patch.object(keymap_file_io_module, "retarget_rows", return_value=[row]), \
                patch.object(self.dialog, "ask_child_save_actions", return_value=None) as ask_rows, \
                patch.object(self.app.config_service, "save_keymap_file") as keymap_write:
            self.assertFalse(keymap_io.save_keymap_to_path(0, keymap, "keymap.json"))
        ask_rows.assert_called_once_with([row])
        keymap_write.assert_not_called()

        trigger_io = TriggerSetFileIo(self.app)
        owner = {"id": "owner-1"}
        trigger_row = self._row(CHILD_SEQUENCE, chosen)
        self.app.data = {}
        with patch.object(trigger_set_file_io_module, "trigger_set_owner", return_value=owner), \
                patch.object(trigger_set_file_io_module, "capture_active", return_value=Mock()), \
                patch.object(trigger_io, "_sequence_save_rows", return_value=[trigger_row]), \
                patch.object(trigger_io, "_token_rows", return_value=[trigger_row]), \
                patch.object(trigger_set_file_io_module, "resolve_targets", return_value={}), \
                patch.object(trigger_set_file_io_module, "retarget_rows", return_value=[trigger_row]), \
                patch.object(self.dialog, "ask_child_save_actions", return_value=None) as ask_rows, \
                patch.object(self.app.config_service, "save_trigger_set_file") as trigger_write:
            self.assertFalse(trigger_io.save_trigger_set_to_path("trigger.json"))
        ask_rows.assert_called_once()
        trigger_write.assert_not_called()

    def test_orphan_sweep_stops_when_save_as_destination_is_cancelled(self):
        chosen = os.path.join(self.user_root, "keymaps", "new-set.json")
        self.app.dirty_tracker.has_unsaved_changes.return_value = True
        self.app.keymap_set_path = ""
        self.app.keymap_set_io = KeymapSetIo(self.app)
        orphan_sweep = OrphanSweepIo(self.app)
        with patch("keyseq.presentation.controllers.config_io.orphan_sweep_io.messagebox.askyesno", return_value=True), \
                patch.object(filedialog, "asksaveasfilename", return_value=chosen), \
                patch.object(choice_dialog, "ask_choice", return_value="cancel") as ask, \
                patch.object(self.app.keymap_set_io, "save_keymap_set_to") as save, \
                patch("keyseq.presentation.controllers.config_io.orphan_sweep_io.OrphanSweepDialog") as sweep_dialog, \
                patch.object(self.app.config_service, "scan_orphans") as scan:
            orphan_sweep.run_sweep()
        ask.assert_called_once()
        save.assert_not_called()
        sweep_dialog.assert_not_called()
        scan.assert_not_called()


if __name__ == "__main__":
    unittest.main()
