from __future__ import annotations

import os
from typing import Any


CHILD_SAVE_LOCATION_KEY = "child_save_location"
CHILD_SAVE_LOCATION_NEARBY = "nearby"
CHILD_SAVE_LOCATION_DEFAULT = "default"


def normalize_child_save_location(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    normalized = value.strip()
    if normalized in (CHILD_SAVE_LOCATION_NEARBY, CHILD_SAVE_LOCATION_DEFAULT):
        return normalized
    return ""


def read_child_save_location(service: Any, keymap_set_path: str) -> str:
    if not keymap_set_path:
        return ""
    try:
        if not os.path.isfile(keymap_set_path):
            return ""
        payload = service.repository.load_json(keymap_set_path)
    except (OSError, ValueError, RecursionError):
        return ""
    if not isinstance(payload, dict):
        return ""
    return normalize_child_save_location(payload.get(CHILD_SAVE_LOCATION_KEY))
