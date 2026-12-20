"""Read startup language and report a running instance without changing settings."""

import logging
from pathlib import Path
from keyseq.presentation import message_box as messagebox

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.json_repository import JsonRepository
from keyseq.presentation.config_paths import ConfigPaths
from keyseq.presentation.startup_settings import load_startup_language
from keyseq.shared.i18n import set_language, tr


def show_already_running(config_root: Path) -> None:
    service = ConfigService(JsonRepository())
    paths = ConfigPaths.for_config_root(str(config_root), service)
    _startup, language = load_startup_language(
        service, paths.resolve_startup_path(),
        on_read_error=lambda exc: logging.getLogger(__name__).info(
            "Could not read startup settings: %s", exc, exc_info=exc,
        ),
    )
    set_language(language)
    messagebox.showinfo(tr("app.already_running.title"), tr("app.already_running.body"))
