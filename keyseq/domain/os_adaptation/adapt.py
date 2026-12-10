from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Literal

from ..config import normalize_key_name, resolve_hook_keys_individual
from ..hotkey import validate_hotkey_syntax
from ..key_hold import KeyHoldSpec, parse_key_hold
from .names import (
    HOTKEY_EXCEPTIONS, OUTPUT_KEY_TABLES, PRESS_KEY_TABLES, UNMAPPED_HOTKEYS,
    UNMAPPED_KEYS, canonical_key_name, collapse_key_side, foreign_key_names,
    other_os, parse_source_os,
)
from .paths import adapt_relative_path, is_absolute_path

REASON_UNMAPPED = "unmapped"
REASON_ABSOLUTE_PATH = "absolute_path"
REASON_OVERLAP = "overlap"
REASON_HOTKEY_SYNTAX = "hotkey_syntax"


@dataclass(frozen=True)
class AdaptationDecision:
    source_os: str
    scope: Literal["all", "foreign_only"]
    inferred: bool


@dataclass(frozen=True)
class ItemLocation:
    kind: str
    keymap_id: str = ""
    keymap_label: str = ""
    trigger_key: str = ""
    line: int | None = None


@dataclass(frozen=True)
class SkippedItem:
    location: ItemLocation
    value: str
    reason: str


@dataclass(frozen=True)
class AdaptationReport:
    """Counts changed string fields, including mapping endpoints and targets."""

    converted_keys: int
    converted_paths: int
    skipped: tuple[SkippedItem, ...]


@dataclass
class _Item:
    owner: dict
    field: object
    old: str
    location: ItemLocation
    side: str = "press"
    group: int | None = None
    unit: object = None
    dict_key: bool = False
    new: str = ""
    reason: str = ""
    eligible: bool = False

    def __post_init__(self) -> None:
        self.new = self.old


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _dicts(value: object) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def _add(items: list[_Item], owner: dict, field: object,
         location: ItemLocation, *, side: str = "press", group: int | None = None,
         unit: object = None, dict_key: bool = False) -> None:
    value = field if dict_key else owner.get(field)
    if isinstance(value, str) and value.strip():
        items.append(_Item(owner, field, value, location, side, group, unit, dict_key))


def _mapping_items(items: list[_Item], mapping: object, location: ItemLocation,
                   values: bool) -> None:
    if not isinstance(mapping, dict):
        return
    for key in mapping:
        # A mapping pair shares selection and rollback, but reports its offending fields.
        unit = (id(mapping), key)
        _add(items, mapping, key, location, group=id(mapping), unit=unit, dict_key=True)
        if values:
            _add(items, mapping, key, location, unit=unit)


def _action_side(action: dict) -> str:
    kind = _text(action.get("type")).strip().lower()
    if kind == "key_hold":
        parsed = parse_key_hold(action)
        return "output" if isinstance(parsed, KeyHoldSpec) and parsed.key else ""
    if kind == "system":
        op = _text(action.get("op")).strip().lower()
        return "target" if op in ("back", "rewind", "call") else ""
    return {"hotkey": "hotkey", "file_line": "path"}.get(kind, "")


def _trigger_items(items: list[_Item], keymap: dict, identity: tuple[str, str]) -> None:
    triggers = keymap.get("triggers")
    for trigger in _dicts(triggers):
        key = _text(trigger.get("key"))
        location = ItemLocation("trigger", *identity, key)
        _add(items, trigger, "key", location, group=id(triggers))
        actions = trigger.get("actions")
        for line, action in enumerate(actions if isinstance(actions, list) else [], 1):
            if not isinstance(action, dict):
                continue
            side = _action_side(action)
            if side:
                field = {"path": "path", "target": "target"}.get(side, "value")
                _add(items, action, field, ItemLocation("action", *identity, key, line),
                     side=side, group=id(triggers) if side == "target" else None)


def _collect(runtime: dict) -> list[_Item]:
    items: list[_Item] = []
    for keymap in _dicts(runtime.get("keymaps")):
        identity = (_text(keymap.get("id")), _text(keymap.get("label")))
        _mapping_items(items, keymap.get("mappings"), ItemLocation("mapping", *identity), True)
        _trigger_items(items, keymap, identity)
    _mapping_items(items, runtime.get("keymap_switch_keys"), ItemLocation("switch_key"), False)
    if resolve_hook_keys_individual(runtime):
        for field, kind in (("hook_stop_key", "stop_key"), ("hook_toggle_key", "toggle_key")):
            _add(items, runtime, field, ItemLocation(kind))
    for layout in _dicts(runtime.get("external_keyboard_layouts")):
        _add(items, layout, "path", ItemLocation("external_layout"), side="path")
    return items


def _has_foreign(item: _Item, current_os: str) -> bool:
    return any(canonical_key_name(p) in foreign_key_names(current_os)
               for p in item.old.split("+"))


def decide_adaptation(runtime: Mapping, source_os_value: object,
                      current_os: str) -> AdaptationDecision | None:
    if current_os not in tuple(PRESS_KEY_TABLES):
        return None
    source = parse_source_os(source_os_value)
    if source and source != current_os:
        return AdaptationDecision(source, "all", False)
    if any(_has_foreign(item, current_os) for item in _collect(dict(runtime))
           if item.side not in ("path", "target")):
        return AdaptationDecision(other_os(current_os), "foreign_only", True)
    return None


def _convert_key(item: _Item, source: str) -> None:
    item.eligible = True
    if item.side == "hotkey":
        error, _, parts = validate_hotkey_syntax(item.old)
        if error:
            item.reason = REASON_HOTKEY_SYNTAX
            return
    else:
        parts = [item.old]
    parts = [canonical_key_name(part) for part in parts]
    combination = frozenset(collapse_key_side(part) for part in parts)
    if any(p in UNMAPPED_KEYS[source] for p in parts) or (
            item.side == "hotkey" and combination in UNMAPPED_HOTKEYS[source]):
        item.reason = REASON_UNMAPPED
        return
    table = PRESS_KEY_TABLES[source] if item.side == "press" else OUTPUT_KEY_TABLES[source]
    converted = [table.get(part, part) for part in parts]
    if item.side == "hotkey" and combination in HOTKEY_EXCEPTIONS[source]:
        converted = HOTKEY_EXCEPTIONS[source][combination].split("+")
    if len(set(converted)) != len(converted):
        item.reason = REASON_OVERLAP
    elif converted != parts:
        item.new = "+".join(converted)


def _resolve_overlaps(items: list[_Item]) -> None:
    grouped = [i for i in items if i.group is not None and i.side == "press"]
    # Restoring a conflicting name can expose another collision with a converted name.
    while True:
        counts = Counter((i.group, canonical_key_name(i.new)) for i in grouped)
        active = {(i.group, canonical_key_name(i.new)) for i in grouped if i.eligible}
        overlaps = [i for i in grouped if counts[i.group, canonical_key_name(i.new)] > 1
                    and (i.group, canonical_key_name(i.new)) in active]
        changed = any(i.new != i.old for i in overlaps)
        conflicting_ids = {id(i) for i in overlaps}
        units = {i.unit for i in overlaps if i.unit is not None}
        for item in items:
            if id(item) in conflicting_ids or (item.unit is not None and item.unit in units):
                item.new = item.old
            if id(item) in conflicting_ids:
                item.reason = REASON_OVERLAP
        if not changed:
            return


def _keep_unmapped_pairs(items: list[_Item]) -> None:
    units = {i.unit for i in items if i.unit is not None and i.reason == REASON_UNMAPPED}
    for item in items:
        if item.unit is not None and item.unit in units:
            item.new = item.old


def _follow_targets(items: list[_Item]) -> None:
    triggers = [i for i in items if i.location.kind == "trigger"]
    for item in items:
        if item.side != "target":
            continue
        for trigger in triggers:
            if (item.group == trigger.group
                    and normalize_key_name(item.old) == normalize_key_name(trigger.old)):
                if trigger.new != trigger.old:
                    item.new = trigger.new
                break


def _write_items(items: list[_Item]) -> None:
    replacements = {(id(i.owner), i.field): i.new for i in items if i.dict_key}
    for item in items:
        if not item.dict_key and item.new != item.old:
            item.owner[item.field] = item.new
    owners = {id(i.owner): i.owner for i in items if i.dict_key}
    for owner_id, owner in owners.items():
        pairs = [(replacements.get((owner_id, key), key), value) for key, value in owner.items()]
        owner.clear()
        owner.update(pairs)


def _convert_items(items: list[_Item], decision: AdaptationDecision, current_os: str) -> None:
    units = {i.unit for i in items if i.unit is not None and _has_foreign(i, current_os)}
    for item in items:
        if item.side == "target":
            continue
        if item.side == "path":
            if decision.scope == "all":
                if is_absolute_path(item.old):
                    item.reason = REASON_ABSOLUTE_PATH
                else:
                    item.new = adapt_relative_path(item.old, decision.source_os, current_os)
        elif decision.scope == "all" or _has_foreign(item, current_os) or (
                item.unit is not None and item.unit in units):
            _convert_key(item, decision.source_os)


def adapt_runtime(runtime: Mapping, decision: AdaptationDecision,
                  current_os: str) -> tuple[dict, AdaptationReport]:
    """Adapt a detached copy; report action locations with one-based line numbers."""
    result = deepcopy(dict(runtime))
    items = _collect(result)
    if (decision.source_os in tuple(PRESS_KEY_TABLES)
            and current_os in tuple(PRESS_KEY_TABLES)):
        _convert_items(items, decision, current_os)
        _keep_unmapped_pairs(items)
        _resolve_overlaps(items)
        _follow_targets(items)
        _write_items(items)
    skipped = tuple(SkippedItem(i.location, i.old, i.reason) for i in items if i.reason)
    return result, AdaptationReport(
        sum(i.new != i.old for i in items if i.side != "path"),
        sum(i.new != i.old for i in items if i.side == "path"), skipped,
    )
