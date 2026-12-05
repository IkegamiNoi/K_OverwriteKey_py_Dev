from __future__ import annotations

import os
import re
from typing import Any

from keyseq.application.save_plan import ACTION_SAVE_AS, CHILD_TRIGGER_SET, SavePlan


class PathReservations(dict[str, set[str]]):
    """未処理の子の予約と、同じ元パスを順番に上書きできる子と、別名保存の明示先だけが付けた使用済みの印を保持する。"""

    def __init__(self) -> None:
        super().__init__()
        self.overwrite_owners: dict[str, set[str]] = {}
        self.explicit_only_paths: set[str] = set()


def mark_used_path(path: str, used_paths: set[str],
    reserved: PathReservations | None = None, *, explicit: bool = False,
) -> None:
    if reserved is not None:
        if not explicit:
            reserved.explicit_only_paths.discard(path)
        elif path not in used_paths:
            reserved.explicit_only_paths.add(path)
    used_paths.add(path)


def can_use_source_path(path: str, used_paths: set[str],
    reserved: PathReservations | None = None, child_id: str = "",
) -> bool:
    if reserved is not None and child_id in reserved.overwrite_owners.get(path, set()):
        used_paths = used_paths - reserved.explicit_only_paths
    return can_use_path(path, used_paths, reserved, child_id)


def can_use_path(path: str, used_paths: set[str],
    reserved: PathReservations | None = None, child_id: str = "",
) -> bool:
    owners = reserved.get(path, set()) if reserved is not None else set()
    overwriters = reserved.overwrite_owners.get(path, set()) if reserved is not None else set()
    # 同じ元ファイルへの上書き保存どうしだけは、先に処理する子が使える。
    competing = owners - (overwriters if child_id in overwriters else {child_id})
    return path not in used_paths and not competing


def is_relocated_source(service, source_path: str, directory: str, config_root: str) -> bool:
    if not source_path or not directory:
        return False
    source = service._resolve_config_relative_path(source_path, config_root)
    return os.path.dirname(service.canonical_path(source, config_root)) != service.canonical_path(directory, config_root)


def relocated_save_path(service, source_path: str, directory: str,
    used_paths: set[str], config_root: str,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    source = service._resolve_config_relative_path(source_path, config_root)
    filename = os.path.basename(source)
    stem = os.path.splitext(filename)[0]
    index = 1
    while True:
        candidate = os.path.join(directory, filename if index == 1 else f"{stem}_{index}.json")
        canonical = service.canonical_path(candidate, config_root)
        if can_use_path(canonical, used_paths, reserved, child_id):
            mark_used_path(canonical, used_paths, reserved)
            return service.to_config_relative_or_absolute(candidate, config_root)
        index += 1


def resolve_trigger_set_save_path(
    service,
    keymap: dict[str, Any],
    *,
    config_root: str,
    keymap_set_path: str,
    split_base_dir: str,
    save_plan: SavePlan,
    used_paths: set[str],
    relocate_existing: bool = False,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    entry = save_plan.entry_for(CHILD_TRIGGER_SET, str(keymap["id"]))
    explicit = entry.target_path if entry is not None and entry.action == ACTION_SAVE_AS else ""
    source_path = str(keymap.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH) or "").strip()
    directory = os.path.join(split_base_dir, "trigger_sets") if split_base_dir else ""
    if not explicit and relocate_existing and is_relocated_source(service, source_path, directory, config_root):
        stored = relocated_save_path(service, source_path, directory, used_paths, config_root, reserved, child_id)
        return service._resolve_config_relative_path(stored, config_root)
    candidate = explicit or source_path
    if candidate:
        resolved = service._resolve_config_relative_path(candidate, config_root)
        canonical = service.canonical_path(resolved, config_root)
        if explicit or can_use_source_path(canonical, used_paths, reserved, child_id):
            mark_used_path(canonical, used_paths, reserved, explicit=bool(explicit))
            return resolved
    default = default_trigger_set_path(
        service, keymap_set_path, config_root=config_root, split_base_dir=split_base_dir,
    )
    stored = allocate_unique_absolute_path(
        service, os.path.dirname(default), os.path.splitext(os.path.basename(default))[0],
        "trigger_set", used_paths, config_root, reserved, child_id,
    )
    return service._resolve_config_relative_path(stored, config_root)

def resolve_sequence_save_path(
    service,
    trigger: dict[str, Any],
    *,
    config_root: str,
    trigger_set_path: str,
    sequences_dir: str,
    used_paths: set[str],
    relocate_existing: bool = False,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    source_path = str(trigger.get(service.INTERNAL_SEQUENCE_SOURCE_PATH) or "").strip()
    if relocate_existing and is_relocated_source(service, source_path, sequences_dir, config_root):
        return relocated_save_path(service, source_path, sequences_dir, used_paths, config_root, reserved, child_id)
    if source_path:
        resolved_source_path = service._resolve_config_relative_path(source_path, config_root)
        stored_source_path = service.to_config_relative_or_absolute(resolved_source_path, config_root)
        collision_key = service.canonical_path(stored_source_path, config_root)
        if can_use_source_path(collision_key, used_paths, reserved, child_id):
            mark_used_path(collision_key, used_paths, reserved)
            return stored_source_path

    base_name = resolve_sequence_file_base_name(service, trigger)
    if is_default_trigger_set_area(service, trigger_set_path, config_root):
        return allocate_unique_relative_path(
            service,
            service.SEQUENCES_RELATIVE_DIR,
            base_name,
            "sequence",
            used_paths,
            config_root,
            reserved, child_id,
        )

    sequence_dir = sequences_dir or os.path.join(os.path.dirname(os.path.abspath(trigger_set_path)), "sequences")
    return allocate_unique_absolute_path(service, sequence_dir, base_name, "sequence", used_paths, config_root, reserved, child_id)


def resolve_sequence_file_base_name(service, trigger: dict[str, Any]) -> str:
    for candidate in (trigger.get("label"), trigger.get("key"), "sequence"):
        slug = slugify_file_stem(candidate)
        if slug:
            return slug
    return "sequence"


def is_default_trigger_set_area(service, trigger_set_path: str, config_root: str) -> bool:
    return service.is_path_within(
        trigger_set_path,
        os.path.join(config_root, "user", "trigger_sets"),
        config_root,
    )


def allocate_unique_relative_path(
    service,
    relative_dir: str,
    base_name: str,
    fallback: str,
    used_paths: set[str],
    config_root: str,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    stem = slugify_file_stem(base_name) or fallback
    index = 1
    while True:
        suffix = "" if index == 1 else f"_{index}"
        candidate = os.path.join(relative_dir, f"{stem}{suffix}.json")
        stored_candidate = service._normalize_path_separators(candidate)
        collision_key = service.canonical_path(stored_candidate, config_root)
        if can_use_path(collision_key, used_paths, reserved, child_id):
            mark_used_path(collision_key, used_paths, reserved)
            return stored_candidate
        index += 1


def allocate_unique_absolute_path(
    service,
    directory: str,
    base_name: str,
    fallback: str,
    used_paths: set[str],
    config_root: str,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    stem = slugify_file_stem(base_name) or fallback
    index = 1
    while True:
        suffix = "" if index == 1 else f"_{index}"
        candidate = os.path.join(directory, f"{stem}{suffix}.json")
        stored = service.to_config_relative_or_absolute(candidate, config_root)
        collision_key = service.canonical_path(stored, config_root)
        if can_use_path(collision_key, used_paths, reserved, child_id):
            mark_used_path(collision_key, used_paths, reserved)
            return stored
        index += 1


def resolve_keymap_file_base_name(
    service, keymap: dict[str, Any], keymap_set_path: str = ""
) -> str:
    source_path = str(keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH) or "").strip()
    if source_path:
        normalized_source = service._normalize_path_separators(source_path)
        source_prefix = service._normalize_path_separators(service.KEYMAPS_RELATIVE_DIR) + "/"
        if normalized_source.startswith(source_prefix):
            filename = os.path.splitext(os.path.basename(normalized_source))[0]
            slug = slugify_file_stem(filename)
            if slug:
                return slug

    label = str(keymap.get("label") or "").strip()
    if label:
        slug = slugify_file_stem(label)
        if slug:
            return slug
    else:
        keymap_set_stem = slugify_file_stem(
            os.path.splitext(os.path.basename(keymap_set_path))[0]
        )
        if keymap_set_stem:
            return keymap_set_stem

    for candidate in (keymap.get("id"), "keymap"):
        slug = slugify_file_stem(candidate)
        if slug:
            return slug
    return "keymap"


def allocate_unique_keymap_path(
    service,
    base_name: str,
    used_relative_paths: set[str],
    config_root: str,
    reserved: PathReservations | None = None, child_id: str = "",
) -> str:
    return allocate_unique_relative_path(
        service, service.KEYMAPS_RELATIVE_DIR, base_name, "keymap",
        used_relative_paths, config_root, reserved, child_id,
    )


def default_trigger_set_path(
    service,
    parent_keymap_path: str,
    *,
    config_root: str,
    split_base_dir: str,
) -> str:
    stem = slugify_file_stem(os.path.splitext(os.path.basename(parent_keymap_path))[0])
    filename = f"{stem or 'default'}.json"
    if split_base_dir:
        return os.path.join(split_base_dir, "trigger_sets", filename)
    return service._resolve_config_relative_path(
        os.path.join(service.TRIGGER_SETS_RELATIVE_DIR, filename),
        config_root,
    )


def default_individual_hotkey_presets_path(
    service,
    keymap_set_path: str,
    *,
    config_root: str,
) -> str:
    stem = slugify_file_stem(os.path.splitext(os.path.basename(keymap_set_path))[0])
    filename = f"{stem or 'default'}.json"
    hotkey_presets_dir = os.path.dirname(
        os.path.dirname(service.HOTKEY_PRESETS_RELATIVE_PATH)
    )
    return service._resolve_config_relative_path(
        os.path.join(hotkey_presets_dir, filename),
        config_root,
    )


def slugify_file_stem(value: Any) -> str:
    normalized = str(value or "").strip()
    normalized = re.sub(r'[\\/:*?"<>|]+', "_", normalized)
    normalized = re.sub(r"_+", "_", normalized)
    normalized = normalized.strip(" ._")
    if not normalized:
        return ""
    reserved_names = {
        "con",
        "prn",
        "aux",
        "nul",
        "com1",
        "com2",
        "com3",
        "com4",
        "com5",
        "com6",
        "com7",
        "com8",
        "com9",
        "lpt1",
        "lpt2",
        "lpt3",
        "lpt4",
        "lpt5",
        "lpt6",
        "lpt7",
        "lpt8",
        "lpt9",
    }
    if normalized.lower() in reserved_names:
        normalized = f"{normalized}_"
    return normalized
