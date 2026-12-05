import os

from keyseq.presentation import config_paths
from keyseq.presentation.controllers.config_io import choice_dialog
from keyseq.shared.i18n import tr


SAVE_DESTINATION_SAVE = "save"
SAVE_DESTINATION_CANCEL = "cancel"
SAVE_DESTINATION_ABORT = "abort"


FOLDER_KIND_LABEL_KEYS: dict[str, str] = {
    config_paths.FOLDER_KIND_KEYMAP_SET: "config_io.destination_kind.kind.keymap_set",
    config_paths.FOLDER_KIND_KEYMAP: "config_io.destination_kind.kind.keymap",
    config_paths.FOLDER_KIND_TRIGGER_SET: "config_io.destination_kind.kind.trigger_set",
    config_paths.FOLDER_KIND_SEQUENCE: "config_io.destination_kind.kind.sequence",
    config_paths.FOLDER_KIND_PROFILE_PRESET: "config_io.destination_kind.kind.profile_preset",
    config_paths.FOLDER_KIND_SHARED_PRESET: "config_io.destination_kind.kind.shared_preset",
    config_paths.FOLDER_KIND_KEYLAYOUT: "config_io.destination_kind.kind.keylayout",
    config_paths.FOLDER_KIND_EXPORT: "config_io.destination_kind.kind.export",
}


def folder_kind_label(kind: str) -> str:
    return tr(FOLDER_KIND_LABEL_KEYS[kind])


def _message(path: str, result, saving_kind: str) -> str:
    folder = os.path.dirname(os.path.abspath(path))
    saving = folder_kind_label(saving_kind)
    if result.app_folder:
        message = tr("config_io.destination_kind.app_folder", folder=folder, saving=saving)
    elif result.kinds:
        kinds = tr("config_io.destination_kind.kind_separator").join(folder_kind_label(kind) for kind in result.kinds)
        message = tr("config_io.destination_kind.kind_folder", folder=folder, kinds=kinds, saving=saving)
    else:
        return tr("config_io.destination_kind.startup_only", path=path, saving=saving)
    if result.startup_file:
        message += "\n\n" + tr("config_io.destination_kind.startup_file")
    return message


def ask_save_destination(
    app, path: str, saving_kind: str, *, base_keymap_set_path: str = "", include_legacy_settings: bool = False
) -> str:
    result = app.paths.classify_save_destination(
        path, base_keymap_set_path=base_keymap_set_path, include_legacy_settings=include_legacy_settings
    )
    if not config_paths.needs_kind_confirmation(result, saving_kind):
        return SAVE_DESTINATION_SAVE
    return choice_dialog.ask_choice(
        app,
        title=tr("config_io.destination_kind.title"),
        message=_message(path, result, saving_kind),
        choices=[
            (SAVE_DESTINATION_SAVE, tr("config_io.destination_kind.save")),
            (SAVE_DESTINATION_CANCEL, tr("common.cancel")),
        ],
        default=SAVE_DESTINATION_CANCEL,
        cancel=SAVE_DESTINATION_CANCEL,
        abort=SAVE_DESTINATION_ABORT,
    )


def confirm_save_destination(
    app, path: str, saving_kind: str, *, base_keymap_set_path: str = "", include_legacy_settings: bool = False
) -> bool:
    return ask_save_destination(
        app, path, saving_kind,
        base_keymap_set_path=base_keymap_set_path, include_legacy_settings=include_legacy_settings,
    ) == SAVE_DESTINATION_SAVE
