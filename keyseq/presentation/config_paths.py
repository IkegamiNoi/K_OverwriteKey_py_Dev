from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime

from keyseq.application.config_service import ConfigService
from keyseq.infrastructure.os_backend import AppIdentity
from keyseq.presentation.bundled_paths import bundled_root


def resolve_config_root(identity: AppIdentity) -> Path:
    return identity.app_data_root(bundled_root()) / "config"


FOLDER_KIND_KEYMAP_SET = "keymap_set"
FOLDER_KIND_KEYMAP = "keymap"
FOLDER_KIND_TRIGGER_SET = "trigger_set"
FOLDER_KIND_SEQUENCE = "sequence"
FOLDER_KIND_PROFILE_PRESET = "profile_preset"
FOLDER_KIND_SHARED_PRESET = "shared_preset"
FOLDER_KIND_KEYLAYOUT = "keylayout"
FOLDER_KIND_EXPORT = "export"


@dataclass(frozen=True)
class SaveDestinationKind:
    app_folder: bool
    kinds: tuple[str, ...]
    startup_file: bool


def _same_path(service, left: str, right: str, config_root: str) -> bool:
    if service.canonical_path(left, config_root) == service.canonical_path(right, config_root):
        return True
    if service.canonical_path(os.path.realpath(left), config_root) == service.canonical_path(
        os.path.realpath(right), config_root
    ):
        return True
    try:
        return os.path.samefile(left, right)
    except OSError:
        return False


def needs_kind_confirmation(result: SaveDestinationKind, saving_kind: str) -> bool:
    if result.startup_file:
        return True
    if result.app_folder:
        return True
    if not result.kinds:
        return False
    return saving_kind not in result.kinds


class ConfigPaths:
    """設定ファイル群の配置規約とパス解決。App の実行時状態には依存しない。"""

    def __init__(self, *, base_dir: str, config_root: str, user_root: str, config_service) -> None:
        self.base_dir = base_dir
        self.config_root = config_root
        self.user_root = user_root
        self._config_service = config_service

    @classmethod
    def for_config_root(cls, config_root: str, config_service) -> ConfigPaths:
        return cls(
            base_dir=str(Path(config_root).parent),
            config_root=config_root,
            user_root=os.path.join(config_root, "user"),
            config_service=config_service,
        )

    def preferred_startup_path(self) -> str:
        return os.path.join(self.config_root, "config.json")

    def preferred_keymap_set_path(self) -> str:
        return os.path.join(self.config_root, "user", "keymap_sets", "default.json")

    def preferred_keymap_sets_dir(self) -> str:
        return os.path.dirname(self.preferred_keymap_set_path())

    def classify_save_destination(
        self, path: str, *, base_keymap_set_path: str = "", include_legacy_settings: bool = False
    ) -> SaveDestinationKind:
        if not path:
            return SaveDestinationKind(False, (), False)
        parent = os.path.dirname(os.path.abspath(path))
        folders = (
            (self.preferred_keymap_sets_dir(), FOLDER_KIND_KEYMAP_SET),
            (self.preferred_keymaps_dir(), FOLDER_KIND_KEYMAP),
            (self.preferred_trigger_sets_dir(), FOLDER_KIND_TRIGGER_SET),
            (self.preferred_sequences_dir(), FOLDER_KIND_SEQUENCE),
            (self.preferred_exports_dir(), FOLDER_KIND_EXPORT),
            (os.path.join(self.config_root, "user", "hotkey_presets"), FOLDER_KIND_PROFILE_PRESET),
            (os.path.join(self.config_root, "user", "hotkey_presets", "global"), FOLDER_KIND_SHARED_PRESET),
            (self.resolve_keylayout_dir(), FOLDER_KIND_KEYLAYOUT),
        )
        kinds = [kind for folder, kind in folders if _same_path(self._config_service, parent, folder, self.config_root)]
        if base_keymap_set_path:
            for kind in self._base_set_kinds(parent, base_keymap_set_path):
                if kind not in kinds:
                    kinds.append(kind)
        in_quarantine = self._is_within_quarantine(parent)
        app_folder = any(_same_path(self._config_service, parent, root, self.config_root) for root in (self.config_root, self.user_root))
        app_folder = app_folder or in_quarantine
        if include_legacy_settings:
            app_folder = app_folder or _same_path(self._config_service, parent, self.legacy_settings_dir(), self.config_root)
        startup_file = _same_path(self._config_service, path, self.resolve_startup_path(), self.config_root)
        return SaveDestinationKind(app_folder, tuple(kinds), startup_file)

    def _base_set_kinds(self, parent: str, base_keymap_set_path: str) -> list[str]:
        base = self.resolve_keymap_set_path(base_keymap_set_path)
        base_dir = os.path.dirname(os.path.abspath(base))
        return [
            kind
            for dirname, kind in (
                ("keymaps", FOLDER_KIND_KEYMAP),
                ("trigger_sets", FOLDER_KIND_TRIGGER_SET),
                ("sequences", FOLDER_KIND_SEQUENCE),
            )
            if _same_path(
                self._config_service,
                parent,
                os.path.join(base_dir, dirname),
                self.config_root,
            )
        ]

    def _is_within_quarantine(self, folder: str) -> bool:
        quarantine = self._config_service.quarantine_root(self.config_root)
        for start in (folder, os.path.realpath(folder)):
            cursor = start
            while True:
                if _same_path(self._config_service, cursor, quarantine, self.config_root):
                    return True
                ancestor = os.path.dirname(cursor)
                if ancestor == cursor:
                    break
                cursor = ancestor
        return False

    def preferred_keymaps_dir(self) -> str:
        return os.path.join(self.config_root, "user", "keymaps")

    def preferred_trigger_sets_dir(self) -> str:
        return os.path.join(self.config_root, "user", "trigger_sets")

    def preferred_sequences_dir(self) -> str:
        return os.path.join(self.config_root, "user", "sequences")

    def preferred_exports_dir(self) -> str:
        return os.path.join(self.config_root, ConfigService.EXPORTS_RELATIVE_DIR)

    def legacy_settings_dir(self) -> str:
        return os.path.join(self.base_dir, "settings")

    def resolve_startup_path(self) -> str:
        new_path = self.preferred_startup_path()
        old_path = os.path.join(self.legacy_settings_dir(), "startup.json")
        return new_path if os.path.exists(new_path) else old_path

    def resolve_keymap_set_path(self, path: str = "") -> str:
        if path:
            return path if os.path.isabs(path) else os.path.normpath(os.path.join(self.config_root, path))
        new_path = self.preferred_keymap_set_path()
        old_path = os.path.join(self.legacy_settings_dir(), "config.json")
        return new_path if os.path.exists(new_path) else old_path

    def resolve_keylayout_dir(self) -> str:
        new_path = os.path.join(self.user_root, "keylayout")
        old_path = os.path.join(self.base_dir, "keylayout")
        return new_path if os.path.exists(new_path) else old_path

    def is_within_legacy_settings(self, path: str) -> bool:
        if not path:
            return False
        return self._config_service.is_path_within(
            path,
            self.legacy_settings_dir(),
        )

    def normalize_keymap_set_save_path(self, path: str) -> str:
        if not path:
            return self.preferred_keymap_set_path()
        normalized = os.path.normpath(str(path).strip())
        if not os.path.isabs(normalized):
            parts = re.split(r"[\\/]+", normalized)
            if parts and parts[0] == "config":
                normalized = os.path.normpath(os.path.join(self.base_dir, normalized))
            else:
                normalized = os.path.normpath(os.path.join(self.config_root, normalized))
        if self.is_within_legacy_settings(normalized):
            return self.preferred_keymap_set_path()
        return normalized

    def suggest_keymap_set_dialog_path(self, current_keymap_set_path: str) -> str:
        current = str(current_keymap_set_path or "").strip()
        if current:
            return self.normalize_keymap_set_save_path(current)
        return self.preferred_keymap_set_path()

    def suggest_keymap_set_dialog_dir(self, current_keymap_set_path: str) -> str:
        current = str(current_keymap_set_path or "").strip()
        if current:
            current_dir = os.path.dirname(os.path.abspath(current))
            if os.path.isdir(current_dir):
                return current_dir

        preferred_dir = self.preferred_keymap_sets_dir()
        if os.path.isdir(preferred_dir):
            return preferred_dir
        return self.config_root

    def suggest_export_dialog_dir(self) -> str:
        exports_dir = self.preferred_exports_dir()
        if os.path.isdir(exports_dir):
            return exports_dir
        return self.user_root if os.path.isdir(self.user_root) else self.base_dir

    def suggest_export_filename(self, current_keymap_set_path: str, now: datetime) -> str:
        stem = (self.filename_stem(current_keymap_set_path) or "keymap_set")[:100]
        return f"{stem}_export_{now.strftime('%Y%m%d_%H%M')}.json"

    def to_config_relative_or_absolute(self, path: str) -> str:
        return self._config_service.to_config_relative_or_absolute(path, self.config_root)

    def is_within_config_root(self, path: str) -> bool:
        return self._config_service.is_path_within(path, self.config_root)

    def json_dialog_initial_dir(self, preferred_dir: str, source_path: str = "") -> str:
        if source_path:
            # source_path は config 相対で保持され得る（data_schema.md §5.7）。
            # cwd 基準で abspath すると別の場所を指すため、必ず config_root から解決する。
            directory = os.path.dirname(
                os.path.abspath(
                    self._config_service.resolve_config_path(source_path, self.config_root)
                )
            )
            if os.path.isdir(directory):
                return directory
        if os.path.isdir(preferred_dir):
            return preferred_dir
        return self.user_root if os.path.isdir(self.user_root) else self.base_dir

    def filename_stem(self, path: str) -> str:
        return os.path.splitext(os.path.basename(str(path or "")))[0]

    def suggest_json_path(self, directory: str, label: str, fallback: str) -> str:
        stem = self._config_service.slugify_file_stem(label) or fallback
        return os.path.join(directory, f"{stem}.json")

    def keymap_set_file_stem(self, current_keymap_set_path: str) -> str:
        stem = self.filename_stem(str(current_keymap_set_path or ""))
        return self._config_service.slugify_file_stem(stem) or "trigger_set"
