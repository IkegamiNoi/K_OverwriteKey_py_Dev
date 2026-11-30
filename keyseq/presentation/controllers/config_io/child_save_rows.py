from __future__ import annotations

import os
from dataclasses import dataclass

from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    RelocationPlan,
    SavePlan,
    compose_sequence_key,
    sequence_rows,
)
from keyseq.domain.keymap_triggers import iter_trigger_sets, INTERNAL_TRIGGER_SET_DIRTY
from keyseq.domain.config import normalize_identifier
from keyseq.presentation.child_kind_labels import parent_kind_label
from keyseq.shared.i18n import tr


SHARE_UNKNOWN = "unknown"
SHARE_SOLE = "sole"
SHARE_SHARED = "shared"
SHARE_OTHER_PARENT = "other"
SHARE_NEW = "new"
SHARE_NEW_COLLIDES = "new_collides"


@dataclass(frozen=True)
class ChildSaveRow:
    kind: str
    key: str
    display_name: str
    target_path: str
    share_state: str
    share_text: str
    default_action: str
    allow_skip: bool = True


def judge_share_state(
    parent_refs,
    current_parent,
    *,
    target_exists,
    config_service=None,
    config_root: str = "",
) -> str:
    if not target_exists:
        return SHARE_NEW
    if not current_parent or not parent_refs:
        return SHARE_UNKNOWN

    canonicalize = (
        (lambda value: config_service.canonical_path(value, config_root))
        if config_service is not None
        else (lambda value: str(value).strip().replace("\\", "/"))
    )
    canonical_current = canonicalize(current_parent)
    canonical_refs: list[str] = []
    for ref in parent_refs:
        if not isinstance(ref, str):
            continue
        canonical_ref = canonicalize(ref)
        if canonical_ref and canonical_ref not in canonical_refs:
            canonical_refs.append(canonical_ref)
    if not canonical_refs:
        return SHARE_UNKNOWN
    if canonical_current not in canonical_refs:
        return SHARE_OTHER_PARENT
    if len(canonical_refs) == 1:
        return SHARE_SOLE
    return SHARE_SHARED


def share_text_for(share_state, ref_count, kind) -> str:
    if share_state == SHARE_NEW_COLLIDES:
        return tr("config_io.child_save.share.new_collides")
    if share_state == SHARE_NEW:
        return tr("menu.file.new")
    if share_state == SHARE_SOLE:
        parent_name = parent_kind_label(kind)
        return tr(
            "config_io.child_save.share.sole",
            parent=parent_name,
        )
    if share_state == SHARE_SHARED:
        parent_name = parent_kind_label(kind)
        return tr(
            "config_io.child_save.share.shared",
            count=ref_count,
            parent=parent_name,
        )
    if share_state == SHARE_OTHER_PARENT:
        parent_name = parent_kind_label(kind)
        return tr(
            "config_io.child_save.share.other_parent",
            parent=parent_name,
        )
    return tr("config_io.child_save.share.unknown")


def default_action_for(share_state) -> str:
    if share_state in (SHARE_UNKNOWN, SHARE_OTHER_PARENT, SHARE_NEW_COLLIDES):
        return ACTION_SAVE_AS
    return ACTION_SAVE


def _migrated_keymap_id(data, config_service) -> str:
    legacy = data.get(config_service.INTERNAL_LEGACY_TRIGGER_SET, {})
    return (
        normalize_identifier(str(legacy.get("keymap_id") or ""))
        if legacy.get("state") == "migrated"
        else ""
    )


def _relocation_state(relocation: RelocationPlan | None, kind: str, key: str) -> tuple[bool, bool]:
    child_id = (kind, key)
    moved = relocation is not None and child_id in relocation.moved
    required = moved or (relocation is not None and child_id in relocation.required_parents)
    return moved, required


def _append_keymap_save_rows(
    rows: list[ChildSaveRow], data, targets, migrated_id: str,
    keymap_parent, config_service, config_root, relocation: RelocationPlan | None = None,
) -> None:
    keymaps = data.get("keymaps", [])
    if isinstance(keymaps, list):
        for keymap in keymaps:
            if not isinstance(keymap, dict):
                continue
            source_path = str(keymap.get(config_service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
            key = normalize_identifier(str(keymap.get("id") or ""))
            moved, required = _relocation_state(relocation, CHILD_KEYMAP, key)
            if not keymap.get(config_service.INTERNAL_KEYMAP_DIRTY, False) and source_path and not required:
                continue
            target_path = targets.get((CHILD_KEYMAP, key))
            if not key or not target_path:
                continue
            rows.append(
                build_row(
                    kind=CHILD_KEYMAP,
                    allow_skip=key != migrated_id and not required,
                    key=key,
                    display_name=str(keymap.get("label") or "").strip() or key,
                    target_path=target_path,
                    current_parent=keymap_parent,
                    config_service=config_service,
                    config_root=config_root,
                    has_source_path=bool(source_path) and not moved,
                )
            )


def _append_trigger_set_save_rows(
    rows: list[ChildSaveRow], data, targets, migrated_id: str,
    migration_source_path, keymap_set_path, config_service, config_root,
    relocation: RelocationPlan | None = None,
) -> None:
    for owner, _, triggers in iter_trigger_sets(data):
        owner_id = normalize_identifier(str(owner.get("id") or ""))
        if not owner_id:
            continue
        owner_name = str(owner.get("label") or owner_id)
        trigger_target = targets.get((CHILD_TRIGGER_SET, owner_id))
        source_path = str(owner.get(config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "").strip()
        is_migrated = owner_id == migrated_id
        _append_trigger_set_row(
            rows, owner, triggers, owner_id, owner_name, trigger_target, source_path, is_migrated,
            targets, migration_source_path, keymap_set_path, config_service, config_root,
            relocation,
        )
        _append_sequence_rows(
            rows, triggers, owner_id, owner_name, trigger_target,
            targets, config_service, config_root, relocation,
        )


def _append_trigger_set_row(
    rows: list[ChildSaveRow], owner, triggers, owner_id: str, owner_name: str,
    trigger_target, source_path: str, is_migrated: bool, targets,
    migration_source_path, keymap_set_path, config_service, config_root,
    relocation: RelocationPlan | None = None,
) -> None:
    moved, required = _relocation_state(relocation, CHILD_TRIGGER_SET, owner_id)
    if trigger_target and (source_path or triggers) and (
        owner.get(INTERNAL_TRIGGER_SET_DIRTY, False)
        or (not source_path and bool(triggers))
        or is_migrated
        or required
    ):
        display_name = tr(
            "config_io.child_save.name.trigger_set",
            name=owner_name,
        )
        rows.append(build_row(
            kind=CHILD_TRIGGER_SET, key=owner_id,
            display_name=display_name, target_path=trigger_target,
            allow_skip=not is_migrated and not required,
            current_parent=_stored_parent_path(config_service, targets[(CHILD_KEYMAP, owner_id)], config_root),
            config_service=config_service, config_root=config_root,
            has_source_path=bool(source_path) and not moved,
            migration_parent_path=(
                migration_source_path or keymap_set_path
            ) if is_migrated else "",
        ))


def _append_sequence_rows(
    rows: list[ChildSaveRow], triggers, owner_id: str, owner_name: str,
    trigger_target, targets, config_service, config_root,
    relocation: RelocationPlan | None = None,
) -> None:
    sequence_entries = sequence_rows(triggers)
    counts = {key: occurrence for _, key, occurrence in sequence_entries}
    positions = iter(enumerate(triggers, 1))
    for trigger, trigger_key, occurrence in sequence_entries:
        row_number = next(position for position, row in positions if row is trigger)
        source_path = str(trigger.get(config_service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
        key = compose_sequence_key(owner_id, trigger_key, occurrence)
        moved, required = _relocation_state(relocation, CHILD_SEQUENCE, key)
        if not trigger.get(config_service.INTERNAL_SEQUENCE_DIRTY, False) and source_path and not required:
            continue
        target_path = targets.get((CHILD_SEQUENCE, key))
        if not target_path:
            continue
        trigger_name = trigger.get("label") or trigger["key"]
        if counts[trigger_key] > 1:
            display_name = tr(
                "config_io.child_save.name.sequence_row",
                name=owner_name,
                trigger_name=trigger_name,
                row=row_number,
            )
        else:
            display_name = tr(
                "config_io.child_save.name.sequence",
                name=owner_name,
                trigger_name=trigger_name,
            )
        rows.append(build_row(
            kind=CHILD_SEQUENCE, key=key,
            allow_skip=not required,
            display_name=display_name,
            target_path=target_path,
            current_parent=_stored_parent_path(config_service, trigger_target, config_root),
            config_service=config_service, config_root=config_root,
            has_source_path=bool(source_path) and not moved,
        ))


def collect_child_save_rows(
    *,
    data,
    dirty_tracker,
    config_service,
    config_root,
    keymap_set_path,
    split_base_dir: str = "",
    save_plan: SavePlan | None = None,
    migration_source_path: str = "",
    relocation: RelocationPlan | None = None,
    relocate_existing: bool = False,
) -> list[ChildSaveRow]:
    if not isinstance(data, dict):
        return []

    targets = config_service.resolve_child_save_targets(
        data,
        config_root=config_root, keymap_set_path=keymap_set_path,
        split_base_dir=split_base_dir, save_plan=save_plan,
        **({"relocate_existing": True} if relocate_existing else {}),
    )
    keymap_parent = _stored_parent_path(config_service, keymap_set_path, config_root)
    rows: list[ChildSaveRow] = []
    migrated_id = _migrated_keymap_id(data, config_service)
    _append_keymap_save_rows(
        rows, data, targets, migrated_id, keymap_parent, config_service, config_root, relocation,
    )
    _append_trigger_set_save_rows(
        rows, data, targets, migrated_id, migration_source_path,
        keymap_set_path, config_service, config_root,
        relocation,
    )
    return rows


def build_row(
    *,
    kind: str,
    key: str,
    display_name: str,
    target_path: str,
    current_parent: str,
    config_service,
    config_root: str,
    has_source_path: bool,
    allow_skip: bool = True,
    migration_parent_path: str = "",
) -> ChildSaveRow:
    target_exists = os.path.exists(target_path)
    refs = config_service.read_parent_refs(target_path) if target_exists else None
    normalized_refs = _stored_parent_refs(config_service, refs, config_root)
    share_state = judge_share_state(
        normalized_refs,
        current_parent,
        target_exists=target_exists,
        config_service=config_service,
        config_root=config_root,
    )
    if kind == CHILD_TRIGGER_SET and migration_parent_path and normalized_refs:
        migration_parent = _stored_parent_path(config_service, migration_parent_path, config_root)
        if migration_parent in normalized_refs:
            share_state = judge_share_state(
                normalized_refs,
                migration_parent,
                target_exists=target_exists,
                config_service=config_service,
                config_root=config_root,
            )
    if (
        kind in (CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE)
        and target_exists
        and not has_source_path
        and share_state in (SHARE_SOLE, SHARE_SHARED)
    ):
        share_state = SHARE_NEW_COLLIDES
    return ChildSaveRow(
        kind=kind,
        key=key,
        display_name=display_name,
        target_path=target_path,
        share_state=share_state,
        share_text=share_text_for(share_state, len(normalized_refs or []), kind),
        default_action=default_action_for(share_state),
        allow_skip=allow_skip,
    )


def _stored_parent_refs(config_service, refs, config_root: str) -> list[str] | None:
    if refs is None:
        return None
    stored_refs: list[str] = []
    for ref in refs:
        stored_path = _stored_parent_path(config_service, ref, config_root)
        if stored_path and stored_path not in stored_refs:
            stored_refs.append(stored_path)
    return stored_refs


def _stored_parent_path(config_service, path, config_root: str) -> str:
    value = str(path or "").strip()
    if not value:
        return ""
    return config_service.canonical_path(value, config_root)
