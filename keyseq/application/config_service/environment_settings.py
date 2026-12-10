from __future__ import annotations

from typing import Any

from keyseq.domain.config import DEFAULT_KEYBOARD_LAYOUT_ID

from . import split_loading


ENVIRONMENT_SETTING_KEYS = (
    "keyboard_layout",
    "external_keyboard_layouts",
    "keyboard_show_physical_key_labels",
    "debug_jis_special_key_events",
    "select_before_run",
)


def normalize_environment_settings(
    service: Any, startup_settings: Any, *, config_root: str,
) -> dict[str, Any]:
    settings = startup_settings if isinstance(startup_settings, dict) else {}
    layout = settings.get("keyboard_layout")
    normalized: dict[str, Any] = {
        "keyboard_layout": (
            layout.strip() or DEFAULT_KEYBOARD_LAYOUT_ID
            if isinstance(layout, str) else DEFAULT_KEYBOARD_LAYOUT_ID
        ),
        "external_keyboard_layouts": split_loading.normalize_external_keyboard_layouts(
            service, settings.get("external_keyboard_layouts"), config_root=config_root,
        ),
    }
    for key in ENVIRONMENT_SETTING_KEYS[2:]:
        value = settings.get(key)
        normalized[key] = value if isinstance(value, bool) else False
    return normalized


def apply_environment_settings(
    service: Any, runtime: dict[str, Any], startup_settings: Any, *, config_root: str,
) -> dict[str, Any]:
    runtime.update(normalize_environment_settings(service, startup_settings, config_root=config_root))
    return runtime
