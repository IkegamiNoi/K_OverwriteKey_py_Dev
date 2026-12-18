import tkinter as tk
from keyseq.presentation import window_menubar
from keyseq.presentation import modal
from keyseq.presentation.views import menu_item_state
from keyseq.shared.i18n import available_languages, tr
from keyseq.presentation.welcome.first_launch import open_welcome_again
from keyseq.presentation.tk_platform import accelerator_text, primary_modifier, is_aqua


def build_menu_bar(app):
    menubar = tk.Menu(app)

    file_menu = tk.Menu(menubar, tearoff=False)
    file_menu.add_command(label=tr("menu.file.new"), command=app.menu_commands.defer(app.keymap_set_io.new_config), accelerator=accelerator_text(app, "Ctrl+N"))
    file_menu.add_separator()
    file_menu.add_command(label=tr("menu.file.save"), command=app.menu_commands.defer(app.keymap_set_io.save_keymap_set), accelerator=accelerator_text(app, "Ctrl+S"))
    file_menu.add_command(label=tr("menu.file.save_as"), command=app.menu_commands.defer(app.keymap_set_io.save_as), accelerator=accelerator_text(app, "Ctrl+Shift+S"))
    file_menu.add_command(label=tr("menu.file.load_keymap_set"), command=app.menu_commands.defer(app.keymap_set_io.load_keymap_set_from), accelerator=accelerator_text(app, "Ctrl+O"))
    file_menu.add_command(label=tr("menu.file.load_history"), command=app.menu_commands.defer(app.keymap_set_history_io.open_history_dialog))
    file_menu.add_separator()
    file_menu.add_command(label="Import...", command=app.menu_commands.defer(app.keymap_set_io.import_config))
    file_menu.add_command(label="Export...", command=app.menu_commands.defer(app.keymap_set_io.export_config))
    file_menu.add_separator()
    file_menu.add_command(label=tr("menu.file.set_startup_keymap_set"), command=app.menu_commands.defer(app.keymap_set_io.set_startup_keymap_set))
    file_menu.add_command(label=tr("menu.file.restore_sample"), command=app.menu_commands.defer(app.keymap_set_io.restore_default))
    file_menu.add_separator()
    file_menu.add_command(label=tr("common.exit"), command=app.menu_commands.defer_quit(app.quit_flow.request_quit))
    menubar.add_cascade(label=tr("menu.file.title"), menu=file_menu)

    settings_menu = tk.Menu(menubar, tearoff=False)
    settings_menu.add_command(label=tr("menu.settings.preset_edit"), command=app.menu_commands.defer(app.open_preset_manager), accelerator=accelerator_text(app, "Ctrl+Alt+P"))
    settings_menu.add_command(label=tr("menu.settings.reference_cleanup"), command=app.menu_commands.defer(app.reference_cleanup_io.run_cleanup))
    settings_menu.add_command(label=tr("menu.settings.orphan_sweep"), command=app.menu_commands.defer(app.orphan_sweep_io.run_sweep))
    settings_menu.add_command(label=tr("menu.settings.quarantine_manage"), command=app.menu_commands.defer(app.quarantine_manage_io.manage_quarantine))
    settings_menu.add_command(label=tr("menu.settings.keyboard_ui"), command=app.menu_commands.defer(app.layout.open_keyboard_window))
    settings_menu.add_separator()
    settings_menu.add_command(label=tr("menu.settings.add_external_layout"), command=app.menu_commands.defer(app.layout.add_external_keyboard_layout))
    settings_menu.add_command(label=tr("menu.settings.delete_layout"), command=app.menu_commands.defer(app.layout.delete_keyboard_layout))
    settings_menu.add_separator()
    settings_menu.add_checkbutton(
        label=tr("menu.settings.show_physical_key_names"),
        variable=app.ui_vars.keyboard_show_physical_key_labels_var,
        command=lambda: _toggle_physical_labels(app),
    )
    settings_menu.add_separator()

    scroll_menu = tk.Menu(settings_menu, tearoff=False)
    scroll_menu.add_checkbutton(
        label=tr("menu.settings.scroll_direction.invert_vertical"),
        variable=app.ui_vars.scroll_invert_vertical_var,
        command=app.menu_commands.defer(app.set_scroll_invert),
    )
    scroll_menu.add_checkbutton(
        label=tr("menu.settings.scroll_direction.invert_horizontal"),
        variable=app.ui_vars.scroll_invert_horizontal_var,
        command=app.menu_commands.defer(app.set_scroll_invert),
    )
    settings_menu.add_cascade(label=tr("menu.settings.scroll_direction"), menu=scroll_menu)

    font_menu = tk.Menu(settings_menu, tearoff=False)
    for delta in (-3, -2, -1, 0, 1, 2, 3):
        label = tr("menu.settings.font_size.standard") if delta == 0 else f"{delta:+d}"
        font_menu.add_radiobutton(
            label=label,
            value=delta,
            variable=app.ui_vars.ui_font_delta_var,
            command=lambda d=delta: app.set_ui_font_delta(d),
        )
    settings_menu.add_cascade(label=tr("menu.settings.font_size"), menu=font_menu)

    language_menu = tk.Menu(settings_menu, tearoff=False)
    for code, name in available_languages():
        language_menu.add_radiobutton(
            label=name,
            value=code,
            variable=app.ui_vars.ui_language_var,
            command=app.menu_commands.defer(lambda c=code: app.set_ui_language(c)),
        )
    settings_menu.add_cascade(label=tr("menu.settings.language"), menu=language_menu)

    menubar.add_cascade(label=tr("menu.settings.title"), menu=settings_menu)

    help_menu = tk.Menu(menubar, tearoff=False)
    help_menu.add_command(label=tr("menu.help.guide"), command=_help_command(app, "guide"))
    help_menu.add_command(label=tr("menu.help.faq"), command=_help_command(app, "faq"))
    help_menu.add_command(
        label=tr("menu.help.show_welcome"), command=app.menu_commands.defer(lambda: open_welcome_again(app)),
    )
    help_menu.add_separator()
    help_menu.add_command(
        label=tr("menu.help.version"),
        command=app.menu_commands.defer(lambda: _open_version_dialog(app)),
    )
    license_menu = tk.Menu(help_menu, tearoff=False)
    license_menu.add_command(label=tr("menu.help.license_app"), command=app.menu_commands.defer(lambda: app.license.open()))
    license_menu.add_command(label=tr("menu.help.license_third_party"), command=app.menu_commands.defer(lambda: app.third_party_license.open()))
    help_menu.add_cascade(label=tr("menu.help.license"), menu=license_menu)
    menubar.add_cascade(label=tr("menu.help.title"), menu=help_menu)

    app.config(menu=menubar)
    app.menubar = menubar
    app.menu_exempt_items = {
        "quit": ((file_menu, tr("common.exit")),),
        "help": ((help_menu, tr("menu.help.guide")), (help_menu, tr("menu.help.faq"))),
    }
    window_menubar.register(menubar)
    menu_item_state.apply_menu_item_state(app)


def _help_command(app, tab: str):
    deferred = app.menu_commands.defer(lambda: app.help.open(tab))

    def command():
        if is_aqua(app) and modal.is_modal_active():
            app.after(0, lambda: menu_item_state.open_help_during_modal(app, tab))
        else:
            deferred()

    return command


def _open_version_dialog(app: tk.Misc) -> None:
    from keyseq.presentation.help.version_dialog import open_version_dialog

    open_version_dialog(app)


def _toggle_physical_labels(app):
    value = bool(app.ui_vars.keyboard_show_physical_key_labels_var.get())
    app.menu_commands.defer(lambda: app.layout.persist_keyboard_show_physical_key_labels(value))()


def bind_menu_shortcuts(app):
    modifier = primary_modifier(app)
    app.bind(f"<{modifier}-n>", app._on_shortcut_new, add="+")
    app.bind(f"<{modifier}-N>", app._on_shortcut_new, add="+")
    app.bind(f"<{modifier}-s>", app._on_shortcut_save, add="+")
    app.bind(f"<{modifier}-S>", app._on_shortcut_save, add="+")
    app.bind(f"<{modifier}-o>", app._on_shortcut_load, add="+")
    app.bind(f"<{modifier}-O>", app._on_shortcut_load, add="+")
    app.bind(f"<{modifier}-Shift-s>", app._on_shortcut_save_as, add="+")
    app.bind(f"<{modifier}-Shift-S>", app._on_shortcut_save_as, add="+")
    if is_aqua(app):
        app.bind("<Command-Option-KeyPress>", lambda event: _on_aqua_preset_shortcut(app, event), add="+")
    else:
        app.bind(f"<{modifier}-Alt-p>", app._on_shortcut_open_preset_manager, add="+")
        app.bind(f"<{modifier}-Alt-P>", app._on_shortcut_open_preset_manager, add="+")


def is_aqua_preset_keycode(keycode: int) -> bool:
    return ((keycode >> 24) & 0xFF) == 35


def _on_aqua_preset_shortcut(app, event):
    if is_aqua_preset_keycode(event.keycode):
        return app._on_shortcut_open_preset_manager(event)
