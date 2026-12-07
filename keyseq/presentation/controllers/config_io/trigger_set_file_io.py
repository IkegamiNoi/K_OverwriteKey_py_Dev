import os
from dataclasses import replace
from tkinter import filedialog
from keyseq.presentation import message_box as messagebox
from keyseq.presentation.config_paths import FOLDER_KIND_TRIGGER_SET
from keyseq.presentation.controllers.config_io import destination_kind_confirm

from keyseq.application.save_plan import (
    ACTION_SAVE_AS,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    SavePlan,
    split_sequence_key,
    sequence_row_token,
    compose_sequence_key,
    split_sequence_row_token,
)
from keyseq.domain.keymap_triggers import (
    INTERNAL_TRIGGER_SET_DIRTY,
    INTERNAL_TRIGGER_SET_IMPORTED,
    ensure_active_triggers,
    get_active_triggers, iter_trigger_sets, set_active_triggers, trigger_set_owner,
    trigger_set_members,
)
from keyseq.domain.config import normalize_identifier
from keyseq.shared.i18n import tr
from keyseq.presentation.controllers.config_io.child_save_rows import collect_child_save_rows
from keyseq.presentation.controllers.config_io.child_save_plan import build_save_plan
from keyseq.presentation.controllers.config_io.individual_save_recheck import (
    confirm_recalculated_overwrites, original_source_paths, resolve_targets, retarget_rows,
)
from keyseq.presentation.controllers.config_io.save_target_snapshot import (
    SAVE_TARGET_CHANGED_MESSAGE,
    SaveTargetSnapshot,
    capture_active,
    snapshot_matches,
)


class TriggerSetFileIo:
    def __init__(self, app) -> None:
        self._app = app

    def save_trigger_set_file(self) -> bool:
        save_target = capture_active(self._app.data)
        path = str(self._app.dirty_tracker.trigger_set_source_path or "").strip()
        if not path:
            suggested = self._app.paths.suggest_json_path(
                self._app.paths.preferred_trigger_sets_dir(),
                self._default_trigger_set_stem(),
                "trigger_set",
            )
            path = self._app.io_dialogs.choose_save_path_with_collision(
                title=tr("config_io.trigger_set.save_title"), suggested_path=suggested, kind=FOLDER_KIND_TRIGGER_SET,
            )
            if not path:
                return False
        return self.save_trigger_set_to_path(path, save_target=save_target)

    def save_trigger_set_file_as(self) -> bool:
        save_target = capture_active(self._app.data)
        source_path = str(self._app.dirty_tracker.trigger_set_source_path or "").strip()
        suggested = self._app.paths.suggest_json_path(
            self._app.paths.json_dialog_initial_dir(self._app.paths.preferred_trigger_sets_dir(), source_path),
            self._app.paths.filename_stem(source_path) or self._default_trigger_set_stem(),
            "trigger_set",
        )
        path = filedialog.asksaveasfilename(
            title=tr("config_io.trigger_set.save_as_title"),
            initialdir=os.path.dirname(os.path.abspath(suggested)),
            initialfile=os.path.basename(suggested),
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return False
        if not destination_kind_confirm.confirm_save_destination(
            self._app, path, FOLDER_KIND_TRIGGER_SET, base_keymap_set_path=self._app.keymap_set_path,
        ):
            return False
        return self.save_trigger_set_to_path(path, save_target=save_target)

    def save_trigger_set_to_path(
        self, path: str, save_target: SaveTargetSnapshot | None = None,
    ) -> bool:
        try:
            if save_target is None:
                save_target = capture_active(self._app.data)
            save_plan = self._collect_sequence_save_plan(path)
            if save_plan is None:
                self._app._set_flash_message(tr("config_io.trigger_set.save_cancelled"))
                return False
            if not snapshot_matches(self._app.data, save_target):
                self._app._set_flash_message(tr(SAVE_TARGET_CHANGED_MESSAGE), auto_clear=False)
                messagebox.showwarning(tr("common.save"), tr(SAVE_TARGET_CHANGED_MESSAGE))
                return False
            source_path_changed = self._save_trigger_set(path, save_plan)
            self._show_save_success(path, source_path_changed)
            return True
        except Exception as e:
            if save_target is not None and not snapshot_matches(self._app.data, save_target):
                self._show_save_target_changed()
                return False
            self._app._set_flash_message(tr("config_io.trigger_set.save_failed_flash", error=e), auto_clear=False)
            messagebox.showerror(tr("keyboard.layout.save_failed_title"), str(e))
            return False

    def _show_save_target_changed(self) -> None:
        self._app._set_flash_message(tr(SAVE_TARGET_CHANGED_MESSAGE), auto_clear=False)
        messagebox.showwarning(tr("common.save"), tr(SAVE_TARGET_CHANGED_MESSAGE))

    def _save_trigger_set(self, path: str, save_plan: SavePlan) -> bool:
        previous_path = str(self._app.dirty_tracker.trigger_set_source_path or "").strip()
        parent_refs = self._shared_keymap_source_paths()
        parent_path = parent_refs[0] if parent_refs else ""
        triggers, _payload = self._app.config_service.save_trigger_set_file(
            path, self._app.data, config_root=self._app.config_root,
            parent_ref=parent_path, parent_refs=parent_refs, save_plan=save_plan,
            keymap_set_path=self._app.keymap_set_path or "",
        )
        self._app.config_service.record_saved_trigger_set_vacated(
            self._app.data,
            triggers,
            previous_path=previous_path,
            new_path=path,
            keymap_set_path=self._app.keymap_set_path or "",
            config_root=self._app.config_root,
        )
        self._apply_saved_trigger_set(triggers, path)
        source_path_changed = self._path_changed(previous_path, path)
        if source_path_changed:
            for member in trigger_set_members(self._app.data):
                self._app.dirty_tracker.mark_keymap_dirty(member)
            self._app.dirty_tracker.set_dirty(True)
        self._app.dirty_tracker.sync_dirty_state()
        return source_path_changed

    def _shared_keymap_source_paths(self) -> list[str]:
        service = self._app.config_service
        paths = []
        for member in trigger_set_members(self._app.data):
            source_path = str(member.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
            if not source_path:
                continue
            resolved_path = service.resolve_config_path(source_path, self._app.config_root)
            if os.path.exists(resolved_path):
                paths.append(source_path)
        return paths

    def _apply_saved_trigger_set(self, triggers: list[dict], path: str) -> None:
        if len(trigger_set_members(self._app.data)) > 1:
            get_active_triggers(self._app.data)[:] = triggers
        else:
            set_active_triggers(self._app.data, triggers)
        self._app.dirty_tracker.set_trigger_set_source_path(self._stored_path(path))
        self._app.dirty_tracker.trigger_set_imported = False
        self._app.dirty_tracker.trigger_set_dirty = False
        self._app.trigger_panel.refresh_triggers()
        self._app.trigger_panel.refresh_actions()

    def _show_save_success(self, path: str, source_path_changed: bool) -> None:
        if source_path_changed:
            completion = tr("config_io.trigger_set.saved_flash_with_notice")
            info = tr("config_io.trigger_set.saved_info_with_notice", path=path)
        else:
            completion = tr("config_io.trigger_set.saved_flash")
            info = tr("config_io.trigger_set.saved_info", path=path)
        self._app._set_flash_message(completion)
        messagebox.showinfo(tr("common.save"), info)

    def _path_changed(self, previous: str, current: str) -> bool:
        return self._app.config_service.canonical_path(
            previous, self._app.config_root
        ) != self._app.config_service.canonical_path(current, self._app.config_root)

    def _collect_sequence_save_plan(self, path: str) -> SavePlan | None:
        owner = trigger_set_owner(self._app.data)
        owner_id = normalize_identifier(str(owner.get("id") or ""))
        if not owner_id:
            return SavePlan()
        scoped_data = {**self._app.data, "keymaps": [owner], "active_keymap_id": owner_id}
        confirmed = SavePlan(entries=(ChildSaveEntry(CHILD_TRIGGER_SET, owner_id, ACTION_SAVE_AS, path),))
        targets = resolve_targets(self._app, scoped_data, confirmed)
        rows = self._sequence_save_rows(scoped_data, confirmed, targets)
        choices = {} if not rows else self._app.child_save_dialog.ask_child_save_actions(
            self._token_rows(rows),
        )
        if choices is None:
            return None
        plan = confirm_recalculated_overwrites(
            self._app, scoped_data, rows, self._composite_choices(owner_id, choices),
            lambda selected: build_save_plan(
                data=scoped_data, rows=[row for row in rows if row.kind == CHILD_SEQUENCE],
                choices=selected, targets=targets, confirmed=confirmed,
                original_paths=original_source_paths(self._app, scoped_data),
            ),
            lambda needed: self._confirm_sequence_overwrites(owner_id, needed),
        )
        if plan is None:
            return None
        return SavePlan(entries=tuple(
            replace(entry, key=sequence_row_token(*split_sequence_key(entry.key)[1:]))
            for entry in plan.entries if entry.kind == CHILD_SEQUENCE
        ))

    def _sequence_save_rows(self, data: dict, plan: SavePlan, targets: dict) -> list:
        rows = collect_child_save_rows(
            data=data, dirty_tracker=self._app.dirty_tracker,
            config_service=self._app.config_service, config_root=self._app.config_root,
            keymap_set_path=self._app.keymap_set_path, save_plan=plan,
        )
        return retarget_rows(
            self._app, data, [row for row in rows if row.kind == CHILD_SEQUENCE], targets,
        )

    @staticmethod
    def _token_rows(rows: list) -> list:
        return [replace(row, key=sequence_row_token(*split_sequence_key(row.key)[1:]))
                for row in rows]

    @staticmethod
    def _composite_choices(owner_id: str, choices: dict) -> dict:
        return {(kind, compose_sequence_key(owner_id, *split_sequence_row_token(key))): value
                for (kind, key), value in choices.items()}

    def _confirm_sequence_overwrites(self, owner_id: str, rows: list) -> dict | None:
        rows = [row for row in rows if row.kind == CHILD_SEQUENCE]
        if not rows:
            return {}
        replacements = self._app.child_save_dialog.confirm_recalculated_overwrite(
            self._token_rows(rows),
        )
        return None if replacements is None else self._composite_choices(owner_id, replacements)

    def _default_trigger_set_stem(self) -> str:
        owner = trigger_set_owner(self._app.data)
        parent_path = owner.get(self._app.config_service.INTERNAL_KEYMAP_SOURCE_PATH)
        return self._app.paths.filename_stem(str(parent_path or "")) or "trigger_set"

    def load_trigger_set_file(self) -> None:
        if not self._app.keymap_set_io.confirm_save_if_dirty(tr("config_io.trigger_set.load_action")):
            return
        path = filedialog.askopenfilename(
            title=tr("config_io.trigger_set.load_title"),
            initialdir=self._app.paths.json_dialog_initial_dir(self._app.paths.preferred_trigger_sets_dir()),
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            self._apply_loaded_trigger_set(path)
        except Exception as e:
            self._app._set_flash_message(tr("config_io.trigger_set.load_failed_flash", error=e), auto_clear=False)
            messagebox.showerror(tr("config_io.common.load_failed_title"), str(e))

    def _apply_loaded_trigger_set(self, path: str) -> None:
        existing = self._existing_trigger_set(path)
        triggers = self._load_or_reuse_trigger_set(path, existing)
        ensure_active_triggers(self._app.data)
        active_id = str(self._app.data.get("active_keymap_id") or "")
        active = self._app.keymap_service.find_keymap(self._app.data, active_id)
        if active is None:
            raise ValueError(tr("config_io.trigger_set.no_load_keymap"))
        joins_existing_set = existing is not None and not any(
            member is active
            for member in trigger_set_members(self._app.data, str(existing[1].get("id") or ""))
        )
        previous_path = str(active.get(self._app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "")
        self._app.config_service.record_vacated_trigger_set_replacement(
            self._app.data,
            previous_path=previous_path,
            new_path=path,
            keymap_set_path=self._app.keymap_set_path or "",
            config_root=self._app.config_root,
        )
        set_active_triggers(self._app.data, triggers)
        stored_path = self._stored_path(path)
        self._app.dirty_tracker.set_trigger_set_source_path(stored_path, key=active_id)
        refs = existing[1].get(self._app.config_service.INTERNAL_TRIGGER_SET_PARENT_REFS) if existing else (
            self._app.config_service.read_parent_refs(path)
        )
        self._apply_loaded_trigger_refs(active_id, refs)
        self._sync_loaded_trigger_set_state(active_id, existing=existing[1] if existing else None)
        if joins_existing_set:
            self._app.dirty_tracker.mark_trigger_set_dirty(active_id)
        if self._path_changed(previous_path, stored_path):
            self._app.dirty_tracker.mark_keymap_dirty(active)
        self._refresh_after_load(path)

    def _existing_trigger_set(self, path: str) -> tuple[list[dict], dict] | None:
        target = self._app.config_service.canonical_path(path, self._app.config_root)
        for owner, _, triggers in iter_trigger_sets(self._app.data):
            source = owner.get(self._app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH)
            if source and self._app.config_service.canonical_path(
                source, self._app.config_root
            ) == target:
                return triggers, owner
        return None

    def _load_or_reuse_trigger_set(
        self, path: str, existing: tuple[list[dict], dict] | None,
    ) -> list[dict]:
        if existing is not None:
            return existing[0]
        return self._app.config_service.load_trigger_set_file(
            path, config_root=self._app.config_root, imported=True,
        )

    def _stored_path(self, path: str) -> str:
        if not self._app.config_root:
            return path
        return self._app.config_service.to_config_relative_or_absolute(
            path, self._app.config_root
        )

    def _apply_loaded_trigger_refs(self, key: str, refs: list[str] | None) -> None:
        refs_key = self._app.config_service.INTERNAL_TRIGGER_SET_PARENT_REFS
        for member in trigger_set_members(self._app.data, key):
            if refs is None:
                member.pop(refs_key, None)
            else:
                member[refs_key] = refs

    def _sync_loaded_trigger_set_state(self, key: str, *, existing: dict | None) -> None:
        if existing is None:
            self._app.dirty_tracker.trigger_set_imported = True
            self._app.dirty_tracker.trigger_set_dirty = False
            return
        for member in trigger_set_members(self._app.data, key):
            member[INTERNAL_TRIGGER_SET_DIRTY] = bool(existing.get(INTERNAL_TRIGGER_SET_DIRTY, False))
            member[INTERNAL_TRIGGER_SET_IMPORTED] = bool(existing.get(INTERNAL_TRIGGER_SET_IMPORTED, False))

    def _refresh_after_load(self, path: str) -> None:
        self._app.state.reset_indices()
        self._app._selected_trigger_idx = 0
        self._app.trigger_panel.refresh_triggers()
        self._app.trigger_panel.refresh_actions()
        self._app.dirty_tracker.set_dirty(True)
        self._app._set_flash_message(tr("config_io.trigger_set.loaded_flash"))
        messagebox.showinfo(tr("keymap_set_history.load_action"), tr("config_io.trigger_set.loaded_info", path=path))
