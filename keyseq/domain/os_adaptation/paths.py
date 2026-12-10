from __future__ import annotations

from .names import OS_MACOS, OS_WINDOWS


def is_absolute_path(path: str) -> bool:
    drive = (len(path) >= 3 and path[0] in
             "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
             and path[1] == ":" and path[2] in "\\/")
    return drive or path.startswith(("\\\\", "/", "~"))


def adapt_relative_path(path: str, source_os: str, current_os: str) -> str:
    if source_os == OS_WINDOWS and current_os == OS_MACOS:
        return path.replace("\\", "/")
    return path
