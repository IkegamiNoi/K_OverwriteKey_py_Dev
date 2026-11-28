"""wait_window の間に親が破棄されたときの後続処理を固定する。"""

from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from keyseq.presentation.app import App
from keyseq.presentation.controllers.config_io import orphan_sweep_io
from keyseq.presentation.dialogs import action_dialog, keymap_edit_dialog


class ModalWaitGuardTest(unittest.TestCase):
    def test_action_skips_rebuild_when_destroyed_during_wait(self):
        for destroyed in (False, True):
            with self.subTest(destroyed=destroyed):
                owner = SimpleNamespace(
                    parent=object(), _stop_recording=Mock(),
                    _rebuild_preset_buttons=Mock(), winfo_exists=Mock(return_value=True),
                )

                def wait():
                    owner.winfo_exists.return_value = not destroyed

                dialog = SimpleNamespace(wait_window=Mock(side_effect=wait))
                with patch.object(action_dialog, "PresetManagerDialog", return_value=dialog):
                    action_dialog.ActionDialog._open_preset_manager(owner)
                dialog.wait_window.assert_called_once_with()
                owner.winfo_exists.assert_called_once_with()
                self.assertEqual(owner._rebuild_preset_buttons.call_count, int(not destroyed))

    def test_app_skips_flash_when_destroyed_during_wait(self):
        for destroyed in (False, True):
            with self.subTest(destroyed=destroyed):
                app = SimpleNamespace(
                    data={"hotkey_presets": []}, _set_flash_message=Mock(),
                    winfo_exists=Mock(return_value=True),
                )

                def wait():
                    app.data["hotkey_presets"] = [{"label": "changed", "value": "a"}]
                    app.winfo_exists.return_value = not destroyed

                dialog = SimpleNamespace(wait_window=Mock(side_effect=wait))
                with patch("keyseq.presentation.app.PresetManagerDialog", return_value=dialog):
                    App.open_preset_manager(app)
                dialog.wait_window.assert_called_once_with()
                app.winfo_exists.assert_called_once_with()
                self.assertEqual(app._set_flash_message.call_count, int(not destroyed))

    def test_grid_skips_focus_and_result_when_parent_tk_is_destroyed(self):
        for destroyed in (False, True):
            with self.subTest(destroyed=destroyed):
                draft = {"before": True}
                owner = SimpleNamespace(
                    _grid_editor_context=Mock(return_value=([object()], "monitor", set())),
                    key_var=SimpleNamespace(get=Mock(return_value="a")),
                    _grid_draft=draft, _key_name_from_event=Mock(),
                    grid_editor_btn=SimpleNamespace(focus_force=Mock()),
                    winfo_exists=Mock(return_value=True),
                )

                def wait():
                    if destroyed:
                        owner.winfo_exists.side_effect = tk.TclError("application destroyed")

                editor = SimpleNamespace(
                    wait_window=Mock(side_effect=wait), result={"after": True},
                )
                with patch.object(keymap_edit_dialog, "GridEditorWindow", return_value=editor):
                    keymap_edit_dialog.KeymapEditDialog._edit_grid(owner)
                editor.wait_window.assert_called_once_with()
                owner.winfo_exists.assert_called_once_with()
                self.assertEqual(owner.grid_editor_btn.focus_force.call_count, int(not destroyed))
                self.assertEqual(owner._grid_draft, draft if destroyed else editor.result)

    def test_sweep_saves_after_dialog_destroy_only_when_app_survives(self):
        for destroyed in (False, True):
            with self.subTest(destroyed=destroyed):
                app = SimpleNamespace(
                    config_root="/config", _startup_settings={},
                    winfo_exists=Mock(return_value=True),
                    dirty_tracker=SimpleNamespace(has_unsaved_changes=Mock(return_value=False)),
                    config_service=SimpleNamespace(
                        normalize_scan_dirs=Mock(side_effect=[(), ("extra",)]),
                        scan_orphans=Mock(),
                    ),
                    startup_io=SimpleNamespace(write_startup=Mock()),
                )
                dialog = SimpleNamespace(
                    scan_dirs=("extra",), result=True, winfo_exists=Mock(return_value=True),
                )

                def wait():
                    dialog.winfo_exists.return_value = False
                    app.winfo_exists.return_value = not destroyed

                dialog.wait_window = Mock(side_effect=wait)
                sweep = orphan_sweep_io.OrphanSweepIo(app)
                with patch.object(orphan_sweep_io, "OrphanSweepDialog", return_value=dialog), \
                        patch.object(sweep, "_scan_arguments", return_value={}) as arguments, \
                        patch.object(sweep, "_confirm_and_quarantine") as confirm:
                    app.config_service.scan_orphans.return_value = SimpleNamespace(entries=[
                        SimpleNamespace(state=orphan_sweep_io.contracts.ORPHAN_CANDIDATE, stored_path="old"),
                    ])
                    sweep.run_sweep()
                dialog.wait_window.assert_called_once_with()
                app.winfo_exists.assert_called_once_with()
                self.assertFalse(dialog.winfo_exists())
                if destroyed:
                    app.startup_io.write_startup.assert_not_called()
                    app.config_service.scan_orphans.assert_not_called()
                    arguments.assert_not_called()
                    confirm.assert_not_called()
                else:
                    app.startup_io.write_startup.assert_called_once_with({
                        orphan_sweep_io.SCAN_DIRS_KEY: ["extra"],
                    })
                    app.config_service.scan_orphans.assert_called_once_with()
                    arguments.assert_called_once_with(("extra",))
                    confirm.assert_called_once()


if __name__ == "__main__":
    unittest.main()
