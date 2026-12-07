from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

from keyseq.shared.i18n import tr

from keyseq.application.save_plan import (
    ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP, CHILD_KEYMAP, CHILD_SEQUENCE,
    CHILD_TRIGGER_SET, ChildSaveEntry, SavePlan,
    compose_sequence_key, sequence_row_token, sequence_rows, split_sequence_key,
    split_sequence_row_token,
)
from keyseq.domain.config import ensure_config_compatibility, normalize_identifier, safe_deepcopy
from keyseq.domain.keymap_triggers import get_active_triggers, iter_trigger_sets, trigger_set_members, trigger_set_owner

from . import disk_reference_check, save_path_resolution, save_plan_execution, split_loading, split_payloads, vacated_paths
from .disk_reference_chain import DiskReferenceChain


def load_sequence_file(
    service,
    path: str,
    *,
    imported: bool = True,
    config_root: str = "",
) -> dict[str, Any]:
    raw_sequence = service.repository.load_json(path)
    if not isinstance(raw_sequence, dict):
        raise ValueError(tr("application.child_file_io.sequence_invalid"))
    sequence = service._normalize_sequence_payload(raw_sequence)
    parent_refs = service._normalize_parent_refs(raw_sequence.get(service.PARENT_REFS_KEY))
    if parent_refs is not None:
        sequence[service.INTERNAL_SEQUENCE_PARENT_REFS] = parent_refs
    sequence[service.INTERNAL_SEQUENCE_SOURCE_PATH] = (
        service.to_config_relative_or_absolute(path, config_root)
        if config_root
        else path
    )
    sequence[service.INTERNAL_SEQUENCE_IMPORTED] = bool(imported)
    sequence[service.INTERNAL_SEQUENCE_DIRTY] = False
    return sequence


def save_sequence_file(
    service,
    path: str,
    trigger: dict[str, Any],
    *,
    parent_ref: str = "",
    config_root: str = "",
    runtime_data: dict[str, Any] | None = None,
    keymap_set_path: str = "",
) -> dict[str, Any]:
    resolved_path = service._resolve_config_relative_path(path, config_root)
    stored_path = (
        service.to_config_relative_or_absolute(resolved_path, config_root)
        if config_root
        else path
    )
    payload = split_payloads.build_sequence_payload(service,
        trigger,
        parent_ref=parent_ref,
        config_root=config_root,
        target_path=resolved_path,
    )
    if runtime_data is not None:
        chain = _validate_sequence_destination(
            service, trigger, resolved_path, runtime_data, config_root, keymap_set_path,
            payload, parent_ref,
        )
    service.repository.save_json(resolved_path, payload)
    if runtime_data is not None:
        _record_sequence_leave(service, runtime_data, trigger, resolved_path, parent_ref, config_root)
        vacated_paths.prune(service, runtime_data, chain, config_root)
    sequence = service._normalize_sequence_payload(payload)
    if service.PARENT_REFS_KEY in payload:
        sequence[service.INTERNAL_SEQUENCE_PARENT_REFS] = safe_deepcopy(payload[service.PARENT_REFS_KEY])
    sequence[service.INTERNAL_SEQUENCE_SOURCE_PATH] = stored_path
    sequence[service.INTERNAL_SEQUENCE_IMPORTED] = False
    sequence[service.INTERNAL_SEQUENCE_DIRTY] = False
    return sequence


def _validate_sequence_destination(
    service, trigger: dict[str, Any], resolved_path: str,
    runtime_data: dict[str, Any], config_root: str, keymap_set_path: str,
    payload: dict[str, Any], parent_ref: str,
) -> DiskReferenceChain:
    own_source = str(trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
    sources = _sequence_unsaved_sources(service, runtime_data, own_source, config_root)
    additional = save_plan_execution.app_file_destinations(service, config_root, keymap_set_path)
    payloads = {"keymaps": [], "trigger_sets": [], "sequences": [{
        "resolved_path": resolved_path, "source_path": own_source, "skip": False,
        "payload": payload,
    }]}
    planned = disk_reference_check._copy_vacated_runtime(service, runtime_data)
    _record_sequence_leave(service, planned, trigger, resolved_path, parent_ref, config_root)
    chain, disk_check = disk_reference_check.prepare_disk_check(
        service, runtime_data, payloads, root_path=keymap_set_path, root_payload=None,
        keymap_set_path=keymap_set_path, config_root=config_root,
        vacated=vacated_paths.vacated_entries(service, planned),
    )
    save_plan_execution._validate_destination_overlaps(
        service, payloads, config_root, additional_destination_paths=additional,
        additional_unsaved_source_paths=sources, disk_check=disk_check,
    )
    return chain


def _sequence_unsaved_sources(
    service: Any, runtime_data: dict[str, Any], own_source: str, config_root: str,
) -> tuple[str, ...]:
    own_path = service._resolve_config_relative_path(own_source, config_root) if own_source else ""
    # Keymap and trigger set sources stay protected even when they are this sequence's own file.
    sources = [str(item.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
               for item in runtime_data.get("keymaps", []) if isinstance(item, dict)]
    for owner, _, rows in iter_trigger_sets(runtime_data):
        sources.append(str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "").strip())
        for row, _, _ in sequence_rows(rows):
            path = str(row.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
            if path and own_path and save_plan_execution._paths_refer_to_same_file(
                service, service._resolve_config_relative_path(path, config_root), own_path, config_root,
            ):
                continue
            sources.append(path)
    return tuple(path for path in sources if path)


def _record_sequence_leave(
    service: Any, runtime: dict[str, Any], trigger: dict[str, Any],
    path: str, parent_ref: str, config_root: str,
) -> None:
    parent, rows = next(
        ((owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH, ""), rows)
         for owner, _, rows in iter_trigger_sets(runtime)
         if any(row is trigger for row in rows)),
        (parent_ref, [trigger]),
    )
    after = [{**row, service.INTERNAL_SEQUENCE_SOURCE_PATH: path} if row is trigger else row
             for row in rows]
    vacated_paths.record_rows_leaving(
        service, runtime, [trigger], after,
        trigger_set_source=parent, config_root=config_root,
    )


def load_trigger_set_file(
    service,
    path: str,
    *,
    config_root: str,
    imported: bool = True,
) -> list[dict[str, Any]]:
    payload = service.repository.load_json(path)
    if not isinstance(payload, dict):
        raise ValueError(tr("application.child_file_io.trigger_set_invalid"))
    triggers, _parent_refs = split_loading.load_triggers_from_trigger_set(
        service,
        payload,
        config_root=config_root,
        imported=imported,
    )
    return triggers


def save_trigger_set_file(
    service,
    path: str,
    data: dict[str, Any],
    *,
    config_root: str,
    parent_ref: str = "",
    parent_refs: list[str] | None = None,
    save_plan: SavePlan | None = None,
    keymap_set_path: str = "",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    resolved_path = service._resolve_config_relative_path(path, config_root)
    normalized = _normalize_trigger_set_save_runtime(service, data)
    owner_id, composite_plan, reserved = _trigger_set_save_reservations(
        service, normalized, path, config_root, save_plan or SavePlan(), keymap_set_path,
    )
    trigger_payload, sequence_items = split_payloads.build_trigger_set_payloads(service,
        normalized,
        config_root=os.path.abspath(config_root),
        trigger_set_path=resolved_path,
        parent_ref=parent_ref,
        additional_parent_refs=parent_refs,
        save_plan=composite_plan,
        trigger_set_id=owner_id or None,
        reserved_sources=reserved,
    )
    sequence_items = [
        {**item, "key": sequence_row_token(*split_sequence_key(item["key"])[1:])}
        for item in sequence_items
    ]
    chain = _validate_trigger_set_destinations(
        service, normalized, data, resolved_path, sequence_items, config_root, keymap_set_path,
        trigger_payload,
    )
    for item in sequence_items:
        if item["skip"]:
            continue
        service.repository.save_json(str(item["resolved_path"]), item["payload"])
    service.repository.save_json(resolved_path, trigger_payload)
    result = _saved_trigger_set_result(service, data, normalized, trigger_payload, sequence_items)
    vacated_paths.record_saved_trigger_set(
        service, data, result[0], previous_path=trigger_set_owner(data).get(
            service.INTERNAL_TRIGGER_SET_SOURCE_PATH, ""),
        new_path=resolved_path, keymap_set_path=keymap_set_path, config_root=config_root,
    )
    vacated_paths.prune(service, data, chain, config_root)
    return result


def _normalize_trigger_set_save_runtime(service, data: dict[str, Any]) -> dict[str, Any]:
    normalized = ensure_config_compatibility(data, profile=service.default_profile)
    raw_triggers = get_active_triggers(data)
    normalized_triggers = get_active_triggers(normalized)
    for raw_trigger, trigger in zip(
        (item for item in raw_triggers if isinstance(item, dict)), normalized_triggers,
    ):
        sequence_parent_refs = service._normalize_parent_refs(raw_trigger.get(service.INTERNAL_SEQUENCE_PARENT_REFS))
        if sequence_parent_refs is not None:
            trigger[service.INTERNAL_SEQUENCE_PARENT_REFS] = sequence_parent_refs
    return normalized


def _saved_trigger_set_result(
    service, data: dict[str, Any], normalized: dict[str, Any],
    trigger_payload: dict[str, Any], sequence_items: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    triggers = safe_deepcopy(get_active_triggers(normalized))
    by_key = {
        item["key"]: item
        for item in sequence_items
        if isinstance(item, dict) and not item["skip"]
    }
    for trigger, key, occurrence in sequence_rows(triggers):
        sequence_item = by_key.get(sequence_row_token(key, occurrence))
        if not isinstance(sequence_item, dict):
            continue
        trigger[service.INTERNAL_SEQUENCE_SOURCE_PATH] = str(sequence_item.get("path") or "")
        if service.PARENT_REFS_KEY in sequence_item.get("payload", {}):
            trigger[service.INTERNAL_SEQUENCE_PARENT_REFS] = safe_deepcopy(
                sequence_item["payload"][service.PARENT_REFS_KEY]
            )
        trigger[service.INTERNAL_SEQUENCE_IMPORTED] = False
        trigger[service.INTERNAL_SEQUENCE_DIRTY] = False
    if service.PARENT_REFS_KEY in trigger_payload:
        for member in trigger_set_members(data):
            member[service.INTERNAL_TRIGGER_SET_PARENT_REFS] = safe_deepcopy(
                trigger_payload[service.PARENT_REFS_KEY]
            )
    return triggers, trigger_payload


def _trigger_set_save_reservations(
    service, normalized: dict[str, Any], path: str,
    config_root: str, save_plan: SavePlan, keymap_set_path: str,
) -> tuple[str, SavePlan, save_path_resolution.PathReservations]:
    owner = trigger_set_owner(normalized)
    owner_id = str(owner.get("id") or "")
    owner_entries: tuple[ChildSaveEntry, ...] = ()
    if owner_id and save_plan.entry_for(CHILD_KEYMAP, owner_id) is None:
        source = str(owner.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
        source_path = service._resolve_config_relative_path(source, config_root) if source else ""
        action = ACTION_SKIP if source_path and os.path.exists(source_path) else ACTION_SAVE
        owner_entries = (ChildSaveEntry(CHILD_KEYMAP, owner_id, action),)
    composite_plan = SavePlan(entries=(
        ChildSaveEntry(CHILD_TRIGGER_SET, owner_id, ACTION_SAVE_AS, path),
        *owner_entries,
        *(replace(entry, key=compose_sequence_key(owner_id, *split_sequence_row_token(entry.key)))
          if entry.kind == CHILD_SEQUENCE and owner_id else entry
          for entry in save_plan.entries
          if (entry.kind, entry.key) != (CHILD_TRIGGER_SET, owner_id)),
    ))
    scoped = {**normalized, "keymaps": [owner] if owner else [], "active_keymap_id": owner_id}
    resolved_root = os.path.abspath(config_root)
    _, reserved = split_payloads.prepare_split_keymaps(
        service, scoped, config_root=resolved_root, split_base_dir="",
        keymap_set_path=(os.path.abspath(keymap_set_path) if keymap_set_path
                         else service._default_keymap_set_path(resolved_root)),
        keymap_set_name_path=keymap_set_path, save_plan=composite_plan,
        reservation_runtime=normalized,
    )
    return owner_id, composite_plan, reserved


def _validate_trigger_set_destinations(
    service, data: dict[str, Any], raw_data: dict[str, Any], resolved_path: str,
    sequence_items: list[dict[str, Any]], config_root: str, keymap_set_path: str,
    trigger_payload: dict[str, Any],
) -> DiskReferenceChain:
    sources = _trigger_set_unsaved_sources(service, data, raw_data)
    owner = trigger_set_owner(data)
    owner_id = str(owner.get("id") or "")
    payloads = {"keymaps": [], "trigger_sets": [{
        "key": owner_id, "resolved_path": resolved_path, "path": resolved_path,
        "source_path": owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH, ""),
        "skip": False, "payload": trigger_payload,
    }], "sequences": [
        {**item, "key": (compose_sequence_key(owner_id, *split_sequence_row_token(item["key"]))
                         if owner_id else item["key"])}
        for item in sequence_items
    ]}
    chain, disk_check = disk_reference_check.prepare_disk_check(
        service, raw_data, payloads, root_path=keymap_set_path, root_payload=None,
        keymap_set_path=keymap_set_path, config_root=config_root,
    )
    save_plan_execution._validate_destination_overlaps(
        service, payloads, config_root,
        additional_destination_paths=save_plan_execution.app_file_destinations(
            service, config_root, keymap_set_path),
        additional_unsaved_source_paths=sources, disk_check=disk_check,
    )
    return chain


def _trigger_set_unsaved_sources(
    service: Any, data: dict[str, Any], raw_data: dict[str, Any],
) -> tuple[str, ...]:
    active_ids = {str(member["id"]) for member in trigger_set_members(data)}
    outside_sources = save_plan_execution.outside_child_source_paths(
        service, data, keymap_ids=set(), trigger_set_ids=active_ids,
    )
    owner_ids = {normalize_identifier(member["id"]) for member in trigger_set_members(data)}
    raw_keymaps = raw_data.get("keymaps", [])
    raw_active_ids = {
        str(item["id"])
        for item in raw_keymaps
        if isinstance(raw_keymaps, list)
        and isinstance(item, dict)
        and isinstance(item.get("id"), str)
        and normalize_identifier(item["id"]) in owner_ids
    } if isinstance(raw_keymaps, list) else set()
    raw_sources = save_plan_execution.outside_child_source_paths(
        service, raw_data, keymap_ids=set(), trigger_set_ids=raw_active_ids,
    ) if isinstance(raw_keymaps, list) else ()
    return (*outside_sources, *raw_sources)
