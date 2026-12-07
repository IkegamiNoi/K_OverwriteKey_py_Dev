from __future__ import annotations

import os
import warnings
from typing import Any, Callable

from keyseq.shared.i18n import tr

from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    SavePlan,
    RelocationPlan,
    SavePlanError,
    compose_sequence_key,
    sequence_rows,
    split_sequence_key,
)
from keyseq.domain.keymap_triggers import iter_trigger_sets
from keyseq.domain.config import ensure_config_compatibility, normalize_identifier, normalize_key_name, safe_deepcopy
from keyseq.domain.default_profile import DefaultProfile, WINDOWS_DEFAULT_PROFILE

from . import disk_reference_check, keymap_set_history, split_payloads, vacated_paths
from .disk_reference_chain import DiskReferenceChain


def app_file_destinations(service, config_root: str, keymap_set_path: str) -> tuple[str, ...]:
    return tuple(path for path in (
        service._resolve_config_relative_path(keymap_set_path, config_root) if keymap_set_path else "",
        service._startup_entry_path(config_root),
        keymap_set_history.history_absolute_path(service, config_root=config_root),
    ) if path)


def normalize_save_runtime(
    data: Any, *, profile: DefaultProfile = WINDOWS_DEFAULT_PROFILE,
) -> dict[str, Any]:
    """区切りが strip で失われる前に保存識別子を検査する。"""
    for owner, _, triggers in iter_trigger_sets(data):
        owner_id = str(owner.get("id") or "")
        if not owner_id:
            continue
        compose_sequence_key(owner_id, "identifier")
        for trigger in triggers:
            key = str(trigger.get("key") or "") if isinstance(trigger, dict) else ""
            if key:
                compose_sequence_key(owner_id, key)
    return ensure_config_compatibility(data, profile=profile)


def _restore_input_parent_refs(
    service: Any, data: Any
) -> tuple[dict[str, Any], list[Any]]:
    normalized = normalize_save_runtime(data, profile=service.default_profile)
    raw_keymaps = (
        data.get("keymaps")
        if isinstance(data, dict) and isinstance(data.get("keymaps"), list)
        else []
    )
    normalized_keymaps = normalized.get("keymaps", [])
    parent_refs_by_id = {
        normalize_identifier(keymap.get("id", "")): parent_refs
        for keymap in raw_keymaps
        if isinstance(keymap, dict)
        for parent_refs in [service._normalize_parent_refs(keymap.get(service.INTERNAL_KEYMAP_PARENT_REFS))]
        if parent_refs is not None
    }
    for keymap in normalized_keymaps:
        parent_refs = parent_refs_by_id.get(normalize_identifier(keymap.get("id", "")))
        if parent_refs is not None:
            keymap[service.INTERNAL_KEYMAP_PARENT_REFS] = parent_refs

    raw_groups = {
        normalize_identifier(str(owner.get("id") or "")): triggers
        for owner, _, triggers in iter_trigger_sets(data)
    }
    for owner, _, triggers in iter_trigger_sets(normalized):
        raw_group = raw_groups.get(str(owner["id"]), [])
        for raw_trigger, trigger in zip((item for item in raw_group if isinstance(item, dict)), triggers):
            parent_refs = service._normalize_parent_refs(raw_trigger.get(service.INTERNAL_SEQUENCE_PARENT_REFS))
            if parent_refs is not None:
                trigger[service.INTERNAL_SEQUENCE_PARENT_REFS] = parent_refs
    return normalized, normalized_keymaps


def _build_and_validate_runtime_payloads(
    service: Any, normalized: dict[str, Any], keymap_set_path: str, *,
    config_root: str, startup_data: Any, startup_entry_loaded: bool,
    keep_legacy_copy: bool, legacy_path: str, split_base_dir: str,
    save_plan: SavePlan | None,
    relocate_existing: bool = False,
    write_startup_entry: bool = False,
    additional_destination_paths: tuple[str, ...] = (),
    child_save_location: str = "",
    migration_source_keymap_set_path: str = "",
) -> tuple[str, str, dict[str, Any], DiskReferenceChain]:
    resolved_config_root = os.path.abspath(config_root)
    resolved_keymap_set_path = os.path.abspath(keymap_set_path) if keymap_set_path else service._default_keymap_set_path(resolved_config_root)
    resolved_split_base_dir = os.path.abspath(split_base_dir) if split_base_dir else ""

    resolved_save_plan = save_plan or SavePlan()
    payloads = split_payloads.build_split_save_payloads(service,
        normalized,
        config_root=resolved_config_root,
        startup_data=startup_data,
        startup_entry_loaded=startup_entry_loaded,
        keymap_set_path=resolved_keymap_set_path,
        keymap_set_name_path=keymap_set_path,
        legacy_path=legacy_path if keep_legacy_copy else "",
        split_base_dir=resolved_split_base_dir,
        save_plan=resolved_save_plan,
        relocate_existing=relocate_existing,
        child_save_location=child_save_location,
    )
    destinations = (
        resolved_keymap_set_path,
        keymap_set_history.history_absolute_path(service, config_root=resolved_config_root),
        *additional_destination_paths,
    )
    if write_startup_entry:
        destinations += (service._startup_entry_path(resolved_config_root),)
    chain, disk_check = disk_reference_check.prepare_disk_check(
        service, normalized, payloads, root_path=resolved_keymap_set_path,
        root_payload=payloads["keymap_set"], keymap_set_path=migration_source_keymap_set_path,
        config_root=resolved_config_root, additional_paths=destinations,
    )
    validate_save_plan(
        service,
        resolved_save_plan,
        normalized,
        payloads,
        config_root=resolved_config_root,
        additional_destination_paths=destinations,
        disk_check=disk_check,
    )
    return resolved_config_root, resolved_keymap_set_path, payloads, chain


def _restore_payload_keymap_parent_refs(
    service: Any,
    normalized_keymaps: list[Any],
    payloads: dict[str, Any],
) -> None:
    keymap_parent_refs_by_id = {
        str(item.get("id") or ""): item["payload"][service.PARENT_REFS_KEY]
        for item in payloads["keymaps"]
        if not item["skip"] and service.PARENT_REFS_KEY in item.get("payload", {})
    }
    for keymap in normalized_keymaps:
        parent_refs = keymap_parent_refs_by_id.get(str(keymap.get("id") or ""))
        if parent_refs is not None:
            keymap[service.INTERNAL_KEYMAP_PARENT_REFS] = safe_deepcopy(parent_refs)


def preview_child_payloads(
    service: Any, keymap_set_path: str, data: Any, *, config_root: str,
    split_base_dir: str, save_plan: SavePlan,
    relocate_existing: bool = False,
    write_startup_entry: bool = False,
    additional_destination_paths: tuple[str, ...] = (),
    migration_source_keymap_set_path: str = "",
) -> list[tuple[str, Any]]:
    normalized, normalized_keymaps = _restore_input_parent_refs(service, data)
    vacated_paths.merge_entries(service, data, normalized)
    resolved_root, resolved_set_path, payloads, _chain = _build_and_validate_runtime_payloads(
        service, normalized, keymap_set_path, config_root=config_root,
        startup_data=None, startup_entry_loaded=False, keep_legacy_copy=False,
        legacy_path="", split_base_dir=split_base_dir, save_plan=save_plan,
        relocate_existing=relocate_existing,
        write_startup_entry=write_startup_entry,
        additional_destination_paths=additional_destination_paths,
        migration_source_keymap_set_path=migration_source_keymap_set_path,
    )
    _restore_payload_keymap_parent_refs(service, normalized_keymaps, payloads)
    children: list[tuple[str, Any]] = []
    for kind in ("sequences", "trigger_sets"):
        children.extend((str(item["resolved_path"]), item["payload"])
                        for item in payloads[kind] if not item["skip"])
    children.extend((service._resolve_config_relative_path(str(item["path"]), resolved_root), item["payload"])
                    for item in payloads["keymaps"] if not item["skip"])
    return children


def _write_runtime_payloads(
    service: Any, payloads: dict[str, Any], resolved_config_root: str,
    resolved_keymap_set_path: str, *,
    keep_legacy_copy: bool, legacy_path: str, sanitized_legacy: Any,
    write_startup_entry: bool = True,
) -> None:
    service.ensure_split_config_dirs(resolved_config_root)
    for item in payloads["sequences"]:
        if item["skip"]:
            continue
        service.repository.save_json(
            str(item["resolved_path"]),
            item["payload"],
        )
    for item in payloads["trigger_sets"]:
        if not item["skip"]:
            service.repository.save_json(str(item["resolved_path"]), item["payload"])
    for item in payloads["keymaps"]:
        if item["skip"]:
            continue
        service.repository.save_json(
            service._resolve_config_relative_path(str(item["path"]), resolved_config_root),
            item["payload"],
        )
    service.repository.save_json(resolved_keymap_set_path, payloads["keymap_set"])
    if write_startup_entry:
        service.repository.save_json(service._startup_entry_path(resolved_config_root), payloads["startup"])

    if keep_legacy_copy:
        target_legacy_path = legacy_path or service._default_legacy_config_path(resolved_config_root)
        service.repository.save_json(target_legacy_path, sanitized_legacy)


def _apply_runtime_save_state(
    service: Any,
    data: Any,
    normalized: dict[str, Any],
    payloads: dict[str, Any],
    config_root: str,
    keymap_set_path: str,
    chain: DiskReferenceChain,
) -> None:
    vacated_paths.merge_entries(service, data, normalized)
    apply_saved_child_paths(service, normalized, payloads, config_root, keymap_set_path)
    vacated_paths.prune(service, normalized, chain, config_root)
    normalized[service.INTERNAL_LEGACY_TRIGGER_SET] = {
        "state": "none", "path": "", "keymap_id": "",
    }
    # 保存時の補完値を明示指定へ変換しない。フラグ省略時のキーからの推論を維持する。
    if isinstance(data, dict) and "hook_keys_individual" not in data:
        normalized.pop("hook_keys_individual", None)


def save_runtime_data(service,
    keymap_set_path: str,
    data: Any,
    *,
    config_root: str,
    startup_data: Any = None,
    startup_entry_loaded: bool = False,
    keep_legacy_copy: bool = False,
    legacy_path: str = "",
    split_base_dir: str = "",
    migration_source_keymap_set_path: str = "",
    post_save_warnings: list[str] | None = None,
    save_plan: SavePlan | None = None,
    write_startup_entry: bool = True,
    relocate_existing: bool = False,
    child_save_location: str = "",
) -> tuple[dict[str, Any], dict[str, Any]]:
    normalized, normalized_keymaps = _restore_input_parent_refs(service, data)
    vacated_paths.merge_entries(service, data, normalized)
    sanitized_legacy = service._sanitize_runtime_for_storage(normalized)
    resolved_config_root, resolved_keymap_set_path, payloads, chain = _build_and_validate_runtime_payloads(
        service,
        normalized,
        keymap_set_path,
        config_root=config_root,
        startup_data=startup_data,
        startup_entry_loaded=startup_entry_loaded,
        keep_legacy_copy=keep_legacy_copy,
        legacy_path=legacy_path,
        split_base_dir=split_base_dir,
        save_plan=save_plan,
        relocate_existing=relocate_existing,
        write_startup_entry=write_startup_entry,
        child_save_location=child_save_location,
        migration_source_keymap_set_path=migration_source_keymap_set_path,
    )

    _restore_payload_keymap_parent_refs(service, normalized_keymaps, payloads)
    _write_runtime_payloads(
        service,
        payloads,
        resolved_config_root,
        resolved_keymap_set_path,
        keep_legacy_copy=keep_legacy_copy,
        legacy_path=legacy_path,
        sanitized_legacy=sanitized_legacy,
        write_startup_entry=write_startup_entry,
    )

    cleanup_warning = _cleanup_migrated_trigger_set_parent_ref(
        service,
        payloads,
        normalized.get(service.INTERNAL_LEGACY_TRIGGER_SET, {}),
        resolved_keymap_set_path,
        migration_source_keymap_set_path,
        config_root=resolved_config_root,
    )
    if cleanup_warning:
        if post_save_warnings is None:
            warnings.warn(cleanup_warning, RuntimeWarning, stacklevel=2)
        else:
            post_save_warnings.append(cleanup_warning)

    _apply_runtime_save_state(
        service, data, normalized, payloads, resolved_config_root,
        migration_source_keymap_set_path,  # 保存前に開いていた構成セット（keymap_set_io.py の保存の入口で取る値）
        chain,
    )
    return normalized, payloads["startup"]


def _cleanup_migrated_trigger_set_parent_ref(
    service, payloads, legacy, saved_path: str, source_path: str, *, config_root: str
) -> str:
    if not isinstance(legacy, dict) or legacy.get("state") != "migrated" or not source_path:
        return ""
    if service.canonical_path(saved_path, config_root) != service.canonical_path(
        source_path, config_root
    ):
        return ""
    trigger_set = next(
        (item for item in payloads["trigger_sets"] if item["key"] == legacy.get("keymap_id")),
        None,
    )
    if trigger_set is None or trigger_set["skip"] or trigger_set["action"] != ACTION_SAVE:
        return ""
    return _remove_migration_parent_ref(
        service,
        trigger_set["resolved_path"],
        source_path,
        trigger_set["payload"],
        config_root=config_root,
    )


def _remove_migration_parent_ref(
    service, trigger_set_path: str, source_path: str, payload: dict[str, Any], *, config_root: str
) -> str:
    try:
        data = service._load_optional_json(trigger_set_path)
        if not isinstance(data, dict):
            raise OSError(tr("application.save_plan_execution.reread_failed"))
        refs = service._normalize_parent_refs(data.get(service.PARENT_REFS_KEY))
        if refs is None:
            return ""
        origin = service.canonical_path(source_path, config_root)
        retained = [ref for ref in refs if service.canonical_path(ref, config_root) != origin]
        if len(retained) == len(refs):
            return ""
        data[service.PARENT_REFS_KEY] = retained
        service.repository.save_json(trigger_set_path, data)
        payload[service.PARENT_REFS_KEY] = retained
    except Exception as exc:
        return tr("application.save_plan_execution.cleanup_failed", path=trigger_set_path, error=exc)
    return ""


def resolve_relocation(service, data: Any, *, config_root: str,
    keymap_set_path: str, split_base_dir: str,
) -> RelocationPlan:
    if not split_base_dir:
        return RelocationPlan(frozenset(), frozenset())
    root = os.path.abspath(config_root)
    payloads = split_payloads.build_split_save_payloads(
        service, normalize_save_runtime(data, profile=service.default_profile),
        config_root=root, startup_data=None,
        keymap_set_path=os.path.abspath(keymap_set_path) if keymap_set_path else service._default_keymap_set_path(root),
        keymap_set_name_path=keymap_set_path, legacy_path="",
        split_base_dir=os.path.abspath(split_base_dir), save_plan=SavePlan(),
        relocate_existing=True,
    )
    moved: set[tuple[str, str]] = set()
    parents: set[tuple[str, str]] = set()
    for kind, collection in ((CHILD_KEYMAP, "keymaps"), (CHILD_TRIGGER_SET, "trigger_sets"), (CHILD_SEQUENCE, "sequences")):
        for item in payloads[collection]:
            if not item["relocated"]:
                continue
            moved.add((kind, str(item["id"] if kind == CHILD_KEYMAP else item["key"])))
            if kind == CHILD_TRIGGER_SET:
                parents.update((CHILD_KEYMAP, key) for key in item["parent_ids"])
            elif kind == CHILD_SEQUENCE:
                parents.add((CHILD_TRIGGER_SET, split_sequence_key(item["key"])[0]))
    return RelocationPlan(frozenset(moved), frozenset(parents))


def resolve_child_save_targets(service,
    data: Any,
    *,
    config_root: str,
    keymap_set_path: str,
    split_base_dir: str = "",
    save_plan: SavePlan | None = None,
    relocate_existing: bool = False,
    reservation_runtime: dict[str, Any] | None = None,
) -> dict[tuple[str, str], str]:
    """ACTION_SAVE 時の子ファイル保存先を、書き込まずに解決する。"""
    runtime = normalize_save_runtime(data, profile=service.default_profile)
    resolved_config_root = os.path.abspath(config_root)
    resolved_keymap_set_path = (
        os.path.abspath(keymap_set_path)
        if keymap_set_path
        else service._default_keymap_set_path(resolved_config_root)
    )
    resolved_split_base_dir = os.path.abspath(split_base_dir) if split_base_dir else ""
    payloads = split_payloads.build_split_save_payloads(service,
        runtime,
        config_root=resolved_config_root,
        startup_data=None,
        keymap_set_path=resolved_keymap_set_path,
        keymap_set_name_path=keymap_set_path,
        legacy_path="",
        split_base_dir=resolved_split_base_dir,
        save_plan=save_plan or SavePlan(),
        relocate_existing=relocate_existing,
        reservation_runtime=reservation_runtime,
    )

    targets = {
        (CHILD_TRIGGER_SET, item["key"]): os.path.abspath(item["resolved_path"])
        for item in payloads["trigger_sets"]
    }
    for keymap in payloads["keymaps"]:
        targets[(CHILD_KEYMAP, str(keymap["id"]))] = os.path.abspath(
            keymap["resolved_path"]
        )
    for sequence in payloads["sequences"]:
        targets[(CHILD_SEQUENCE, str(sequence["key"]))] = os.path.abspath(
            sequence["resolved_path"]
        )
    return targets

def find_dependency_blocked_sequences(service,
    data: Any,
    *,
    config_root: str,
    keymap_set_path: str,
    split_base_dir: str = "",
    save_plan: SavePlan,
    relocate_existing: bool = False,
) -> list[str]:
    """trigger_set を保存しない計画で、保存先が変わる sequence を返す。"""
    runtime = normalize_save_runtime(data, profile=service.default_profile)
    resolved_config_root = os.path.abspath(config_root)
    resolved_keymap_set_path = (
        os.path.abspath(keymap_set_path)
        if keymap_set_path
        else service._default_keymap_set_path(resolved_config_root)
    )
    payloads = split_payloads.build_split_save_payloads(service,
        runtime,
        config_root=resolved_config_root,
        startup_data=None,
        keymap_set_path=resolved_keymap_set_path,
        keymap_set_name_path=keymap_set_path,
        legacy_path="",
        split_base_dir=os.path.abspath(split_base_dir) if split_base_dir else "",
        save_plan=save_plan,
        relocate_existing=relocate_existing,
    )
    return sequence_keys_requiring_trigger_set_save(service, save_plan, payloads)

def find_dependency_blocked_parents(service, data: Any, *, config_root: str,
    keymap_set_path: str, split_base_dir: str = "", save_plan: SavePlan,
    relocate_existing: bool = False,
    reservation_runtime: dict[str, Any] | None = None,
) -> dict[tuple[str, str], list[str]]:
    """子の保存先変更によって保存が必要になる、SKIP 指定の直接の親。"""
    payloads = split_payloads.build_split_save_payloads(
        service, normalize_save_runtime(data, profile=service.default_profile),
        config_root=os.path.abspath(config_root),
        startup_data=None, keymap_set_path=os.path.abspath(keymap_set_path),
        keymap_set_name_path=keymap_set_path, legacy_path="",
        split_base_dir=split_base_dir, save_plan=save_plan,
        relocate_existing=relocate_existing,
        reservation_runtime=reservation_runtime,
    )
    blocked: dict[tuple[str, str], list[str]] = {}
    for key in sequence_keys_requiring_trigger_set_save(service, save_plan, payloads):
        blocked.setdefault((CHILD_TRIGGER_SET, split_sequence_key(key)[0]), []).append(key)
    for item in payloads["trigger_sets"]:
        if item["skip"] or not sequence_save_path_changed(item):
            continue
        for key in item["parent_ids"]:
            entry = save_plan.entry_for(CHILD_KEYMAP, key)
            if entry and entry.action == ACTION_SKIP:
                blocked.setdefault((CHILD_KEYMAP, key), []).append(item["key"])
    return blocked

def sequence_keys_requiring_trigger_set_save(service,
    save_plan: SavePlan,
    payloads: dict[str, Any],
) -> list[str]:
    return [
        str(item["key"])
        for item in payloads["sequences"]
        if not item["skip"] and sequence_save_path_changed(item)
        and (entry := save_plan.entry_for(CHILD_TRIGGER_SET, split_sequence_key(item["key"])[0]))
        and entry.action == ACTION_SKIP
    ]


def trigger_sets_requiring_keymap_save(save_plan: SavePlan, payloads: dict[str, Any]) -> list[str]:
    """保存先が変わる一覧を参照する全キーマップの保存を要求する。"""
    return [
        item["key"] for item in payloads["trigger_sets"]
        if not item["skip"] and sequence_save_path_changed(item)
        and any(
            (entry := save_plan.entry_for(CHILD_KEYMAP, key)) and entry.action == ACTION_SKIP
            for key in item["parent_ids"]
        )
    ]

def sequence_save_path_changed(item: dict[str, Any]) -> bool:
    source_path = str(item.get("source_path") or "")
    return item["action"] == ACTION_SAVE_AS or (
        not source_path
        or os.path.normcase(os.path.abspath(str(item["resolved_path"])))
        != os.path.normcase(os.path.abspath(source_path))
    )

def validate_save_plan(service,
    save_plan: SavePlan,
    runtime: dict[str, Any],
    payloads: dict[str, Any],
    *,
    config_root: str,
    additional_destination_paths: tuple[str, ...] = (),
    additional_unsaved_source_paths: tuple[str, ...] = (),
    disk_check: Callable[[], None] | None = None,
) -> None:
    keymap_ids = {
        normalize_identifier(item.get("id", ""))
        for item in runtime.get("keymaps", [])
        if isinstance(item, dict) and normalize_identifier(item.get("id", ""))
    }
    sequence_keys = {item["key"] for item in payloads["sequences"]}
    trigger_set_ids = {item["key"] for item in payloads["trigger_sets"]}
    seen: set[tuple[str, str]] = set()
    for entry in save_plan.entries:
        if entry.kind not in {CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE}:
            raise SavePlanError(tr("application.save_plan_execution.kind_unknown", kind=entry.kind))
        if entry.action not in {ACTION_SAVE, ACTION_SAVE_AS, ACTION_SKIP}:
            raise SavePlanError(tr("application.save_plan_execution.action_invalid", kind=entry.kind, key=entry.key))
        entry_id = (entry.kind, entry.key)
        if entry_id in seen:
            raise SavePlanError(tr("application.save_plan_execution.entry_duplicate", kind=entry.kind, key=entry.key))
        seen.add(entry_id)
        if entry.kind == CHILD_KEYMAP and entry.key not in keymap_ids:
            raise SavePlanError(tr("application.save_plan_execution.keymap_missing", key=entry.key))
        if entry.kind == CHILD_SEQUENCE and entry.key not in sequence_keys:
            raise SavePlanError(tr("application.save_plan_execution.sequence_missing", key=entry.key))
        if entry.kind == CHILD_TRIGGER_SET and entry.key not in trigger_set_ids:
            raise SavePlanError(tr("application.save_plan_execution.trigger_set_missing", key=entry.key))
        legacy = runtime.get(service.INTERNAL_LEGACY_TRIGGER_SET, {})
        if (entry.kind in {CHILD_KEYMAP, CHILD_TRIGGER_SET} and entry.action == ACTION_SKIP
                and legacy.get("state") == "migrated" and entry.key == legacy.get("keymap_id")):
            raise SavePlanError(tr("application.save_plan_execution.migration_skip"))
        if entry.action == ACTION_SAVE_AS:
            if not entry.target_path.strip():
                raise SavePlanError(tr("application.save_plan_execution.target_empty", kind=entry.kind, key=entry.key))
            target_path = service._resolve_config_relative_path(entry.target_path, config_root)
            try:
                os.makedirs(os.path.dirname(os.path.abspath(target_path)), exist_ok=True)
            except OSError as exc:
                raise SavePlanError(
                    tr("application.save_plan_execution.mkdir_failed", kind=entry.kind, key=entry.key)
                ) from exc

    _validate_destination_overlaps(
        service, payloads, config_root, additional_destination_paths,
        additional_unsaved_source_paths, disk_check=disk_check,
    )
    blocked_sets = trigger_sets_requiring_keymap_save(save_plan, payloads)
    if blocked_sets and not save_plan.allow_deferred_index:
        raise SavePlanError(tr("application.save_plan_execution.keymap_save_required", key=blocked_sets[0]))

    blocked_keys = sequence_keys_requiring_trigger_set_save(service, save_plan, payloads)
    if blocked_keys and not save_plan.allow_deferred_index:
        raise SavePlanError(
            tr("application.save_plan_execution.trigger_set_save_required", key=blocked_keys[0])
        )


def _validate_destination_overlaps(
    service, payloads: dict[str, Any], config_root: str,
    additional_destination_paths: tuple[str, ...] = (),
    additional_unsaved_source_paths: tuple[str, ...] = (),
    disk_check: Callable[[], None] | None = None,
) -> None:
    children = (*payloads["keymaps"], *payloads["trigger_sets"], *payloads["sequences"])
    destinations = [
        item["resolved_path"] for item in children if not item["skip"]
    ] + list(additional_destination_paths)
    moved_sources = [
        item["source_path"]
        for item in children if item.get("relocated") and item.get("source_path")
    ]
    skipped_sources = [
        item["source_path"] for item in children
        if item["skip"] and item.get("source_path")
    ] + [service._resolve_config_relative_path(path, config_root)
         for path in additional_unsaved_source_paths]
    for path in destinations:
        if any(_paths_refer_to_same_file(service, path, source, config_root)
               for source in moved_sources):
            raise SavePlanError(tr(
                "application.save_plan_execution.relocation_source_overwrite", path=path,
            ))
    for path in destinations:
        if any(_paths_refer_to_same_file(service, path, source, config_root)
               for source in skipped_sources):
            raise SavePlanError(tr(
                "application.save_plan_execution.destination_overlaps_unsaved_child",
                path=path,
            ))
    if disk_check is not None:
        disk_check()
    for index, path in enumerate(destinations):
        if any(_paths_refer_to_same_file(service, path, other, config_root)
               for other in destinations[:index]):
            raise SavePlanError(tr(
                "application.save_plan_execution.destination_duplicate", path=path,
            ))


def outside_child_source_paths(
    service, runtime: dict[str, Any], *,
    keymap_ids: set[str], trigger_set_ids: set[str],
) -> tuple[str, ...]:
    """保存対象の外にいる子の元パスを、共有一覧は一度だけ集める。"""
    paths = [str(item.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
             for item in runtime.get("keymaps", []) if isinstance(item, dict)
             and str(item.get("id") or "") not in keymap_ids]
    for owner, members, rows in iter_trigger_sets(runtime):
        if any(str(member["id"]) in trigger_set_ids for member in members):
            continue
        paths.append(str(owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "").strip())
        paths.extend(str(row.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
                     for row, _, _ in sequence_rows(rows))
    return tuple(path for path in paths if path)


def _paths_refer_to_same_file(service, left: str, right: str, config_root: str) -> bool:
    if service.canonical_path(left, config_root) == service.canonical_path(right, config_root):
        return True
    if service.canonical_path(os.path.realpath(left), config_root) == service.canonical_path(
        os.path.realpath(right), config_root
    ):
        return True
    try:
        return os.path.samefile(left, right)
    except OSError:
        return False


def apply_saved_child_paths(service,
    runtime: dict[str, Any],
    payloads: dict[str, Any],
    config_root: str,
    keymap_set_path: str = "",
) -> None:
    _record_saved_child_leaves(service, runtime, payloads, config_root, keymap_set_path)
    paths_by_keymap_id = {
        str(item["id"]): str(item["path"])
        for item in payloads["keymaps"]
        if not item["skip"]
    }
    for keymap in runtime.get("keymaps", []):
        if isinstance(keymap, dict):
            path = paths_by_keymap_id.get(str(keymap.get("id") or ""))
            if path:
                keymap[service.INTERNAL_KEYMAP_SOURCE_PATH] = path

    sequences = {item["key"]: item for item in payloads["sequences"] if not item["skip"]}
    sets = {item["key"]: item for item in payloads["trigger_sets"] if not item["skip"]}
    for owner, members, triggers in iter_trigger_sets(runtime):
        key = str(owner["id"])
        item = sets.get(key)
        if item:
            for member in members:
                member[service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = item["path"]
                if service.PARENT_REFS_KEY in item["payload"]:
                    member[service.INTERNAL_TRIGGER_SET_PARENT_REFS] = safe_deepcopy(item["payload"][service.PARENT_REFS_KEY])
        for trigger, trigger_key, occurrence in sequence_rows(triggers):
            item = sequences.get(compose_sequence_key(key, trigger_key, occurrence))
            if item:
                trigger[service.INTERNAL_SEQUENCE_SOURCE_PATH] = item["path"]
                if service.PARENT_REFS_KEY in item["payload"]:
                    trigger[service.INTERNAL_SEQUENCE_PARENT_REFS] = safe_deepcopy(item["payload"][service.PARENT_REFS_KEY])


def _record_saved_child_leaves(
    service: Any, runtime: dict[str, Any], payloads: dict[str, Any],
    config_root: str, keymap_set_path: str,
) -> None:
    keymaps = {str(item["id"]): item for item in payloads["keymaps"] if not item["skip"]}
    for keymap in runtime.get("keymaps", []):
        item = keymaps.get(str(keymap.get("id") or "")) if isinstance(keymap, dict) else None
        if item:
            vacated_paths.record_path_change(
                service, runtime, path=keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH, ""),
                new_path=item["path"], kind=CHILD_KEYMAP,
                parent_paths=vacated_paths.keymap_parents(keymap_set_path), config_root=config_root,
            )
    sets = {item["key"]: item for item in payloads["trigger_sets"] if not item["skip"]}
    sequences = {item["key"]: item for item in payloads["sequences"] if not item["skip"]}
    for owner, members, triggers in iter_trigger_sets(runtime):
        key = str(owner["id"])
        previous = owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH, "")
        item = sets.get(key)
        if item:
            vacated_paths.record_path_change(
                service, runtime, path=previous, new_path=item["path"], kind=CHILD_TRIGGER_SET,
                parent_paths=vacated_paths.trigger_set_parents(
                    service, runtime, holder_keymaps=members,
                    keymap_set_path=keymap_set_path, config_root=config_root), config_root=config_root,
            )
        _record_saved_sequence_leaves(service, runtime, triggers, key, previous, sequences, config_root)


def _record_saved_sequence_leaves(
    service: Any, runtime: dict[str, Any], triggers: list[dict], key: str,
    previous: str, sequences: dict, config_root: str,
) -> None:
    saved = {}
    for trigger, trigger_key, occurrence in sequence_rows(triggers):
        item = sequences.get(compose_sequence_key(key, trigger_key, occurrence))
        if item:
            saved[id(trigger)] = {**trigger, service.INTERNAL_SEQUENCE_SOURCE_PATH: item["path"]}
    after = [saved.get(id(trigger), trigger) for trigger in triggers]
    vacated_paths.record_rows_leaving(
        service, runtime, triggers, after,
        trigger_set_source=previous, config_root=config_root,
    )
