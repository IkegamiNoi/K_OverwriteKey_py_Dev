"""Runtime-only records of child paths whose parent links were removed."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

from keyseq.application.save_plan import (
    CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET, compose_sequence_key,
    sequence_rows,
)
from keyseq.domain.keymap_triggers import (
    get_active_triggers, iter_trigger_sets, trigger_set_members,
)

from .disk_reference_chain import DiskReferenceChain


@dataclass(frozen=True)
class VacatedPath:
    path: str
    kind: str
    parent_path: str


def vacated_entries(service: Any, runtime: Any) -> tuple[VacatedPath, ...]:
    values = runtime.get(service.INTERNAL_VACATED_PATHS) if isinstance(runtime, dict) else None
    if not isinstance(values, list):
        return ()
    return tuple(VacatedPath(item["path"], item["kind"], item["parent_path"])
                 for item in values if isinstance(item, dict)
                 and all(isinstance(item.get(key), str) and item[key]
                         for key in ("path", "kind", "parent_path"))
                 and item["kind"] in (CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE))


def _entry_key(service: Any, entry: VacatedPath, config_root: str) -> tuple[str, str, str]:
    return (service.canonical_path(entry.path, config_root), entry.kind,
            service.canonical_path(entry.parent_path, config_root))


def record_leave(service: Any, runtime: dict, *, path: str, kind: str,
                 parent_paths: Iterable[str], config_root: str) -> None:
    if not path:
        return
    entries = list(vacated_entries(service, runtime))
    seen = {_entry_key(service, entry, config_root) for entry in entries}
    for parent in parent_paths:
        if not parent:
            continue
        entry = VacatedPath(service.resolve_config_path(path, config_root), kind,
                            service.resolve_config_path(parent, config_root))
        key = _entry_key(service, entry, config_root)
        if key not in seen:
            entries.append(entry)
            seen.add(key)
    if entries:
        runtime[service.INTERNAL_VACATED_PATHS] = [asdict(entry) for entry in entries]


def merge_entries(service: Any, source: Any, target: dict) -> None:
    """Copy runtime records without sharing a mutable list with the input."""
    entries = vacated_entries(service, target)
    combined = dict.fromkeys((*entries, *vacated_entries(service, source)))
    if combined:
        target[service.INTERNAL_VACATED_PATHS] = [asdict(entry) for entry in combined]


def copy_runtime(service: Any, runtime: dict[str, Any]) -> dict[str, Any]:
    copied = dict(runtime)
    values = runtime.get(service.INTERNAL_VACATED_PATHS)
    copied[service.INTERNAL_VACATED_PATHS] = list(values) if isinstance(values, list) else []
    return copied


def keymap_parents(keymap_set_path: str) -> tuple[str, ...]:
    return (keymap_set_path,) if keymap_set_path else ()


def trigger_set_parents(service: Any, runtime: dict, *, holder_keymaps: Iterable[dict],
                        keymap_set_path: str, config_root: str) -> tuple[str, ...]:
    paths = [item.get(service.INTERNAL_KEYMAP_SOURCE_PATH, "") for item in holder_keymaps]
    paths.extend(entry.path for entry in vacated_entries(service, runtime)
                 if entry.kind == CHILD_KEYMAP)
    paths.extend(keymap_parents(keymap_set_path))
    return tuple(service.resolve_config_path(path, config_root) for path in paths if path)


def sequence_parents(service: Any, runtime: dict, *, trigger_set_source: str) -> tuple[str, ...]:
    paths = [trigger_set_source] if trigger_set_source else []
    paths.extend(entry.path for entry in vacated_entries(service, runtime)
                 if entry.kind == CHILD_TRIGGER_SET)
    return tuple(paths)


def rows_leaving(service: Any, before: Iterable[dict], after: Iterable[dict],
                 config_root: str) -> list[dict]:
    remaining = {service.canonical_path(row.get(service.INTERNAL_SEQUENCE_SOURCE_PATH, ""),
                                        config_root)
                 for row in after if isinstance(row, dict)}
    return [row for row in before if isinstance(row, dict)
            and row.get(service.INTERNAL_SEQUENCE_SOURCE_PATH)
            and service.canonical_path(row[service.INTERNAL_SEQUENCE_SOURCE_PATH], config_root)
            not in remaining]


def prune(service: Any, runtime: dict, chain: DiskReferenceChain, config_root: str) -> None:
    if not chain.root_read:
        return
    references = {(service.canonical_path(ref.parent_path, config_root),
                   service.canonical_path(ref.path, config_root)) for ref in chain.references}
    # An unread ancestor can conceal the parent; absence is then unproven.
    unread_ancestors = bool(chain.unread_files)
    retained = []
    for entry in vacated_entries(service, runtime):
        path, _, parent = _entry_key(service, entry, config_root)
        if parent in chain.read_files and (parent, path) not in references:
            continue
        if parent not in chain.reached_files and not unread_ancestors:
            continue
        retained.append(asdict(entry))
    if service.INTERNAL_VACATED_PATHS in runtime:
        runtime[service.INTERNAL_VACATED_PATHS] = retained


def record_path_change(service: Any, runtime: dict, *, path: str, new_path: str,
                       kind: str, parent_paths: Iterable[str], config_root: str) -> None:
    if path and service.canonical_path(path, config_root) != service.canonical_path(new_path, config_root):
        record_leave(service, runtime, path=path, kind=kind,
                     parent_paths=parent_paths, config_root=config_root)


def record_rows_leaving(service: Any, runtime: dict, before: Iterable[dict], after: Iterable[dict],
                        *, trigger_set_source: str, config_root: str) -> None:
    parents = sequence_parents(service, runtime, trigger_set_source=trigger_set_source)
    for row in rows_leaving(service, before, after, config_root):
        record_leave(service, runtime, path=row[service.INTERNAL_SEQUENCE_SOURCE_PATH],
                     kind=CHILD_SEQUENCE, parent_paths=parents, config_root=config_root)


def _record_detached_set(service: Any, runtime: dict, keymap: dict, members: list[dict],
                         *, keymap_set_path: str, config_root: str) -> None:
    previous = keymap.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH, "")
    record_leave(service, runtime, path=previous, kind=CHILD_TRIGGER_SET,
                 parent_paths=trigger_set_parents(service, runtime, holder_keymaps=[keymap],
                                                keymap_set_path=keymap_set_path, config_root=config_root),
                 config_root=config_root)
    if len(members) == 1:
        record_rows_leaving(service, runtime, keymap.get("triggers", []), [],
                            trigger_set_source=previous, config_root=config_root)


def record_keymap_removal(service: Any, runtime: dict, keymap: dict,
                          *, keymap_set_path: str, config_root: str) -> None:
    members = trigger_set_members(runtime, str(keymap.get("id") or ""))
    record_leave(service, runtime, path=keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH, ""),
                 kind=CHILD_KEYMAP, parent_paths=keymap_parents(keymap_set_path), config_root=config_root)
    _record_detached_set(service, runtime, keymap, members,
                         keymap_set_path=keymap_set_path, config_root=config_root)


def record_trigger_set_replacement(service: Any, runtime: dict, *, previous_path: str,
                                   new_path: str, keymap_set_path: str, config_root: str) -> None:
    if not previous_path or service.canonical_path(previous_path, config_root) == service.canonical_path(new_path, config_root):
        return
    members = trigger_set_members(runtime)
    keymap = next((item for item in members if item.get("id") == runtime.get("active_keymap_id")), None)
    if keymap is not None:
        _record_detached_set(service, runtime, keymap, members,
                             keymap_set_path=keymap_set_path, config_root=config_root)


def record_saved_trigger_set(service: Any, runtime: dict, triggers: list[dict], *,
                             previous_path: str, new_path: str, keymap_set_path: str,
                             config_root: str) -> None:
    record_path_change(
        service, runtime, path=previous_path, new_path=new_path, kind=CHILD_TRIGGER_SET,
        parent_paths=trigger_set_parents(service, runtime, holder_keymaps=trigger_set_members(runtime),
                                        keymap_set_path=keymap_set_path, config_root=config_root),
        config_root=config_root,
    )
    record_rows_leaving(
        service, runtime, get_active_triggers(runtime), triggers,
        trigger_set_source=previous_path, config_root=config_root,
    )


def record_saved_child_leaves(
    service: Any, runtime: dict[str, Any], payloads: dict[str, Any],
    config_root: str, keymap_set_path: str,
) -> None:
    keymaps = {str(item["id"]): item for item in payloads["keymaps"] if not item["skip"]}
    for keymap in runtime.get("keymaps", []):
        item = keymaps.get(str(keymap.get("id") or "")) if isinstance(keymap, dict) else None
        if item:
            record_path_change(
                service, runtime, path=keymap.get(service.INTERNAL_KEYMAP_SOURCE_PATH, ""),
                new_path=item["path"], kind=CHILD_KEYMAP,
                parent_paths=keymap_parents(keymap_set_path), config_root=config_root,
            )
    sets = {item["key"]: item for item in payloads["trigger_sets"] if not item["skip"]}
    sequences = {item["key"]: item for item in payloads["sequences"] if not item["skip"]}
    for owner, members, triggers in iter_trigger_sets(runtime):
        key = str(owner["id"])
        previous = owner.get(service.INTERNAL_TRIGGER_SET_SOURCE_PATH, "")
        item = sets.get(key)
        if item:
            record_path_change(
                service, runtime, path=previous, new_path=item["path"], kind=CHILD_TRIGGER_SET,
                parent_paths=trigger_set_parents(
                    service, runtime, holder_keymaps=members,
                    keymap_set_path=keymap_set_path, config_root=config_root), config_root=config_root,
            )
        record_saved_sequence_leaves(
            service, runtime, triggers, key, previous, sequences, config_root,
        )


def record_saved_sequence_leaves(
    service: Any, runtime: dict[str, Any], triggers: list[dict], key: str,
    previous: str, sequences: dict, config_root: str,
) -> None:
    saved = {}
    for trigger, trigger_key, occurrence in sequence_rows(triggers):
        item = sequences.get(compose_sequence_key(key, trigger_key, occurrence))
        if item:
            saved[id(trigger)] = {**trigger, service.INTERNAL_SEQUENCE_SOURCE_PATH: item["path"]}
    after = [saved.get(id(trigger), trigger) for trigger in triggers]
    record_rows_leaving(
        service, runtime, triggers, after,
        trigger_set_source=previous, config_root=config_root,
    )
