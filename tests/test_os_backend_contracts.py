from __future__ import annotations

import ast
from dataclasses import fields
import inspect
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from keyseq.infrastructure.os_backend import (
    AppIdentity, Capabilities, ImeBackend, KeyboardBackend, KeySend, MouseBackend,
    OsBackend, TkKeyTranslator, WindowBackend, get_backend,
)
from keyseq.domain.default_profile import (
    MACOS_DEFAULT_PROFILE,
    WINDOWS_DEFAULT_PROFILE,
)



def _public_methods(cls: type) -> dict[str, object]:
    """Public methods including inherited ones (e.g. PyAutoGuiMouseBackend)."""
    return {
        name: getattr(cls, name) for name in dir(cls)
        if not name.startswith("_") and callable(getattr(cls, name))
    }

class OsBackendContractTests(unittest.TestCase):
    def test_bring_app_to_front_contract(self) -> None:
        self.assertEqual(list(inspect.signature(WindowBackend.bring_app_to_front).parameters), ["self"])

    def test_windows_bring_app_to_front_returns_true(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend
        self.assertTrue(WindowsWindowBackend().bring_app_to_front())

    def test_releases_topmost_during_modal_contract(self) -> None:
        self.assertEqual(list(inspect.signature(WindowBackend.releases_topmost_during_modal).parameters), ["self"])

    def test_detaches_deep_transients_during_minimize_contract(self) -> None:
        self.assertEqual(list(inspect.signature(WindowBackend.detaches_deep_transients_during_minimize).parameters), ["self"])

    def test_windows_detaches_deep_transients_during_minimize(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend

        self.assertTrue(WindowsWindowBackend().detaches_deep_transients_during_minimize())

    def test_windows_keeps_topmost_during_modal(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend

        self.assertFalse(WindowsWindowBackend().releases_topmost_during_modal())

    def test_windows_modifier_translations_preserve_existing_names(self) -> None:
        from keyseq.infrastructure.os_backend.windows.tk_key_translator import modifier_name

        expected = {
            ("Control_L", False): "ctrl", ("Control_L", True): "left ctrl",
            ("Shift_R", False): "shift", ("Shift_R", True): "right shift",
            ("Alt_L", False): "alt", ("Alt_L", True): "left alt",
            ("Meta_L", False): "windows", ("Meta_L", True): "left windows",
            ("Super_R", True): "right windows",
        }
        for (keysym, sided), name in expected.items():
            with self.subTest(keysym=keysym, sided=sided):
                self.assertEqual(modifier_name(keysym, sided=sided), name)
        self.assertIsNone(modifier_name("unknown", sided=False))

    def test_layout_key_ids_contract_is_present_on_both_platforms(self) -> None:
        from keyseq.infrastructure.os_backend.macos.keyboard_backend import MacKeyboardBackend

        self.assertEqual(
            list(inspect.signature(KeyboardBackend.set_layout_key_ids).parameters),
            ["self", "key_ids"],
        )
        keyboard = MacKeyboardBackend()
        self.assertIsNone(keyboard.set_layout_key_ids(frozenset({"yen"})))
        # Windows adapter can be inspected without loading its native dependencies.
        source = (Path(__file__).resolve().parents[1] /
                  "keyseq/infrastructure/os_backend/windows/keyboard_backend.py").read_text(
                      encoding="utf-8-sig"
                  )
        tree = ast.parse(source)
        adapter = next(n for n in tree.body if isinstance(n, ast.ClassDef)
                       and n.name == "WindowsKeyboardBackend")
        method = next(n for n in adapter.body if isinstance(n, ast.FunctionDef)
                      and n.name == "set_layout_key_ids")
        self.assertEqual([arg.arg for arg in method.args.args], ["self", "key_ids"])

    def test_os_backend_fields_include_profile_with_windows_constructor_default(self) -> None:
        self.assertEqual(
            [field.name for field in fields(OsBackend)],
            [
                "capabilities", "ime", "window", "tk_keys", "app", "keyboard",
                "mouse", "default_profile", "queued_hook_dispatch", "platform_key",
            ],
        )
        legacy_constructor = OsBackend(
            Capabilities(True, True, True, True), Mock(), Mock(), Mock(), Mock(), Mock(), Mock()
        )
        self.assertIs(legacy_constructor.default_profile, WINDOWS_DEFAULT_PROFILE)
        self.assertFalse(legacy_constructor.queued_hook_dispatch)
        self.assertEqual(legacy_constructor.platform_key, "win32")

    def test_macos_stub_contracts_and_factory(self) -> None:
        from keyseq.infrastructure.os_backend.macos.backend import create_backend
        from keyseq.infrastructure.os_backend.macos.app_identity import MacAppIdentity
        from keyseq.infrastructure.os_backend.macos.ime_backend import MacImeBackend
        from keyseq.infrastructure.os_backend.macos.keyboard_backend import MacKeyboardBackend
        from keyseq.infrastructure.os_backend.macos.mouse_backend import MacMouseBackend
        from keyseq.infrastructure.os_backend.macos.tk_key_translator import MacTkKeyTranslator
        from keyseq.infrastructure.os_backend.macos.window_backend import MacWindowBackend

        for protocol, implementation in (
            (ImeBackend, MacImeBackend), (WindowBackend, MacWindowBackend),
            (TkKeyTranslator, MacTkKeyTranslator), (AppIdentity, MacAppIdentity),
            (KeyboardBackend, MacKeyboardBackend), (MouseBackend, MacMouseBackend),
        ):
            expected = {n: m for n, m in protocol.__dict__.items() if callable(m) and not n.startswith("_")}
            actual = _public_methods(implementation)
            self.assertEqual(set(actual), set(expected))
            for name in expected:
                self.assertEqual(list(inspect.signature(actual[name]).parameters), list(inspect.signature(expected[name]).parameters))
        backend = create_backend()
        self.assertEqual(backend.capabilities, Capabilities(True, True, False, False))
        self.assertIs(backend.default_profile, MACOS_DEFAULT_PROFILE)
        self.assertTrue(backend.queued_hook_dispatch)
        self.assertEqual(backend.platform_key, "darwin")
        self.assertIsInstance(backend.keyboard, MacKeyboardBackend)
        self.assertIs(backend.tk_keys._keyboard, backend.keyboard)
        with patch("keyseq.infrastructure.os_backend.macos.keyboard_backend.EventTap") as tap_factory:
            handle = backend.keyboard.register_global_hook(lambda _event: None)
            backend.keyboard.unregister_hook(handle)
        tap_factory.return_value.start.assert_called_once_with()
        tap_factory.return_value.stop.assert_called_once_with()

    def test_get_backend_creates_macos_stub(self) -> None:
        from keyseq.infrastructure.os_backend.macos.keyboard_backend import MacKeyboardBackend
        with patch("keyseq.infrastructure.os_backend.sys.platform", "darwin"), patch("keyseq.infrastructure.os_backend._backend", None):
            self.assertIsInstance(get_backend().keyboard, MacKeyboardBackend)

    def test_windows_backend_matches_ime_protocol(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsImeBackend
        protocol = {name: member for name, member in ImeBackend.__dict__.items() if callable(member) and not name.startswith("_")}
        implementation = {name: member for name, member in WindowsImeBackend.__dict__.items() if callable(member) and not name.startswith("_")}
        self.assertEqual(set(implementation), set(protocol))
        for name in protocol:
            self.assertEqual(list(inspect.signature(implementation[name]).parameters), list(inspect.signature(protocol[name]).parameters))

    def test_windows_backends_match_new_protocols(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsAppIdentity, WindowsTkKeyTranslator, WindowsWindowBackend
        from keyseq.infrastructure.os_backend.windows.keyboard_backend import WindowsKeyboardBackend
        from keyseq.infrastructure.os_backend.windows.mouse_backend import WindowsMouseBackend
        from keyseq.infrastructure.os_backend.windows.backend import create_backend as create_windows_backend
        self.assertIs(
            create_windows_backend().default_profile,
            WINDOWS_DEFAULT_PROFILE,
        )
        self.assertEqual(create_windows_backend().platform_key, "win32")
        for protocol, implementation in (
            (WindowBackend, WindowsWindowBackend),
            (TkKeyTranslator, WindowsTkKeyTranslator),
            (AppIdentity, WindowsAppIdentity),
            (KeyboardBackend, WindowsKeyboardBackend),
            (MouseBackend, WindowsMouseBackend),
        ):
            with self.subTest(protocol=protocol.__name__):
                protocol_methods = {
                    name: member for name, member in protocol.__dict__.items()
                    if callable(member) and not name.startswith("_")
                }
                implementation_methods = _public_methods(implementation)
                self.assertEqual(set(implementation_methods), set(protocol_methods))
                for name, method in protocol_methods.items():
                    self.assertEqual(
                        list(inspect.signature(implementation_methods[name]).parameters),
                        list(inspect.signature(method).parameters),
                    )
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend
        self.assertTrue(WindowsWindowBackend().order_out(Mock()))
        self.assertTrue(WindowsWindowBackend().install_minimize_preparation(Mock()))

    def test_windows_keyboard_permission_api_and_listener_preserve_hook(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows import keyboard_backend as module

        keyboard = module.WindowsKeyboardBackend()
        listener = Mock()
        callback = Mock()
        self.assertTrue(keyboard.input_permission_granted())
        self.assertFalse(keyboard.open_input_permission_settings())
        event = Mock(scan_code=999, name="unmapped")
        with patch.object(module.keyboard, "hook", side_effect=("without-listener", "with-listener")) as hook:
            self.assertEqual(keyboard.register_global_hook(callback, suppress=True), "without-listener")
            keyboard.set_hook_failure_listener(listener)
            self.assertEqual(keyboard.register_global_hook(callback, suppress=True), "with-listener")
        self.assertEqual(hook.call_count, 2)
        for call_args in hook.call_args_list:
            self.assertTrue(callable(call_args.args[0]))
            self.assertIsNot(call_args.args[0], callback)
            self.assertEqual(call_args.kwargs, {"suppress": True})
        hook.call_args_list[0].args[0](event)
        callback.assert_called_once_with(event)
        listener.assert_not_called()

    def test_capabilities_require_all_values(self) -> None:
        with self.assertRaises(TypeError):
            Capabilities()  # type: ignore[call-arg]
        self.assertEqual(list(inspect.signature(Capabilities).parameters), ["click_through_window", "window_stacking", "status_icon", "ime_control"])

    def test_backend_is_cached_after_single_creation(self) -> None:
        created = OsBackend(
            Capabilities(True, True, True, True), Mock(), Mock(), Mock(), Mock(), Mock(), Mock()
        )
        # macos のスタブは標準ライブラリだけなので、どの OS でも patch 先を import できる
        with patch("keyseq.infrastructure.os_backend.sys.platform", "darwin"), patch("keyseq.infrastructure.os_backend._backend", None), patch(
            "keyseq.infrastructure.os_backend.macos.backend.create_backend", return_value=created
        ) as create:
            self.assertIs(get_backend(), created)
            self.assertIs(get_backend(), created)
            create.assert_called_once_with()

    def test_backend_factory_assembles_all_windows_adapters(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsAppIdentity, WindowsImeBackend, WindowsTkKeyTranslator, WindowsWindowBackend
        from keyseq.infrastructure.os_backend.windows.keyboard_backend import WindowsKeyboardBackend
        from keyseq.infrastructure.os_backend.windows.mouse_backend import WindowsMouseBackend
        with patch("keyseq.infrastructure.os_backend.windows.backend.ime_control"), \
             patch("keyseq.infrastructure.os_backend.windows.backend.own_ime_status"):
            from keyseq.infrastructure.os_backend.windows.backend import create_backend

            backend = create_backend()
        self.assertIsInstance(backend.ime, WindowsImeBackend)
        self.assertIs(backend.default_profile, WINDOWS_DEFAULT_PROFILE)
        self.assertFalse(backend.queued_hook_dispatch)
        self.assertIsInstance(backend.window, WindowsWindowBackend)
        self.assertIsInstance(backend.tk_keys, WindowsTkKeyTranslator)
        self.assertIsInstance(backend.app, WindowsAppIdentity)
        self.assertIsInstance(backend.keyboard, WindowsKeyboardBackend)
        self.assertIsInstance(backend.mouse, WindowsMouseBackend)

    def test_key_send_and_new_contracts_are_public_exports(self) -> None:
        from keyseq.infrastructure import os_backend

        for name in ("KeySend", "KeyboardBackend", "MouseBackend"):
            with self.subTest(name=name):
                self.assertIn(name, os_backend.__all__)
                self.assertIs(getattr(os_backend, name), globals()[name])
        self.assertEqual(list(inspect.signature(KeySend).parameters), ["kind", "values", "key"])

    def test_app_loads_backend_before_tk_initialization(self) -> None:
        source = (Path(__file__).resolve().parents[1] / "keyseq/presentation/app.py").read_text(encoding="utf-8-sig")
        tree = ast.parse(source)
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "App")
        init = next(node for node in app_class.body if isinstance(node, ast.FunctionDef) and node.name == "__init__")
        backend_calls = [
            node for node in ast.walk(init)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "get_backend"
        ]
        super_calls = [
            node for node in ast.walk(init)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "__init__" and isinstance(node.func.value, ast.Call)
            and isinstance(node.func.value.func, ast.Name) and node.func.value.func.id == "super"
        ]
        self.assertTrue(backend_calls)
        self.assertTrue(super_calls)
        self.assertLess(min(node.lineno for node in backend_calls), min(node.lineno for node in super_calls))

    def test_non_windows_platform_raises(self) -> None:
        with patch("keyseq.infrastructure.os_backend.sys.platform", "linux"), patch("keyseq.infrastructure.os_backend._backend", None):
            with self.assertRaises(RuntimeError):
                get_backend()

    def test_window_id_is_converted_and_failures_return_safe_values(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsImeBackend
        backend = WindowsImeBackend()
        window = Mock()
        window.winfo_id.return_value = "42"
        with patch("keyseq.infrastructure.os_backend.windows.backend.own_ime_status.get_open_status", return_value=True) as get_status, patch(
            "keyseq.infrastructure.os_backend.windows.backend.own_ime_status.set_open_status", return_value=True
        ) as set_status:
            self.assertTrue(backend.get_own_open_status(window))
            self.assertTrue(backend.set_own_open_status(window, True))
        get_status.assert_called_once_with(42)
        set_status.assert_called_once_with(42, True)
        window.winfo_id.side_effect = RuntimeError("destroyed")
        self.assertIsNone(backend.get_own_open_status(window))
        self.assertFalse(backend.set_own_open_status(window, True))

    def test_window_backend_converts_tk_windows_before_delegation(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend
        backend = WindowsWindowBackend()
        window = Mock()
        window.wm_frame.return_value = "2a"
        window.winfo_id.return_value = 17
        calls = []
        window.attributes.side_effect = lambda *args: calls.append(("attributes", args))
        window.update_idletasks.side_effect = lambda: calls.append(("update", ()))
        with patch("keyseq.infrastructure.os_backend.windows.backend.win32_window.place_window_below", return_value=True) as place, \
             patch("keyseq.infrastructure.os_backend.windows.backend.win32_window.make_click_through_overlay", side_effect=lambda hwnd: calls.append(("overlay", (hwnd,))) or True) as overlay:
            self.assertEqual(backend.window_handle(window), 42)
            self.assertTrue(backend.place_window_below(window, 99))
            self.assertTrue(backend.make_click_through_overlay(window, "#ff00fe"))
            self.assertTrue(backend.disable_minimize_button(window))
        place.assert_called_once_with(42, 99)
        overlay.assert_called_once_with(17)
        self.assertEqual([call[0] for call in calls], ["attributes", "update", "overlay"])

    def test_translator_and_app_identity_delegate_through_modules(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsAppIdentity, WindowsTkKeyTranslator
        with patch("keyseq.infrastructure.os_backend.windows.backend.win32_window.vk_to_scan_code", return_value=30) as scan, \
             patch("keyseq.infrastructure.os_backend.windows.backend.win32_window.vk_to_char", return_value="a") as char, \
             patch("keyseq.infrastructure.os_backend.windows.backend.tk_key_translator.numpad_name_from_tk_event", return_value="num enter") as numpad, \
             patch("keyseq.infrastructure.os_backend.windows.backend.win32_window.set_app_user_model_id", return_value=True) as identity, \
             patch("keyseq.infrastructure.os_backend.windows.backend.app_relaunch.relaunch_app", return_value=None) as relaunch:
            translator = WindowsTkKeyTranslator()
            app = WindowsAppIdentity()
            self.assertEqual(translator.vk_to_scan_code(65), 30)
            self.assertEqual(translator.vk_to_char(65), "a")
            self.assertEqual(translator.numpad_name(13, 0x40000), "num enter")
            self.assertTrue(app.apply_process_identity("K-KeyBridge.app"))
            self.assertIsNone(app.relaunch("C:/work"))
        scan.assert_called_once_with(65)
        char.assert_called_once_with(65)
        numpad.assert_called_once_with(13, 0x40000)
        identity.assert_called_once_with("K-KeyBridge.app")
        relaunch.assert_called_once_with("C:/work")

    def test_windows_app_data_roots(self) -> None:
        if sys.platform != "win32": self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsAppIdentity
        dev_root = Path("/dev/root")
        with patch("sys.frozen", False, create=True):
            self.assertEqual(WindowsAppIdentity().app_data_root(dev_root), dev_root)
        with patch("sys.frozen", True, create=True), patch("sys.executable", "C:/app/K-KeyBridge.exe"):
            self.assertEqual(WindowsAppIdentity().app_data_root(dev_root), Path("C:/app"))

    def test_macos_app_data_roots(self) -> None:
        from keyseq.infrastructure.os_backend.macos.app_identity import MacAppIdentity
        dev_root = Path("/dev/root")
        with patch("sys.frozen", False, create=True):
            self.assertEqual(MacAppIdentity().app_data_root(dev_root), dev_root)
        with patch("sys.frozen", True, create=True), patch("pathlib.Path.home", return_value=Path("/Users/test")):
            self.assertEqual(MacAppIdentity().app_data_root(dev_root), Path("/Users/test/Library/Application Support/K-KeyBridge"))

    def test_macos_relaunch_delegates_to_shared_function(self) -> None:
        from keyseq.infrastructure.os_backend.macos.app_identity import MacAppIdentity
        with patch("keyseq.infrastructure.os_backend.macos.app_identity.app_relaunch.relaunch_app", return_value=None) as relaunch:
            self.assertIsNone(MacAppIdentity().relaunch("/work"))
        relaunch.assert_called_once_with("/work")

    def test_hands_grab_to_active_child_window_contract(self) -> None:
        self.assertEqual(
            list(inspect.signature(WindowBackend.hands_grab_to_active_child_window).parameters),
            ["self"],
        )

    def test_windows_hands_grab_to_active_child_window(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsWindowBackend

        self.assertFalse(WindowsWindowBackend().hands_grab_to_active_child_window())

    def test_windows_ime_finish_own_open_switch_is_noop(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsImeBackend

        backend = WindowsImeBackend()
        window = Mock()
        window.winfo_id.return_value = 42
        with patch("keyseq.infrastructure.os_backend.windows.backend.ime_control") as control, patch(
            "keyseq.infrastructure.os_backend.windows.backend.own_ime_status"
        ) as status:
            backend.disable_for_text()
            backend.get_own_open_status(window)
            control.disable_for_text.assert_called_once_with()
            status.get_open_status.assert_called_once_with(42)
            control.reset_mock()
            status.reset_mock()
            self.assertIsNone(backend.finish_own_open_switch())
            self.assertEqual(control.mock_calls, [])
            self.assertEqual(status.mock_calls, [])

    def test_input_key_name_contract(self) -> None:
        from keyseq.infrastructure.os_backend.macos.tk_key_translator import MacTkKeyTranslator

        expected = inspect.signature(TkKeyTranslator.input_key_name)
        self.assertEqual(list(expected.parameters), ["self", "keysym"])
        self.assertEqual(inspect.signature(MacTkKeyTranslator.input_key_name), expected)
        if sys.platform == "win32":
            from keyseq.infrastructure.os_backend.windows.backend import WindowsTkKeyTranslator

            self.assertEqual(inspect.signature(WindowsTkKeyTranslator.input_key_name), expected)

    def test_windows_input_key_names_are_case_insensitive_and_limited(self) -> None:
        from keyseq.infrastructure.os_backend.windows.tk_key_translator import input_key_name

        for keysym, expected in (
            ("Scroll_Lock", "scroll lock"), ("Num_Lock", "num lock"), ("App", "menu"),
        ):
            for spelling in (keysym, keysym.lower(), keysym.upper()):
                with self.subTest(keysym=spelling):
                    self.assertEqual(input_key_name(spelling), expected)
        for keysym in (
            "Caps_Lock", "Print", "Super_L", "Super_R", "Win_L", "Win_R",
            "Return", "a", "??", "", "scroll lock", "num lock", "menu",
        ):
            with self.subTest(keysym=keysym):
                self.assertIsNone(input_key_name(keysym))

    def test_windows_input_key_name_delegates_through_module(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows implementation")
        from keyseq.infrastructure.os_backend.windows.backend import WindowsTkKeyTranslator

        translator = WindowsTkKeyTranslator()
        with patch(
            "keyseq.infrastructure.os_backend.windows.backend.tk_key_translator.input_key_name",
            side_effect=("scroll lock", None),
        ) as translate:
            self.assertEqual(translator.input_key_name("Scroll_Lock"), "scroll lock")
            self.assertIsNone(translator.input_key_name("Return"))
        self.assertEqual(translate.call_args_list, [call("Scroll_Lock"), call("Return")])


if __name__ == "__main__":
    unittest.main()
