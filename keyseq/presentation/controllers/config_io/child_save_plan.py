from __future__ import annotations

import os
from copy import deepcopy
from typing import Any, Mapping, Sequence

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
    SavePlanError,
    compose_sequence_key,
    sequence_rows,
)
from keyseq.domain.keymap_triggers import INTERNAL_TRIGGER_SET_DIRTY, iter_trigger_sets
from keyseq.domain.config import normalize_identifier
from keyseq.presentation.controllers.config_io.child_save_rows import (
    ChildSaveRow, _append_keymap_save_rows, _append_trigger_set_save_rows,
)
from keyseq.shared.i18n import tr


Choice = tuple[str, str]
ChildId = tuple[str, str]


def build_child_rows(
    data: dict[str, Any], child_ids: set[ChildId],
    targets: Mapping[ChildId, str], *, config_service, config_root: str,
    keymap_set_path: str, relocation: RelocationPlan | None = None,
) -> list[ChildSaveRow]:
    """Build requested rows using list formatting without changing runtime dirtiness."""
    if not child_ids:
        return []
    row_data = deepcopy(data)
    for keymap in row_data.get("keymaps", []):
        keymap[config_service.INTERNAL_KEYMAP_DIRTY] = True
    for owner, _, triggers in iter_trigger_sets(row_data):
        owner[INTERNAL_TRIGGER_SET_DIRTY] = True
        for trigger, _, _ in sequence_rows(triggers):
            trigger[config_service.INTERNAL_SEQUENCE_DIRTY] = True
    result = []
    parent = config_service.to_config_relative_or_absolute(keymap_set_path, config_root)
    _append_keymap_save_rows(
        result, row_data, targets, "", parent, config_service, config_root, relocation,
    )
    _append_trigger_set_save_rows(
        result, row_data, targets, "", "", keymap_set_path,
        config_service, config_root, relocation,
    )
    return [row for row in result if (row.kind, row.key) in child_ids]


def build_save_plan(
    *,
    data: dict[str, Any],
    rows: Sequence[Any],
    choices: Mapping[ChildId, Choice],
    targets: Mapping[ChildId, str],
    confirmed: SavePlan | None = None,
    original_paths: Mapping[ChildId, str] | None = None,
) -> SavePlan:
    """一覧選択、確定済み操作、未変更既定の優先順で保存計画を作る。"""
    choices_by_child = _choices_by_child(rows, choices)
    entries = [
        _entry_for(CHILD_KEYMAP, key, choices_by_child, targets, confirmed, original_paths)
        for key in _keymap_ids(data)
    ]
    entries.extend(
        _entry_for(CHILD_TRIGGER_SET, str(owner["id"]), choices_by_child, targets, confirmed, original_paths)
        for owner, _, _ in iter_trigger_sets(data)
        if (CHILD_TRIGGER_SET, str(owner["id"])) in targets
    )
    entries.extend(
        _entry_for(CHILD_SEQUENCE, key, choices_by_child, targets, confirmed, original_paths)
        for key in _sequence_keys(data)
    )
    legacy = data.get("_legacy_trigger_set", {})
    if legacy.get("state") == "migrated":
        migrated_id = str(legacy.get("keymap_id") or "")
        for index, entry in enumerate(entries):
            if entry.kind in {CHILD_KEYMAP, CHILD_TRIGGER_SET} and entry.key == migrated_id:
                if choices_by_child.get((entry.kind, entry.key), (None, ""))[0] == ACTION_SKIP:
                    raise SavePlanError(tr("config_io.child_save.skip_migrated_error"))
                if entry.action == ACTION_SKIP:
                    entries[index] = ChildSaveEntry(entry.kind, entry.key, ACTION_SAVE)
    return SavePlan(entries=tuple(entries))


def _choices_by_child(
    rows: Sequence[Any], choices: Mapping[ChildId, Choice]
) -> dict[ChildId, Choice]:
    result: dict[ChildId, Choice] = {}
    for row in rows:
        child_id = (str(row.kind), str(row.key))
        if child_id not in choices:
            raise ValueError(
                tr(
                    "config_io.child_save.action_missing_error",
                    kind=child_id[0],
                    key=child_id[1],
                )
            )
        result[child_id] = choices[child_id]
    return result


def _entry_for(
    kind: str,
    key: str,
    choices: Mapping[ChildId, Choice],
    targets: Mapping[ChildId, str],
    confirmed: SavePlan | None,
    original_paths: Mapping[ChildId, str] | None,
) -> ChildSaveEntry:
    child_id = (kind, key)
    choice = choices.get(child_id)
    if choice is not None:
        action, target_path = choice
        return ChildSaveEntry(kind, key, action, target_path if action == ACTION_SAVE_AS else "")
    confirmed_entry = confirmed.entry_for(kind, key) if confirmed is not None else None
    if confirmed_entry is not None:
        return confirmed_entry
    original_path = (original_paths or {}).get(child_id, targets[child_id])
    action = ACTION_SKIP if os.path.exists(original_path) else ACTION_SAVE
    return ChildSaveEntry(kind, key, action)


def _keymap_ids(data: dict[str, Any]) -> list[str]:
    keymaps = data.get("keymaps", [])
    if not isinstance(keymaps, list):
        return []
    return _unique_normalized_keys(keymap.get("id") for keymap in keymaps if isinstance(keymap, dict))


def _sequence_keys(data: dict[str, Any]) -> list[str]:
    return [
        compose_sequence_key(str(owner["id"]), key, occurrence)
        for owner, _, triggers in iter_trigger_sets(data)
        for _, key, occurrence in sequence_rows(triggers)
    ]

def _unique_normalized_keys(values) -> list[str]:
    result: list[str] = []
    for value in values:
        key = normalize_identifier(str(value or ""))
        if key and key not in result:
            result.append(key)
    return result
