from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_TRIGGER_SET
from keyseq.domain.keymap_triggers import INTERNAL_TRIGGER_SET_DIRTY, trigger_set_members
from keyseq.presentation.controllers.config_io import choice_dialog
from keyseq.shared.i18n import tr


class DeferredParentTracker:
    def __init__(self, app) -> None:
        self._app = app
        self._deferred_parents: dict[tuple[str, str], tuple[str, ...]] = {}
        self._deferred_flash: tuple[str, bool, str | None] | None = None

    def clear(self) -> None:
        self._deferred_parents.clear()

    def remember(self, kind: str, key: str) -> None:
        self._remove_resolved_deferred_parents()
        self._remember_deferred_parent(kind, key)

    def prune(self) -> None:
        self._remove_resolved_deferred_parents()

    def add_trigger_set_member(self, existing_member_id: str, new_member_id: str) -> None:
        current_members = tuple(
            str(item.get("id") or "")
            for item in trigger_set_members(self._app.data, existing_member_id)
        )
        if not current_members:
            return
        for parent, remembered in self._deferred_parents.items():
            if parent[0] == CHILD_TRIGGER_SET and any(member in remembered for member in current_members):
                self._deferred_parents[parent] = tuple(dict.fromkeys((*remembered, new_member_id)))

    def confirm_continue(self, action_name: str) -> bool:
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
                resolved = self._unresolved_trigger_set_member((kind, key)) is None
            if resolved:
                del self._deferred_parents[(kind, key)]

    def _unresolved_trigger_set_member(self, parent: tuple[str, str]) -> dict | None:
        keymaps = {str(item.get("id") or ""): item for item in self._app.data.get("keymaps", []) if isinstance(item, dict)}
        for member in self._deferred_parents[parent]:
            if member not in keymaps:
                continue
            members = trigger_set_members(self._app.data, member)
            if members and members[0].get(INTERNAL_TRIGGER_SET_DIRTY, False):
                return keymaps[member]
        return None

    def _deferred_parent_name(self, parent: tuple[str, str]) -> str:
        kind, key = parent
        if kind == CHILD_KEYMAP:
            item = next(item for item in self._app.data["keymaps"] if str(item.get("id") or "") == key)
            name = str(item.get("label") or key)
            path = item.get(self._app.config_service.INTERNAL_KEYMAP_SOURCE_PATH, "")
        else:
            representative = self._unresolved_trigger_set_member(parent)
            if representative is None:
                return ""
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
            if not members:
                return
            for parent, remembered in self._deferred_parents.items():
                if parent[0] == kind and any(member in remembered for member in members):
                    self._deferred_parents[parent] = tuple(dict.fromkeys((*remembered, *members)))
                    return
        self._deferred_parents[(kind, key)] = members

    @staticmethod
    def notice(parents) -> str:
        notice_key = (
            "config_io.keymap_set.deferred_trigger_set_notice"
            if all(kind == CHILD_TRIGGER_SET for kind, _ in parents)
            else "config_io.keymap_set.deferred_child_files_notice"
        )
        return tr(notice_key)

    def record_save(self, deferred_parents, *, completion: str, had_notice: bool, failure_reason: str | None) -> None:
        self._remove_resolved_deferred_parents()
        for kind, key in deferred_parents:
            self._remember_deferred_parent(kind, key)
        self._deferred_flash = (completion, had_notice, failure_reason)

    def _replay_deferred_flash(self) -> None:
        if self._deferred_flash is None:
            return
        completion, had_notice, failure_reason = self._deferred_flash
        if failure_reason is not None:
            self._app._set_flash_message(failure_reason, auto_clear=False)
            return
        if not had_notice and self._deferred_parents:
            completion = "\n".join((completion, self.notice(self._deferred_parents)))
        self._app._set_flash_message(completion, auto_clear=True)
