from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from tkinter import filedialog
from keyseq.presentation import message_box as messagebox
from keyseq.presentation import modal

from keyseq.shared.i18n import tr

from keyseq.domain.config import normalize_identifier, normalize_key_name
from keyseq.infrastructure.os_backend import get_backend
from keyseq.presentation.dialogs import LayoutDeleteDialog
from keyseq.presentation.keyboard_layouts import (
    BUILTIN_LAYOUTS,
    DEFAULT_LAYOUT_ID,
    KeyboardLayout,
    collect_keyboard_layouts,
    load_layout_from_json,
    resolve_layout_scan_code_from_key_name,
    resolve_layout_key_id_from_scan_code,
)
from keyseq.presentation.keyboard_window import KeyboardWindow
from keyseq.presentation.keyboard_window_size import (
    KEYBOARD_WINDOW_WIDTHS_KEY,
    parse_keyboard_window_widths,
)


_TOPMOST_WATCH_MS = 200
_LOG = logging.getLogger(__name__)


class LayoutController:
    """キーボードレイアウト辞書・表示名マップと KeyboardWindow のライフサイクル管理。"""

    def __init__(self, app) -> None:
        self._app = app
        self.keyboard_layout_id = DEFAULT_LAYOUT_ID
        self._active_layout = BUILTIN_LAYOUTS[DEFAULT_LAYOUT_ID]
        self._keyboard_layout_entries = {}
        self._keyboard_layout_display_to_id = {}
        self._keyboard_layout_id_to_display = {}
        self.keyboard_window = None
        self._topmost_watch_job = None
        self._topmost_released = False
        self.keyboard_layouts_dir = app.paths.resolve_keylayout_dir()
        self._layout_combos = []

    def register_layout_combo(self, combo) -> None:
        self._layout_combos.append(combo)

    def open_keyboard_window(self):
        layout = self.get_current_keyboard_layout()
        window = self.keyboard_window
        if window is not None:
            try:
                if window.winfo_exists():
                    window.update_layout(layout)
                    window.deiconify()
                    window.lift()
                    window.focus_force()
                    self.refresh_keyboard_window()
                    self.apply_keyboard_topmost()
                    self._update_topmost_watch()
                    return
            except Exception:
                self._cancel_topmost_watch()
                self._topmost_released = False
                self.keyboard_window = None

        self.keyboard_window = KeyboardWindow(
            self._app,
            layout=layout,
            on_close=self.on_keyboard_window_closed,
            on_assign_keymap=self._app.keymap_panel.assign_keymap_from_keyboard_ui,
            on_clear_keymap=self._app.keymap_panel.clear_keymap_from_keyboard_ui,
            is_mouse_button_down=getattr(self._app, "is_mouse_button_down", None),
            get_saved_width=self._get_saved_keyboard_window_width,
            on_width_settled=self._save_keyboard_window_width,
        )
        self.refresh_keyboard_window()
        self.apply_keyboard_topmost()
        self._update_topmost_watch()

    def _get_saved_keyboard_window_width(self, layout_id: str) -> int | None:
        widths = parse_keyboard_window_widths(
            self._app._startup_settings.get(KEYBOARD_WINDOW_WIDTHS_KEY)
        )
        return widths.get(layout_id)

    def _save_keyboard_window_width(self, layout_id: str, width: int) -> None:
        widths = parse_keyboard_window_widths(
            self._app._startup_settings.get(KEYBOARD_WINDOW_WIDTHS_KEY)
        )
        widths[layout_id] = width
        self._app.startup_io.write_startup({KEYBOARD_WINDOW_WIDTHS_KEY: widths})

    def on_keyboard_window_closed(self):
        self._cancel_topmost_watch()
        self._topmost_released = False
        self.keyboard_window = None

    def on_keyboard_topmost_changed(self) -> None:
        self._topmost_released = False
        self.apply_keyboard_topmost()
        self._update_topmost_watch()

    def resync_keyboard_topmost(self) -> None:
        window = self.keyboard_window
        try:
            opened = window is not None and bool(window.winfo_exists())
            enabled = bool(self._app.ui_vars.keyboard_always_on_top_var.get())
        except Exception:
            return
        if not opened or not enabled:
            return
        self._topmost_released = False
        self.apply_keyboard_topmost()
        self._update_topmost_watch()

    def apply_keyboard_topmost(self) -> None:
        window = self.keyboard_window
        if window is None:
            return
        try:
            if window.winfo_exists():
                enabled = bool(self._app.ui_vars.keyboard_always_on_top_var.get())
                topmost = enabled and not self._topmost_released and not (
                    modal.is_modal_active() and get_backend().window.releases_topmost_during_modal()
                )
                window.attributes("-topmost", topmost)
        except Exception:
            pass

    def _cancel_topmost_watch(self) -> None:
        job = self._topmost_watch_job
        self._topmost_watch_job = None
        if job is not None:
            try:
                self._app.after_cancel(job)
            except Exception:
                pass

    def _update_topmost_watch(self) -> None:
        window = self.keyboard_window
        try:
            enabled = bool(self._app.ui_vars.keyboard_always_on_top_var.get())
            opened = window is not None and bool(window.winfo_exists())
        except Exception:
            opened = False
            enabled = False
        if enabled and opened:
            if self._topmost_watch_job is None:
                try:
                    self._topmost_watch_job = self._app.after(
                        _TOPMOST_WATCH_MS, self._watch_topmost_tick
                    )
                except Exception:
                    self._topmost_watch_job = None
            return
        self._cancel_topmost_watch()
        self._topmost_released = False

    def _watch_topmost_tick(self) -> None:
        self._topmost_watch_job = None
        try:
            window = self.keyboard_window
            enabled = bool(self._app.ui_vars.keyboard_always_on_top_var.get())
            if not enabled or window is None or not window.winfo_exists():
                self._topmost_released = False
                return

            backend = get_backend().window
            get_foreground = getattr(self._app, "foreground_own_window", None)
            foreground = get_foreground() if callable(get_foreground) else None
            is_dialog = False
            if foreground is not None:
                main = backend.window_handle(self._app)
                keyboard = backend.window_handle(window)
                if main is not None and keyboard is not None:
                    is_dialog = foreground not in (main, keyboard)
            try:
                has_grab = self._app.grab_current() is not None
            except Exception:
                has_grab = False
            should_release = is_dialog or has_grab
            if should_release != self._topmost_released:
                was_released = self._topmost_released
                self._topmost_released = should_release
                self.apply_keyboard_topmost()
                if is_dialog and not was_released:
                    place_below = getattr(self._app, "place_window_below", None)
                    if callable(place_below):
                        place_below(window, foreground)
        except Exception:
            pass
        finally:
            self._update_topmost_watch()

    def refresh_keyboard_window(self):
        screen_grid = getattr(self._app, "screen_grid", None)
        if screen_grid is not None:
            screen_grid.sync()
        window = self.keyboard_window
        if window is None:
            return
        try:
            if not window.winfo_exists():
                self.keyboard_window = None
                return
            window.update_layout(self.get_current_keyboard_layout())
            window.update_from_config(
                self._app.data,
                custom_enabled=True,
                show_physical_key_labels=bool(self._app.data.get("keyboard_show_physical_key_labels", False)),
            )
        except Exception:
            pass

    def _refresh_lists_after_layout_change(self) -> None:
        trigger_panel = getattr(self._app, "trigger_panel", None)
        if trigger_panel is None:
            self.refresh_keyboard_window()
            return
        # キーボードUIも refresh_triggers の中で描き直される。
        trigger_panel.refresh_triggers()
        trigger_panel.refresh_actions()

    def get_current_keyboard_layout(self):
        return self._active_layout

    def current_key_symbols(self) -> Mapping[str, str] | None:
        try:
            return self._active_layout.key_symbol_map
        except Exception:
            _LOG.exception("Could not read active layout key symbols")
            return None

    def _layout_display_label(self, layout: KeyboardLayout) -> str:
        return self._keyboard_layout_id_to_display.get(layout.layout_id) or (
            (layout.display_name or "").strip() or layout.layout_id
        )

    def _refresh_active_layout(self) -> None:
        entry = self._keyboard_layout_entries.get(self.keyboard_layout_id)
        self._active_layout = (
            entry.layout if entry is not None else BUILTIN_LAYOUTS[DEFAULT_LAYOUT_ID]
        )
        try:
            get_backend().keyboard.set_layout_key_ids(
                frozenset(key.id for key in self._active_layout.keys)
            )
        except Exception:
            _LOG.exception("Could not notify keyboard backend of active layout")
        if hasattr(self._app, "set_flash_underlay"):
            reason = self._active_layout.key_symbols_invalid_reason
            self._app.set_flash_underlay(
                tr("keyboard.layout.key_symbols.ignored", name=self._layout_display_label(self._active_layout), reason=reason)
                if reason else ""
            )

    def get_fallback_keyboard_layout_id(self, *, exclude: str | None = None) -> str:
        excluded = (exclude or "").strip()
        if DEFAULT_LAYOUT_ID in self._keyboard_layout_entries and DEFAULT_LAYOUT_ID != excluded:
            return DEFAULT_LAYOUT_ID
        for layout_id in self._keyboard_layout_entries.keys():
            if layout_id != excluded:
                return layout_id
        return DEFAULT_LAYOUT_ID

    def reload_keyboard_layouts(self, *, refresh_window: bool = True):
        self._release_held_inputs_before_layout_change()
        self._keyboard_layout_entries = collect_keyboard_layouts(
            self._app.data.get("external_keyboard_layouts", []),
            base_dir=self._app.paths.config_root,
        )
        self.sync_keyboard_layout_controls(refresh_window=refresh_window)

    def _release_held_inputs_before_layout_change(self) -> None:
        held_inputs = getattr(self._app, "held_inputs", None)
        if held_inputs is None:
            return

        errors = held_inputs.release_all()
        hook = getattr(self._app, "hook", None)
        if errors and hook is not None:
            hook.show_action_error(
                "",
                {"type": "key_hold", "value": tr("action.key_hold.release_all")},
                RuntimeError("\n".join(str(error) for error in errors)),
            )

    def sync_keyboard_layout_controls(self, *, refresh_window: bool = True):
        self.rebuild_keyboard_layout_display_maps()
        display_values = list(self._keyboard_layout_display_to_id.keys())
        selected = str(self._app.data.get("keyboard_layout", self.keyboard_layout_id or DEFAULT_LAYOUT_ID)).strip()
        if selected not in self._keyboard_layout_entries:
            selected = self.get_fallback_keyboard_layout_id()

        if selected != self.keyboard_layout_id:
            self._release_held_inputs_before_layout_change()
        self.keyboard_layout_id = selected
        self._refresh_active_layout()
        self._app.data["keyboard_layout"] = selected
        self._app.ui_vars.keyboard_layout_var.set(self._keyboard_layout_id_to_display.get(selected, ""))

        state = "readonly" if display_values else "disabled"
        for combo in self._layout_combos:
            try:
                combo.configure(values=display_values, state=state)
                combo.set(self._keyboard_layout_id_to_display.get(selected, ""))
            except Exception:
                pass

        if refresh_window:
            self.refresh_keyboard_window()

    def persist_keyboard_show_physical_key_labels(self, value: bool) -> bool:
        if not self._app.startup_io.write_environment_settings({"keyboard_show_physical_key_labels": value}):
            saved = self._app.config_service.normalize_environment_settings(
                self._app._startup_settings, config_root=self._app.config_root,
            )
            self._app.ui_vars.keyboard_show_physical_key_labels_var.set(saved["keyboard_show_physical_key_labels"])
            return False
        self._app.ui_vars.keyboard_show_physical_key_labels_var.set(value)
        self.refresh_keyboard_window()
        return True

    def set_keyboard_layout_selection(
        self, layout_id: str, *, refresh: bool = True
    ):
        selected = str(layout_id or "").strip()
        if selected not in self._keyboard_layout_entries:
            selected = self.get_fallback_keyboard_layout_id()

        if selected != self.keyboard_layout_id:
            self._release_held_inputs_before_layout_change()
        self.keyboard_layout_id = selected
        self._refresh_active_layout()
        self._app.data["keyboard_layout"] = selected
        self._app.ui_vars.keyboard_layout_var.set(self._keyboard_layout_id_to_display.get(selected, ""))

        for combo in self._layout_combos:
            try:
                combo.set(self._keyboard_layout_id_to_display.get(selected, ""))
            except Exception:
                pass

        if refresh:
            self._refresh_lists_after_layout_change()
        return True

    def on_keyboard_layout_selected(self, _event=None):
        selected = self._keyboard_layout_display_to_id.get(str(self._app.ui_vars.keyboard_layout_var.get() or "").strip(), "")
        if not selected:
            selected = self.get_fallback_keyboard_layout_id()
        if not self._app.startup_io.write_environment_settings({"keyboard_layout": selected}):
            display = self._keyboard_layout_id_to_display.get(self.keyboard_layout_id, "")
            self._app.ui_vars.keyboard_layout_var.set(display)
            for combo in self._layout_combos:
                try:
                    combo.set(display)
                except Exception:
                    pass
            return False
        self.reload_keyboard_layouts(refresh_window=False)
        self._refresh_lists_after_layout_change()
        return True

    def add_external_keyboard_layout(self):
        path = filedialog.askopenfilename(
            title=tr("keyboard.layout.add_title"),
            initialdir=self.keyboard_layouts_dir if os.path.isdir(self.keyboard_layouts_dir) else self._app.base_dir,
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
        )
        if not path:
            return

        try:
            layout = load_layout_from_json(path, existing_layout_ids=set(self._keyboard_layout_entries.keys()))
            saved = self._app.config_service.normalize_environment_settings(
                self._app._startup_settings, config_root=self._app.config_root,
            )
            registrations = list(saved["external_keyboard_layouts"])
            stored_path = self._app.paths.to_config_relative_or_absolute(path)
            if any(str(item.get("path") or "").strip() == stored_path for item in registrations if isinstance(item, dict)):
                raise ValueError(tr("keyboard.layout.already_registered"))
            registrations.append({"path": stored_path})
        except Exception as e:
            messagebox.showerror(tr("keyboard.layout.add_failed_title"), str(e))
            return

        if not self._app.startup_io.write_environment_settings({"external_keyboard_layouts": registrations}):
            return
        self.reload_keyboard_layouts(refresh_window=False)
        self._refresh_lists_after_layout_change()
        if layout.key_symbols_invalid_reason:
            message = tr(
                "keyboard.layout.added_key_symbols_ignored",
                layout_id=layout.layout_id,
                name=self._layout_display_label(layout),
                reason=layout.key_symbols_invalid_reason,
            )
        else:
            message = tr("keyboard.layout.added", layout_id=layout.layout_id)
        self._app._set_flash_message(message)

    def delete_keyboard_layout(self):
        items = [
            (layout_id, entry.layout.display_name)
            for layout_id, entry in self._keyboard_layout_entries.items()
            if entry.source == "external" and entry.path
        ]
        if not items:
            messagebox.showinfo(tr("keyboard.layout.delete_title"), tr("keyboard.layout.no_external_layouts"))
            return

        dlg = LayoutDeleteDialog(self._app, title=tr("keyboard.layout.delete_dialog_title"), items=items)
        dlg.wait_window()
        target_id = getattr(dlg, "result", None)
        if not target_id:
            return

        entry = self._keyboard_layout_entries.get(target_id)
        if entry is None or entry.source != "external" or not entry.path:
            messagebox.showerror(tr("keyboard.layout.delete_title"), tr("keyboard.layout.delete_target_missing"))
            return

        if not messagebox.askyesno(tr("keyboard.layout.confirm_title"), tr("keyboard.layout.delete_confirm", layout_id=target_id)):
            return

        saved = self._app.config_service.normalize_environment_settings(
            self._app._startup_settings, config_root=self._app.config_root,
        )
        registrations = [
            item
            for item in saved["external_keyboard_layouts"]
            if str(item.get("path") or "").strip() != str(entry.path or "").strip()
        ]

        updates = {"external_keyboard_layouts": registrations}
        if target_id == self.keyboard_layout_id:
            updates["keyboard_layout"] = self.get_fallback_keyboard_layout_id(exclude=target_id)
        if not self._app.startup_io.write_environment_settings(updates):
            return
        self.reload_keyboard_layouts(refresh_window=False)
        self._refresh_lists_after_layout_change()
        self._app._set_flash_message(tr("keyboard.layout.deleted", layout_id=target_id))

    def rebuild_keyboard_layout_display_maps(self):
        self._keyboard_layout_display_to_id = {}
        self._keyboard_layout_id_to_display = {}
        display_counts: dict[str, int] = {}

        for entry in self._keyboard_layout_entries.values():
            display_name = (entry.layout.display_name or "").strip() or entry.layout.layout_id
            display_counts[display_name] = display_counts.get(display_name, 0) + 1

        for layout_id, entry in self._keyboard_layout_entries.items():
            display_name = (entry.layout.display_name or "").strip() or layout_id
            if display_counts.get(display_name, 0) > 1:
                display_name = f"{display_name} [{layout_id}]"
            self._keyboard_layout_display_to_id[display_name] = layout_id
            self._keyboard_layout_id_to_display[layout_id] = display_name

    def resolve_key_name_from_scan_code(self, scan_code: object) -> str:
        layout = self._active_layout
        return normalize_key_name(
            resolve_layout_key_id_from_scan_code(layout, scan_code)
        )

    def resolve_scan_code_from_key_name(self, key_name: str) -> int | None:
        layout = self._active_layout
        return resolve_layout_scan_code_from_key_name(layout, key_name)

    def should_debug_special_key_event(self, event: object, resolved_key: str) -> bool:
        if not bool(self._app.data.get("debug_jis_special_key_events", False)):
            return False
        if normalize_identifier(str(getattr(event, "event_type", "") or "")) != "down":
            return False

        try:
            scan_code = int(getattr(event, "scan_code", None))
        except Exception:
            return False

        layout = self._active_layout
        for key_spec in getattr(layout, "keys", ()) or ():
            try:
                if int(getattr(key_spec, "scan_code", None)) == scan_code:
                    return True
            except Exception:
                pass
            try:
                if any(
                    int(extra_scan_code) == scan_code
                    for extra_scan_code in getattr(key_spec, "extra_scan_codes", ())
                ):
                    return True
            except Exception:
                continue
        return False

    def debug_special_key_event(self, event: object, resolved_key: str) -> None:
        print(
            "[JIS special key debug] "
            f"event.name={getattr(event, 'name', '')!r} "
            f"event.scan_code={getattr(event, 'scan_code', None)!r} "
            f"resolved_key={resolved_key!r}"
        )
