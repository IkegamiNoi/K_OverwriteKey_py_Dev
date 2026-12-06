from __future__ import annotations

import os
from typing import Any

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET, SavePlan,
    compose_sequence_key, sequence_rows,
)
from keyseq.domain.keymap_triggers import iter_trigger_sets
from keyseq.domain.config import normalize_identifier

from . import save_path_resolution


def reserve_sources(
    service: Any, items: list[tuple[str, dict[str, Any]]], source_key: str,
    directory: str, config_root: str, save_plan: SavePlan, kind: str,
    relocate_existing: bool,
    active_ids: set[str] | None = None,
    reserved: save_path_resolution.PathReservations | None = None,
) -> save_path_resolution.PathReservations:
    if reserved is None:
        reserved = save_path_resolution.PathReservations()
    for path in used_save_as_paths(service, save_plan, config_root, kind):
        save_path_resolution.mark_used_path(path, reserved, kind, explicit=True)
    for child_id, item in items:
        source = str(item.get(source_key) or "").strip()
        if not source:
            continue
        path = service._resolve_config_relative_path(source, config_root)
        canonical = service.canonical_path(path, config_root)
        child_ref = (kind, child_id)
        reserved.setdefault(canonical, set()).add(child_ref)
        entry = save_plan.entry_for(kind, child_id)
        relocated = relocate_existing and save_path_resolution.is_relocated_source(
            service, source, directory, config_root,
        )
        if (not relocated and (active_ids is None or child_id in active_ids)
                and (entry is None or entry.action == ACTION_SAVE)):
            reserved.overwrite_owners.setdefault(canonical, set()).add(child_ref)
    return reserved


def reserve_existing_children(
    service: Any, runtime: dict[str, Any], config_root: str, split_base_dir: str,
    save_plan: SavePlan, relocate_existing: bool,
    target_runtime: dict[str, Any] | None = None,
) -> save_path_resolution.PathReservations:
    target = target_runtime if target_runtime is not None else runtime
    reserved = reserve_sources(
        service, [(normalize_identifier(item.get("id", "")), item)
                  for item in runtime.get("keymaps", [])
                  if isinstance(item, dict) and isinstance(item.get("id"), str)],
        service.INTERNAL_KEYMAP_SOURCE_PATH,
        os.path.join(split_base_dir, "keymaps") if split_base_dir else "", config_root,
        save_plan, CHILD_KEYMAP, relocate_existing,
        {normalize_identifier(item.get("id", ""))
         for item in target.get("keymaps", [])
         if isinstance(item, dict) and isinstance(item.get("id"), str)},
    )
    groups, active_ids = _reservation_groups(runtime, target_runtime)
    reserve_sources(
        service, [(key, owner) for key, owner, _ in groups], service.INTERNAL_TRIGGER_SET_SOURCE_PATH,
        os.path.join(split_base_dir, "trigger_sets") if split_base_dir else "", config_root,
        save_plan, CHILD_TRIGGER_SET, relocate_existing, active_ids, reserved,
    )
    reserve_sources(
        service, [(compose_sequence_key(owner_id, key, occurrence), row)
                  for owner_id, _, rows in groups for row, key, occurrence in sequence_rows(rows)],
        service.INTERNAL_SEQUENCE_SOURCE_PATH,
        os.path.join(split_base_dir, "sequences") if split_base_dir else "", config_root,
        save_plan, CHILD_SEQUENCE, relocate_existing,
        {compose_sequence_key(owner_id, key, occurrence)
         for owner_id, _, rows in groups if owner_id in active_ids
         for _, key, occurrence in sequence_rows(rows)},
        reserved,
    )
    return reserved


def _reservation_groups(
    runtime: dict[str, Any], target_runtime: dict[str, Any] | None,
) -> tuple[list[tuple[str, dict[str, Any], list]], set[str]]:
    targets = list(iter_trigger_sets(target_runtime if target_runtime is not None else runtime))
    owners = {str(member["id"]): str(owner["id"])
              for owner, members, _ in targets for member in members}
    groups = []
    for owner, members, rows in iter_trigger_sets(runtime):
        key = next((owners[str(member["id"])] for member in members
                    if str(member["id"]) in owners), str(owner["id"]))
        groups.append((key, owner, rows))
    return groups, set(owners.values())


def release_reserved_source(
    service: Any, source: str, config_root: str,
    reserved: save_path_resolution.PathReservations, child_id: save_path_resolution.ChildRef,
) -> None:
    if not source:
        return
    canonical = service.canonical_path(service._resolve_config_relative_path(source, config_root), config_root)
    reserved.get(canonical, set()).discard(child_id)


def used_save_as_paths(
    service: Any,
    save_plan: SavePlan,
    config_root: str,
    child_kind: str,
) -> set[str]:
    return {
        service.canonical_path(entry.target_path, config_root)
        for entry in save_plan.entries
        if entry.kind == child_kind and entry.action == ACTION_SAVE_AS and entry.target_path
    }
