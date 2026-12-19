import os
from datetime import datetime
from keyseq.presentation import file_dialog
from keyseq.presentation import message_box as messagebox
from keyseq.presentation import modal

from keyseq.application.config_service import ConfigService
from keyseq.application.save_plan import (
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    SavePlan,
)
from keyseq.domain.keymap_triggers import (
    INTERNAL_TRIGGER_SET_DIRTY, get_active_triggers, iter_trigger_sets, trigger_set_members,
)
from keyseq.domain.config import normalize_identifier
from keyseq.presentation.controllers.config_io import choice_dialog
from keyseq.presentation.controllers.config_io import destination_kind_confirm
from keyseq.presentation.controllers.config_io.import_os_adaptation import (
    confirm_adaptation,
    current_os_name,
    format_adaptation_report,
)
from keyseq.presentation.config_paths import FOLDER_KIND_EXPORT, FOLDER_KIND_KEYMAP_SET
from keyseq.presentation.controllers.config_io.keymap_set_child_save_collection import KeymapSetChildSaveCollector
from keyseq.presentation.controllers.config_io.save_location_decision import (
    SAVE_LOCATION_ABORT,
    SAVE_LOCATION_DISMISSED,
    decide_save_location,
)
from keyseq.presentation.controllers.config_io.save_target_snapshot import (
    SAVE_TARGET_CHANGED_MESSAGE,
    capture_all,
    snapshot_matches,
)
from keyseq.shared.i18n import tr


DEFAULT_KEYMAP_SET_FILENAME = "keymap_set.json"
KEYMAP_SET_LOAD_OK = "ok"
KEYMAP_SET_LOAD_FAILED = "failed"


def _now() -> datetime:
    return datetime.now()


class KeymapSetIo:
    def __init__(self, app) -> None:
        self._app = app
        self._child_save = KeymapSetChildSaveCollector(app)
        self._deferred_parents: dict[tuple[str, str], tuple[str, ...]] = {}
        self._deferred_flash: tuple[str, bool, str | None] | None = None

    def confirm_save_if_dirty(self, action_name: str, parent=None) -> bool:
        if not self._app.dirty_tracker.has_unsaved_changes():
            return True

        result = messagebox.askyesnocancel(
            tr("config_io.keymap_set.unsaved_title"),
            tr("config_io.keymap_set.unsaved_prompt", action=action_name),
            **({"parent": parent} if parent is not None else {}),
        )
        if result is None:
            return False
        if result is False:
            return True

        if self._app.keymap_set_path:
            saved = self.save_keymap_set(show_success_dialog=False)
        else:
            saved = self.save_as(show_success_dialog=False)
        if not saved:
            return False
        self._remove_resolved_deferred_parents()
        if not self._deferred_parents:
            return True
        rows = "\n".join(self._deferred_parent_name(item) for item in self._deferred_parents)
        choice = choice_dialog.ask_choice(
            self._app, title=tr("config_io.keymap_set.unsaved_title"),
            message=tr("config_io.keymap_set.deferred_parent_confirm_prompt", action=action_name, parents=rows),
            choices=[("continue", tr("config_io.keymap_set.deferred_parent_continue")),
                     ("abort", tr("config_io.keymap_set.deferred_parent_abort"))],
            default="abort", cancel="abort",
        )
        if choice == "abort":
            self._replay_deferred_flash()
            return False
        return True

    def _remove_resolved_deferred_parents(self) -> None:
        keymaps = {str(item.get("id") or ""): item for item in self._app.data.get("keymaps", []) if isinstance(item, dict)}
        for kind, key in list(self._deferred_parents):
            if kind == CHILD_KEYMAP:
                item = keymaps.get(key)
                resolved = item is None or not item.get(self._app.config_service.INTERNAL_KEYMAP_DIRTY, False)
            else:
                representative = next((member for member in self._deferred_parents[(kind, key)] if member in keymaps), None)
                members = trigger_set_members(self._app.data, representative) if representative is not None else []
                resolved = not members or not members[0].get(INTERNAL_TRIGGER_SET_DIRTY, False)
            if resolved:
                del self._deferred_parents[(kind, key)]

    def _deferred_parent_name(self, parent: tuple[str, str]) -> str:
        kind, key = parent
        if kind == CHILD_KEYMAP:
            item = next(item for item in self._app.data["keymaps"] if str(item.get("id") or "") == key)
            name = str(item.get("label") or key)
            path = item.get(self._app.config_service.INTERNAL_KEYMAP_SOURCE_PATH, "")
        else:
            representative = next(
                item for member in self._deferred_parents[parent]
                for item in self._app.data["keymaps"] if str(item.get("id") or "") == member
            )
            representative_id = str(representative.get("id") or "")
            owner = trigger_set_members(self._app.data, representative_id)[0]
            name = tr("config_io.child_save.name.trigger_set", name=str(representative.get("label") or representative_id))
            path = owner.get(self._app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH, "")
        if path:
            name = tr(
                "config_io.keymap_set.deferred_parent_row", name=name,
                path=self._app.config_service.to_config_relative_or_absolute(path, self._app.config_root),
            )
        return name

    def _remember_deferred_parent(self, kind: str, key: str) -> None:
        members = tuple(str(item.get("id") or "") for item in trigger_set_members(self._app.data, key)) if kind == CHILD_TRIGGER_SET else ()
        if kind == CHILD_TRIGGER_SET:
            for parent, remembered in self._deferred_parents.items():
                if parent[0] == kind and any(member in remembered for member in members):
                    self._deferred_parents[parent] = tuple(dict.fromkeys((*remembered, *members)))
                    return
        self._deferred_parents[(kind, key)] = members

    @staticmethod
    def _deferred_notice(parents) -> str:
        notice_key = (
            "config_io.keymap_set.deferred_trigger_set_notice"
            if all(kind == CHILD_TRIGGER_SET for kind, _ in parents)
            else "config_io.keymap_set.deferred_child_files_notice"
        )
        return tr(notice_key)

    def _replay_deferred_flash(self) -> None:
        if self._deferred_flash is None:
            return
        completion, had_notice, failure_reason = self._deferred_flash
        if failure_reason is not None:
            self._app._set_flash_message(failure_reason, auto_clear=False)
            return
        if not had_notice and self._deferred_parents:
            completion = "\n".join((completion, self._deferred_notice(self._deferred_parents)))
        self._app._set_flash_message(completion, auto_clear=True)

    def new_config(self):
        if not self.confirm_save_if_dirty(tr("menu.file.new")):
            return

        clipboard = getattr(self._app, "list_clipboard", None)
        if clipboard is not None:
            clipboard.clear()

        self._start_new_data()
        self._app._set_flash_message(tr("config_io.keymap_set.created_flash"))

    def start_empty(self) -> None:
        self._start_new_data()

    def _start_new_data(self) -> None:
        data = self._app.config_service.new_base_data()
        self._app.config_service.apply_global_defaults(data, config_root=self._app.config_root)
        self._app.replace_runtime_data(self._app.config_service.normalize_runtime_data(data))
        self._deferred_parents.clear()
        self._app.dirty_tracker.reset_trigger_set_state()
        self._app.keymap_set_path = ""

        self._app.discard_retained_hook_keys()
        self._app._sync_control_vars_from_data()

        self._app.state.reset_indices()
        self._app._selected_trigger_idx = 0
        self._app.trigger_panel.refresh_triggers()
        self._app.trigger_panel.refresh_actions()
        self._app.dirty_tracker.set_dirty(True)

    def save_keymap_set(self, *, show_success_dialog: bool = True) -> bool:
        if not self._app.keymap_set_path:
            return self.save_as(show_success_dialog=show_success_dialog)
        return self.save_keymap_set_to(
            self._app.keymap_set_path,
            flash_message=tr("config_io.keymap_set.saved_flash"),
            show_success_dialog=show_success_dialog,
        )

    def save_as(self, *, show_success_dialog: bool = True) -> bool:
        suggested_path = self._app.suggest_keymap_set_dialog_path()
        initialfile = (
            os.path.basename(suggested_path)
            if self._app.keymap_set_path
            else DEFAULT_KEYMAP_SET_FILENAME
        )
        path = file_dialog.asksaveasfilename(
            title=tr("config_io.keymap_set.save_as_title"),
            initialdir=self._app.suggest_keymap_set_dialog_dir(),
            initialfile=initialfile,
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All", "*.*")]
        )
        if not path:
            return False
        if not destination_kind_confirm.confirm_save_destination(
            self._app, path, FOLDER_KIND_KEYMAP_SET, base_keymap_set_path=self._app.keymap_set_path
        ):
            return False
        return self.save_keymap_set_to(
            path,
            flash_message=tr("config_io.keymap_set.saved_as_flash"),
            show_success_dialog=show_success_dialog,
            save_as=True,
        )

    def save_keymap_set_to(
        self, path: str, *, flash_message: str, show_success_dialog: bool,
        save_as: bool = False,
    ) -> bool:
        save_target = None
        try:
            save_path = self._app.paths.normalize_keymap_set_save_path(path)
            migration_source_path = self._app.keymap_set_path
            post_save_warnings: list[str] = []
            within_config_root = self._app.paths.is_within_config_root(save_path)
            recorded = "" if within_config_root else self._app.config_service.read_child_save_location(save_path)
            decision = decide_save_location(
                save_path, within_config_root=within_config_root, save_as=save_as,
                recorded=recorded, ask=self.ask_save_location,
            )
            if decision is None:
                if modal.window_alive(self._app):
                    self._app._set_flash_message(tr("config_io.keymap_set.save_cancelled"))
                return False
            split_base_dir = decision.split_base_dir
            relocation = self._app.config_service.resolve_relocation(
                self._app.data, config_root=self._app.config_root,
                keymap_set_path=save_path, split_base_dir=split_base_dir,
            ) if decision.relocate else None
            save_target = capture_all(self._app.data)
            save_plan, recalculation_notice, deferred_index = self._child_save._collect_child_save_plan(
                save_path,
                split_base_dir,
                **({"relocation": relocation} if relocation is not None else {}),
            )
            if save_plan is None:
                if modal.window_alive(self._app):
                    self._app._set_flash_message(tr("config_io.keymap_set.save_cancelled"))
                return False
            skipped_dirty_children = self._skipped_dirty_children(save_plan)
            deferred_parents = self._child_save._blocked_parents(
                save_path, split_base_dir, save_plan, relocation=relocation,
            ) if deferred_index else {}
            if not snapshot_matches(self._app.data, save_target):
                self._app._set_flash_message(tr(SAVE_TARGET_CHANGED_MESSAGE), auto_clear=False)
                messagebox.showwarning(tr("common.save"), tr(SAVE_TARGET_CHANGED_MESSAGE))
                return False
            self._app.discard_retained_hook_keys()
            if save_path != self._app.keymap_set_path:
                if self._app.data.get("hotkey_presets_individual") is True:
                    self._app.config_service.preview_child_payloads(
                        save_path, self._app.data, config_root=self._app.config_root,
                        split_base_dir=split_base_dir, save_plan=save_plan,
                        relocate_existing=relocation is not None,
                        migration_source_keymap_set_path=migration_source_path,
                    )
                relocated_path = self._app.config_service.relocate_individual_hotkey_presets(
                    self._app.data,
                    config_root=self._app.config_root,
                    keymap_set_path=save_path,
                )
                if relocated_path:
                    self._app.data["hotkey_presets_path"] = relocated_path
            saved, startup_payload = self._app.config_service.save_runtime_data(
                save_path,
                self._app.data,
                config_root=self._app.config_root,
                startup_data=self._app._startup_settings,
                startup_entry_loaded=self._app.startup_io.entry_loaded,
                split_base_dir=split_base_dir,
                **({"relocate_existing": True} if relocation is not None else {}),
                child_save_location=decision.record,
                migration_source_keymap_set_path=migration_source_path,
                post_save_warnings=post_save_warnings,
                save_plan=save_plan,
            )
            self._app.keymap_set_path = save_path
            self._app.startup_path = self._app.paths.preferred_startup_path()
            self._app._startup_settings = startup_payload
            self._app.replace_runtime_data(saved)
            self._app.startup_io.entry_loaded = True
            self._app.dirty_tracker.sync_trigger_set_source_path_from_data()
            self._clear_saved_child_dirty_flags(*skipped_dirty_children)
            for kind, key in deferred_parents:
                if kind == CHILD_TRIGGER_SET:
                    self._app.dirty_tracker.mark_trigger_set_dirty(key)
                else:
                    target = next(item for item in self._app.data["keymaps"] if item["id"] == key)
                    self._app.dirty_tracker.mark_keymap_dirty(target)
            self._app.dirty_tracker.set_dirty(False)
            self._app.dirty_tracker.sync_dirty_state()
            notices = [notice for notice in (recalculation_notice,) if notice]
            notices.extend(post_save_warnings)
            if deferred_index:
                notices.append(self._deferred_notice(deferred_parents))
            completion_message = "\n".join((flash_message, *notices))
            self._app._set_flash_message(completion_message)
            if show_success_dialog:
                if notices:
                    notice_text = "\n".join(notices)
                    message = tr(
                        "config_io.keymap_set.saved_info_with_notices",
                        path=save_path,
                        notices=notice_text,
                    )
                else:
                    message = tr("config_io.keymap_set.saved_info", path=save_path)
                messagebox.showinfo(tr("common.save"), message)
            recorded, reason = self._app.keymap_set_history_io.record(self._app.keymap_set_path)
            if not recorded:
                self._app._set_flash_message(reason, auto_clear=False)
            self._remove_resolved_deferred_parents()
            for kind, key in deferred_parents:
                self._remember_deferred_parent(kind, key)
            self._deferred_flash = (completion_message, bool(deferred_index), reason if not recorded else None)
            return True
        except Exception as e:
            if save_target is not None and not snapshot_matches(self._app.data, save_target):
                self._show_save_target_changed()
                return False
            self._app._set_flash_message(tr("keyboard.layout.save_failed_message", error=e), auto_clear=False)
            messagebox.showerror(tr("keyboard.layout.save_failed_title"), str(e))
            return False

    def _show_save_target_changed(self) -> None:
        self._app._set_flash_message(tr(SAVE_TARGET_CHANGED_MESSAGE), auto_clear=False)
        messagebox.showwarning(tr("common.save"), tr(SAVE_TARGET_CHANGED_MESSAGE))

    def _skipped_dirty_children(self, save_plan: SavePlan) -> tuple[list[str], list[str], list[str]]:
        skipped_keymaps = [
            normalize_identifier(str(item.get("id") or ""))
            for item in self._app.data.get("keymaps", [])
            if isinstance(item, dict)
            and bool(item.get(self._app.config_service.INTERNAL_KEYMAP_DIRTY, False))
            and self._is_skipped(save_plan, CHILD_KEYMAP, normalize_identifier(str(item.get("id") or "")))
        ]
        skipped_sequences = [
            entry.key for entry in save_plan.entries
            if entry.kind == CHILD_SEQUENCE and entry.action == ACTION_SKIP
        ]
        skipped_sets = [
            entry.key for entry in save_plan.entries
            if entry.kind == CHILD_TRIGGER_SET and entry.action == ACTION_SKIP
        ]
        return skipped_keymaps, skipped_sequences, skipped_sets

    def _clear_saved_child_dirty_flags(self, skipped_keymaps, skipped_sequences, skipped_sets) -> None:
        if not (skipped_keymaps or skipped_sequences or skipped_sets):
            self._app.dirty_tracker.clear_individual_dirty_flags()
            return
        self._app.dirty_tracker.clear_individual_dirty_flags(
            skipped_keymap_ids=skipped_keymaps, skipped_sequence_keys=skipped_sequences,
            skipped_trigger_set_ids=skipped_sets,
        )

    @staticmethod
    def _is_skipped(save_plan: SavePlan, kind: str, key: str) -> bool:
        entry = save_plan.entry_for(kind, key)
        return entry is not None and entry.action == ACTION_SKIP

    def load_keymap_set_from(self) -> None:
        if not self.confirm_save_if_dirty(tr("keymap_set_history.load_action")):
            return

        path = file_dialog.askopenfilename(
            title=tr("config_io.keymap_set.load_title"),
            initialdir=self._app.suggest_keymap_set_dialog_dir(),
            filetypes=[("JSON", "*.json"), ("All", "*.*")]
        )
        if not path:
            return
        self.load_keymap_set_path(path)

    def load_keymap_set_path(self, path: str) -> str:
        """パス指定で構成セットを読み込む。未保存確認は呼び出し側の責務。"""
        try:
            self._app.replace_runtime_data(self._app.config_service.load_runtime_data_from_keymap_set_path(
                path,
                config_root=self._app.config_root,
            ))
            self._app.keymap_set_path = path
            self.apply_loaded_data_to_ui()

            self._app.state.reset_indices()
            self._app.trigger_panel.refresh_triggers()
            self._app.trigger_panel.refresh_actions()
            if self._app.data.get(ConfigService.INTERNAL_LEGACY_TRIGGER_SET, {}).get("state") != "migrated":
                self._app.dirty_tracker.set_dirty(False)
            self._app.dirty_tracker.sync_dirty_state()
            self._app._set_flash_message(tr("config_io.keymap_set.loaded_flash"))
            messagebox.showinfo(tr("keymap_set_history.load_action"), tr("config_io.keymap_set.loaded_info", path=path))
            recorded, reason = self._app.keymap_set_history_io.record(path)
            if not recorded:
                self._app._set_flash_message(reason, auto_clear=False)
            self.notify_migrated_legacy_trigger_set()
            return KEYMAP_SET_LOAD_OK
        except Exception as e:
            self._app._set_flash_message(tr("config_io.keymap_set.load_failed_flash", error=e), auto_clear=False)
            messagebox.showerror(tr("config_io.common.load_failed_title"), str(e))
            return KEYMAP_SET_LOAD_FAILED

    def notify_migrated_legacy_trigger_set(self) -> None:
        legacy = self._app.data.get(ConfigService.INTERNAL_LEGACY_TRIGGER_SET, {})
        if legacy.get("state") != "migrated" or not legacy.get("auto_created"):
            return
        keymap_id = normalize_identifier(str(legacy.get("keymap_id") or ""))
        keymap = self._app.keymap_service.find_keymap(self._app.data, keymap_id)
        name = str(keymap.get("label") or "").strip() if keymap else keymap_id
        legacy_path = legacy.get("path", "")
        messagebox.showinfo(
            tr("keymap_set_history.load_action"),
            tr("config_io.keymap_set.legacy_trigger_set_migrated", path=legacy_path, name=name),
        )

    def import_config(self):
        if not self.confirm_save_if_dirty("Import"):
            return

        path = file_dialog.askopenfilename(
            title="Import",
            initialdir=self._app.user_root if os.path.isdir(self._app.user_root) else self._app.base_dir,
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            current_os = current_os_name()
            candidate = self._app.config_service.load_import_candidate(path, current_os)
            data = candidate.data
            report_message = ""
            if candidate.decision is not None:
                answer = confirm_adaptation(candidate.decision, current_os)
                if answer is None:
                    return
                if answer:
                    data, report = self._app.config_service.adapt_import_data(data, candidate.decision, current_os)
                    report_message = format_adaptation_report(report)
            self._app.replace_runtime_data(data)
            self._app.config_service.clear_individual_hotkey_presets(self._app.data)
            self._app.config_service.apply_global_defaults(self._app.data, config_root=self._app.config_root)
            self._app.keymap_set_path = ""
            self.apply_loaded_data_to_ui()
            self._app.state.reset_indices()
            self._app.trigger_panel.refresh_triggers()
            self._app.trigger_panel.refresh_actions()
            self._app.dirty_tracker.set_dirty(True)
            self._app._set_flash_message(tr("config_io.keymap_set.imported_flash"))
            message = tr("config_io.keymap_set.imported_info", path=path)
            if report_message:
                message += "\n" + report_message
            messagebox.showinfo("Import", message)
        except Exception as e:
            self._app._set_flash_message(tr("config_io.keymap_set.import_failed_flash", error=e), auto_clear=False)
            messagebox.showerror(tr("config_io.keymap_set.import_failed_title"), str(e))

    def export_config(self):
        path = file_dialog.asksaveasfilename(
            title="Export",
            initialdir=self._app.suggest_export_dialog_dir(),
            initialfile=self._app.suggest_export_filename(_now()),
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return
        if not destination_kind_confirm.confirm_save_destination(
            self._app, path, FOLDER_KIND_EXPORT, base_keymap_set_path=self._app.keymap_set_path,
            include_legacy_settings=True,
        ):
            return
        try:
            self._app.config_service.export_runtime_data(path, self._app.data, source_os=current_os_name())
            self._app._set_flash_message(tr("config_io.keymap_set.exported_flash"))
            messagebox.showinfo("Export", tr("config_io.keymap_set.exported_info", path=path))
        except Exception as e:
            self._app._set_flash_message(tr("config_io.keymap_set.export_failed_flash", error=e), auto_clear=False)
            messagebox.showerror(tr("config_io.keymap_set.export_failed_title"), str(e))

    def restore_default(self, parent=None):
        dialog_options = {"parent": parent} if parent is not None else {}
        if not self.confirm_save_if_dirty(tr("config_io.keymap_set.restore_action"), **dialog_options):
            return
        if not messagebox.askyesno(
            tr("keyboard.layout.confirm_title"), tr("config_io.keymap_set.restore_prompt"),
            **dialog_options,
        ):
            return

        self._app.replace_runtime_data(self._app.config_service.new_default_data())
        self._deferred_parents.clear()
        self._app.config_service.apply_global_defaults(self._app.data, config_root=self._app.config_root)
        self._app.dirty_tracker.reset_trigger_set_state()
        self._app.keymap_set_path = ""
        for owner, members, triggers in iter_trigger_sets(self._app.data):
            for member in members:
                self._app.dirty_tracker.mark_trigger_set_dirty(member.get("id"))
            for trigger in triggers:
                self._app.dirty_tracker.mark_sequence_dirty(trigger)
        for keymap in self._app.data.get("keymaps", []):
            self._app.dirty_tracker.mark_keymap_dirty(keymap)
        self._app.discard_retained_hook_keys()
        self._app._sync_control_vars_from_data()
        self._app.state.reset_indices()
        self._app.trigger_panel.refresh_triggers()
        self._app.trigger_panel.refresh_actions()
        self._app.dirty_tracker.set_dirty(True)
        self._app._set_flash_message(tr("config_io.keymap_set.restored_flash"))

    def set_startup_keymap_set(self):
        """ユーザーが起動時に読み込む keymap_set.json を選び、起動設定へ保存する"""
        if not self.confirm_save_if_dirty(tr("config_io.keymap_set.startup_action")):
            return

        path = file_dialog.askopenfilename(
            title=tr("config_io.keymap_set.startup_select_title"),
            initialdir=self._app.suggest_keymap_set_dialog_dir(),
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return

        try:
            self._app.replace_runtime_data(self._app.config_service.load_runtime_data_from_keymap_set_path(
                path,
                config_root=self._app.config_root,
            ))
        except Exception as e:
            messagebox.showerror(tr("menu.settings.title"), str(e))
            return

        self._app.keymap_set_path = path
        self._app.keymap_set_history_io.record(path)
        startup_saved = self._app.startup_io.write_startup(
            {"keymap_set_path": self._app.paths.to_config_relative_or_absolute(path)}
        )
        if startup_saved:
            self._app.startup_io.entry_loaded = True
        self.apply_loaded_data_to_ui()
        self._app.state.reset_indices()
        self._app.trigger_panel.refresh_triggers()
        self._app.trigger_panel.refresh_actions()
        if self._app.data.get(ConfigService.INTERNAL_LEGACY_TRIGGER_SET, {}).get("state") != "migrated":
            self._app.dirty_tracker.set_dirty(False)
        self._app.dirty_tracker.sync_dirty_state()
        if not startup_saved:
            self._app._set_flash_message(tr("config_io.keymap_set.startup_save_failed"), auto_clear=False)
            self.notify_migrated_legacy_trigger_set()
            return
        self._app._set_flash_message(tr("config_io.keymap_set.startup_updated_flash"))
        messagebox.showinfo(tr("menu.settings.title"), tr("config_io.keymap_set.startup_updated_info", path=path))
        self.notify_migrated_legacy_trigger_set()

    def apply_loaded_data_to_ui(self):
        self._deferred_parents.clear()
        clipboard = getattr(self._app, "list_clipboard", None)
        if clipboard is not None:
            clipboard.clear()
        self._app.discard_retained_hook_keys()
        self._app.dirty_tracker.sync_trigger_set_source_path_from_data()
        self._app.dirty_tracker.trigger_set_dirty = False
        self._app._sync_control_vars_from_data()
        # 重なりの表は停止 / トグルキーの trace にも依存するが、読込の契機では明示的に作り直す（暫定 25 §2-27）。
        self._app._refresh_key_overlap_report()
        self._app.dirty_tracker.clear_individual_dirty_flags()
        if self._app.data.get(ConfigService.INTERNAL_LEGACY_TRIGGER_SET, {}).get("state") != "migrated":
            self._app.dirty_tracker.set_dirty(False)
        self._app.dirty_tracker.mark_migrated_keymap_dirty()

    def ask_save_location(self) -> str:
        return choice_dialog.ask_choice(
            self._app,
            title=tr("config_io.io_dialogs.collision.title"),
            message=(
                tr("config_io.keymap_set.save_location_prompt")
            ),
            choices=[("nearby", tr("config_io.keymap_set.save_nearby")), ("default", tr("config_io.keymap_set.save_default_location"))],
            default="nearby",
            cancel=SAVE_LOCATION_DISMISSED,
            abort=SAVE_LOCATION_ABORT,
        )
