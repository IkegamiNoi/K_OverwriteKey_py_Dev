from __future__ import annotations

import logging
import threading
import time
import tkinter as tk
from keyseq.presentation import message_box as messagebox
from typing import Callable

from keyseq.shared.i18n import tr

from keyseq.application.input_router import GridKeyAction, InputRoute, SelectKeymapAction, SendKeyAction, StopHookAction, TriggerAction
from keyseq.application.key_overlap import AssignmentConflict, KeyOverlapAnalysis, analyze_key_overlaps
from keyseq.domain.config import HOOK_STOP_KEY, HOOK_TOGGLE_KEY, normalize_key_name
from keyseq.domain.make_only_keys import is_make_only_scan_code
from keyseq.domain.screen_grid import has_enabled_grid
from keyseq.presentation.controllers.button_width import apply_fixed_button_width
from keyseq.presentation.controllers.config_io import choice_dialog
from keyseq.presentation.hook_dispatcher import HookDispatcher, ImmediateHookDispatcher
from keyseq.presentation.hook_button_texts import (
    HOOK_START_TEXT, HOOK_STOP_TEXT, HOOK_TOGGLE_TEXTS,
    TRIGGER_DISABLE_TEXT, TRIGGER_ENABLE_TEXT, TRIGGER_TOGGLE_TEXTS,
)


class HookController:
    """フック開始/停止・サスペンドカウンタ・入力イベント入口という安全機構の中枢。"""

    def __init__(
        self,
        app,
        dispatch: HookDispatcher | None = None,
    ) -> None:
        self._app = app
        self._dispatcher = dispatch if dispatch is not None else ImmediateHookDispatcher(app.after)
        self._dispatch = self._dispatcher.dispatch
        self._hook_generation = 0
        self._switch_reservation = 0
        self._overloaded = threading.Event()
        self._overload_lock = threading.Lock()
        self.hook_active = False
        self.custom_input_enabled = True
        self.hook_suspend_count = 0
        self.hook_was_active_before_dialog = False
        self.error_dialog_open = False
        self._shutting_down = False
        self._hold_start_for_quit = False
        self._hook_button_pairs = []
        self._fixed_width_button_pairs = []
        self._status_before_shadowed_notice: str | None = None
        self._last_shadowed_status: str | None = None

    def register_hook_buttons(self, hook_btn, trigger_btn, *, fixed_width: bool = False) -> None:
        self._hook_button_pairs.append((hook_btn, trigger_btn))
        if fixed_width:
            self._fixed_width_button_pairs.append((hook_btn, trigger_btn))
            apply_fixed_button_width(hook_btn, tuple(tr(key) for key in HOOK_TOGGLE_TEXTS))
            apply_fixed_button_width(trigger_btn, tuple(tr(key) for key in TRIGGER_TOGGLE_TEXTS))

    def apply_fixed_button_widths(self) -> None:
        for hook_btn, trigger_btn in self._fixed_width_button_pairs:
            apply_fixed_button_width(hook_btn, tuple(tr(key) for key in HOOK_TOGGLE_TEXTS))
            apply_fixed_button_width(trigger_btn, tuple(tr(key) for key in TRIGGER_TOGGLE_TEXTS))

    # ---------------- Hook suspend/resume for modal dialogs ----------------
    def suspend_hook_for_dialog(self, window: tk.Misc | None = None) -> None:
        """フックを一時停止し、window 指定時は破棄後に自動解除する（ネスト対応）。"""
        was_active_before_dialog = self.hook_was_active_before_dialog
        self.hook_suspend_count += 1
        if self.hook_suspend_count == 1:
            self.hook_was_active_before_dialog = bool(self.hook_active)
            if self.hook_was_active_before_dialog:
                try:
                    self.stop_hook(reset_custom_input_mode=False)
                except Exception:
                    self.hook_suspend_count -= 1
                    self.hook_was_active_before_dialog = was_active_before_dialog
                    try:
                        self.sync_hook_toggle_buttons()
                    except Exception:
                        logging.getLogger(__name__).exception(
                            "Could not sync hook buttons after failed suspend"
                        )
                    if window is not None:
                        try:
                            window.destroy()
                        except Exception:
                            logging.getLogger(__name__).exception(
                                "Could not destroy dialog after failed suspend"
                            )
                    raise
            else:
                self.sync_hook_toggle_buttons()

        if window is not None:
            resume_scheduled = False

            def schedule_resume(event):
                nonlocal resume_scheduled
                if event.widget is not window or resume_scheduled:
                    return
                resume_scheduled = True
                self._app.after(0, self.resume_hook_after_dialog)

            window.bind("<Destroy>", schedule_resume, "+")

    def resume_hook_after_dialog(self):
        """一時停止したフックを元に戻す（ネスト対応。最後のダイアログが閉じた時だけ復帰）"""
        if self.hook_suspend_count <= 0:
            self.hook_suspend_count = 0
            return
        self.hook_suspend_count -= 1
        if self.hook_suspend_count == 0:
            was_on = self.hook_was_active_before_dialog
            self.hook_was_active_before_dialog = False
            if was_on:
                try:
                    self.start_hook()
                finally:
                    self.sync_hook_toggle_buttons()
            else:
                self.sync_hook_toggle_buttons()
                if not self._shutting_down:
                    self._app.trigger_panel.refresh_triggers()

    def hold_for_quit(self) -> None:
        """Keep one hook suspension and refuse starts for the quit flow."""
        if self._hold_start_for_quit:
            return
        self.suspend_hook_for_dialog()
        self._hold_start_for_quit = True

    def release_for_quit(self) -> None:
        """Release only the suspension owned by the quit flow."""
        if not self._hold_start_for_quit:
            return
        self._hold_start_for_quit = False
        self.resume_hook_after_dialog()

    def get_hook_pause_count(self) -> int:
        return int(self.hook_suspend_count)

    # ---------------- Hook toggle button sync ----------------
    def sync_hook_toggle_buttons(self):
        text = tr(HOOK_STOP_TEXT if self.hook_active else HOOK_START_TEXT)
        state = "disabled" if not self.hook_active and self.hook_suspend_count > 0 else "normal"
        for hook_btn, _trigger_btn in self._hook_button_pairs:
            try:
                hook_btn.configure(text=text, state=state)
            except Exception:
                pass

    def sync_trigger_toggle_buttons(self):
        if not self.hook_active:
            text = tr(TRIGGER_DISABLE_TEXT)
            state = "disabled"
        elif self.custom_input_enabled:
            text = tr(TRIGGER_DISABLE_TEXT)
            state = "normal"
        else:
            text = tr(TRIGGER_ENABLE_TEXT)
            state = "normal"

        for _hook_btn, trigger_btn in self._hook_button_pairs:
            try:
                trigger_btn.configure(text=text, state=state)
            except Exception:
                pass

    # ---------------- Hook logic ----------------
    def begin_shutdown(self) -> None:
        """終了確定後は、同期・遅延のどちらの解除経路でもフックを再開しない。"""
        self._shutting_down = True
        self._clear_keymap_switch_in_progress()

    def _clear_keymap_switch_in_progress(self) -> None:
        marker = getattr(self._app, "_keymap_switch_in_progress", None)
        if marker is not None:
            marker.clear()

    def start_hook(self):
        self._overloaded.clear()
        if self._shutting_down or self._hold_start_for_quit or self.hook_suspend_count > 0:
            return
        self._clear_keymap_switch_in_progress()
        desired_custom_input_state = bool(self.custom_input_enabled)
        if self.hook_active:
            self.stop_hook(reset_custom_input_mode=False)

        if not self.validate_hook_configuration():
            self.sync_hook_toggle_buttons()
            self.sync_trigger_toggle_buttons()
            return

        overlap = self._key_overlap_report()

        def _on_error(title: str, msg: str) -> None:
            self._app.after(0, lambda: messagebox.showerror(title, msg))

        self._app.key_state_manager.clear()
        self._app.make_only_keys.clear()
        self._hook_generation += 1
        generation = self._hook_generation
        self._app.input_gateway.set_hook_failure_listener(
            lambda: self._handle_hook_failure(generation),
        )
        started = self._app.hook_coordinator.start(
            triggers=overlap.all_triggers,
            on_input_event=self.on_input_event,
            on_error=_on_error,
            has_keymaps=bool(overlap.all_source_keys),
            has_trigger_keys=bool(overlap.all_trigger_keys),
            has_grid_keymaps=has_enabled_grid(self._app.data.get("keymaps")),
            on_permission_required=lambda: self._app.after(0, self._show_permission_guidance),
        )

        if not started:
            self._app.input_gateway.set_hook_failure_listener(None)
            self.sync_hook_toggle_buttons()
            self.sync_trigger_toggle_buttons()
            return

        self.hook_active = True
        self.custom_input_enabled = desired_custom_input_state
        self.sync_hook_toggle_buttons()
        self.sync_trigger_toggle_buttons()
        self._app.layout.refresh_keyboard_window()
        self._app.trigger_panel.update_status()

    def stop_hook(self, *, reset_custom_input_mode: bool = True):
        try:
            self._clear_keymap_switch_in_progress()
            self._dispatcher.invalidate()
            self._app.input_gateway.set_hook_failure_listener(None)
            self._app.sequence_runner.stop_run_to_end()
            self._app.sequence_runner.cancel_pending_waits()
            self._app.hook_coordinator.stop()
            self._app.key_state_manager.clear()
            self._app.make_only_keys.clear()
            self.hook_active = False
            if reset_custom_input_mode:
                self.custom_input_enabled = True
        finally:
            # 停止処理が例外でも、押したままのキーは必ず離す（暫定 35 §5）。
            self._release_held_inputs()

        self.sync_hook_toggle_buttons()
        self.sync_trigger_toggle_buttons()
        self._app.layout.refresh_keyboard_window()
        self._app.trigger_panel.update_status()

    def toggle_hook(self):
        if self.hook_active:
            self.stop_hook()
        else:
            self.start_hook()

    def toggle_custom_input_enabled(self):
        if not self.hook_active:
            return

        if self.custom_input_enabled:
            # 無効化した瞬間に連続実行中を止める
            self._clear_keymap_switch_in_progress()
            try:
                self._app.sequence_runner.stop_run_to_end()
                self._app.sequence_runner.cancel_pending_waits()
            finally:
                self.custom_input_enabled = False
                self._release_held_inputs()
        else:
            def _on_error(title: str, msg: str) -> None:
                self._app.after(0, lambda: messagebox.showerror(title, msg))

            overlap = self._key_overlap_report()
            enabled = self._app.hook_coordinator.can_enable_custom_input(
                triggers=overlap.all_triggers,
                on_error=_on_error,
                has_keymaps=bool(overlap.all_source_keys),
                has_trigger_keys=bool(overlap.all_trigger_keys),
                has_grid_keymaps=has_enabled_grid(self._app.data.get("keymaps")),
            )
            if not enabled:
                self.sync_trigger_toggle_buttons()
                self._app.trigger_panel.update_status()
                return
            self.custom_input_enabled = True

        self._app.trigger_panel.refresh_actions()
        self.sync_trigger_toggle_buttons()
        self._app.layout.refresh_keyboard_window()
        self._app.trigger_panel.update_status()

    def toggle_triggers_enabled(self):
        self.toggle_custom_input_enabled()

    def _release_held_inputs(self) -> None:
        errors = self._app.held_inputs.release_all()
        if errors:
            self.show_action_error(
                "", {"type": "key_hold", "value": tr("action.key_hold.release_all")},
                RuntimeError("\n".join(str(error) for error in errors)),
            )

    def validate_hook_configuration(self) -> bool:
        overlap = self._key_overlap_report()
        if not overlap.stop_toggle_conflict:
            return True
        stop_key = normalize_key_name(self._app.data.get(HOOK_STOP_KEY, ""))
        messagebox.showerror(
            tr("hook.configuration.start_failed"),
            tr("hook.configuration.stop_toggle_conflict", stop_key=stop_key),
        )
        return False

    def _key_overlap_report(self) -> KeyOverlapAnalysis:
        report = getattr(self._app, "_key_overlap_report", None)
        if callable(report):
            cached = report()
            if isinstance(cached, KeyOverlapAnalysis):
                return cached
        data = self._app.data
        return analyze_key_overlaps(data, data.get(HOOK_STOP_KEY, ""), data.get(HOOK_TOGGLE_KEY, ""))

    def show_shadowed_assignments(
        self, action: object, conflicts: tuple[AssignmentConflict, ...]
    ) -> None:
        notices = [self._format_shadowed_assignment(item) for item in conflicts]
        if not notices:
            return
        flash_var = getattr(self._app.ui_vars, "flash_message_var", None)
        if hasattr(self._app, "_flash_message"):
            current = str(self._app._flash_message or "")
        else:
            current = str(flash_var.get() or "") if flash_var is not None else ""
        if current == self._last_shadowed_status:
            current = self._status_before_shadowed_notice or ""
        self._status_before_shadowed_notice = current
        parts = []
        if isinstance(action, StopHookAction):
            parts.append(current)
            parts.append(tr("hook.status.stopped"))
        parts.extend(notices)
        self._last_shadowed_status = "\n".join(dict.fromkeys(part for part in parts if part))
        self._app._set_flash_message(self._last_shadowed_status)

    @staticmethod
    def _format_shadowed_assignment(conflict: AssignmentConflict) -> str:
        reason = tr({
            "stop": "hook.conflict.stop",
            "toggle": "hook.conflict.toggle",
            "switch": "hook.conflict.switch",
        }.get(conflict.winner, "hook.conflict.other"))
        if conflict.kind == "keymap_switch":
            name = conflict.keymap_label or conflict.keymap_id
            return tr("hook.conflict.keymap_switch", key=conflict.key, reason=reason, name=name)
        return tr("hook.conflict.trigger", key=conflict.key, reason=reason)

    def on_input_event(self, event: object):
        if self._overloaded.is_set():
            return True
        debug = bool((getattr(self._app, "data", None) or {}).get("debug_jis_special_key_events", False))
        started_at = time.perf_counter() if debug else 0.0
        resolved_key = self._app.layout.resolve_key_name_from_scan_code(getattr(event, "scan_code", None))
        if self._app.layout.should_debug_special_key_event(event):
            self._app.layout.debug_special_key_event(event, resolved_key)
        result = self._app.make_only_keys.handle(event)
        if result is not None:
            accepted = self._schedule_make_only_routes(result.routes, result.generation)
            accept = result.accept if accepted else True
            actions = sum(len(route.actions) for route in result.routes)
        else:
            route = self._app.input_router.handle(event)
            accept = route.accept
            for action in route.actions:
                if not self._dispatch_action(
                    action, lambda aa=action, ss=route.shadowed: self._execute_reserved_action(aa, ss),
                ):
                    accept = True
                    break
            actions = len(route.actions)
        if debug:
            ended_at = time.perf_counter()
            print(
                f"[hook] t={started_at:.4f}"
                f" type={getattr(event, 'event_type', None)}"
                f" scan={getattr(event, 'scan_code', None)}"
                f" name={getattr(event, 'name', None)}"
                f" make_only={is_make_only_scan_code(getattr(event, 'scan_code', None))}"
                f" accept={accept} actions={actions}"
                f" guard={self._app._get_send_guard_count()}"
                f" dur_ms={(ended_at - started_at) * 1000:.3f}",
                flush=True,
            )
        return accept

    def _schedule_make_only_routes(
        self, routes: tuple[InputRoute, ...], generation: int,
    ) -> bool:
        if self._overloaded.is_set():
            return False
        for route in routes:
            for action in route.actions:
                if not self._dispatch_action(
                    action, lambda aa=action, ss=route.shadowed: self._execute_make_only_action(
                        aa, ss, generation,
                    ),
                ):
                    return False
        return True

    def _dispatch_action(self, action: object, run: Callable[[], None]) -> bool:
        on_discard = None
        priority = isinstance(action, StopHookAction)
        if isinstance(action, SelectKeymapAction):
            self._switch_reservation += 1
            reservation = self._switch_reservation

            def on_discard() -> None:
                if reservation == self._switch_reservation:
                    self._clear_keymap_switch_in_progress()

        if priority:
            original_run = run
            generation = self._hook_generation

            def run() -> None:
                if generation == self._hook_generation:
                    original_run()

        if self._dispatch(run, on_discard=on_discard, priority=priority):
            return True
        self._handle_overload()
        return False

    def _handle_overload(self) -> None:
        with self._overload_lock:
            if self._overloaded.is_set():
                return
            self._overloaded.set()
            generation = self._hook_generation

        def stop_overloaded_hook() -> None:
            if generation != self._hook_generation:
                return
            self.stop_hook()
            messagebox.showwarning(tr("hook.overload.title"), tr("hook.overload.body"))

        self._dispatch(stop_overloaded_hook, priority=True)

    def _handle_hook_failure(self, generation: int) -> None:
        with self._overload_lock:
            if generation != self._hook_generation or self._overloaded.is_set():
                return
            self._overloaded.set()

        def stop_failed_hook() -> None:
            if generation != self._hook_generation or not self.hook_active:
                return
            self.stop_hook()
            if not self._app.input_gateway.input_permission_granted():
                self._show_permission_guidance()
            else:
                messagebox.showwarning(tr("hook.tap_failure.title"), tr("hook.tap_failure.body"))

        self._dispatch(stop_failed_hook, priority=True)

    def _show_permission_guidance(self) -> None:
        if self._shutting_down:
            return
        choice = choice_dialog.ask_choice(
            self._app,
            title=tr("application.hook.permission_required_title"),
            message=tr("application.hook.permission_required_body"),
            choices=[
                ("open", tr("application.hook.open_permission_settings")),
                ("close", tr("common.close")),
            ],
            default="open", cancel="close",
        )
        if choice == "open":
            threading.Thread(
                target=self._open_permission_settings, name="input-permission-settings", daemon=True,
            ).start()

    def _open_permission_settings(self) -> None:
        if self._app.input_gateway.open_input_permission_settings():
            return

        def notify_failed() -> None:
            if not self._shutting_down:
                messagebox.showwarning(
                    tr("application.hook.permission_required_title"),
                    tr("application.hook.permission_settings_failed"),
                )

        self._dispatch(notify_failed, priority=True)

    def _execute_make_only_action(
        self, action: object, shadowed: tuple[AssignmentConflict, ...], generation: int,
    ) -> None:
        discarded = generation != self._app.make_only_keys.generation
        self._trace_ui_action(action, f"generation={generation} discarded={discarded}")
        if discarded:
            return
        self._execute_reserved_action(action, shadowed)

    def schedule_make_only_routes(
        self, routes: tuple[InputRoute, ...], generation: int,
    ) -> None:
        try:
            self._schedule_make_only_routes(routes, generation)
        except Exception:
            logging.getLogger(__name__).exception("Could not schedule make-only key actions")

    def _execute_reserved_action(
        self, action: object, shadowed: tuple[AssignmentConflict, ...],
    ) -> None:
        self._trace_ui_action(action, "generation_check=not_applicable discarded=False")
        if isinstance(action, GridKeyAction):
            if self.hook_active and self.custom_input_enabled:
                self._app.screen_grid.handle(action)
            return
        if isinstance(action, (TriggerAction, SendKeyAction)) and not (
            self.hook_active and self.custom_input_enabled
        ):
            return
        self._app.action_executor.execute_router_action(action, shadowed=shadowed)

    def _trace_ui_action(self, action: object, generation_result: str) -> None:
        if (getattr(self._app, "data", None) or {}).get("debug_jis_special_key_events"):
            print(
                f"[ui] t={time.perf_counter():.4f} action={type(action).__name__} "
                f"{generation_result}",
                flush=True,
            )

    def show_action_error(self, trigger_key: str, action: dict, err: Exception):
        """送信エラーをUIスレッドで表示（多重表示は抑止）"""
        if self.error_dialog_open:
            return
        self.error_dialog_open = True
        try:
            t = (action.get("type") or "").strip().lower()
            v = action.get("value") or ""
            msg = tr("hook.send_error.body", action_type=t, value=v, error=err)
            # 知らせの表示中はキーリピートを止めて抑止する（暫定 36 §4.8）。
            repeater = getattr(self._app, "key_repeater", None)
            if repeater is not None:
                repeater.begin_suppress()
            try:
                messagebox.showerror(tr("hook.send_error.title"), msg)
            finally:
                if repeater is not None:
                    repeater.end_suppress()
        finally:
            self.error_dialog_open = False
