from __future__ import annotations

import os
from typing import Any

from keyseq.application.save_plan import ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET, SavePlan, compose_sequence_key, sequence_row_token, sequence_rows
from keyseq.domain.keymap_triggers import iter_trigger_sets, trigger_set_members
from keyseq.domain.config import (
    DEFAULT_KEYBOARD_LAYOUT_ID,
    DEFAULT_RUN_TO_END_DELAY_MS,
    HOOK_STOP_KEY,
    HOOK_TOGGLE_KEY,
    copy_keymap_optional_keys,
    normalize_identifier,
    normalize_key_name,
    resolve_hook_keys_individual,
    safe_deepcopy,
)
from keyseq.domain import sequence_control
from . import save_path_resolution
from .child_save_location import CHILD_SAVE_LOCATION_KEY, normalize_child_save_location


def build_split_save_payloads(service,
    runtime: dict[str, Any],
    *,
    config_root: str,
    startup_data: Any,
    startup_entry_loaded: bool = False,
    keymap_set_path: str,
    keymap_set_name_path: str = "",
    legacy_path: str,
    split_base_dir: str,
    save_plan: SavePlan,
    relocate_existing: bool = False,
    child_save_location: str = "",
    reservation_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    keymaps_dir = os.path.join(split_base_dir, "keymaps") if split_base_dir else ""
    sequences_dir = os.path.join(split_base_dir, "sequences") if split_base_dir else ""
    keymap_payloads = build_keymap_payloads(
        service, runtime, config_root=config_root, keymaps_dir=keymaps_dir,
        parent_ref=keymap_set_path, keymap_set_name_path=keymap_set_name_path,
        save_plan=save_plan, relocate_existing=relocate_existing,
        reservation_runtime=reservation_runtime,
    )
    keymap_paths_by_id = {
        str(item["id"]): str(item["path"])
        for item in keymap_payloads
        if str(item.get("id") or "").strip() and str(item.get("path") or "").strip()
    }
    startup_payload = build_startup_payload(
        service, startup_data, startup_entry_loaded=startup_entry_loaded,
        config_root=config_root, keymap_set_path=keymap_set_path,
        legacy_path=legacy_path,
    )
    trigger_sets = []
    sequence_payloads = []
    used_trigger_paths = _used_save_as_paths(service, save_plan, config_root, CHILD_TRIGGER_SET)
    used_sequence_paths = _used_save_as_paths(service, save_plan, config_root, CHILD_SEQUENCE)
    reserved_triggers, reserved_sequences = _reserve_existing_children(
        service, reservation_runtime if reservation_runtime is not None else runtime,
        config_root, split_base_dir, save_plan, relocate_existing, target_runtime=runtime,
    )
    keymaps_by_id = {item["id"]: item for item in keymap_payloads}
    for owner, members, triggers in iter_trigger_sets(runtime):
        _append_split_trigger_set_payloads(
            service, runtime, owner, members, triggers, keymaps_by_id,
            trigger_sets, sequence_payloads, config_root=config_root,
            split_base_dir=split_base_dir, sequences_dir=sequences_dir,
            save_plan=save_plan, used_trigger_paths=used_trigger_paths,
            used_sequence_paths=used_sequence_paths, relocate_existing=relocate_existing,
            reserved_triggers=reserved_triggers, reserved_sequences=reserved_sequences,
        )
    keymap_set_payload = build_keymap_set_payload(
        service, runtime, keymap_paths_by_id, config_root=config_root, trigger_set_path="",
        child_save_location=child_save_location,
    )
    serialized_keymaps = _serialize_split_keymap_payloads(keymap_payloads)
    return {
        "startup": startup_payload,
        "keymap_set": keymap_set_payload,
        "trigger_sets": trigger_sets,
        "keymaps": serialized_keymaps,
        "sequences": sequence_payloads,
    }


def _reserve_sources(
    service: Any, items: list[tuple[str, dict[str, Any]]], source_key: str,
    directory: str, config_root: str, save_plan: SavePlan, kind: str,
    relocate_existing: bool,
    active_ids: set[str] | None = None,
) -> save_path_resolution.PathReservations:
    reserved = save_path_resolution.PathReservations()
    reserved.explicit_only_paths.update(_used_save_as_paths(service, save_plan, config_root, kind))
    for child_id, item in items:
        source = str(item.get(source_key) or "").strip()
        if not source:
            continue
        path = service._resolve_config_relative_path(source, config_root)
        canonical = service.canonical_path(path, config_root)
        reserved.setdefault(canonical, set()).add(child_id)
        entry = save_plan.entry_for(kind, child_id)
        relocated = relocate_existing and save_path_resolution.is_relocated_source(
            service, source, directory, config_root,
        )
        if (not relocated and (active_ids is None or child_id in active_ids)
                and (entry is None or entry.action == ACTION_SAVE)):
            reserved.overwrite_owners.setdefault(canonical, set()).add(child_id)
    return reserved


def _reserve_existing_children(
    service: Any, runtime: dict[str, Any], config_root: str, split_base_dir: str,
    save_plan: SavePlan, relocate_existing: bool,
    target_runtime: dict[str, Any] | None = None,
) -> tuple[save_path_resolution.PathReservations, save_path_resolution.PathReservations]:
    groups, active_ids = _reservation_groups(runtime, target_runtime)
    triggers = _reserve_sources(
        service, [(key, owner) for key, owner, _ in groups], service.INTERNAL_TRIGGER_SET_SOURCE_PATH,
        os.path.join(split_base_dir, "trigger_sets") if split_base_dir else "", config_root,
        save_plan, CHILD_TRIGGER_SET, relocate_existing, active_ids,
    )
    sequences = _reserve_sources(
        service, [(compose_sequence_key(owner_id, key, occurrence), row)
                  for owner_id, _, rows in groups for row, key, occurrence in sequence_rows(rows)],
        service.INTERNAL_SEQUENCE_SOURCE_PATH,
        os.path.join(split_base_dir, "sequences") if split_base_dir else "", config_root,
        save_plan, CHILD_SEQUENCE, relocate_existing,
        {compose_sequence_key(owner_id, key, occurrence)
         for owner_id, _, rows in groups if owner_id in active_ids
         for _, key, occurrence in sequence_rows(rows)},
    )
    return triggers, sequences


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


def _release_reserved_source(
    service: Any, source: str, config_root: str,
    reserved: save_path_resolution.PathReservations, child_id: str,
) -> None:
    if not source:
        return
    canonical = service.canonical_path(service._resolve_config_relative_path(source, config_root), config_root)
    reserved.get(canonical, set()).discard(child_id)


def _used_save_as_paths(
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


def _merge_split_trigger_set_parent_refs(
    service: Any,
    payload: dict[str, Any],
    members: list[dict[str, Any]],
    keymaps_by_id: dict[Any, dict[str, Any]],
    config_root: str,
) -> None:
    for member in members[1:]:
        refs = service._merge_parent_ref(
            payload.get(service.PARENT_REFS_KEY),
            keymaps_by_id[member["id"]]["resolved_path"],
            config_root=config_root,
        )
        if refs is not None:
            payload[service.PARENT_REFS_KEY] = refs


def _resolve_split_trigger_set_indexed_path(
    service: Any,
    owner: dict[str, Any],
    path: str,
    skip: bool,
    config_root: str,
) -> str:
    source_path = str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "")
    resolved_source_path = (
        service._resolve_config_relative_path(source_path, config_root)
        if source_path
        else ""
    )
    if skip:
        return (
            service.to_config_relative_or_absolute(resolved_source_path, config_root)
            if resolved_source_path and os.path.exists(resolved_source_path)
            else ""
        )
    return service.to_config_relative_or_absolute(path, config_root)


def _append_split_trigger_set_payloads(
    service: Any, runtime: dict[str, Any], owner: dict[str, Any],
    members: list[dict[str, Any]], triggers: list[Any],
    keymaps_by_id: dict[Any, dict[str, Any]],
    trigger_sets: list[dict[str, Any]], sequence_payloads: list[dict[str, Any]], *,
    config_root: str, split_base_dir: str, sequences_dir: str,
    save_plan: SavePlan, used_trigger_paths: set[str],
    used_sequence_paths: set[str], relocate_existing: bool = False,
    reserved_triggers: save_path_resolution.PathReservations | None = None,
    reserved_sequences: save_path_resolution.PathReservations | None = None,
) -> None:
    result = _build_split_trigger_set_entry(
        service, runtime, owner, members, triggers, keymaps_by_id,
        config_root=config_root, split_base_dir=split_base_dir,
        sequences_dir=sequences_dir, save_plan=save_plan,
        used_trigger_paths=used_trigger_paths,
        used_sequence_paths=used_sequence_paths, relocate_existing=relocate_existing,
        reserved_triggers=reserved_triggers, reserved_sequences=reserved_sequences,
    )
    if result is None:
        return
    trigger_set, sequences, path, skip = result
    trigger_sets.append(trigger_set)
    sequence_payloads.extend(sequences)
    indexed_path = _resolve_split_trigger_set_indexed_path(
        service, owner, path, skip, config_root
    )
    for member in members:
        keymaps_by_id[member["id"]]["payload"]["trigger_set_path"] = indexed_path


def _resolve_trigger_set_payload_path(
    service: Any, owner: dict[str, Any], *, config_root: str, parent: str,
    split_base_dir: str, save_plan: SavePlan, action: str, used_paths: set[str],
    relocate_existing: bool, reserved: save_path_resolution.PathReservations | None,
) -> str:
    key = str(owner["id"])
    source = str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "")
    directory = os.path.join(split_base_dir, "trigger_sets") if split_base_dir else ""
    relocated = relocate_existing and save_path_resolution.is_relocated_source(service, source, directory, config_root)
    if action == ACTION_SAVE and not relocated and reserved is not None:
        _release_reserved_source(service, source, config_root, reserved, key)
    if action == ACTION_SKIP and source and reserved is not None:
        return service._resolve_config_relative_path(source, config_root)
    return save_path_resolution.resolve_trigger_set_save_path(
        service, owner, config_root=config_root, keymap_set_path=parent,
        split_base_dir=split_base_dir, save_plan=save_plan,
        used_paths=used_paths, relocate_existing=relocate_existing,
        reserved=reserved, child_id=key,
    )


def _build_split_trigger_set_entry(
    service: Any, runtime: dict[str, Any], owner: dict[str, Any],
    members: list[dict[str, Any]], triggers: list[Any],
    keymaps_by_id: dict[Any, dict[str, Any]], *,
    config_root: str, split_base_dir: str, sequences_dir: str,
    save_plan: SavePlan, used_trigger_paths: set[str],
    used_sequence_paths: set[str], relocate_existing: bool = False,
    reserved_triggers: save_path_resolution.PathReservations | None = None,
    reserved_sequences: save_path_resolution.PathReservations | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], str, bool] | None:
    key = str(owner["id"])
    if not triggers and not owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH):
        for member in members:
            keymaps_by_id[member["id"]]["payload"]["trigger_set_path"] = ""
        return None
    parent = keymaps_by_id[key]["resolved_path"]
    entry = save_plan.entry_for(CHILD_TRIGGER_SET, key)
    action = entry.action if entry else ACTION_SAVE
    path = _resolve_trigger_set_payload_path(
        service, owner, config_root=config_root, parent=parent,
        split_base_dir=split_base_dir, save_plan=save_plan, action=action,
        used_paths=used_trigger_paths, relocate_existing=relocate_existing,
        reserved=reserved_triggers,
    )
    skip = action == ACTION_SKIP
    payload, sequences = build_trigger_set_payloads(
        service, runtime, config_root=config_root, trigger_set_path=path,
        sequences_dir=sequences_dir, parent_ref=parent, save_plan=save_plan,
        trigger_set_id=key, used_paths=used_sequence_paths,
        relocate_existing=relocate_existing, reserved_sources=reserved_sequences,
    )
    _merge_split_trigger_set_parent_refs(service, payload, members, keymaps_by_id, config_root)
    source = str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "")
    trigger_set = {
        "key": key, "path": service.to_config_relative_or_absolute(path, config_root),
        "resolved_path": path, "source_path": service._resolve_config_relative_path(source, config_root) if source else "",
        "action": action, "skip": skip, "payload": payload,
        "parent_ids": [str(member["id"]) for member in members],
        "relocated": relocate_existing and save_path_resolution.is_relocated_source(
            service, source, os.path.join(split_base_dir, "trigger_sets") if split_base_dir else "", config_root),
    }
    return trigger_set, sequences, path, skip


def _serialize_split_keymap_payloads(
    keymap_payloads: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        {
            "path": str(item["path"]),
            "resolved_path": str(item["resolved_path"]),
            "payload": item["payload"],
            "id": item["id"],
            "skip": item["skip"],
            "source_path": item["source_path"],
            "relocated": item["relocated"],
        }
        for item in keymap_payloads
    ]


def _resolve_keymap_payload_path(
    service: Any, keymap: dict[str, Any], *, config_root: str,
    keymaps_dir: str, keymap_set_name_path: str, action: str, target_path: str,
    relocated: bool, used_paths: set[str], reserved: save_path_resolution.PathReservations,
    child_id: str,
) -> str:
    source = str(keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
    if action == ACTION_SAVE_AS or (action == ACTION_SKIP and source):
        path = target_path if action == ACTION_SAVE_AS else source
        stored = service.to_config_relative_or_absolute(service._resolve_config_relative_path(path, config_root), config_root)
        save_path_resolution.mark_used_path(
            service.canonical_path(stored, config_root), used_paths, reserved,
            explicit=action == ACTION_SAVE_AS,
        )
        return stored
    if relocated:
        return save_path_resolution.relocated_save_path(service, source, keymaps_dir, used_paths, config_root, reserved, child_id)
    if source:
        stored = service.to_config_relative_or_absolute(service._resolve_config_relative_path(source, config_root), config_root)
        canonical = service.canonical_path(stored, config_root)
        if save_path_resolution.can_use_source_path(canonical, used_paths, reserved, child_id):
            save_path_resolution.mark_used_path(canonical, used_paths, reserved)
            return stored
    base_name = save_path_resolution.resolve_keymap_file_base_name(service, keymap, keymap_set_name_path)
    if keymaps_dir and not source:
        return save_path_resolution.allocate_unique_absolute_path(
            service, keymaps_dir, base_name, "keymap", used_paths, config_root, reserved, child_id,
        )
    return save_path_resolution.allocate_unique_keymap_path(service, base_name, used_paths, config_root, reserved, child_id)


def build_keymap_payloads(service,
    runtime: dict[str, Any],
    *,
    config_root: str,
    keymaps_dir: str = "",
    parent_ref: str = "",
    keymap_set_name_path: str = "",
    save_plan: SavePlan,
    relocate_existing: bool = False,
    reservation_runtime: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    keymaps = runtime.get("keymaps", [])
    if not isinstance(keymaps, list):
        return []

    resolved_paths: list[dict[str, Any]] = []
    reserved = _reserve_sources(
        service, [(normalize_identifier(item.get("id", "")), item)
                  for item in (reservation_runtime if reservation_runtime is not None else runtime).get("keymaps", [])
                  if isinstance(item, dict)],
        service.INTERNAL_KEYMAP_SOURCE_PATH, keymaps_dir, config_root,
        save_plan, CHILD_KEYMAP, relocate_existing,
        {normalize_identifier(item.get("id", "")) for item in keymaps if isinstance(item, dict)},
    )
    used_relative_paths: set[str] = set()
    if relocate_existing and keymaps_dir:
        used_relative_paths.update(_used_save_as_paths(service, save_plan, config_root, CHILD_KEYMAP))
    for keymap in keymaps:
        if not isinstance(keymap, dict):
            continue

        keymap_id = normalize_identifier(keymap.get("id", ""))
        if not keymap_id:
            continue

        stored_path = str(keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
        relocated = relocate_existing and save_path_resolution.is_relocated_source(service, stored_path, keymaps_dir, config_root)
        entry = save_plan.entry_for(CHILD_KEYMAP, keymap_id)
        action = entry.action if entry is not None else ACTION_SAVE
        if action == ACTION_SAVE and not relocated:
            _release_reserved_source(service, stored_path, config_root, reserved, keymap_id)
        relative_path = _resolve_keymap_payload_path(
            service, keymap, config_root=config_root, keymaps_dir=keymaps_dir,
            keymap_set_name_path=keymap_set_name_path, action=action,
            target_path=entry.target_path if entry else "", relocated=relocated,
            used_paths=used_relative_paths, reserved=reserved, child_id=keymap_id,
        )
        source_path = str(keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
        resolved_source_path = (
            service._resolve_config_relative_path(source_path, config_root)
            if source_path
            else ""
        )
        skip = action == ACTION_SKIP
        index_path = relative_path
        if skip:
            index_path = (
                service.to_config_relative_or_absolute(resolved_source_path, config_root)
                if resolved_source_path and os.path.exists(resolved_source_path)
                else ""
            )
        resolved_paths.append(
            {
                "id": keymap_id,
                "relocated": relocated,
                "path": index_path,
                "resolved_path": service._resolve_config_relative_path(relative_path, config_root),
                "source_path": resolved_source_path,
                "action": action,
                "skip": skip,
                "payload": build_keymap_file_payload(service,
                    keymap,
                    parent_ref=parent_ref,
                    config_root=config_root,
                    target_path=service._resolve_config_relative_path(relative_path, config_root)
                    if not skip
                    else "",
                ),
            }
        )
    return resolved_paths

def build_trigger_set_payloads(service,
    runtime: dict[str, Any],
    *,
    config_root: str,
    trigger_set_path: str,
    sequences_dir: str = "",
    parent_ref: str = "",
    additional_parent_refs: list[str] | None = None,
    save_plan: SavePlan,
    trigger_set_id: str | None = None,
    used_paths: set[str] | None = None,
    relocate_existing: bool = False,
    reserved_sources: save_path_resolution.PathReservations | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    members = trigger_set_members(runtime, trigger_set_id)
    owner = members[0] if members else {}
    triggers = next((items for candidate, _, items in iter_trigger_sets(runtime) if candidate is owner), [])
    if not isinstance(triggers, list):
        triggers = []

    used_paths = used_paths if used_paths is not None else set()
    trigger_entries: list[dict[str, Any]] = []
    sequence_payloads: list[dict[str, Any]] = []
    for trigger, key, occurrence in sequence_rows(triggers):
        source = str(trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
        relocated = relocate_existing and save_path_resolution.is_relocated_source(service, source, sequences_dir, config_root)
        plan_key = (
            compose_sequence_key(trigger_set_id, key, occurrence)
            if trigger_set_id is not None else sequence_row_token(key, occurrence)
        )
        entry = save_plan.entry_for(CHILD_SEQUENCE, plan_key)
        action = entry.action if entry is not None else ACTION_SAVE
        if action == ACTION_SAVE and not relocated and reserved_sources is not None:
            _release_reserved_source(service, source, config_root, reserved_sources, plan_key)
        sequence_path = ""
        if action == ACTION_SKIP and source and reserved_sources is not None:
            sequence_path = service.to_config_relative_or_absolute(
                service._resolve_config_relative_path(source, config_root), config_root,
            )
        elif not (action == ACTION_SAVE_AS and (relocated or reserved_sources is not None)):
            sequence_path = save_path_resolution.resolve_sequence_save_path(
                service, trigger, config_root=config_root,
                trigger_set_path=trigger_set_path, sequences_dir=sequences_dir,
                used_paths=used_paths, relocate_existing=relocate_existing,
                reserved=reserved_sources, child_id=plan_key,
            )
        if action == ACTION_SAVE_AS and entry is not None:
            sequence_path = service.to_config_relative_or_absolute(
                service._resolve_config_relative_path(entry.target_path, config_root),
                config_root,
            )
        resolved_sequence_path = service._resolve_config_relative_path(sequence_path, config_root)
        save_path_resolution.mark_used_path(
            service.canonical_path(resolved_sequence_path, config_root), used_paths,
            reserved_sources, explicit=action == ACTION_SAVE_AS,
        )
        stored_sequence_path = service.to_config_relative_or_absolute(resolved_sequence_path, config_root)
        source_path = str(trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
        resolved_source_path = (
            service._resolve_config_relative_path(source_path, config_root)
            if source_path
            else ""
        )
        skip = action == ACTION_SKIP
        indexed_sequence_path = stored_sequence_path
        if skip:
            indexed_sequence_path = (
                service.to_config_relative_or_absolute(resolved_source_path, config_root)
                if resolved_source_path and os.path.exists(resolved_source_path)
                else ""
            )
        trigger_entries.append(
            {
                "key": key,
                "suppress": bool(trigger.get("suppress", True)),
                "sequence_path": indexed_sequence_path,
            }
        )
        sequence_payloads.append(
            {
                "key": plan_key,
                "relocated": relocated,
                "path": stored_sequence_path,
                "resolved_path": resolved_sequence_path,
                "source_path": resolved_source_path,
                "action": action,
                "skip": skip,
                "payload": build_sequence_payload(service,
                    trigger,
                    parent_ref=trigger_set_path,
                    config_root=config_root,
                    target_path=resolved_sequence_path if not skip else "",
                ),
            }
        )

    payload = {"triggers": trigger_entries}
    effective_parent_ref = (
        additional_parent_refs[0]
        if additional_parent_refs
        else parent_ref
    )
    parent_refs = service._parent_refs_for_save(
        service._normalize_parent_refs(owner.get(service.INTERNAL_TRIGGER_SET_PARENT_REFS)),
        target_path=trigger_set_path,
        parent_ref=effective_parent_ref,
        config_root=config_root,
    )
    for shared_parent_ref in additional_parent_refs or []:
        parent_refs = service._merge_parent_ref(
            parent_refs, shared_parent_ref, config_root=config_root,
        )
    if parent_refs is not None:
        payload[service.PARENT_REFS_KEY] = parent_refs
    return payload, sequence_payloads

def build_keymap_set_payload(service,
    runtime: dict[str, Any],
    keymap_paths_by_id: dict[str, str],
    *,
    config_root: str,
    trigger_set_path: str,
    child_save_location: str = "",
) -> dict[str, Any]:
    trigger_set_path = ""
    keymap_entries: list[dict[str, Any]] = []
    switch_keys = runtime.get("keymap_switch_keys", {})
    switch_keys_by_id: dict[str, str] = {}
    if isinstance(switch_keys, dict):
        for raw_key, raw_keymap_id in switch_keys.items():
            switch_key = normalize_key_name(str(raw_key or ""))
            keymap_id = normalize_identifier(str(raw_keymap_id or ""))
            if switch_key and keymap_id and keymap_id not in switch_keys_by_id:
                switch_keys_by_id[keymap_id] = switch_key

    keymaps = runtime.get("keymaps", [])
    if isinstance(keymaps, list):
        for keymap in keymaps:
            if not isinstance(keymap, dict):
                continue
            keymap_id = normalize_identifier(keymap.get("id", ""))
            keymap_path = keymap_paths_by_id.get(keymap_id, "")
            if not keymap_path:
                continue
            keymap_entries.append(
                {
                    "path": keymap_path,
                    "switch_key": switch_keys_by_id.get(keymap_id, ""),
                }
            )

    active_keymap_id = normalize_identifier(runtime.get("active_keymap_id", ""))
    active_keymap_path = keymap_paths_by_id.get(active_keymap_id, "")
    if not active_keymap_path and keymap_entries:
        active_keymap_path = str(keymap_entries[0].get("path") or "")

    hook_keys_individual = resolve_hook_keys_individual(runtime)
    hotkey_presets_individual = runtime.get("hotkey_presets_individual", False)
    payload = {
        "trigger_set_path": service.to_config_relative_or_absolute(trigger_set_path, config_root)
        if trigger_set_path
        else "",
        "hotkey_presets_path": service.to_config_relative_or_absolute(
            str(runtime.get("hotkey_presets_path") or "").strip(),
            config_root,
        )
        if str(runtime.get("hotkey_presets_path") or "").strip()
        else "",
        "hotkey_presets_individual": (
            hotkey_presets_individual if isinstance(hotkey_presets_individual, bool) else False
        ),
        "select_before_run": (
            runtime.get("select_before_run", False)
            if isinstance(runtime.get("select_before_run", False), bool)
            else False
        ),
        "counter_starts": sequence_control.normalize_counter_starts(
            runtime.get("counter_starts")
        ),
        "active_keymap_path": active_keymap_path,
        "keymaps": keymap_entries,
        "hook_stop_key": normalize_key_name(runtime.get(HOOK_STOP_KEY, "")) if hook_keys_individual else "",
        "hook_toggle_key": normalize_key_name(runtime.get(HOOK_TOGGLE_KEY, "")) if hook_keys_individual else "",
        "hook_keys_individual": hook_keys_individual,
        "keyboard_layout": str(runtime.get("keyboard_layout") or DEFAULT_KEYBOARD_LAYOUT_ID).strip()
        or DEFAULT_KEYBOARD_LAYOUT_ID,
        "keyboard_show_physical_key_labels": bool(runtime.get("keyboard_show_physical_key_labels", False)),
        "debug_jis_special_key_events": bool(runtime.get("debug_jis_special_key_events", False)),
        "external_keyboard_layouts": safe_deepcopy(runtime.get("external_keyboard_layouts", []))
        if isinstance(runtime.get("external_keyboard_layouts"), list)
        else [],
    }
    normalized_child_save_location = normalize_child_save_location(child_save_location)
    if normalized_child_save_location:
        payload[CHILD_SAVE_LOCATION_KEY] = normalized_child_save_location
    return payload

def build_startup_payload(service,
    startup_data: Any,
    *,
    startup_entry_loaded: bool = False,
    config_root: str,
    keymap_set_path: str,
    legacy_path: str,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if isinstance(startup_data, dict):
        payload.update(safe_deepcopy(startup_data))

    payload.pop("config_path", None)
    existing_entry = payload.get("keymap_set_path")
    if not (isinstance(existing_entry, str) and existing_entry and startup_entry_loaded):
        payload["keymap_set_path"] = service.to_config_relative_or_absolute(keymap_set_path, config_root)
    try:
        payload["ui_font_delta_pt"] = int(payload.get("ui_font_delta_pt", 0) or 0)
    except Exception:
        payload["ui_font_delta_pt"] = 0
    payload["last_used_directory"] = str(payload.get("last_used_directory") or "")
    if legacy_path:
        payload["config_path"] = service.resolve_startup_relative_path(legacy_path, os.path.dirname(config_root))
    return payload

def build_keymap_file_payload(service,
    keymap: dict[str, Any],
    *,
    parent_ref: str = "",
    config_root: str = "",
    target_path: str = "",
) -> dict[str, Any]:
    payload = {
        "id": normalize_identifier(keymap.get("id", "")),
        "trigger_set_path": str(keymap.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or ""),
        "label": str(keymap.get("label") or "").strip(),
        "mappings": safe_deepcopy(keymap.get("mappings", {}))
        if isinstance(keymap.get("mappings"), dict)
        else {},
    }
    copy_keymap_optional_keys(keymap, payload)
    parent_refs = service._parent_refs_for_save(
        service._normalize_parent_refs(keymap.get(service.INTERNAL_KEYMAP_PARENT_REFS)),
        target_path=target_path,
        parent_ref=parent_ref,
        config_root=config_root,
    )
    if parent_refs is not None:
        payload[service.PARENT_REFS_KEY] = parent_refs
    return payload

def build_sequence_payload(service,
    trigger: dict[str, Any],
    *,
    parent_ref: str = "",
    config_root: str = "",
    target_path: str = "",
) -> dict[str, Any]:
    payload = {
        "label": str(trigger.get("label") or "").strip(),
        "run_to_end": bool(trigger.get("run_to_end", False)),
        "select_before_run": bool(trigger.get("select_before_run", False)),
        "run_to_end_delay_ms": service._coerce_nonnegative_int(
            trigger.get("run_to_end_delay_ms", DEFAULT_RUN_TO_END_DELAY_MS),
            DEFAULT_RUN_TO_END_DELAY_MS,
        ),
        "actions": safe_deepcopy(trigger.get("actions", []))
        if isinstance(trigger.get("actions"), list)
        else [],
    }
    parent_refs = service._parent_refs_for_save(
        service._normalize_parent_refs(trigger.get(service.INTERNAL_SEQUENCE_PARENT_REFS)),
        target_path=target_path,
        parent_ref=parent_ref,
        config_root=config_root,
    )
    if parent_refs is not None:
        payload[service.PARENT_REFS_KEY] = parent_refs
    return payload
