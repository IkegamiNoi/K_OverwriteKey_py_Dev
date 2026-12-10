from __future__ import annotations

OS_WINDOWS = "windows"
OS_MACOS = "macos"

MAC_ONLY_MODIFIER_NAMES = frozenset({
    "command", "left command", "right command", "cmd", "option",
    "left option", "right option",
})
WINDOWS_ONLY_MODIFIER_NAMES = frozenset({
    "windows", "left windows", "right windows", "win", "left win",
    "right win", "alt", "left alt", "right alt", "left menu",
})
KEY_ALIASES = {
    "win": "windows", "left win": "left windows", "right win": "right windows",
    "left menu": "left alt", "right menu": "right alt",
    "cmd": "command", "left cmd": "left command", "right cmd": "right command",
    "control": "ctrl", "left control": "left ctrl", "right control": "right ctrl",
    "altgr": "alt gr",
}


def parse_source_os(value: object) -> str | None:
    normalized = value.strip().lower() if isinstance(value, str) else None
    return normalized if normalized in (OS_WINDOWS, OS_MACOS) else None


def other_os(os_name: str) -> str:
    return OS_MACOS if os_name == OS_WINDOWS else OS_WINDOWS


def foreign_key_names(current_os: str) -> frozenset[str]:
    if current_os == OS_WINDOWS:
        return MAC_ONLY_MODIFIER_NAMES
    if current_os == OS_MACOS:
        return WINDOWS_ONLY_MODIFIER_NAMES
    return frozenset()


def canonical_key_name(name: str) -> str:
    normalized = name.strip().lower().replace("_", " ")
    return KEY_ALIASES.get(normalized, normalized)


def collapse_key_side(name: str) -> str:
    canonical = canonical_key_name(name)
    for prefix in ("left ", "right "):
        if canonical.startswith(prefix) and canonical[len(prefix):] in {
            "ctrl", "alt", "shift", "windows", "command", "option", "fn",
        }:
            return canonical[len(prefix):]
    return canonical


def _sided_table(pairs: tuple[tuple[str, str], ...]) -> dict[str, str]:
    return {prefix + source: prefix + target
            for source, target in pairs for prefix in ("", "left ", "right ")}


PRESS_KEY_TABLES = {
    OS_WINDOWS: _sided_table((("windows", "command"), ("alt", "option"))),
    OS_MACOS: _sided_table((("command", "windows"), ("option", "alt"))),
}
OUTPUT_KEY_TABLES = {
    OS_WINDOWS: _sided_table((("ctrl", "command"), ("alt", "option"), ("windows", "ctrl"))),
    OS_MACOS: _sided_table((("command", "ctrl"), ("option", "alt"))),
}
_EXCEPTION_PAIRS = (
    ("alt+tab", "command+tab"),
    ("alt+f4", "command+q"),
    ("windows+s", "command+space"),
    ("windows+l", "ctrl+command+q"),
    ("windows+e", "option+command+space"),
)
HOTKEY_EXCEPTIONS = {
    OS_WINDOWS: {frozenset(a.split("+")): b for a, b in _EXCEPTION_PAIRS},
    OS_MACOS: {frozenset(b.split("+")): a for a, b in _EXCEPTION_PAIRS},
}
UNMAPPED_KEYS = {
    OS_WINDOWS: frozenset({"alt gr", "menu", "caps lock"}),
    OS_MACOS: frozenset({"fn", "left fn", "right fn"}),
}
UNMAPPED_HOTKEYS = {
    OS_WINDOWS: frozenset({frozenset({"windows", "d"})}),
    OS_MACOS: frozenset(),
}
