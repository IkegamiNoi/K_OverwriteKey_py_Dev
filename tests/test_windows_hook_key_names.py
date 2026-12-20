from __future__ import annotations

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch


@unittest.skipUnless(sys.platform == "win32", "Windows implementation")
class WindowsHookKeyNamesTests(unittest.TestCase):
    def setUp(self) -> None:
        from keyseq.infrastructure.os_backend.windows import keyboard_backend
        self.module = keyboard_backend

    def _register(self, names: dict[int, str]):
        order: list[str] = []
        hook = Mock(side_effect=lambda *args, **kwargs: (order.append("hook"), "hook-handle")[1])
        def get_names(scan, vk, ext, mods):
            order.append("table")
            name = names.get((vk, ext), names.get(vk))
            return iter([name] if name is not None else [])
        wk = SimpleNamespace(
            user32=SimpleNamespace(MapVirtualKeyExW=lambda vk, kind, layout: 0x1D if vk in (0xA2, 0xA3) else vk & 0xFF),
            get_event_names=get_names,
        )
        with patch.object(self.module.keyboard, "hook", hook), \
             patch.object(self.module.keyboard, "_winkeyboard", wk), \
             patch.object(self.module.keyboard, "_canonical_names", SimpleNamespace(
                 normalize_name=lambda value: value.strip().lower().replace("_", " ")
             )):
            received: list[object] = []
            callback = lambda event: received.append(event) or True
            handle = self.module.WindowsKeyboardBackend().register_global_hook(callback)
            hook.assert_called_once()
            self.assertEqual(handle, "hook-handle")
            return hook.call_args.args[0], received, order

    def test_translates_locale_names_and_preserves_event(self) -> None:
        locale_names = {0xA2: "strg", 0xA3: "strg-rechts", 0xA0: "umschalt", 0xA1: "umschalt-rechts", 0xA5: "altgr-rechts", 0x25: "nach-links", 0x2D: "einfg", 0x91: "rollen-feststell"}
        translator, received, order = self._register(locale_names)
        cases = [(0xA2, "ctrl"), (0xA3, "right ctrl"), (0xA0, "shift"), (0xA1, "right shift"), (0xA5, "right alt"), (0x25, "left"), (0x2D, "insert"), (0x91, "scroll lock")]
        for vk, expected in cases:
            event = SimpleNamespace(scan_code=0x1D if vk in (0xA2, 0xA3) else vk, name=locale_names[vk], event_type="down", is_keypad=False, time=4, device="d", modifiers=[])
            self.assertTrue(translator(event))
            self.assertEqual(received[-1].name, expected)
            self.assertIsNot(received[-1], event)
            self.assertEqual(event.name, locale_names[vk])
            self.assertEqual(received[-1].time, event.time)
        self.assertEqual(order[-1], "hook")
        self.assertTrue(all(item == "table" for item in order[:-1]))

    def test_keeps_canonical_unmapped_and_altgr_names(self) -> None:
        translator, received, _ = self._register({0xA2: "ctrl", 0xA3: "right ctrl"})
        for scan, name in [(0xA2, "ctrl"), (541, "alt gr"), (77, "other"), (-0xFF, "unknown")]:
            event = SimpleNamespace(scan_code=scan, name=name)
            translator(event)
            self.assertIs(received[-1], event)
        negative = SimpleNamespace(scan_code=-0xA3, name="locale")
        translator(negative)
        self.assertEqual(received[-1].name, "right ctrl")
        unchanged = SimpleNamespace(scan_code=0xA2, name="ctrl")
        translator(unchanged)
        self.assertIs(received[-1], unchanged)
        self.assertEqual(received[-1].name, "ctrl")

    def test_duplicate_pairs_are_removed_and_errors_return_empty_map(self) -> None:
        with patch.object(self.module, "_HOOK_KEY_NAMES", ((1, 0, "one"), (2, 0, "two"))), \
             patch.object(self.module.keyboard, "_winkeyboard", SimpleNamespace(
                 user32=SimpleNamespace(MapVirtualKeyExW=lambda *args: 9),
                 get_event_names=lambda *args: iter(["same"]),
             )), patch.object(self.module.keyboard, "_canonical_names", SimpleNamespace(normalize_name=str.lower)):
            self.assertNotIn((9, "same"), self.module._build_hook_name_map())
        with patch.object(self.module.keyboard, "_winkeyboard", SimpleNamespace(
                user32=SimpleNamespace(MapVirtualKeyExW=Mock(side_effect=RuntimeError("failed"))),
                get_event_names=Mock(),
             )), self.assertLogs(self.module.__name__, level="ERROR"):
            self.assertEqual(self.module._build_hook_name_map(), {})
        translator, received, _ = self._register({})
        event = SimpleNamespace(scan_code=2, name="original")
        translator(event)
        self.assertIs(received[-1], event)
        self.assertEqual(received[-1].name, "original")

    def test_scan_code_541_is_never_replaced(self) -> None:
        received: list[object] = []
        backend = self.module.WindowsKeyboardBackend()
        with patch.object(self.module, "_build_hook_name_map", return_value={(541, "alt gr"): "ctrl"}), \
             patch.object(self.module.keyboard, "hook", side_effect=lambda cb, **kw: cb):
            translator = backend.register_global_hook(lambda event: received.append(event))
        event = SimpleNamespace(scan_code=541, name="alt gr")
        translator(event)
        self.assertIs(received[-1], event)
        self.assertEqual(received[-1].name, "alt gr")

    def test_print_screen_extra_scan_and_keypad_multiply(self) -> None:
        translator, received, _ = self._register({(0x2C, 1): "locale print", (0x2C, 0): "*"})
        event = SimpleNamespace(scan_code=0x37, name="locale print", is_keypad=False)
        translator(event)
        self.assertEqual(received[-1].name, "print screen")
        keypad = SimpleNamespace(scan_code=0x37, name="*", is_keypad=True)
        translator(keypad)
        self.assertIs(received[-1], keypad)

    def test_zero_scan_is_omitted_but_negative_vk_is_kept(self) -> None:
        with patch.object(self.module, "_HOOK_KEY_NAMES", ((0x14, 0, "caps lock"),)), \
             patch.object(self.module.keyboard, "_winkeyboard", SimpleNamespace(
                 user32=SimpleNamespace(MapVirtualKeyExW=lambda *args: 0),
                 get_event_names=lambda *args: iter(["locale caps"]),
             )), patch.object(self.module.keyboard, "_canonical_names", SimpleNamespace(normalize_name=str.lower)):
            mapping = self.module._build_hook_name_map()
        self.assertNotIn((0, "locale caps"), mapping)
        self.assertEqual(mapping[(-0x14, None)], "caps lock")

    def test_name_map_is_built_once_and_failure_is_logged_once(self) -> None:
        backend = self.module.WindowsKeyboardBackend()
        with patch.object(self.module, "_build_hook_name_map", return_value={}) as build, \
             patch.object(self.module.keyboard, "hook", side_effect=("first", "second")):
            backend.register_global_hook(lambda _event: None)
            backend.register_global_hook(lambda _event: None)
        build.assert_called_once_with()

        backend = self.module.WindowsKeyboardBackend()
        map_scan = Mock(side_effect=RuntimeError("failed"))
        wk = SimpleNamespace(user32=SimpleNamespace(MapVirtualKeyExW=map_scan), get_event_names=Mock())
        with patch.object(self.module.keyboard, "_winkeyboard", wk), \
             patch.object(self.module, "_build_hook_name_map", wraps=self.module._build_hook_name_map) as build, \
             patch.object(self.module.keyboard, "hook", side_effect=("first", "second")), \
             self.assertLogs(self.module.__name__, level="ERROR") as logs:
            backend.register_global_hook(lambda _event: None)
            backend.register_global_hook(lambda _event: None)
        build.assert_called_once_with()
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(backend._hook_name_map, {})

    def test_extended_bit_splits_ctrl_and_keeps_scan_code_for_layout_resolution(self) -> None:
        translator, received, _ = self._register({(0xA2, 0): "locale ctrl", (0xA3, 1): "locale right ctrl"})
        left = SimpleNamespace(scan_code=0x1D, name="locale ctrl", is_keypad=False)
        translator(left)
        self.assertEqual(received[-1].name, "ctrl")
        self.assertEqual(received[-1].scan_code, 0x1D)
        self.assertFalse(received[-1].is_keypad)
        right = SimpleNamespace(scan_code=0x1D, name="locale right ctrl", is_keypad=False)
        translator(right)
        self.assertEqual(received[-1].name, "right ctrl")
        self.assertEqual(received[-1].scan_code, 0x1D)

