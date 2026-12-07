from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Sequence

from keyseq.application.save_plan import CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET
from keyseq.domain.config import coerce_label

KIND_KEYMAP_SET = "keymap_set"


@dataclass(frozen=True)
class DiskReference:
    path: str
    kind: str
    parent_path: str


@dataclass(frozen=True)
class WrittenFile:
    path: str
    kind: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class DiskReferenceChain:
    references: tuple[DiskReference, ...]
    read_files: frozenset[str]
    root_read: bool
    reached_files: frozenset[str] = frozenset()
    unread_files: frozenset[str] = frozenset()


def _comparison_path(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def _directory_entry(path: str) -> str:
    return os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))


def reads_written_payload(path: str, written_path: str) -> bool:
    target = _comparison_path(_directory_entry(written_path))
    current = _directory_entry(path)
    for _ in range(40):
        if _comparison_path(current) == target:
            return True
        if not os.path.islink(current):
            return False
        link = os.readlink(current)
        current = os.path.join(os.path.dirname(current), link) if not os.path.isabs(link) else link
        current = _directory_entry(current)
    return False


def _references(data: dict[str, Any]) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    entries = data.get("keymaps")
    if isinstance(entries, list):
        for entry in entries:
            value = coerce_label(entry.get("path") if isinstance(entry, dict) else entry)
            if value:
                result.append((value, CHILD_KEYMAP))
    active = coerce_label(data.get("active_keymap_path"))
    if active:
        result.append((active, CHILD_KEYMAP))
    legacy = coerce_label(data.get("trigger_set_path"))
    if legacy:
        result.append((legacy, CHILD_TRIGGER_SET))
    return result


def _child_references(data: dict[str, Any], kind: str) -> list[tuple[str, str]]:
    if kind == KIND_KEYMAP_SET:
        return _references(data)
    if kind == CHILD_KEYMAP:
        path = coerce_label(data.get("trigger_set_path"))
        return [(path, CHILD_TRIGGER_SET)] if path else []
    if kind == CHILD_TRIGGER_SET:
        triggers = data.get("triggers")
        if isinstance(triggers, list):
            return [(path, CHILD_SEQUENCE) for item in triggers
                    if isinstance(item, dict)
                    if (path := coerce_label(item.get("sequence_path")))]
    return []


def collect_disk_references(
    service: Any, *, root_path: str, root_payload: dict[str, Any] | None,
    written: Sequence[WrittenFile], config_root: str,
) -> DiskReferenceChain:
    if root_payload is None and not root_path:
        return DiskReferenceChain((), frozenset(), False)
    root_resolved = service.resolve_config_path(root_path, config_root) if root_path else ""
    root_canonical = service.canonical_path(root_resolved, config_root) if root_resolved else ""
    if root_payload is not None:
        root_data = root_payload
    elif root_resolved and os.path.isfile(root_resolved):
        root_data = service._load_optional_json(root_resolved)
    else:
        root_data = None
    if not isinstance(root_data, dict):
        reached = frozenset({root_canonical}) if root_canonical else frozenset()
        unread = reached if root_payload is None and root_canonical else frozenset()
        return DiskReferenceChain((), frozenset(), False, reached, unread)
    refs: list[DiskReference] = []
    read_files: set[str] = set()
    unread_files: set[str] = set()
    seen_refs: set[tuple[str, str, str]] = set()
    seen_reads: set[tuple[str, str]] = set()
    reached_files = {service.canonical_path(root_resolved, config_root)} if root_resolved else set()

    def visit(path: str, kind: str, parent: str, parent_is_payload: bool) -> None:
        resolved = service.resolve_config_path(path, config_root)
        reached_files.add(service.canonical_path(resolved, config_root))
        ref = DiskReference(resolved, kind, parent)
        ref_key = (resolved, kind, parent)
        if not parent_is_payload and ref_key not in seen_refs:
            refs.append(ref)
            seen_refs.add(ref_key)
        if kind == CHILD_SEQUENCE:
            return
        canonical = service.canonical_path(resolved, config_root)
        read_key = (canonical, kind)
        if read_key in seen_reads:
            return
        seen_reads.add(read_key)
        override = next((item for item in written if reads_written_payload(resolved, item.path)), None)
        if override is not None:
            read_files.add(canonical)
            if override.kind != kind:
                return
            content = override.payload
        else:
            if not os.path.isfile(resolved):
                unread_files.add(canonical)
                return
            content = service._load_optional_json(resolved)
            if isinstance(content, dict):
                read_files.add(canonical)
        if not isinstance(content, dict):
            unread_files.add(canonical)
            return
        for child, child_kind in _child_references(content, kind):
            visit(child, child_kind, resolved, override is not None)

    root_kind = KIND_KEYMAP_SET
    if root_payload is not None or isinstance(root_data, dict):
        read_files.add(root_canonical)
    for child, child_kind in _child_references(root_data, root_kind):
        visit(child, child_kind, root_resolved, root_payload is not None)
    return DiskReferenceChain(
        tuple(refs), frozenset(read_files), True, frozenset(reached_files),
        frozenset(unread_files),
    )
