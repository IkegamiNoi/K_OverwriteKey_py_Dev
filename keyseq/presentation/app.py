import os
import copy
import logging
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import tkinter as tk
from typing import Any, Callable
from tkinter import ttk
from keyseq.presentation import message_box as messagebox

from keyseq.shared.i18n import resolve_language, set_language, tr, tr_in
from keyseq.presentation.dialogs import (
    PresetManagerDialog,
)
from keyseq.presentation.controllers.config_io import (
    HotkeyPresetsIo,
    IoDialogs,
    KeymapFileIo,
    KeymapSetIo,
    SequenceFileIo,
    StartupIo,
    TriggerSetFileIo,
)
from keyseq.presentation.controllers.config_io.child_save_dialog import ChildSaveDialog
from keyseq.presentation.controllers.config_io import choice_dialog
from keyseq.presentation.controllers.config_io.reference_cleanup_io import ReferenceCleanupIo
from keyseq.presentation.controllers.config_io.orphan_sweep_io import OrphanSweepIo
from keyseq.presentation.controllers.config_io.keymap_set_history_io import KeymapSetHistoryIo
from keyseq.presentation.controllers.config_io.quarantine_manage_io import QuarantineManageIo
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.welcome import (
    external_layout_entries, is_first_launch, run_first_launch_welcome,
)
from keyseq.presentation.list_clipboard import ListClipboard
from keyseq.presentation.controllers.dirty_state import DirtyStateTracker
from keyseq.presentation.controllers.hook_controller import HookController
from keyseq.presentation.controllers.quit_flow_controller import QuitFlowController
from keyseq.presentation.controllers.mac_quit_entry import install_mac_quit_entry
from keyseq.presentation.help.help_window_controller import HelpWindowController
from keyseq.presentation.help.license_window import (
    AppLicenseWindow, LicenseWindowController, ThirdPartyLicenseWindow,
)
from keyseq.presentation.controllers.key_capture import SingleKeyCaptureController
from keyseq.presentation.controllers.keymap_panel.keymap_panel_controller import (
    KeymapPanelController,
)
from keyseq.presentation.controllers.layout_controller import LayoutController
from keyseq.presentation.controllers.call_view_controller import CallViewController
from keyseq.presentation.controllers.compact_sequence_controller import CompactSequenceController
from keyseq.presentation.controllers.compact_header_controller import CompactHeaderController
from keyseq.presentation.controllers.compact_pane_layout import CompactPaneLayout
from keyseq.presentation.controllers.compact_keymap_layout import CompactKeymapLayout
from keyseq.presentation.controllers.compact_window_controller import CompactWindowController
from keyseq.presentation.controllers.pane_layout import PaneLayoutController
from keyseq.presentation.controllers.trigger_panel import TriggerPanelController
from keyseq.presentation.pane_width_rules import (
    DEFAULT_WINDOW_WIDTH, WINDOW_WIDTH_KEY, parse_saved_window_width,
)
from keyseq.presentation.ui_vars import UiVars
from keyseq.presentation.views.compact_view.compact_view import CompactView
from keyseq.presentation.views.full_view.full_view import FullView
from keyseq.presentation.views.menu_bar import build_menu_bar, bind_menu_shortcuts
from keyseq.presentation.views.menu_command_queue import MenuCommandQueue
from keyseq.presentation.views.menu_item_state import apply_menu_item_state
from keyseq.presentation.views.status_bar import build_status_area
from keyseq.presentation.startup_settings import load_startup_settings
from keyseq.presentation.theme import apply_global_theme, coerce_font_delta
from keyseq.presentation import modal
from keyseq.presentation.modal import install_minimize_grab_custody
from keyseq.presentation.status_text import one_line
from keyseq.presentation.status_icon import StatusIcon
from keyseq.presentation.bundled_paths import bundled_keylayout_dir, bundled_root, status_icon_dir
from keyseq.infrastructure.bundled_layouts import install_bundled_layouts
from keyseq.presentation.screen_grid import ScreenGridController
from keyseq.presentation.key_capture_hook import KeyCaptureHook
from keyseq.presentation.key_capture_ime import (
    capture_accepts_command,
    capture_key_generation,
    configure_capture_hook,
    deliver_captured_key,
    shutdown_capture_hook,
)


from keyseq.application.action_executor import ActionExecutor
from keyseq.application.file_line_loader import FileLineLoader
from keyseq.application.file_line_reader import resolve_file_line_path
from keyseq.application.config_service import ConfigService
from keyseq.application.app_state import AppState
from keyseq.application.counter_values import counter_value
from keyseq.application.hotkey_service import HotkeyService
from keyseq.application.held_inputs import HeldInputs
from keyseq.application.hook_coordinator import HookCoordinator
from keyseq.application.input_router import InputRouter
from keyseq.application.delayed_calls import DelayedCallWorker
from keyseq.application.make_only_keys import MakeOnlyKeyFilter
from keyseq.application.key_overlap import KeyOverlapAnalysis, analyze_key_overlaps
from keyseq.application.keymap_service import KeymapService
from keyseq.application.key_state_manager import KeyStateManager
from keyseq.application.sequence_runner import SequenceRunner
from keyseq.application.key_repeat import KeyRepeater
from keyseq.application.trigger_service import TriggerService
from keyseq.domain.config import (
    HOOK_KEY_FIELDS,
    HOOK_STOP_KEY,
    HOOK_TOGGLE_KEY,
    normalize_identifier,
    normalize_key_name,
    safe_deepcopy,
)
from keyseq.domain.mouse_scroll import ScrollInvert, coerce_scroll_invert, scroll_invert_to_json
from keyseq.domain.numpad_keys import numpad_name_from_event
from keyseq.infrastructure.input_gateway import (
    InputGateway, keyboard_repeat_timing,
)
from keyseq.infrastructure.os_backend import get_backend
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.hook_dispatcher import create_hook_dispatcher

STARTUP_REVEAL_FALLBACK_MS = 3000

class App(tk.Tk):
    def __init__(self, *, first_launch_welcome: bool = False):
        # The backend import loads pyautogui, which makes the process DPI aware;
        # it must happen before Tk creates its first window.
        backend = get_backend()
        super().__init__()
        self._startup_window_revealed = False
        self._startup_reveal_after_id = None
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            logging.getLogger(__name__).exception("Could not make startup window transparent")
        window_backend = backend.window

        self.repository = JsonRepository()
        self.config_service = ConfigService(self.repository, default_profile=backend.default_profile)

        self.base_dir = str(backend.app.app_data_root(bundled_root()))
        self.config_root = os.path.join(self.base_dir, "config")
        self.user_root = os.path.join(self.config_root, "user")
        self.config_service.ensure_split_config_dirs(self.config_root)
        try:
            install_bundled_layouts(bundled_keylayout_dir(), Path(self.user_root))
        except OSError:
            logging.getLogger(__name__).exception("Could not install bundled key layouts")
        self.paths = ConfigPaths(
            base_dir=self.base_dir,
            config_root=self.config_root,
            user_root=self.user_root,
            config_service=self.config_service,
        )
        self.startup_path = self.paths.resolve_startup_path()
        self._first_launch = first_launch_welcome and is_first_launch(self.paths)
        if self._first_launch:
            self.withdraw()
        self.keymap_set_path = ""
        startup_read_errors: list[Exception] = []
        self._startup_settings = load_startup_settings(
            self.config_service,
            self.startup_path,
            on_read_error=startup_read_errors.append,
        )
        self._scroll_invert = coerce_scroll_invert(self._startup_settings.get("scroll_invert"))
        set_language(resolve_language(self._startup_settings.get("ui_language")))
        for exc in startup_read_errors:
            messagebox.showwarning(
                tr("app.startup.read_error.title"),
                tr("app.startup.read_error.body", error=exc),
            )
        self._ui_font_delta_pt = coerce_font_delta(self._startup_settings.get("ui_font_delta_pt", 0))
        apply_global_theme(self, font_delta_pt=self._ui_font_delta_pt)
        if self._first_launch:
            self._prepare_first_launch()
        self.replace_runtime_data(self.config_service.new_base_data())
        self.config_service.apply_global_defaults(self.data, config_root=self.config_root)
        self._key_overlap_analysis = analyze_key_overlaps(
            self.data, self.data.get(HOOK_STOP_KEY, ""), self.data.get(HOOK_TOGGLE_KEY, "")
        )
        self.ui_vars = UiVars(
            self, ui_font_delta_pt=self._ui_font_delta_pt,
            ui_language=self._startup_settings.get("ui_language"),
            scroll_invert=self._scroll_invert,
        )
        self._retained_hook_keys: dict[str, str] | None = None
        self.restart_requested = False
        self._closing = False

        self.title("K-KeyBridge")
        self.status_icon = StatusIcon(self, status_icon_dir())
        self.status_icon.apply("off")
        width = parse_saved_window_width(
            self._startup_settings.get(WINDOW_WIDTH_KEY), self.winfo_screenwidth(),
        )
        self.geometry(f"{DEFAULT_WINDOW_WIDTH if width is None else width}x820")

        self.trigger_service = TriggerService()
        self.keymap_service = KeymapService()
        self.input_gateway = InputGateway(
            resolve_layout_scan_code=lambda name: self.layout.resolve_scan_code_from_key_name(
                name
            )
        )
        self.key_repeater = KeyRepeater(
            after=self.after,
            after_cancel=self.after_cancel,
            get_timing=keyboard_repeat_timing,
            is_blocked=window_backend.is_own_process_foreground,
        )
        self.held_inputs = HeldInputs(
            self.input_gateway,
            on_change=lambda _names: self.after(0, self.trigger_panel.update_status),
            repeater=self.key_repeater,
            on_repeat_error=lambda action, message: self.hook.show_action_error(
                "", action, message,
            ),
        )
        self.hotkey_service = HotkeyService(validate_key_name=self.input_gateway.validate_key_name)
        self.key_state_manager = KeyStateManager(resolve_scan_code=lambda sc: self.layout.resolve_key_name_from_scan_code(sc))
        self._keymap_switch_in_progress = threading.Event()
        self.file_line_loader = FileLineLoader()
        self.action_executor = ActionExecutor(
            input_gateway=self.input_gateway,
            held_inputs=self.held_inputs,
            validate_hotkey=self.hotkey_service.validate,
            on_action_error=lambda action, err: self.hook.show_action_error("", action, err),
            on_runtime_error=self._show_runtime_error,
            on_stop_hook=lambda: self.hook.stop_hook(),
            on_toggle_mode=lambda: self.hook.toggle_custom_input_enabled(),
            on_select_keymap=lambda keymap_id: self.keymap_panel.activate_keymap_by_id(keymap_id, show_flash=True),
            on_trigger=lambda key, repeat: self.sequence_runner.handle_key(key, repeat),
            resolve_file_line_path=lambda p: resolve_file_line_path(p, self.config_root),
            get_counter=lambda name: counter_value(self.state.counters, name),
            file_line_loader=self.file_line_loader,
            on_shadowed_action=lambda action, conflicts: self.hook.show_shadowed_assignments(action, conflicts),
            can_switch_keymap=lambda keymap_id: self.state.can_switch_keymap(
                normalize_identifier(keymap_id), self.keymap_service.get_active_keymap_id(self.data)
            ),
            on_keymap_switch_blocked=lambda: self.keymap_panel.show_keymap_switch_blocked(),
            keymap_switch_in_progress=self._keymap_switch_in_progress,
            get_scroll_invert=lambda: self._scroll_invert,
        )
        self.screen_grid = ScreenGridController(self)
        self.input_router = InputRouter(
            key_state_manager=self.key_state_manager,
            get_send_guard_count=self._get_send_guard_count,
            get_hook_pause_count=lambda: self.hook.get_hook_pause_count(),
            get_stop_key=lambda: self.data.get(HOOK_STOP_KEY, ""),
            get_toggle_key=lambda: self.data.get(HOOK_TOGGLE_KEY, ""),
            get_key_overlap_report=self._key_overlap_report,
            get_custom_input_enabled=lambda: bool(self.hook.custom_input_enabled),
            get_grid_snapshot=self.screen_grid.snapshot,
            find_keymap_switch_target=self._find_keymap_switch_target_id,
            find_trigger=self._find_trigger_by_key,
            find_keymap_target=self._find_keymap_target,
            keymap_switch_in_progress=self._keymap_switch_in_progress,
            resolve_scan_code=lambda sc: self.layout.resolve_key_name_from_scan_code(sc),
        )
        self.delayed_calls = DelayedCallWorker()
        self.make_only_keys = MakeOnlyKeyFilter(
            route=self.input_router.handle,
            release_state=self.key_state_manager.handle_event,
            clock=time.perf_counter,
            schedule=self.delayed_calls.schedule,
            get_hook_pause_count=lambda: self.hook.get_hook_pause_count(),
            get_repeat_delay_ms=lambda: keyboard_repeat_timing()[0],
            on_routes=lambda routes, generation: self.hook.schedule_make_only_routes(
                routes, generation,
            ),
            trace=self._make_only_trace,
        )
        self.state = AppState()
        self.state.reset_listeners.append(self.file_line_loader.clear_cache)
        # --- controllers (計画02で順次追加) ---
        self.dirty_tracker = DirtyStateTracker(
            get_data=lambda: self.data,
            keymap_service=self.keymap_service,
            config_service=self.config_service,
            on_change=self._update_file_status,
        )
        self.stop_key_capture = SingleKeyCaptureController(
            self,
            data_key=HOOK_STOP_KEY,
            var=self.ui_vars.stop_key_var,
            label=tr("app.hook.stop_key"),
            single_key_example="f12",
            conflict_checks=[
                (lambda app, key: normalize_key_name(key) in app._key_overlap_report().all_trigger_keys, tr("app.hook.trigger_key")),
                (lambda app, key: app.trigger_service.is_toggle_key_conflict(app.data, key), tr("app.hook.toggle_key")),
                (lambda app, key: bool(app.keymap_service.get_keymap_by_switch_key(app.data, key)), tr("app.hook.switch_key")),
                (lambda app, key: normalize_key_name(key) in app._key_overlap_report().all_source_keys, tr("app.hook.source_key")),
            ],
        )
        self.toggle_key_capture = SingleKeyCaptureController(
            self,
            data_key=HOOK_TOGGLE_KEY,
            var=self.ui_vars.toggle_key_var,
            label=tr("app.hook.toggle_key"),
            single_key_example="f11",
            conflict_checks=[
                (lambda app, key: normalize_key_name(key) in app._key_overlap_report().all_trigger_keys, tr("app.hook.trigger_key")),
                (lambda app, key: app.trigger_service.is_stop_key_conflict(app.data, key), tr("app.hook.stop_key")),
                (lambda app, key: bool(app.keymap_service.get_keymap_by_switch_key(app.data, key)), tr("app.hook.switch_key")),
                (lambda app, key: normalize_key_name(key) in app._key_overlap_report().all_source_keys, tr("app.hook.source_key")),
            ],
        )
        self.keymap_set_io = KeymapSetIo(self)
        self.list_clipboard = ListClipboard()
        self.keymap_set_history_io = KeymapSetHistoryIo(self)
        self.startup_io = StartupIo(self)
        self.hotkey_presets_io = HotkeyPresetsIo(self)
        self.io_dialogs = IoDialogs(self)
        self.child_save_dialog = ChildSaveDialog(self)
        self.keymap_io = KeymapFileIo(self)
        self.trigger_set_io = TriggerSetFileIo(self)
        self.sequence_io = SequenceFileIo(self)
        self.reference_cleanup_io = ReferenceCleanupIo(self)
        self.orphan_sweep_io = OrphanSweepIo(self)
        self.quarantine_manage_io = QuarantineManageIo(self)
        self.is_mouse_button_down = window_backend.is_mouse_button_down
        self.foreground_own_window = window_backend.foreground_own_window
        self.place_window_below = window_backend.place_window_below
        self.layout = LayoutController(self)
        self.hook_dispatcher = create_hook_dispatcher(
            self.after, queued=backend.queued_hook_dispatch,
        )
        configure_capture_hook(KeyCaptureHook(
            register_hook=lambda callback: self.input_gateway.register_global_hook(
                callback, suppress=True,
            ),
            unregister_hook=self.input_gateway.unregister_hook,
            resolve_name=self.layout.resolve_key_name_from_scan_code,
            numpad_name=numpad_name_from_event,
            is_foreground=window_backend.is_own_process_foreground,
            after=self.after,
            dispatch=self.hook_dispatcher.dispatch,
            repeat_delay_ms=lambda: keyboard_repeat_timing()[0],
            deliver=deliver_captured_key,
            get_generation=capture_key_generation,
            accepts_command=capture_accepts_command,
        ))
        self.pane_layout = PaneLayoutController(self)
        self.keymap_panel = KeymapPanelController(self)
        self.trigger_panel = TriggerPanelController(self)
        self.call_view = CallViewController(self)
        self.compact_sequence = CompactSequenceController(self)
        self.compact_header = CompactHeaderController(self)
        self.compact_pane_layout = CompactPaneLayout(self)
        self.compact_keymap_layout = CompactKeymapLayout(self)
        self.compact_window = CompactWindowController(self)
        self.hook = HookController(self, dispatch=self.hook_dispatcher)
        self.help = HelpWindowController(self)
        self.license = LicenseWindowController(self, AppLicenseWindow)
        self.third_party_license = LicenseWindowController(self, ThirdPartyLicenseWindow)

        self.hook_coordinator = HookCoordinator(self.input_gateway)
        self.sequence_runner = SequenceRunner(
            state=self.state,
            held_inputs=self.held_inputs,
            find_trigger=self._find_trigger_by_key,
            list_trigger_keys=lambda: [t["key"] for t in self.trigger_service.get_triggers(self.data)
                                       if self._find_trigger_by_key(t["key"]) is t],
            perform_action=self._perform_action,
            select_trigger=lambda key: self.trigger_panel.select_trigger_by_key(key),
            get_selected_trigger_key=lambda: (
                self.trigger_panel.selected_trigger_key()
                if self.trigger_panel.selected_trigger_is_effective() else None
            ),
            is_select_before_run_enabled=lambda: self.data.get("select_before_run") is True,
            refresh_actions=lambda: self.trigger_panel.refresh_actions(),
            update_status=lambda: self.trigger_panel.update_status(),
            notify_call_view=self.call_view.on_changed,
            after=self.after,
            after_cancel=self.after_cancel,
            get_trigger_set_id=lambda: self.keymap_service.get_active_trigger_set_id(self.data),
            notify_error=lambda action, msg: self.hook.show_action_error("", action, msg),
            notify_message=lambda msg: self._set_flash_message(msg),
            begin_file_line=self.action_executor.begin_file_line,
            poll_file_line=self.action_executor.poll_file_line,
        )
        self.state.reset_listeners.append(self.sequence_runner.on_runtime_reset)

        self._compact_mode = False
        self._full_geometry = None  # 省略表示へ入る前の geometry を記憶
        self._selected_trigger_idx = 0  # Full/Compact で選択を共有する

        self._programmatic_action_select = False  # action_list選択をコード側で変更中か
        self._flash_after_id = None
        self._flash_message = ""
        self._flash_underlay: str = ""
        self._build_ui()
        self.call_view.install()
        self.compact_pane_layout.install()
        self.pane_layout.install()
        self.compact_window.install()
        self.compact_keymap_layout.install()
        self.startup_io.load_startup_and_config()
        if self._first_launch:
            self._finish_first_launch()
        self.layout.reload_keyboard_layouts()
        self.trigger_panel.refresh_triggers()
        self.trigger_panel.refresh_actions()
        self.trigger_panel.update_status()
        self.hook.sync_hook_toggle_buttons()
        self.ui_vars.stop_key_var.trace_add("write", self._refresh_key_overlap_views)
        self.ui_vars.toggle_key_var.trace_add("write", self._refresh_key_overlap_views)

        self.protocol("WM_DELETE_WINDOW", self.quit_flow.request_quit)
        install_mac_quit_entry(self)
        install_minimize_grab_custody(self)
        modal.set_modal_presence_listener(self._on_modal_presence_changed)
        modal.set_modal_front_listener(self._on_modal_front_changed)
        self._startup_reveal_after_id = self.after(
            STARTUP_REVEAL_FALLBACK_MS, self.reveal_startup_window
        )

    def reveal_startup_window(self) -> None:
        if self._startup_window_revealed:
            return
        self._startup_window_revealed = True
        after_id = self._startup_reveal_after_id
        self._startup_reveal_after_id = None
        if after_id is not None:
            try:
                self.after_cancel(after_id)
            except tk.TclError:
                pass
        try:
            self.attributes("-alpha", 1.0)
        except tk.TclError:
            logging.getLogger(__name__).exception("Could not reveal startup window")

    def _prepare_first_launch(self) -> None:
        result = run_first_launch_welcome(self)
        set_language(result.language)
        self._startup_settings["ui_language"] = result.language
        self._startup_settings["keyboard_layout"] = result.layout_id
        self._startup_settings["external_keyboard_layouts"] = external_layout_entries(result.layout_id)
        self._welcome_result = result
        self._welcome_sample_error = None
        if result.start == "sample":
            installed = self.config_service.install_sample(
                config_root=self.config_root,
            )
            if installed.status in ("written", "existing"):
                self._startup_settings["keymap_set_path"] = "user/keymap_sets/sample.json"
            else:
                self._welcome_sample_error = installed

    def _finish_first_launch(self) -> None:
        result = self._welcome_result
        if result.start == "empty" or self._welcome_sample_error is not None:
            self.keymap_set_io.start_empty()
        startup = {
            "ui_language": result.language,
            "keyboard_layout": self._startup_settings["keyboard_layout"],
            "external_keyboard_layouts": self._startup_settings["external_keyboard_layouts"],
        }
        if "keymap_set_path" in self._startup_settings:
            startup["keymap_set_path"] = self._startup_settings["keymap_set_path"]
        self.startup_io.write_startup(startup)
        if self._welcome_sample_error is not None:
            self.deiconify()
            messagebox.showwarning(
                tr("welcome.sample_failed.title"),
                tr(
                    "welcome.sample_failed.body",
                    status=self._welcome_sample_error.status,
                    error=self._welcome_sample_error.error,
                ),
            )
        else:
            self.deiconify()

    @contextmanager
    def repeat_suppressed(self):
        """知らせの表示中に、キーリピートの開始と発火を抑止する。"""
        repeater = getattr(self, "key_repeater", None)
        if repeater is None:
            yield
            return
        repeater.begin_suppress()
        try:
            yield
        finally:
            repeater.end_suppress()

    def _show_runtime_error(self, title: str, message: str) -> None:
        """リピートを抑止して実行エラーを表示する。"""
        with self.repeat_suppressed():
            messagebox.showerror(title, message)

    # ---------------- State compatibility aliases ----------------
    @property
    def _selected_trigger_idx(self) -> int:
        return self.state.get_selected_index(self._active_trigger_set_id())

    @_selected_trigger_idx.setter
    def _selected_trigger_idx(self, value: int) -> None:
        self.state.update_selected_index(value, self._active_trigger_set_id())

    @property
    def _indices(self) -> dict[str, int]:
        return self.state.indices_for(self._active_trigger_set_id())

    @_indices.setter
    def _indices(self, value: dict[str, int]) -> None:
        trigger_set_id = self._active_trigger_set_id()
        target = dict(value) if isinstance(value, dict) else {}
        if trigger_set_id:
            self.state.keymap_indices[trigger_set_id] = target
        else:
            self.state.indices = target

    def _active_trigger_set_id(self) -> str:
        return self.keymap_service.get_active_trigger_set_id(self.data)


    def _get_send_guard_count(self) -> int:
        return int(self.action_executor.send_guard_count)

    def _make_only_trace(self, line: str) -> None:
        if self.data.get("debug_jis_special_key_events"):
            print("[make-only] " + line, flush=True)

    # ---------------- UI ----------------
    def _build_ui(self):
        self.outer = ttk.Frame(self, padding=12)
        self.outer.pack(fill="both", expand=True)

        # 2画面（フル/省略）を用意し、pack_forgetで切替
        self.full_view = FullView(self.outer, app=self)
        self.compact_view = CompactView(self.outer, app=self)
        self.compact_header.register_section(
            "hook", self.compact_view.hook_frame, self.compact_view.hook_frame.heading,
            self.compact_view.hook_heading, tr("view.hook.title"),
        )
        self.compact_header.register_section(
            "display", self.compact_view.display_frame, self.compact_view.display_frame.heading,
            self.compact_view.display_heading, tr("view.display.title"),
        )
        self.compact_header.register_section(
            "keymap", self.compact_view.keymap_frame, self.compact_view.keymap_frame.heading,
            self.compact_view.keymap_heading, tr("view.compact_keymap.title"),
        )
        self.compact_header.apply_initial_state()

        self.full_view.pack(fill="both", expand=True)
        # compact_view は最初は非表示
        self.menu_commands = MenuCommandQueue(self)
        self.quit_flow = QuitFlowController(
            self, on_state_changed=lambda: apply_menu_item_state(self),
        )
        build_menu_bar(self)
        bind_menu_shortcuts(self)
        build_status_area(self, self)

    def _update_file_status(self):
        name = os.path.basename(self.keymap_set_path or "") or tr("status.file_unset")
        save_state = tr("status.file_unsaved") if self.dirty_tracker.has_unsaved_changes() else tr("status.file_saved")
        text = tr("status.file_state", name=name, save_state=save_state)
        self._write_status_bar_text(self.ui_vars.file_status_var, self.ui_vars.file_status_full_var, text)

    def _status_bar_text(self, text: str) -> str:
        return one_line(text) if self._compact_mode else text

    def _write_status_bar_text(self, var, full_var, text: str) -> None:
        full_var.set(text)
        var.set(self._status_bar_text(text))

    def _refresh_status_bar(self) -> None:
        self._update_file_status()
        self._show_flash_area()

    def _show_flash_area(self) -> None:
        """一時メッセージがあればそれ、無ければ下敷きを欄に出す。"""
        self._write_status_bar_text(
            self.ui_vars.flash_message_var,
            self.ui_vars.flash_message_full_var,
            self._flash_message or self._flash_underlay,
        )


    def mark_keymap_dirty(self, keymap: dict | None = None) -> None:
        target = keymap if keymap is not None else self.keymap_service.get_active_keymap(self.data)
        self.dirty_tracker.mark_keymap_dirty(target)


    def mark_sequence_dirty(self, trigger: dict | None = None) -> None:
        target = trigger if isinstance(trigger, dict) else self.trigger_panel.selected_trigger()
        self.dirty_tracker.mark_sequence_dirty(target)


    def set_flash_underlay(self, text: str) -> None:
        self._flash_underlay = text
        if not self._flash_message:
            self._show_flash_area()

    def _clear_flash_message(self):
        self._flash_after_id = None
        self._flash_message = ""
        self._show_flash_area()

    def _set_flash_message(self, msg: str, *, auto_clear: bool = True):
        try:
            if self._flash_after_id:
                self.after_cancel(self._flash_after_id)
                self._flash_after_id = None
        except Exception:
            self._flash_after_id = None
        self._flash_message = str(msg or "")
        self._show_flash_area()
        if auto_clear and msg:
            self._flash_after_id = self.after(4000, self._clear_flash_message)

    def _apply_fixed_button_widths(self) -> None:
        self.hook.apply_fixed_button_widths()
        self.stop_key_capture.apply_fixed_button_width()
        self.toggle_key_capture.apply_fixed_button_width()

    def _apply_font_delta(self, delta: int) -> bool:
        new_delta = coerce_font_delta(delta)
        if new_delta == int(getattr(self, "_ui_font_delta_pt", 0)):
            return False

        self._ui_font_delta_pt = new_delta
        self.ui_vars.ui_font_delta_var.set(int(new_delta))
        apply_global_theme(self, font_delta_pt=new_delta)
        self._apply_fixed_button_widths()
        self.call_view.on_font_changed()
        self.pane_layout.on_font_changed()
        self.compact_window.on_font_changed()
        self.compact_keymap_layout.apply()
        self.screen_grid.on_font_changed()
        self.help.on_font_changed()
        self.third_party_license.on_font_changed()
        self.startup_io.write_startup({"ui_font_delta_pt": new_delta})
        return True

    def set_ui_font_delta(self, delta: int):
        if not self._apply_font_delta(delta):
            return
        if hasattr(self, "menubar"):
            build_menu_bar(self)

        new_delta = self._ui_font_delta_pt
        if new_delta == 0:
            self._set_flash_message(tr("app.font_size.reset"))
        else:
            delta = f"{new_delta:+d}"
            self._set_flash_message(tr("app.font_size.changed", delta=delta))


    def set_ui_language(self, code: str) -> None:
        saved = resolve_language(self._startup_settings.get("ui_language"))
        if code == saved:
            return
        if not self.startup_io.write_startup({"ui_language": code}):
            self.ui_vars.ui_language_var.set(saved)
            return
        self.ui_vars.ui_language_var.set(code)
        choice = choice_dialog.ask_choice(
            self,
            title=tr_in(code, "dialog.language_restart.title"),
            message=tr_in(code, "dialog.language_restart.body"),
            choices=[
                ("restart", tr_in(code, "dialog.language_restart.restart_now")),
                ("later", tr_in(code, "dialog.language_restart.later")),
            ],
            default="restart",
            cancel="later",
        )
        if choice == "restart":
            self.restart()

    def set_scroll_invert(self) -> None:
        chosen = ScrollInvert(
            vertical=bool(self.ui_vars.scroll_invert_vertical_var.get()),
            horizontal=bool(self.ui_vars.scroll_invert_horizontal_var.get()),
        )
        saved = coerce_scroll_invert(self._startup_settings.get("scroll_invert"))
        if chosen == saved:
            return
        if not self.startup_io.write_startup({"scroll_invert": scroll_invert_to_json(chosen)}):
            self.ui_vars.scroll_invert_vertical_var.set(saved.vertical)
            self.ui_vars.scroll_invert_horizontal_var.set(saved.horizontal)
            return
        self._scroll_invert = chosen

    def restart(self) -> None:
        self.restart_requested = True
        self.on_close()
        try:
            exists = bool(self.winfo_exists())
        except tk.TclError:
            exists = False
        if exists:
            self.restart_requested = False

    def _is_menu_shortcut_enabled(self) -> bool:
        if self.stop_key_capture.capturing or self.toggle_key_capture.capturing:
            return False
        try:
            return self.focus_displayof() is not None
        except Exception:
            return False

    def _on_shortcut_save(self, _event=None):
        if not self._is_menu_shortcut_enabled():
            return "break"
        self.keymap_set_io.save_keymap_set()
        return "break"

    def _on_shortcut_new(self, _event=None):
        if not self._is_menu_shortcut_enabled():
            return "break"
        self.keymap_set_io.new_config()
        return "break"

    def _on_shortcut_save_as(self, _event=None):
        if not self._is_menu_shortcut_enabled():
            return "break"
        self.keymap_set_io.save_as()
        return "break"

    def _on_shortcut_load(self, _event=None):
        if not self._is_menu_shortcut_enabled():
            return "break"
        self.keymap_set_io.load_keymap_set_from()
        return "break"

    def _on_shortcut_open_preset_manager(self, _event=None):
        if not self._is_menu_shortcut_enabled():
            return "break"
        self.open_preset_manager()
        return "break"


    def show_compact_view(self):
        if self.stop_key_capture.capturing or self.toggle_key_capture.capturing:
            # 制御キーキャプチャ中に切替すると紛らわしいので止める（安全）
            return
        if self._compact_mode:
            return
        try:
            self._full_geometry = self.geometry()
        except Exception:
            self._full_geometry = None
        self._compact_mode = True
        try:
            self.full_view.pack_forget()
        except Exception:
            pass
        self.pane_layout.release_window_min_size()
        self.trigger_panel.update_status()
        self._refresh_status_bar()
        self._apply_compact_geometry()
        # geometry 内の idle 処理では、切替前の幅で省略表示の既定高さを決めない。
        # （子が外れていても geometry を明示済みなのでウィンドウの高さは保たれる）
        self.compact_view.pack(fill="both", expand=True)
        self.trigger_panel.sync_trigger_selection_to_views()
        self.trigger_panel.refresh_actions()

    def show_full_view(self):
        if not self._compact_mode:
            return
        self.compact_window.cancel_save()
        self._compact_mode = False
        self._refresh_status_bar()
        try:
            self.compact_view.pack_forget()
        except Exception:
            pass
        self.full_view.pack(fill="both", expand=True)
        # 省略表示の最小の大きさが残ると、フル表示の高さの復元が省略表示の最小で止まる。
        self.pane_layout.release_window_min_size()
        self._restore_full_geometry()
        self.trigger_panel.sync_trigger_selection_to_views()
        self.trigger_panel.refresh_actions()  # full側のシーケンス表示を復帰
        self.trigger_panel.update_status()
        self.pane_layout.on_full_view_shown()

    def _apply_compact_geometry(self):
        self.compact_window.apply()
        self.compact_keymap_layout.apply()

    def _restore_full_geometry(self):
        """省略表示に入る前のサイズへ復元（取れていれば）"""
        if not self._full_geometry:
            return
        try:
            self.geometry(self._full_geometry)
        except Exception:
            pass

    def _find_trigger_by_key(self, key: str):
        return self.trigger_service.find_trigger_by_key(self.data, key)

    def _key_overlap_report(self) -> KeyOverlapAnalysis:
        return self._key_overlap_analysis

    def _refresh_key_overlap_report(self) -> KeyOverlapAnalysis:
        self._key_overlap_analysis = analyze_key_overlaps(
            self.data, self.data.get(HOOK_STOP_KEY, ""), self.data.get(HOOK_TOGGLE_KEY, "")
        )
        return self._key_overlap_analysis

    def _refresh_key_overlap_views(self, *_args) -> None:
        self.trigger_panel.refresh_triggers()

    def _find_keymap_target(self, key: str) -> str:
        return self.keymap_service.find_mapping_target(self.data, key)

    def _find_keymap_switch_target_id(self, key: str) -> str:
        return self.keymap_service.get_keymap_by_switch_key(self.data, key)

    def _apply_always_on_top(self):
        """チェック状態に応じてウィンドウを常に手前にする"""
        try:
            self.attributes("-topmost", self.effective_always_on_top())
        except Exception:
            # 失敗してもアプリは止めない
            pass
        try:
            self.help.apply_topmost()
        except Exception:
            logging.getLogger(__name__).exception("Could not apply help window topmost")
        try:
            self.license.apply_topmost()
        except Exception:
            logging.getLogger(__name__).exception("Could not apply license window topmost")
        try:
            self.third_party_license.apply_topmost()
        except Exception:
            logging.getLogger(__name__).exception("Could not apply third-party license window topmost")
        try:
            self.layout.resync_keyboard_topmost()
        except Exception:
            logging.getLogger(__name__).exception("Could not resync keyboard window topmost")

    def _on_modal_front_changed(self) -> None:
        self.help.on_modal_front_changed()
        apply_menu_item_state(self)

    def _on_modal_presence_changed(self) -> None:
        """Re-apply always-on-top only where the OS releases it during a modal (Windows unchanged)."""
        apply_menu_item_state(self)
        from keyseq.infrastructure.os_backend import get_backend
        try:
            releases = get_backend().window.releases_topmost_during_modal()
        except Exception:
            logging.getLogger(__name__).exception("Could not read modal topmost policy")
            return
        if releases:
            self._apply_always_on_top()

    def effective_always_on_top(self) -> bool:
        """Always-on-top as applied: released while a modal is open where the OS needs it (aqua)."""
        from keyseq.infrastructure.os_backend import get_backend
        return bool(self.ui_vars.always_on_top_var.get()) and not (
            modal.is_modal_active() and get_backend().window.releases_topmost_during_modal()
        )

    # ---------------- Startup config ----------------
    def suggest_keymap_set_dialog_path(self) -> str:
        return self.paths.suggest_keymap_set_dialog_path(str(getattr(self, "keymap_set_path", "") or ""))

    def suggest_keymap_set_dialog_dir(self) -> str:
        return self.paths.suggest_keymap_set_dialog_dir(str(getattr(self, "keymap_set_path", "") or ""))

    def suggest_export_dialog_dir(self) -> str:
        return self.paths.suggest_export_dialog_dir()

    def suggest_export_filename(self, now: datetime) -> str:
        return self.paths.suggest_export_filename(str(getattr(self, "keymap_set_path", "") or ""), now)


    def keymap_set_file_stem(self) -> str:
        return self.paths.keymap_set_file_stem(str(getattr(self, "keymap_set_path", "") or ""))

    def replace_runtime_data(self, data: dict[str, Any]) -> None:
        self.config_service.apply_environment_settings(
            data, self._startup_settings, config_root=self.config_root,
        )
        self.data = data

    def _sync_control_vars_from_data(self) -> None:
        """data の内容を制御キー表示・レイアウト選択などの共有 Var へ反映する。"""
        self.ui_vars.stop_key_var.set(str(self.data.get(HOOK_STOP_KEY, "")))
        self.ui_vars.toggle_key_var.set(str(self.data.get(HOOK_TOGGLE_KEY, "")))
        self.ui_vars.hook_keys_individual_var.set(bool(self.data.get("hook_keys_individual", False)))
        self.ui_vars.select_before_run_var.set(self.data.get("select_before_run") is True)
        self.state.set_counter_starts(self.data.get("counter_starts", {}))
        self.ui_vars.keyboard_show_physical_key_labels_var.set(
            bool(self.data.get("keyboard_show_physical_key_labels", False))
        )
        self.layout.reload_keyboard_layouts()

    def open_preset_manager(self):
        before = copy.deepcopy(self.data.get("hotkey_presets", []))
        PresetManagerDialog(self, title=tr("app.preset.title")).wait_window()
        if not modal.window_alive(self):
            return
        after = self.data.get("hotkey_presets", [])
        if before != after:
            self._set_flash_message(tr("app.preset.updated"))

    def save_hotkey_presets(
        self,
        presets: list,
        *,
        individual: bool | None = None,
        loaded_presets: list | None = None,
        on_overwrite_conflict: Callable[[str, list | None], str] | None = None,
    ) -> bool:
        current_individual = self.data.get("hotkey_presets_individual") is True
        target_individual = current_individual if individual is None else individual

        stored_path = self.config_service.resolve_hotkey_presets_save_path(
            self.data,
            config_root=self.config_root,
            keymap_set_path=self.keymap_set_path,
            individual=target_individual,
        )
        if target_individual:
            rejection_reason = self.config_service.individual_hotkey_presets_save_rejection_reason(
                stored_path,
                config_root=self.config_root,
            )
            if rejection_reason:
                self.hotkey_presets_io.show_save_path_rejection(
                    rejection_reason,
                    stored_path=stored_path,
                )
                return False
            overwrite = self.config_service.describe_individual_hotkey_presets_overwrite(
                stored_path,
                loaded_presets,
                config_root=self.config_root,
            )
            if overwrite["conflict"] and on_overwrite_conflict is not None:
                choice = on_overwrite_conflict(stored_path, overwrite["existing"])
                if choice != "overwrite":
                    return False
        previous_path = self.data.get("hotkey_presets_path")
        if not self.hotkey_presets_io.write_presets(presets, stored_path=stored_path):
            return False
        self.data["hotkey_presets"] = safe_deepcopy(presets)
        if stored_path:
            self.data["hotkey_presets_path"] = stored_path
            if previous_path != stored_path:
                self.dirty_tracker.set_dirty(True)
        if individual is not None and target_individual != current_individual:
            self.data["hotkey_presets_individual"] = target_individual
            self.dirty_tracker.set_dirty(True)
        return True

    def _perform_action(self, action: dict) -> bool:
        return self.action_executor.execute(action)
            
    def validate_hotkey(self, hotkey: str) -> tuple[str, str]:
        """
        hotkey を検証し、(エラーメッセージ, 正規化したhotkey) を返す。
        エラーなしならエラーメッセージは ""。
        """
        return self.hotkey_service.validate(hotkey)

    # ---------------- Control key capture logic (相互排他の調整役。App に残す) ----------------
    def toggle_select_before_run(self) -> None:
        value = bool(self.ui_vars.select_before_run_var.get())
        if not self.startup_io.write_environment_settings({"select_before_run": value}):
            saved = self.config_service.normalize_environment_settings(
                self._startup_settings, config_root=self.config_root,
            )
            self.ui_vars.select_before_run_var.set(saved["select_before_run"])

    def toggle_hook_keys_individual(self):
        individual = bool(self.ui_vars.hook_keys_individual_var.get())
        if individual:
            retained = self._retained_hook_keys or {}
            for field in HOOK_KEY_FIELDS:
                self.data[field] = str(retained.get(field, ""))
            self._retained_hook_keys = None
        else:
            self._retained_hook_keys = {
                field: str(self.data.get(field, ""))
                for field in HOOK_KEY_FIELDS
            }
        self.data["hook_keys_individual"] = individual
        if not individual:
            self.config_service.apply_global_hook_key_defaults(self.data, config_root=self.config_root)
        self._sync_control_vars_from_data()
        self.dirty_tracker.set_dirty(True)

    def discard_retained_hook_keys(self) -> None:
        """保持していた個別値を捨てる（保存後・別データ読込後は復活させない）。"""
        self._retained_hook_keys = None

    def toggle_stop_key_capture(self):
        if self.stop_key_capture.capturing:
            self.stop_key_capture.stop(cancel=True)
        else:
            self.start_stop_key_capture()

    def start_stop_key_capture(self):
        self.toggle_key_capture.stop(cancel=True)
        self.stop_key_capture.start()

    def toggle_toggle_key_capture(self):
        if self.toggle_key_capture.capturing:
            self.toggle_key_capture.stop(cancel=True)
        else:
            self.start_toggle_key_capture()

    def start_toggle_key_capture(self):
        self.stop_key_capture.stop(cancel=True)
        self.toggle_key_capture.start()

    # ---------------- Close ----------------
    def on_close(self):
        if self._closing:
            return
        self._closing = True
        try:
            if not self.keymap_set_io.confirm_save_if_dirty(tr("common.exit")):
                self._closing = False
                return
            self.pane_layout.cancel_window_width_save()
            self.compact_window.cancel_save()
            self.hook.begin_shutdown()
            self.help.stop_following()
        except Exception:
            self._closing = False
            raise
        try:
            self.hook_dispatcher.close()
        except Exception:
            logging.getLogger(__name__).exception("Could not close hook dispatcher")
        try:
            try:
                shutdown_capture_hook()
            except Exception:
                logging.getLogger(__name__).exception("Could not shut down key capture hook")
            if self.layout.keyboard_window is not None:
                try:
                    if self.layout.keyboard_window.winfo_exists():
                        self.layout.keyboard_window.destroy()
                except Exception:
                    pass
            try:
                self.help.close()
            except Exception:
                logging.getLogger(__name__).exception("Could not close help window")
            try:
                self.license.close()
            except Exception:
                logging.getLogger(__name__).exception("Could not close license window")
            try:
                self.third_party_license.close()
            except Exception:
                logging.getLogger(__name__).exception("Could not close third-party license window")
            self.hook.stop_hook()
        finally:
            try:
                self.delayed_calls.stop()
            except Exception:
                logging.getLogger(__name__).exception("Could not stop delayed callbacks")
            try:
                errors = self.held_inputs.release_all()
                if errors:
                    self.hook.show_action_error(
                        "", {"type": "key_hold", "value": tr("action.key_hold.release_all")},
                        RuntimeError("\n".join(str(error) for error in errors)),
                    )
            finally:
                try:
                    self.input_gateway.restore_ime_now()
                finally:
                    try:
                        screen_grid = getattr(self, "screen_grid", None)
                        if screen_grid is not None:
                            screen_grid.shutdown()
                    finally:
                        self.menu_commands.cancel_all()
                        self.destroy()


if __name__ == "__main__":
    app = App()
    app.mainloop()


