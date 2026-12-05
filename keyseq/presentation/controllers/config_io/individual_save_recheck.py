import os
from collections.abc import Callable

from keyseq.application.save_plan import (
    ACTION_SAVE, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET,
    SavePlan, compose_sequence_key, sequence_rows, split_sequence_key,
)
from keyseq.domain.config import normalize_identifier
from keyseq.domain.keymap_triggers import iter_trigger_sets
from keyseq.presentation.controllers.config_io.child_save_plan import build_child_rows
from keyseq.presentation.controllers.config_io.child_save_rows import (
    SHARE_SOLE, ChildSaveRow, build_row,
)


def resolve_targets(app, data: dict, plan: SavePlan) -> dict:
    return app.config_service.resolve_child_save_targets(
        data, config_root=app.config_root, keymap_set_path=app.keymap_set_path,
        save_plan=plan, reservation_runtime=app.data,
    )


def original_source_paths(app, data: dict) -> dict[tuple[str, str], str]:
    service = app.config_service
    sources = [
        ((CHILD_KEYMAP, normalize_identifier(str(item["id"]))),
         item.get(service.INTERNAL_KEYMAP_SOURCE_PATH))
        for item in data.get("keymaps", [])
    ]
    for owner, _, triggers in iter_trigger_sets(data):
        owner_id = str(owner["id"])
        sources.append(((CHILD_TRIGGER_SET, owner_id),
                        owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH)))
        sources.extend(
            ((CHILD_SEQUENCE, compose_sequence_key(owner_id, key, occurrence)),
             trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH))
            for trigger, key, occurrence in sequence_rows(triggers)
        )
    return {
        child_id: service.resolve_config_path(str(source), app.config_root)
        for child_id, source in sources if source
    }


def _source_ids(app, data: dict) -> set[tuple[str, str]]:
    service = app.config_service
    result = set()
    for owner, _, triggers in iter_trigger_sets(data):
        owner_id = normalize_identifier(str(owner["id"]))
        if not owner_id:
            continue
        if str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "").strip():
            result.add((CHILD_TRIGGER_SET, owner_id))
        for trigger, key, occurrence in sequence_rows(triggers):
            if str(trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip():
                result.add((CHILD_SEQUENCE, compose_sequence_key(owner_id, key, occurrence)))
    return result


def retarget_rows(app, data: dict, rows: list, targets: dict) -> list[ChildSaveRow]:
    sources = _source_ids(app, data)
    legacy = data.get(app.config_service.INTERNAL_LEGACY_TRIGGER_SET, {})
    migrated_id = (
        normalize_identifier(str(legacy.get("keymap_id") or ""))
        if legacy.get("state") == "migrated"
        else ""
    )
    result = []
    for row in rows:
        target_path = targets[(row.kind, row.key)]
        if app.config_service.canonical_path(
            row.target_path, app.config_root,
        ) == app.config_service.canonical_path(target_path, app.config_root):
            result.append(row)
            continue
        parent_id = (CHILD_TRIGGER_SET, split_sequence_key(row.key)[0]) if (
            row.kind == CHILD_SEQUENCE
        ) else (CHILD_KEYMAP, row.key)
        parent = app.config_service.to_config_relative_or_absolute(
            targets[parent_id], app.config_root,
        )
        result.append(build_row(
            kind=row.kind, key=row.key, display_name=row.display_name,
            target_path=target_path, current_parent=parent,
            config_service=app.config_service, config_root=app.config_root,
            has_source_path=(row.kind, row.key) in sources, allow_skip=row.allow_skip,
            migration_parent_path=(app.keymap_set_path
                                   if row.kind == CHILD_TRIGGER_SET and row.key == migrated_id
                                   else ""),
        ))
    return result


def _needed_rows(app, data: dict, rows: list, plan: SavePlan, targets: dict, seen: set) -> list:
    changed = []

    def canonical(path):
        return app.config_service.canonical_path(path, app.config_root)

    for row in rows:
        child_id = (row.kind, row.key)
        entry = plan.entry_for(*child_id)
        target = targets[child_id]
        if (entry is not None and entry.action == ACTION_SAVE
                and canonical(row.target_path) != canonical(target)
                and os.path.exists(target)
                and (*child_id, canonical(target)) not in seen):
            changed.append(row)
    changed_rows = retarget_rows(app, data, changed, targets)
    changed_rows += _unlisted_overwrite_rows(app, data, rows, plan, targets, seen)
    return [row for row in changed_rows if row.share_state != SHARE_SOLE]


def _unlisted_overwrite_rows(app, data, rows, plan, targets, seen) -> list:
    def canonical(path):
        return app.config_service.canonical_path(path, app.config_root)

    listed = {(row.kind, row.key) for row in rows}
    child_ids = {(entry.kind, entry.key) for entry in plan.entries
                 if entry.action == ACTION_SAVE and (entry.kind, entry.key) not in listed}
    candidates = build_child_rows(
        data, child_ids, targets, config_service=app.config_service,
        config_root=app.config_root, keymap_set_path=app.keymap_set_path,
    )
    sources = original_source_paths(app, data)
    return [
        row for row in candidates if os.path.exists(row.target_path)
        and ((row.kind, row.key) not in sources
             or canonical(sources[(row.kind, row.key)]) != canonical(row.target_path))
        and (row.kind, row.key, canonical(row.target_path)) not in seen
    ]


def confirm_recalculated_overwrites(
    app, data: dict, rows: list, choices: dict, rebuild: Callable[[dict], SavePlan],
    confirm: Callable[[list], dict | None] | None = None,
) -> SavePlan | None:
    seen: set[tuple[str, str, str]] = set()
    plan = rebuild(choices)
    plan_rows = rows if isinstance(rows, list) else list(rows)
    row_ids = {(row.kind, row.key) for row in rows}
    row_ids.update((entry.kind, entry.key) for entry in plan.entries)
    for _ in range(len(row_ids) + 1):
        targets = resolve_targets(app, data, plan)
        needed = _needed_rows(app, data, plan_rows, plan, targets, seen)
        if not needed:
            return plan
        seen.update((row.kind, row.key, app.config_service.canonical_path(
            row.target_path, app.config_root)) for row in needed)
        replacements = (confirm or app.child_save_dialog.confirm_recalculated_overwrite)(needed)
        if replacements is None:
            return None
        choices = {**choices, **replacements}
        known = {(row.kind, row.key) for row in plan_rows}
        plan_rows.extend(row for row in needed if (row.kind, row.key) not in known)
        plan = rebuild(choices)
    return None
