from __future__ import annotations

import ctypes
import copy
import logging
from ctypes import wintypes
from typing import Callable, Sequence

import keyboard

from keyseq.domain.config import is_uppercase_mapping_target
from keyseq.domain.numpad_keys import numpad_key_spec
from keyseq.domain.os_adaptation.names import MAC_ONLY_MODIFIER_NAMES
from keyseq.infrastructure.os_backend.contracts import KeySend, ResolveLayoutScanCode
from .send_input import _INPUT, _INPUT_KEYBOARD, _KEYBDINPUT, _send_input_api


_EXTENDED_KEYS = {
    "up": (0x26, 0x48),
    "down": (0x28, 0x50),
    "left": (0x25, 0x4B),
    "right": (0x27, 0x4D),
    "home": (0x24, 0x47),
    "end": (0x23, 0x4F),
    "page up": (0x21, 0x49),
    "page down": (0x22, 0x51),
    "insert": (0x2D, 0x52),
    "delete": (0x2E, 0x53),
    "right ctrl": (0xA3, 0x1D),
    "right alt": (0xA5, 0x38),
    "windows": (0x5B, 0x5B),
    "left windows": (0x5B, 0x5B),
    "right windows": (0x5C, 0x5C),
    "menu": (0x5D, 0x5D),
    "print screen": (0x2C, 0x37),
    "num lock": (0x90, 0x45),
}
_KEYEVENTF_EXTENDEDKEY = 0x0001
_KEYEVENTF_KEYUP = 0x0002
_KEYEVENTF_SCANCODE = 0x0008
_SPI_GETKEYBOARDSPEED = 0x000A
_SPI_GETKEYBOARDDELAY = 0x0016
_DEFAULT_REPEAT_DELAY_MS = 500
_DEFAULT_REPEAT_INTERVAL_MS = 33
_MAPVK_VK_TO_VSC_EX = 4
_HOOK_KEY_NAMES = (
    (0xA0, 0, "shift"), (0xA1, 0, "right shift"),
    (0xA2, 0, "ctrl"), (0xA3, 1, "right ctrl"), (0xA5, 1, "right alt"),
    (0x14, 0, "caps lock"), (0x21, 1, "page up"), (0x22, 1, "page down"),
    (0x23, 1, "end"), (0x24, 1, "home"), (0x25, 1, "left"),
    (0x26, 1, "up"), (0x27, 1, "right"), (0x28, 1, "down"),
    (0x2C, 1, "print screen", (0x37,)), (0x2D, 1, "insert"), (0x2E, 1, "delete"),
    (0x5B, 1, "left windows"), (0x5C, 1, "right windows"),
    (0x5D, 1, "menu"), (0x91, 0, "scroll lock"),
)


def _build_hook_name_map() -> dict[tuple[int, str], str]:
    try:
        winkeyboard = keyboard._winkeyboard
        normalize = keyboard._canonical_names.normalize_name
        map_scan = winkeyboard.user32.MapVirtualKeyExW
        result: dict[tuple[int, str], str] = {}
        duplicates: set[tuple[int, str]] = set()
        for row in _HOOK_KEY_NAMES:
            vk, extended, target = row[:3]
            mapped_scan = int(map_scan(vk, _MAPVK_VK_TO_VSC_EX, 0)) & 0xFF
            result[(-vk, None)] = target
            scans = tuple(dict.fromkeys((mapped_scan, *row[3]))) if len(row) > 3 else (mapped_scan,)
            for scan in scans:
                if scan == 0:
                    continue
                names = list(winkeyboard.get_event_names(scan, vk, extended, ()))
                if not names:
                    continue
                key = (scan, normalize(names[0]))
                if key in result:
                    duplicates.add(key)
                else:
                    result[key] = target
        for key in duplicates:
            result.pop(key, None)
        return result
    except Exception:
        logging.getLogger(__name__).exception("Windows hook key name map creation failed")
        return {}


def _keyboard_name(send: KeySend) -> str:
    return send.key.lower() if is_uppercase_mapping_target(send.key) else send.key


def _normalize_key_name(name: str) -> str:
    return name.strip().lower().replace("_", " ")


def _needs_shift(key: str) -> bool:
    try:
        name = keyboard.normalize_name(key)
        _scan_code, modifiers = next(iter(keyboard._os_keyboard.map_name(name)))
        return tuple(modifiers) == ("shift",)
    except Exception:
        return False


def repeat_delay_ms(value: int) -> int | None:
    """Windows のキーボード待ち設定をミリ秒へ換算する。"""
    if not 0 <= value <= 3:
        return None
    return 250 * (value + 1)


def repeat_interval_ms(value: int) -> int | None:
    """Windows のキーボード間隔設定をミリ秒へ換算する。"""
    if not 0 <= value <= 31:
        return None
    return round(1000 / (2.5 + value * 27.5 / 31))


def _read_keyboard_setting(action: int, value_type) -> int | None:
    try:
        value = value_type()
        succeeded = ctypes.windll.user32.SystemParametersInfoW(
            action, 0, ctypes.byref(value), 0
        )
        return int(value.value) if succeeded else None
    except Exception:
        return None


def _resolve_extended_key(name: str) -> tuple[int, int] | None:
    try:
        normalized = keyboard.normalize_name(name.strip())
    except Exception:
        return None
    return _EXTENDED_KEYS.get(normalized)


def _send_extended_event(vk: int, scan: int, key_up: bool) -> None:
    flags = _KEYEVENTF_EXTENDEDKEY | (_KEYEVENTF_KEYUP if key_up else 0)
    try:
        listener = keyboard._listener
        previous_replaying = listener.is_replaying
    except AttributeError:
        ctypes.windll.user32.keybd_event(vk, scan, flags, 0)
        return

    listener.is_replaying = True
    try:
        ctypes.windll.user32.keybd_event(vk, scan, flags, 0)
    finally:
        listener.is_replaying = previous_replaying


def _send_numpad_event(scan: int, extended: bool, key_up: bool) -> None:
    flags = _KEYEVENTF_SCANCODE
    if extended:
        flags |= _KEYEVENTF_EXTENDEDKEY
    if key_up:
        flags |= _KEYEVENTF_KEYUP
    event = _INPUT(
        type=_INPUT_KEYBOARD,
        ki=_KEYBDINPUT(wVk=0, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0),
    )

    def send() -> None:
        if _send_input_api()(1, ctypes.byref(event), ctypes.sizeof(_INPUT)) != 1:
            error_code = ctypes.get_last_error()
            raise OSError(error_code, "SendInput failed")

    try:
        listener = keyboard._listener
        previous_replaying = listener.is_replaying
    except AttributeError:
        send()
        return

    listener.is_replaying = True
    try:
        send()
    finally:
        listener.is_replaying = previous_replaying


class WindowsKeyboardBackend:
    def __init__(self) -> None:
        self._hook_failure_listener: Callable[[], None] | None = None
        self._hook_name_map: dict[tuple[int, str], str] | None = None

    def accepts_key_name(self, name: str) -> bool:
        return _normalize_key_name(name) not in MAC_ONLY_MODIFIER_NAMES

    def input_permission_granted(self) -> bool:
        return True

    def open_input_permission_settings(self) -> bool:
        return False

    def set_hook_failure_listener(self, callback: Callable[[], None] | None) -> None:
        self._hook_failure_listener = callback

    def set_layout_key_ids(self, key_ids: frozenset[str]) -> None:
        pass

    def register_global_hook(
        self,
        callback: Callable[[object], bool | None],
        *,
        suppress: bool = False,
    ) -> object:
        if self._hook_name_map is None:
            self._hook_name_map = _build_hook_name_map()
        name_map = self._hook_name_map

        def translated(event: object) -> bool | None:
            scan = getattr(event, "scan_code", None)
            if scan == 541:
                return callback(event)
            target = None
            if isinstance(scan, int) and scan < 0:
                target = name_map.get((scan, None))
            elif isinstance(scan, int):
                target = name_map.get((scan, getattr(event, "name", None)))
            if target is None:
                return callback(event)
            if target == getattr(event, "name", None):
                return callback(event)
            cloned = copy.copy(event)
            cloned.name = target
            return callback(cloned)

        return keyboard.hook(translated, suppress=suppress)

    def unregister_hook(self, handle: object) -> None:
        keyboard.unhook(handle)

    def resolve_send(
        self, key: str, resolve_layout_scan_code: ResolveLayoutScanCode
    ) -> KeySend:
        if not self.accepts_key_name(key):
            raise ValueError(f"Unknown key name: {key!r}")
        uppercase = is_uppercase_mapping_target(key)
        lookup_key = key.lower() if uppercase else key
        numpad = numpad_key_spec(lookup_key)
        if numpad is not None:
            return KeySend("numpad", (numpad[0], int(numpad[1])), key)
        extended = _resolve_extended_key(lookup_key)
        if extended is not None:
            return KeySend("extended", extended, key)
        try:
            scan_codes = tuple(keyboard.key_to_scan_codes(lookup_key))
        except Exception:
            scan_codes = ()
        if scan_codes:
            return KeySend("keyboard", scan_codes, key)
        if resolve_layout_scan_code is not None:
            try:
                scan_code = resolve_layout_scan_code(lookup_key)
            except Exception:
                scan_code = None
            if (
                isinstance(scan_code, int)
                and not isinstance(scan_code, bool)
                and 1 <= scan_code <= 255
            ):
                return KeySend("layout", (scan_code,), key)
        raise ValueError(f"Unknown key name: {key!r}")

    def press_send(self, send: KeySend) -> None:
        kind, values = send.kind, send.values
        if kind == "numpad":
            _send_numpad_event(values[0], bool(values[1]), key_up=False)
            return
        if kind == "extended":
            _send_extended_event(values[0], values[1], key_up=False)
        elif kind == "layout":
            _send_numpad_event(values[0], False, key_up=False)
        else:
            keyboard.press(_keyboard_name(send))

    def release_send(self, send: KeySend) -> None:
        kind, values = send.kind, send.values
        if kind == "numpad":
            _send_numpad_event(values[0], bool(values[1]), key_up=True)
            return
        if kind == "extended":
            _send_extended_event(values[0], values[1], key_up=True)
        elif kind == "layout":
            _send_numpad_event(values[0], False, key_up=True)
        else:
            keyboard.release(_keyboard_name(send))

    def identity_of(self, send: KeySend) -> tuple[int, bool]:
        kind, values = send.kind, send.values
        if kind == "numpad":
            return values[0], bool(values[1])
        if kind == "extended":
            return values[1], True
        if kind == "layout":
            return values[0], False
        if kind == "keyboard":
            scan_code = values[0]
            if (scan_code & 0xFF00) == 0xE000:
                return scan_code & 0xFF, True
            return scan_code, False
        raise ValueError(f"Unknown key name: {send.key!r}")

    def needs_shift(self, send: KeySend) -> bool:
        return is_uppercase_mapping_target(send.key) or (send.kind == "keyboard" and _needs_shift(send.key))

    def sent_modifiers_down(self) -> tuple[bool, bool]:
        return False, False

    def press_shift(self) -> None:
        keyboard.press("shift")

    def release_shift(self) -> None:
        keyboard.release("shift")

    def send_native_hotkey(
        self, hotkey: str, keys: Sequence[str],
        resolve_layout_scan_code: ResolveLayoutScanCode,
    ) -> bool:
        all_keyboard = True
        for key in keys:
            try:
                send = self.resolve_send(key, resolve_layout_scan_code)
            except ValueError:
                all_keyboard = False
                break
            if send.kind != "keyboard":
                all_keyboard = False
                break
        if all_keyboard:
            keyboard.send(hotkey)
            return True

        return False

    def write_text(self, text: str) -> None:
        keyboard.write(text, restore_state_after=False)

    def repeat_timing(self) -> tuple[int, int]:
        """OS のキーリピート待ち時間と間隔をミリ秒で返す。"""
        delay_value = _read_keyboard_setting(_SPI_GETKEYBOARDDELAY, wintypes.UINT)
        interval_value = _read_keyboard_setting(_SPI_GETKEYBOARDSPEED, wintypes.DWORD)
        delay = repeat_delay_ms(delay_value) if delay_value is not None else None
        interval = repeat_interval_ms(interval_value) if interval_value is not None else None
        return (
            delay if delay is not None else _DEFAULT_REPEAT_DELAY_MS,
            interval if interval is not None else _DEFAULT_REPEAT_INTERVAL_MS,
        )
