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
            return iter([names[vk]] if vk in names else [])
        wk = SimpleNamespace(
            user32=SimpleNamespace(MapVirtualKeyExW=lambda vk, kind, layout: vk & 0xFF),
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
            event = SimpleNamespace(scan_code=vk, name=locale_names[vk], event_type="down", is_keypad=False, time=4, device="d", modifiers=[])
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

