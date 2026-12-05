import os

from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    ChildSaveEntry,
    RelocationPlan,
    SavePlan,
    compose_sequence_key,
    sequence_rows,
    split_sequence_key,
)
from keyseq.domain.keymap_triggers import iter_trigger_sets, trigger_set_members
from keyseq.presentation.controllers.config_io.child_save_dialog import DEPENDENCY_ABORTED
from keyseq.presentation.controllers.config_io.child_save_plan import (
    build_child_rows, build_save_plan,
)
from keyseq.presentation.controllers.config_io.child_save_rows import (
    SHARE_NEW,
    SHARE_SOLE,
    build_row,
    collect_child_save_rows,
)
from keyseq.shared.i18n import tr


class KeymapSetChildSaveCollector:
    def __init__(self, app) -> None:
        self._app = app

    def _collect_child_save_plan(
        self, save_path: str, split_base_dir: str, relocation: RelocationPlan | None = None,
    ) -> tuple[SavePlan | None, str, bool]:
        # 構成セットの保存中の子の別名保存は、この保存の構成セットの横のフォルダで判定する（暫定 70 R2）。
        self._app.child_save_dialog.base_keymap_set_path = save_path
        try:
            return self._collect_child_save_plan_with_base(save_path, split_base_dir, relocation)
        finally:
            self._app.child_save_dialog.base_keymap_set_path = ""

    def _collect_child_save_plan_with_base(
        self, save_path: str, split_base_dir: str, relocation: RelocationPlan | None,
    ) -> tuple[SavePlan | None, str, bool]:
        pending = SavePlan()
        while True:
            targets, rows = self._collect_rows_and_targets(
                save_path, split_base_dir, pending,
                **({"relocation": relocation} if relocation is not None else {}),
            )
            choices = {} if not rows else self._app.child_save_dialog.ask_child_save_actions(rows)
            if choices is None:
                return None, "", False
            plan = self._build_plan(rows=rows, choices=choices, targets=targets, confirmed=pending, relocation=relocation)
            recalculation_notice = ""
            trigger_target_changed = any(
                entry.kind == CHILD_TRIGGER_SET
                and self._trigger_target_changed(
                    entry, targets, save_path, split_base_dir, plan, relocation=relocation,
                )
                for entry in plan.entries
            )
            if self._relocation_targets_changed(
                rows, save_path, split_base_dir, plan, relocation=relocation,
            ) or trigger_target_changed:
                recalculated = self._recalculate_for_trigger_target(
                    rows=rows,
                    choices=choices,
                    confirmed=pending,
                    save_path=save_path,
                    split_base_dir=split_base_dir,
                    plan=plan,
                    relocation=relocation,
                    trigger_target_changed=trigger_target_changed,
                )
                if recalculated is None:
                    return None, "", False
                plan, targets, choices, recalculation_notice = recalculated
            deferred = set()
            while True:
                blocked = {child: keys for child, keys in self._blocked_parents(save_path, split_base_dir, plan, relocation=relocation).items() if child not in deferred}
                if not blocked:
                    return SavePlan(entries=plan.entries, allow_deferred_index=bool(deferred)), recalculation_notice, bool(deferred)
                parent_id, keys = next(iter(blocked.items()))
                parent_row = self._dependency_parent_row(
                    rows, targets, save_path, parent_id,
                    **({"relocation": relocation} if relocation is not None else {}),
                )
                action = ACTION_SAVE if parent_row.share_state in (SHARE_SOLE, SHARE_NEW) else self._app.child_save_dialog.confirm_trigger_set_dependency(
                    blocked_labels=self._blocked_labels(keys), trigger_set_row=parent_row,
                )
                if action == DEPENDENCY_ABORTED:
                    return None, "", False
                if not action:
                    if not rows:
                        return None, "", False
                    pending = SavePlan()
                    break
                if action == ACTION_SKIP:
                    deferred.add(parent_id)
                    continue
                if action == ACTION_SAVE and parent_id[0] == CHILD_TRIGGER_SET:
                    recalculation_notice = "\n".join(filter(None, (recalculation_notice, tr("config_io.keymap_set.trigger_set_saved_notice"))))
                target = self._app.child_save_dialog.trigger_set_save_as_path if action == ACTION_SAVE_AS else ""
                replacement = ChildSaveEntry(*parent_id, action, target)
                plan = SavePlan(entries=tuple(replacement if (entry.kind, entry.key) == parent_id else entry for entry in plan.entries))
                choices = {**choices, parent_id: (action, target)}
                trigger_target_changed = (
                    parent_id[0] == CHILD_TRIGGER_SET and self._trigger_target_changed(
                        replacement, targets, save_path, split_base_dir, plan,
                        relocation=relocation,
                    )
                )
                if self._relocation_targets_changed(
                    rows, save_path, split_base_dir, plan, relocation=relocation,
                    comparison_targets=targets,
                ) or trigger_target_changed:
                    recalculated = self._recalculate_for_trigger_target(
                        rows=rows, choices=choices, confirmed=plan, plan=plan,
                        save_path=save_path, split_base_dir=split_base_dir,
                        relocation=relocation,
                        trigger_target_changed=trigger_target_changed,
                    )
                    if recalculated is None:
                        return None, "", False
                    plan, targets, choices, recalculation_notice = recalculated

    def _blocked_parents(
        self, save_path: str, split_base_dir: str, plan: SavePlan, *,
        relocation: RelocationPlan | None = None,
    ) -> dict[tuple[str, str], list[str]]:
        return self._app.config_service.find_dependency_blocked_parents(
            self._app.data, config_root=self._app.config_root, keymap_set_path=save_path,
            split_base_dir=split_base_dir, save_plan=plan,
            **({"relocate_existing": True} if relocation is not None else {}),
        )

    def _build_plan(
        self, *, rows, choices, targets, confirmed, relocation: RelocationPlan | None = None,
    ) -> SavePlan:
        return build_save_plan(
            data=self._app.data,
            rows=rows,
            choices=choices,
            targets=targets,
            confirmed=confirmed,
            original_paths=self._original_source_paths(relocation),
        )

    def _original_source_paths(
        self, relocation: RelocationPlan | None,
    ) -> dict[tuple[str, str], str]:
        service = self._app.config_service
        sources = [
            ((CHILD_KEYMAP, str(item["id"])), item.get(service.INTERNAL_KEYMAP_SOURCE_PATH))
            for item in self._app.data.get("keymaps", [])
        ]
        for owner, _, triggers in iter_trigger_sets(self._app.data):
            owner_id = str(owner["id"])
            sources.append(((CHILD_TRIGGER_SET, owner_id), owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH)))
            sources.extend(
                ((CHILD_SEQUENCE, compose_sequence_key(owner_id, key, occurrence)),
                 trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH))
                for trigger, key, occurrence in sequence_rows(triggers)
            )
        return {
            child_id: service.resolve_config_path(str(source), self._app.config_root)
            for child_id, source in sources
            if source and not (relocation is not None and child_id in relocation.moved)
        }

    def _collect_rows_and_targets(
        self, save_path: str, split_base_dir: str, pending: SavePlan,
        relocation: RelocationPlan | None = None,
    ):
        targets = self._app.config_service.resolve_child_save_targets(
            self._app.data,
            config_root=self._app.config_root,
            keymap_set_path=save_path,
            split_base_dir=split_base_dir,
            save_plan=pending,
            **({"relocate_existing": True} if relocation is not None else {}),
        )
        rows = collect_child_save_rows(
            data=self._app.data,
            dirty_tracker=self._app.dirty_tracker,
            config_service=self._app.config_service,
            config_root=self._app.config_root,
            keymap_set_path=save_path,
            split_base_dir=split_base_dir,
            save_plan=pending,
            migration_source_path=self._app.keymap_set_path,
            **({"relocation": relocation, "relocate_existing": True} if relocation is not None else {}),
        )
        return targets, rows

    def _recalculate_for_trigger_target(
        self, *, rows, choices, confirmed, plan, save_path: str, split_base_dir: str,
        relocation: RelocationPlan | None = None,
        trigger_target_changed: bool = False,
    ):
        plan, targets = self._rebuild_plan_with_targets(
            rows=rows,
            choices=choices,
            confirmed=confirmed,
            save_path=save_path,
            split_base_dir=split_base_dir,
            plan=plan,
            relocation=relocation,
        )
        confirmed_plan = self._confirm_recalculated_overwrites(
            rows=rows,
            choices=choices,
            targets=targets,
            save_path=save_path,
            confirmed=confirmed,
            relocation=relocation,
            split_base_dir=split_base_dir,
        )
        if confirmed_plan is None:
            return None
        plan, choices, targets = confirmed_plan
        notice = self._recalculation_notice(rows, targets) if (
            relocation is not None or trigger_target_changed
        ) else ""
        return plan, targets, choices, notice

    def _rebuild_plan_with_targets(
        self,
        *,
        rows,
        choices,
        confirmed: SavePlan,
        save_path: str,
        split_base_dir: str,
        plan: SavePlan,
        relocation: RelocationPlan | None = None,
    ) -> tuple[SavePlan, dict[tuple[str, str], str]]:
        targets = self._app.config_service.resolve_child_save_targets(
            self._app.data,
            config_root=self._app.config_root,
            keymap_set_path=save_path,
            split_base_dir=split_base_dir,
            save_plan=plan,
            **({"relocate_existing": True} if relocation is not None else {}),
        )
        return (
            self._build_plan(rows=rows, choices=choices, targets=targets, confirmed=confirmed, relocation=relocation),
            targets,
        )

    def _confirm_recalculated_overwrites(
        self,
        *,
        rows,
        choices,
        targets,
        save_path: str,
        confirmed: SavePlan,
        relocation: RelocationPlan | None = None,
        split_base_dir: str = "",
    ) -> tuple[SavePlan, dict, dict] | None:
        seen = set()
        plan = self._build_plan(rows=rows, choices=choices, targets=targets, confirmed=confirmed, relocation=relocation)
        row_ids = {(row.kind, row.key) for row in rows}
        plan_rows = list(rows)
        row_ids.update((entry.kind, entry.key) for entry in plan.entries)
        for _ in range(len(row_ids) + 1):
            recalculated_rows = self._recalculated_existing_rows(
                plan_rows, choices, targets, save_path, confirmed, relocation=relocation
            )
            candidates = self._recalculated_overwrite_rows(recalculated_rows, choices, confirmed)
            candidates += self._unlisted_overwrite_rows(plan_rows, plan, targets, save_path, relocation)
            needed = [row for row in candidates
                      if (row.kind, row.key, self._app.config_service.canonical_path(
                          row.target_path, self._app.config_root)) not in seen]
            save_as_rows = self._defaulted_save_as_rows(recalculated_rows, choices, confirmed)
            if save_as_rows:
                replacements = self._recalculated_save_as_choices(save_as_rows)
            elif not needed:
                return self._build_plan(rows=plan_rows, choices=choices, targets=targets, confirmed=confirmed, relocation=relocation), choices, targets
            else:
                seen.update((row.kind, row.key, self._app.config_service.canonical_path(row.target_path, self._app.config_root)) for row in needed)
                replacements = self._app.child_save_dialog.confirm_recalculated_overwrite(needed)
                known = {(row.kind, row.key) for row in plan_rows}
                plan_rows.extend(row for row in needed if (row.kind, row.key) not in known)
            if replacements is None:
                return None
            choices = {**choices, **replacements}
            plan, targets = self._rebuild_plan_with_targets(
                rows=plan_rows, choices=choices, confirmed=confirmed, save_path=save_path,
                split_base_dir=split_base_dir, plan=self._build_plan(rows=plan_rows, choices=choices, targets=targets, confirmed=confirmed, relocation=relocation),
                relocation=relocation,
            )
        return None

    def _recalculated_save_as_choices(self, rows) -> dict | None:
        choices = {}
        for row in rows:
            target_path = self._app.child_save_dialog._ask_save_as_path(row)
            if not target_path:
                return None
            choices[(row.kind, row.key)] = (ACTION_SAVE_AS, target_path)
        return choices

    def _unlisted_overwrite_rows(self, rows, plan, targets, save_path, relocation):
        service = self._app.config_service
        sources = self._original_source_paths(relocation)
        listed = {(row.kind, row.key) for row in rows}
        child_ids = {(entry.kind, entry.key) for entry in plan.entries
                     if entry.action == ACTION_SAVE and (entry.kind, entry.key) not in listed}
        candidates = build_child_rows(
            self._app.data, child_ids, targets, config_service=service,
            config_root=self._app.config_root, keymap_set_path=save_path,
            relocation=relocation,
        )
        return [
            row for row in candidates
            if os.path.exists(row.target_path) and row.share_state != SHARE_SOLE
            and ((row.kind, row.key) not in sources or service.canonical_path(
                sources[(row.kind, row.key)], self._app.config_root,
            ) != service.canonical_path(row.target_path, self._app.config_root))
        ]

    def _defaulted_save_as_rows(self, rows, choices, confirmed):
        return [
            row for row in rows
            if self._recalculated_choice(row, choices, confirmed)[0] == ACTION_SAVE_AS
            and not self._recalculated_choice(row, choices, confirmed)[2]
        ]

    def _recalculated_overwrite_rows(self, rows, choices, confirmed):
        return [
            row for row in rows
            if self._recalculated_choice(row, choices, confirmed)[0] == ACTION_SAVE
            and row.share_state != SHARE_SOLE
        ]

    def _recalculated_choice(self, row, choices, confirmed) -> tuple[str, str, bool]:
        selected = self._selected_recalculated_choice(row, choices, confirmed)
        if selected is not None:
            return selected[0], selected[1], True
        return row.default_action, "", False

    def _selected_recalculated_choice(self, row, choices, confirmed):
        child_id = (row.kind, row.key)
        choice = choices.get(child_id)
        if choice is not None:
            return choice
        entry = confirmed.entry_for(*child_id)
        if entry is not None:
            return entry.action, entry.target_path
        return None

    def _recalculated_existing_rows(self, rows, choices, targets, save_path: str, confirmed, *,
        relocation: RelocationPlan | None = None,
    ):
        recalculated_rows = []
        for row in rows:
            child_id = (row.kind, row.key)
            target_path = targets[child_id]
            selected = self._selected_recalculated_choice(row, choices, confirmed)
            if (selected is not None and selected[0] == ACTION_SKIP) or (
                self._app.config_service.canonical_path(row.target_path, self._app.config_root)
                == self._app.config_service.canonical_path(target_path, self._app.config_root)
            ) or not os.path.exists(target_path):
                continue
            parent_path = save_path
            if row.kind == CHILD_SEQUENCE:
                parent_path = targets[(CHILD_TRIGGER_SET, split_sequence_key(row.key)[0])]
            elif row.kind == CHILD_TRIGGER_SET:
                parent_path = targets[(CHILD_KEYMAP, row.key)]
            current_parent = self._app.config_service.to_config_relative_or_absolute(parent_path, self._app.config_root)
            recalculated_row = build_row(
                kind=row.kind,
                key=row.key,
                display_name=row.display_name,
                target_path=target_path,
                current_parent=current_parent,
                config_service=self._app.config_service,
                config_root=self._app.config_root,
                has_source_path=self._has_source_path(row.kind, row.key) and not (
                    relocation is not None and child_id in relocation.moved
                ),
            )
            recalculated_rows.append(recalculated_row)
        return recalculated_rows

    def _recalculation_notice(self, rows, targets) -> str:
        changed_sequences = sum(
            row.kind == CHILD_SEQUENCE
            and self._app.config_service.canonical_path(row.target_path, self._app.config_root)
            != self._app.config_service.canonical_path(
                targets[(row.kind, row.key)], self._app.config_root
            )
            for row in rows
        )
        return (
            tr("config_io.keymap_set.recalculated_sequences_notice", count=changed_sequences)
        )

    def _relocation_targets_changed(self, rows, save_path, split_base_dir, plan, *,
        relocation: RelocationPlan | None = None, comparison_targets=None,
    ) -> bool:
        service = self._app.config_service
        targets = service.resolve_child_save_targets(
            self._app.data, config_root=self._app.config_root,
            keymap_set_path=save_path, split_base_dir=split_base_dir,
            save_plan=plan, relocate_existing=relocation is not None,
        )
        return bool(self._unlisted_overwrite_rows(
            rows, plan, targets, save_path, relocation,
        )) or any(
            (entry := plan.entry_for(row.kind, row.key)) is not None and entry.action == ACTION_SAVE
            and service.canonical_path(
                (comparison_targets or {}).get((row.kind, row.key), row.target_path), self._app.config_root
            ) != service.canonical_path(targets[(row.kind, row.key)], self._app.config_root)
            for row in rows
        )

    def _trigger_target_changed(
        self,
        entry: ChildSaveEntry,
        targets: dict[tuple[str, str], str],
        save_path: str,
        split_base_dir: str,
        save_plan: SavePlan,
        *,
        relocation: RelocationPlan | None = None,
    ) -> bool:
        planned_targets = self._app.config_service.resolve_child_save_targets(
            self._app.data,
            config_root=self._app.config_root,
            keymap_set_path=save_path,
            split_base_dir=split_base_dir,
            save_plan=save_plan,
            **({"relocate_existing": True} if relocation is not None else {}),
        )
        current_target = targets[(CHILD_TRIGGER_SET, entry.key)]
        planned_target = planned_targets[(CHILD_TRIGGER_SET, entry.key)]
        return self._app.config_service.canonical_path(
            planned_target, self._app.config_root
        ) != self._app.config_service.canonical_path(current_target, self._app.config_root)

    def _dependency_parent_row(
        self, rows, targets, save_path: str, child_id,
        relocation: RelocationPlan | None = None,
    ):
        for row in rows:
            if (row.kind, row.key) == child_id:
                return row
        kind, key = child_id
        owner = next(item for item in self._app.data["keymaps"] if item["id"] == key)
        parent = targets[(CHILD_KEYMAP, key)] if kind == CHILD_TRIGGER_SET else save_path
        name = str(owner.get("label") or key)
        return build_row(
            kind=kind, key=key, display_name=tr("config_io.child_save.name.trigger_set", name=name) if kind == CHILD_TRIGGER_SET else name,
            target_path=targets[child_id],
            current_parent=self._app.config_service.to_config_relative_or_absolute(parent, self._app.config_root),
            config_service=self._app.config_service, config_root=self._app.config_root,
            has_source_path=self._has_source_path(kind, key) and not (
                relocation is not None and child_id in relocation.moved
            ),
        )

    def _has_source_path(self, kind: str, key: str) -> bool:
        if kind == CHILD_TRIGGER_SET:
            members = trigger_set_members(self._app.data, key)
            return bool(members and members[0].get(self._app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH))
        if kind == CHILD_KEYMAP:
            return any(item.get("id") == key and item.get(self._app.config_service.INTERNAL_KEYMAP_SOURCE_PATH) for item in self._app.data.get("keymaps", []))
        owner_id, trigger_key, occurrence = split_sequence_key(key)
        return any(
            (row_key, row_occurrence) == (trigger_key, occurrence)
            and trigger.get(self._app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH)
            for owner, _, triggers in iter_trigger_sets(self._app.data) if owner["id"] == owner_id
            for trigger, row_key, row_occurrence in sequence_rows(triggers)
        )

    def _blocked_labels(self, blocked_keys: list[str]) -> list[str]:
        labels = {}
        for owner, _, triggers in iter_trigger_sets(self._app.data):
            name = str(owner.get("label") or owner["id"])
            labels[str(owner["id"])] = tr("config_io.child_save.name.trigger_set", name=name)
            sequence_entries = sequence_rows(triggers)
            counts = {key: occurrence for _, key, occurrence in sequence_entries}
            positions = iter(enumerate(triggers, 1))
            for trigger, trigger_key, occurrence in sequence_entries:
                row_number = next(position for position, row in positions if row is trigger)
                key = compose_sequence_key(str(owner["id"]), trigger_key, occurrence)
                trigger_label = str(trigger.get("label") or trigger["key"])
                if counts[trigger_key] > 1:
                    label = tr(
                        "config_io.keymap_set.sequence_row_label",
                        name=name,
                        trigger=trigger_label,
                        row=row_number,
                    )
                else:
                    label = tr(
                        "config_io.keymap_set.sequence_label",
                        name=name,
                        trigger=trigger_label,
                    )
                labels[key] = label
        return [labels.get(key, key) for key in blocked_keys]
