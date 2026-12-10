from __future__ import annotations

import logging
import os
import shutil
from collections.abc import Iterable
from typing import Any

from keyseq.shared.i18n import tr

from keyseq.domain.config import (
    build_base_config,
    build_sample_config,
    DEFAULT_RUN_TO_END_DELAY_MS,
    HOOK_KEY_FIELDS,
    copy_keymap_optional_keys,
    coerce_key_name,
    coerce_label,
    coerce_nonnegative_int,
    ensure_config_compatibility,
    normalize_identifier,
    normalize_actions,
    normalize_key_name,
    safe_deepcopy,
)
from keyseq.domain.default_profile import DefaultProfile, WINDOWS_DEFAULT_PROFILE
from keyseq.domain.keymap_triggers import (
    INTERNAL_TRIGGER_SET_DIRTY,
    INTERNAL_TRIGGER_SET_IMPORTED,
    INTERNAL_TRIGGER_SET_PARENT_REFS,
    INTERNAL_TRIGGER_SET_SOURCE_PATH,
    ensure_active_triggers,
    migrate_single_json_triggers,
)
from keyseq.infrastructure.json_repository import JsonRepository
from . import child_file_io, child_save_location, hotkey_presets_files, import_adaptation, keymap_save_plan, keymap_set_history, orphan_scan, parent_refs_cleanup, quarantine, quarantine_manage, reference_scan, sample_install, save_path_resolution, save_plan_execution, split_loading, split_payloads
from . import environment_settings, vacated_paths

from keyseq.application.save_plan import RelocationPlan, SavePlan


class ConfigService:
    KEYMAP_SET_RELATIVE_PATH = os.path.join("user", "keymap_sets", "default.json")
    KEYMAP_SET_HISTORY_RELATIVE_PATH = "keymap_set_history.json"
    TRIGGER_SETS_RELATIVE_DIR = os.path.join("user", "trigger_sets")
    HOTKEY_PRESETS_RELATIVE_PATH = os.path.join(
        "user", "hotkey_presets", "global", "default.json"
    )
    KEYMAPS_RELATIVE_DIR = os.path.join("user", "keymaps")
    SEQUENCES_RELATIVE_DIR = os.path.join("user", "sequences")
    EXPORTS_RELATIVE_DIR = os.path.join("user", "exports")
    LEGACY_CONFIG_RELATIVE_PATH = os.path.join("user", "config.json")
    INTERNAL_KEYMAP_SOURCE_PATH = "_keymap_source_path"
    INTERNAL_KEYMAP_IMPORTED = "_keymap_imported"
    INTERNAL_KEYMAP_DIRTY = "_keymap_dirty"
    INTERNAL_SEQUENCE_SOURCE_PATH = "_sequence_source_path"
    INTERNAL_SEQUENCE_IMPORTED = "_sequence_imported"
    INTERNAL_SEQUENCE_DIRTY = "_sequence_dirty"
    INTERNAL_TRIGGER_SET_SOURCE_PATH = INTERNAL_TRIGGER_SET_SOURCE_PATH
    PARENT_REFS_KEY = "_parent_refs"
    INTERNAL_KEYMAP_PARENT_REFS = "_keymap_parent_refs"
    INTERNAL_SEQUENCE_PARENT_REFS = "_sequence_parent_refs"
    INTERNAL_TRIGGER_SET_PARENT_REFS = INTERNAL_TRIGGER_SET_PARENT_REFS
    INTERNAL_LEGACY_TRIGGER_SET = "_legacy_trigger_set"
    INTERNAL_VACATED_PATHS = "_vacated_paths"

    def __init__(
        self, repository: JsonRepository, *,
        default_profile: DefaultProfile = WINDOWS_DEFAULT_PROFILE,
    ):
        self.repository = repository
        self.default_profile = default_profile

    def new_default_data(self) -> dict[str, Any]:
        return build_sample_config(self.default_profile)

    def new_base_data(self) -> dict[str, Any]:
        return build_base_config(self.default_profile)

    def install_sample(
        self, *, config_root: str,
    ) -> sample_install.SampleInstallResult:
        return sample_install.install_sample(
            self, config_root=config_root,
        )

    def normalize_environment_settings(
        self, startup_settings: Any, *, config_root: str,
    ) -> dict[str, Any]:
        return environment_settings.normalize_environment_settings(
            self, startup_settings, config_root=config_root,
        )

    def apply_environment_settings(
        self, runtime: dict[str, Any], startup_settings: Any, *, config_root: str,
    ) -> dict[str, Any]:
        return environment_settings.apply_environment_settings(
            self, runtime, startup_settings, config_root=config_root,
        )

    def check_sample_complete(self, *, config_root: str) -> bool:
        return sample_install.check_sample_complete(self, config_root=config_root)

    def sample_keymap_set_path(self, config_root: str) -> str:
        return sample_install.sample_keymap_set_path(config_root)

    def new_empty_data(self) -> dict[str, Any]:
        data = self.new_base_data()
        data["triggers"] = []
        data["keymaps"] = []
        data["active_keymap_id"] = ""
        data["keymap_switch_keys"] = {}
        ensure_active_triggers(data)
        return ensure_config_compatibility(data, profile=self.default_profile)

    def normalize_runtime_data(self, data: Any) -> dict[str, Any]:
        return ensure_config_compatibility(data, profile=self.default_profile)

    def record_vacated_path_change(
        self, runtime: dict, *, path: str, new_path: str, kind: str,
        parent_paths: Iterable[str], config_root: str,
    ) -> None:
        vacated_paths.record_path_change(
            self, runtime, path=path, new_path=new_path, kind=kind,
            parent_paths=parent_paths, config_root=config_root,
        )

    def record_vacated_rows_leaving(
        self, runtime: dict, before: Iterable[dict], after: Iterable[dict], *,
        trigger_set_source: str, config_root: str,
    ) -> None:
        vacated_paths.record_rows_leaving(
            self, runtime, before, after,
            trigger_set_source=trigger_set_source, config_root=config_root,
        )

    def record_vacated_keymap_removal(
        self, runtime: dict, keymap: dict, *, keymap_set_path: str, config_root: str,
    ) -> None:
        vacated_paths.record_keymap_removal(
            self, runtime, keymap, keymap_set_path=keymap_set_path, config_root=config_root,
        )

    def record_vacated_trigger_set_replacement(
        self, runtime: dict, *, previous_path: str, new_path: str,
        keymap_set_path: str, config_root: str,
    ) -> None:
        vacated_paths.record_trigger_set_replacement(
            self, runtime, previous_path=previous_path, new_path=new_path,
            keymap_set_path=keymap_set_path, config_root=config_root,
        )

    def merge_vacated_paths(self, source: Any, target: dict, *, replace: bool = False) -> None:
        if source is target:
            return
        if replace:
            target.pop(self.INTERNAL_VACATED_PATHS, None)
        vacated_paths.merge_entries(self, source, target)


    def load(self, path: str) -> dict[str, Any]:
        loaded = self.repository.load_json(path)
        normalized = ensure_config_compatibility(loaded, profile=self.default_profile)
        migrate_single_json_triggers(normalized)
        return normalized

    def load_legacy_runtime_data(self, path: str) -> dict[str, Any]:
        return self.load(path)


    def load_runtime_data_from_keymap_set_path(
        self,
        keymap_set_path: str,
        *,
        config_root: str | None = None,
    ) -> dict[str, Any]:
        resolved_keymap_set_path = os.path.abspath(keymap_set_path)
        resolved_config_root = os.path.abspath(config_root) if config_root else self._infer_config_root_from_keymap_set_path(resolved_keymap_set_path)
        if not os.path.exists(resolved_keymap_set_path):
            raise FileNotFoundError(resolved_keymap_set_path)
        return split_loading.load_split_config(
            self,
            config_root=resolved_config_root,
            keymap_set_path=resolved_keymap_set_path,
        )


    def load_startup(self, startup_path: str) -> dict[str, Any]:
        if not os.path.exists(startup_path):
            return {}
        return self.repository.load_json(startup_path)

    def save_startup(self, path: str, data: Any) -> None:
        self.repository.save_json(path, data)


    def resolve_startup_relative_path(self, path: str, base_dir: str) -> str:
        try:
            rel = os.path.relpath(path, base_dir)
            if rel.startswith(".."):
                return path
            return rel
        except Exception:
            return path


    def export_runtime_data(self, path: str, data: Any, *, source_os: str = "") -> dict[str, Any]:
        normalized = ensure_config_compatibility(data, profile=self.default_profile)
        payload = self._sanitize_runtime_for_storage(normalized)
        import_adaptation.apply_export_source_os(payload, source_os)
        self.repository.save_json(path, payload)
        return normalized

    def load_import_candidate(self, path: str, current_os: str) -> import_adaptation.ImportCandidate:
        return import_adaptation.load_import_candidate(self, path, current_os)

    def adapt_import_data(
        self, data: dict[str, Any], decision: import_adaptation.AdaptationDecision, current_os: str,
    ) -> tuple[dict, import_adaptation.AdaptationReport]:
        return import_adaptation.adapt_import_data(data, decision, current_os)

    def load_keymap_file(
        self,
        path: str,
        *,
        used_keymap_ids: set[str] | None = None,
        imported: bool = True,
        config_root: str = "",
        trigger_set_cache: dict[
            str, tuple[list[dict[str, Any]], list[str] | None, str, bool | None, bool | None]
        ] | None = None,
    ) -> dict[str, Any]:
        raw_keymap = self.repository.load_json(path)
        if not isinstance(raw_keymap, dict):
            raise ValueError(tr("application.config_service.keymap_invalid"))
        normalized = self._normalize_loaded_keymap(
            path, raw_keymap, used_keymap_ids=used_keymap_ids,
            imported=imported, config_root=config_root,
        )
        trigger_set_path = coerce_label(raw_keymap.get("trigger_set_path"))
        if trigger_set_path:
            split_loading.attach_trigger_set(
                self,
                normalized,
                trigger_set_path,
                config_root=config_root,
                trigger_sets=trigger_set_cache if trigger_set_cache is not None else {},
            )
        return normalized

    def _normalize_loaded_keymap(
        self,
        path: str,
        raw_keymap: dict[str, Any],
        *,
        used_keymap_ids: set[str] | None,
        imported: bool,
        config_root: str,
    ) -> dict[str, Any]:
        used_ids = used_keymap_ids if used_keymap_ids is not None else set()
        keymap_id = self._generate_keymap_id(path, raw_keymap, used_ids)
        mappings = raw_keymap.get("mappings")
        if not isinstance(mappings, dict):
            mappings = {}
        keymap = {
            "id": keymap_id,
            "label": coerce_label(raw_keymap.get("label")),
            "mappings": safe_deepcopy(mappings),
            self.INTERNAL_KEYMAP_SOURCE_PATH: (
                self.to_config_relative_or_absolute(path, config_root)
                if config_root
                else path
            ),
            self.INTERNAL_KEYMAP_IMPORTED: bool(imported),
            self.INTERNAL_KEYMAP_DIRTY: False,
        }
        copy_keymap_optional_keys(raw_keymap, keymap)
        parent_refs = self._normalize_parent_refs(raw_keymap.get(self.PARENT_REFS_KEY))
        normalized = ensure_config_compatibility(
            {"keymaps": [keymap]}, profile=self.default_profile,
        ).get("keymaps", [keymap])[0]
        if parent_refs is not None:
            normalized[self.INTERNAL_KEYMAP_PARENT_REFS] = parent_refs
        return normalized

    def save_keymap_file(
        self,
        path: str,
        keymap: dict[str, Any],
        *,
        parent_ref: str = "",
        config_root: str = "",
        runtime_data: dict[str, Any] | None = None,
        save_plan: SavePlan | None = None,
        reservation_runtime: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if runtime_data is not None and save_plan is not None:
            return keymap_save_plan.save_keymap_with_plan(self,
                path,
                keymap,
                runtime_data=runtime_data,
                parent_ref=parent_ref,
                config_root=config_root,
                save_plan=save_plan,
                reservation_runtime=reservation_runtime,
            )
        return self._save_keymap_payload(path, keymap, parent_ref=parent_ref, config_root=config_root)

    def _save_keymap_payload(
        self,
        path: str,
        keymap: dict[str, Any],
        *,
        parent_ref: str,
        config_root: str,
    ) -> dict[str, Any]:
        resolved_path = self._resolve_config_relative_path(path, config_root)
        item = self._keymap_item_for_save(keymap)
        payload = split_payloads.build_keymap_file_payload(self,
            item,
            parent_ref=parent_ref,
            config_root=config_root,
            target_path=resolved_path,
        )
        self.repository.save_json(resolved_path, payload)
        return self._saved_keymap_result(item, path, resolved_path, config_root, payload)

    def _keymap_item_for_save(self, keymap: dict[str, Any]) -> dict[str, Any]:
        normalized = ensure_config_compatibility(
            {"keymaps": [keymap]}, profile=self.default_profile,
        ).get("keymaps", [])
        if not normalized:
            raise ValueError(tr("application.config_service.keymap_missing"))
        item = normalized[0]
        parent_refs = self._normalize_parent_refs(keymap.get(self.INTERNAL_KEYMAP_PARENT_REFS))
        if parent_refs is not None:
            item[self.INTERNAL_KEYMAP_PARENT_REFS] = parent_refs
        return item

    def _saved_keymap_result(
        self,
        item: dict[str, Any],
        path: str,
        resolved_path: str,
        config_root: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        saved = safe_deepcopy(item)
        if self.PARENT_REFS_KEY in payload:
            saved[self.INTERNAL_KEYMAP_PARENT_REFS] = safe_deepcopy(payload[self.PARENT_REFS_KEY])
        saved[self.INTERNAL_KEYMAP_SOURCE_PATH] = (
            self.to_config_relative_or_absolute(resolved_path, config_root)
            if config_root
            else path
        )
        saved[self.INTERNAL_KEYMAP_IMPORTED] = False
        saved[self.INTERNAL_KEYMAP_DIRTY] = False
        return saved

    def load_sequence_file(
        self,
        path: str,
        *,
        imported: bool = True,
        config_root: str = "",
    ) -> dict[str, Any]:
        return child_file_io.load_sequence_file(self, path, imported=imported, config_root=config_root)

    def save_sequence_file(
        self,
        path: str,
        trigger: dict[str, Any],
        *,
        parent_ref: str = "",
        config_root: str = "",
        runtime_data: dict[str, Any] | None = None,
        keymap_set_path: str = "",
    ) -> dict[str, Any]:
        return child_file_io.save_sequence_file(
            self, path, trigger, parent_ref=parent_ref, config_root=config_root,
            runtime_data=runtime_data, keymap_set_path=keymap_set_path,
        )

    def load_trigger_set_file(
        self,
        path: str,
        *,
        config_root: str,
        imported: bool = True,
    ) -> list[dict[str, Any]]:
        return child_file_io.load_trigger_set_file(self, path, config_root=config_root, imported=imported)

    def save_trigger_set_file(
        self,
        path: str,
        data: dict[str, Any],
        *,
        config_root: str,
        parent_ref: str = "",
        parent_refs: list[str] | None = None,
        save_plan: SavePlan | None = None,
        keymap_set_path: str = "",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        return child_file_io.save_trigger_set_file(self, path, data, config_root=config_root, parent_ref=parent_ref, parent_refs=parent_refs, save_plan=save_plan, keymap_set_path=keymap_set_path)

    def save_runtime_data(
        self,
        keymap_set_path: str,
        data: Any,
        *,
        config_root: str,
        startup_data: Any = None,
        startup_entry_loaded: bool = False,
        keep_legacy_copy: bool = False,
        legacy_path: str = "",
        split_base_dir: str = "",
        migration_source_keymap_set_path: str = "",
        post_save_warnings: list[str] | None = None,
        save_plan: SavePlan | None = None,
        write_startup_entry: bool = True,
        relocate_existing: bool = False,
        child_save_location: str = "",
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        return save_plan_execution.save_runtime_data(
            self, keymap_set_path, data, config_root=config_root, startup_data=startup_data,
            startup_entry_loaded=startup_entry_loaded,
            keep_legacy_copy=keep_legacy_copy, legacy_path=legacy_path,
            split_base_dir=split_base_dir,
            migration_source_keymap_set_path=migration_source_keymap_set_path,
            post_save_warnings=post_save_warnings, save_plan=save_plan,
            write_startup_entry=write_startup_entry,
            relocate_existing=relocate_existing,
            child_save_location=child_save_location,
        )

    def read_child_save_location(self, keymap_set_path: str) -> str:
        return child_save_location.read_child_save_location(self, keymap_set_path)

    def preview_child_payloads(self, keymap_set_path: str, data: Any, *,
        config_root: str, split_base_dir: str, save_plan: SavePlan,
        relocate_existing: bool = False,
        migration_source_keymap_set_path: str = "",
    ) -> list[tuple[str, Any]]:
        preset_path = save_path_resolution.default_individual_hotkey_presets_path(
            self, keymap_set_path, config_root=config_root,
        ) if data.get("hotkey_presets_individual") is True else ""
        return save_plan_execution.preview_child_payloads(
            self, keymap_set_path, data, config_root=config_root,
            split_base_dir=split_base_dir, save_plan=save_plan,
            relocate_existing=relocate_existing, write_startup_entry=True,
            migration_source_keymap_set_path=migration_source_keymap_set_path,
            additional_destination_paths=(preset_path,) if preset_path and not os.path.exists(preset_path) else (),
        )

    def resolve_relocation(self, data: Any, *, config_root: str,
        keymap_set_path: str, split_base_dir: str,
    ) -> RelocationPlan:
        return save_plan_execution.resolve_relocation(
            self, data, config_root=config_root, keymap_set_path=keymap_set_path,
            split_base_dir=split_base_dir,
        )

    def resolve_child_save_targets(
        self,
        data: Any,
        *,
        config_root: str,
        keymap_set_path: str,
        split_base_dir: str = "",
        save_plan: SavePlan | None = None,
        relocate_existing: bool = False,
        reservation_runtime: dict[str, Any] | None = None,
    ) -> dict[tuple[str, str], str]:
        """ACTION_SAVE 時の子ファイル保存先を、書き込まずに解決する。"""
        return save_plan_execution.resolve_child_save_targets(
            self, data, config_root=config_root, keymap_set_path=keymap_set_path,
            split_base_dir=split_base_dir, save_plan=save_plan,
            relocate_existing=relocate_existing,
            reservation_runtime=reservation_runtime,
        )

    def find_dependency_blocked_sequences(
        self,
        data: Any,
        *,
        config_root: str,
        keymap_set_path: str,
        split_base_dir: str = "",
        save_plan: SavePlan,
        relocate_existing: bool = False,
    ) -> list[str]:
        """trigger_set を保存しない計画で、保存先が変わる sequence を返す。"""
        return save_plan_execution.find_dependency_blocked_sequences(
            self, data, config_root=config_root, keymap_set_path=keymap_set_path,
            split_base_dir=split_base_dir, save_plan=save_plan,
            relocate_existing=relocate_existing,
        )

    def find_dependency_blocked_parents(self, data: Any, *, config_root: str,
        keymap_set_path: str, split_base_dir: str = "", save_plan: SavePlan,
        relocate_existing: bool = False,
        reservation_runtime: dict[str, Any] | None = None,
    ) -> dict[tuple[str, str], list[str]]:
        return save_plan_execution.find_dependency_blocked_parents(
            self, data, config_root=config_root, keymap_set_path=keymap_set_path,
            split_base_dir=split_base_dir, save_plan=save_plan,
            relocate_existing=relocate_existing,
            reservation_runtime=reservation_runtime,
        )

    def read_parent_refs(self, path: str) -> list[str] | None:
        """子JSONの参照元を読み、読めない場合や未知の場合は None を返す。"""
        payload = self._load_optional_json(path)
        if not isinstance(payload, dict):
            return None
        return self._normalize_parent_refs(payload.get(self.PARENT_REFS_KEY))

    def inspect_parent_refs(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
        keymap_set_path: str,
    ) -> list[Any]:
        return parent_refs_cleanup.inspect_parent_refs(
            self,
            runtime,
            config_root=config_root,
            keymap_set_path=keymap_set_path,
        )

    def prune_parent_refs(
        self,
        inspections: list[Any],
        *,
        runtime: dict[str, Any],
        config_root: str,
        keymap_set_path: str,
    ) -> Any:
        return parent_refs_cleanup.prune_parent_refs(
            self,
            inspections,
            runtime=runtime,
            config_root=config_root,
            keymap_set_path=keymap_set_path,
        )

    def collect_reference_paths(self, keymap_set_paths: list[str], *, config_root: str) -> Any:
        return reference_scan.collect_reference_paths(self, keymap_set_paths, config_root=config_root)

    def scan_orphans(
        self,
        *,
        config_root: str,
        scan_dirs: list[str],
        startup_keymap_set_path: str,
        current_keymap_set_path: str,
        protected_paths: list[str],
    ) -> Any:
        return orphan_scan.scan_orphans(
            self,
            config_root=config_root,
            scan_dirs=scan_dirs,
            startup_keymap_set_path=startup_keymap_set_path,
            current_keymap_set_path=current_keymap_set_path,
            protected_paths=protected_paths,
        )

    def collect_protected_paths(self, runtime: Any, *, keymap_set_path: str) -> Any:
        return orphan_scan.collect_protected_paths(self, runtime, keymap_set_path=keymap_set_path)

    def normalize_scan_dirs(self, values: Any, *, config_root: str) -> Any:
        return orphan_scan.normalize_scan_dirs(self, values, config_root=config_root)

    def quarantine_orphans(
        self,
        presented_paths: list[str],
        *,
        config_root: str,
        scan_dirs: list[str],
        startup_keymap_set_path: str,
        current_keymap_set_path: str,
        protected_paths: list[str],
    ) -> Any:
        return quarantine.quarantine_orphans(
            self,
            presented_paths,
            config_root=config_root,
            scan_dirs=scan_dirs,
            startup_keymap_set_path=startup_keymap_set_path,
            current_keymap_set_path=current_keymap_set_path,
            protected_paths=protected_paths,
        )

    def quarantine_root(self, config_root: str) -> str:
        return quarantine.quarantine_root(config_root)

    def list_quarantine_units(self, *, config_root: str) -> Any:
        return quarantine_manage.list_quarantine_units(self, config_root=config_root)

    def restore_quarantine_unit(self, unit_id: str, *, config_root: str) -> Any:
        return quarantine_manage.restore_quarantine_unit(self, unit_id, config_root=config_root)

    def collect_unit_paths(self, unit_id: str, *, config_root: str) -> tuple[str, ...]:
        return quarantine_manage.collect_unit_paths(self, unit_id, config_root=config_root)

    def delete_quarantine_unit(
        self, unit_id: str, *, config_root: str, allow_invalid_manifest: bool = False,
    ) -> Any:
        return quarantine_manage.delete_quarantine_unit(self, unit_id, config_root=config_root, allow_invalid_manifest=allow_invalid_manifest)

    def _normalize_sequence_payload(self, sequence: dict[str, Any]) -> dict[str, Any]:
        return {
            "label": coerce_label(sequence.get("label")),
            "run_to_end": bool(sequence.get("run_to_end", False)),
            "select_before_run": bool(sequence.get("select_before_run", False)),
            "run_to_end_delay_ms": self._coerce_nonnegative_int(
                sequence.get("run_to_end_delay_ms", DEFAULT_RUN_TO_END_DELAY_MS),
                DEFAULT_RUN_TO_END_DELAY_MS,
            ),
            "actions": normalize_actions(sequence.get("actions")),
        }

    def _sanitize_runtime_for_storage(self, data: dict[str, Any]) -> dict[str, Any]:
        sanitized = safe_deepcopy(data)
        for key in environment_settings.ENVIRONMENT_SETTING_KEYS:
            sanitized.pop(key, None)
        sanitized.pop(self.INTERNAL_LEGACY_TRIGGER_SET, None)
        sanitized.pop(self.INTERNAL_VACATED_PATHS, None)
        sanitized["triggers"] = []

        raw_keymaps = sanitized.get("keymaps")
        if isinstance(raw_keymaps, list):
            cleaned_keymaps: list[dict[str, Any]] = []
            for keymap in raw_keymaps:
                if not isinstance(keymap, dict):
                    continue
                cleaned = safe_deepcopy(keymap)
                cleaned.pop(self.INTERNAL_KEYMAP_SOURCE_PATH, None)
                cleaned.pop(self.INTERNAL_KEYMAP_IMPORTED, None)
                cleaned.pop(self.INTERNAL_KEYMAP_DIRTY, None)
                cleaned.pop(self.INTERNAL_KEYMAP_PARENT_REFS, None)
                for key in (
                    self.INTERNAL_TRIGGER_SET_SOURCE_PATH,
                    self.INTERNAL_TRIGGER_SET_PARENT_REFS,
                    INTERNAL_TRIGGER_SET_DIRTY, INTERNAL_TRIGGER_SET_IMPORTED,
                ):
                    cleaned.pop(key, None)
                for trigger in cleaned.get("triggers", []):
                    for key in (
                        self.INTERNAL_SEQUENCE_SOURCE_PATH,
                        self.INTERNAL_SEQUENCE_IMPORTED,
                        self.INTERNAL_SEQUENCE_DIRTY,
                        self.INTERNAL_SEQUENCE_PARENT_REFS,
                    ):
                        trigger.pop(key, None)
                cleaned_keymaps.append(cleaned)
            sanitized["keymaps"] = cleaned_keymaps
        return sanitized

    def _generate_keymap_id(
        self,
        stored_path: str,
        raw_keymap: dict[str, Any],
        used_keymap_ids: set[str],
    ) -> str:
        preferred = normalize_identifier(raw_keymap.get("id")) if isinstance(raw_keymap.get("id"), str) else ""
        if not preferred:
            preferred = normalize_identifier(os.path.splitext(os.path.basename(stored_path))[0])
        if not preferred:
            preferred = "keymap"

        candidate = preferred
        suffix = 2
        while candidate in used_keymap_ids:
            candidate = f"{preferred}_{suffix}"
            suffix += 1
        return candidate

    def ensure_split_config_dirs(self, config_root: str) -> None:
        os.makedirs(config_root, exist_ok=True)
        os.makedirs(os.path.join(config_root, "user"), exist_ok=True)
        os.makedirs(os.path.join(config_root, "user", "keymap_sets"), exist_ok=True)
        os.makedirs(os.path.join(config_root, "user", "keymaps"), exist_ok=True)
        os.makedirs(os.path.join(config_root, "user", "trigger_sets"), exist_ok=True)
        os.makedirs(os.path.join(config_root, "user", "hotkey_presets"), exist_ok=True)
        os.makedirs(
            os.path.join(config_root, os.path.dirname(self.HOTKEY_PRESETS_RELATIVE_PATH)),
            exist_ok=True,
        )
        os.makedirs(os.path.join(config_root, "user", "sequences"), exist_ok=True)
        exports_dir = os.path.join(config_root, self.EXPORTS_RELATIVE_DIR)
        try:
            os.makedirs(exports_dir, exist_ok=True)
        except OSError as exc:
            logging.getLogger(__name__).warning("Could not create exports directory %s: %s", exports_dir, exc)

    def apply_global_hook_key_defaults(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
    ) -> dict[str, Any]:
        """個別指定 OFF の runtime へ config.json の hook キー全体デフォルトを注入する。"""
        runtime.setdefault("hook_keys_individual", False)
        if runtime.get("hook_keys_individual"):
            return runtime
        for field, value in zip(
            HOOK_KEY_FIELDS,
            split_loading.load_global_hook_keys(self, config_root=config_root),
        ):
            runtime[field] = value
        return runtime

    def apply_global_defaults(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
    ) -> dict[str, Any]:
        """runtime を新規化・置換した直後に、config.json の全体デフォルトを注入する。"""
        runtime.setdefault("select_before_run", False)
        runtime.setdefault("counter_starts", {})
        self.apply_global_hook_key_defaults(runtime, config_root=config_root)
        hotkey_presets = hotkey_presets_files.load_global_hotkey_presets(self, config_root=config_root)
        if hotkey_presets is not None:
            runtime["hotkey_presets"] = hotkey_presets
        return runtime

    def clear_individual_hotkey_presets(self, runtime: dict[str, Any]) -> dict[str, Any]:
        """個別プリセット指定を解除し、保存用の2キーを明示する。"""
        runtime["hotkey_presets_individual"] = False
        runtime["hotkey_presets_path"] = ""
        return runtime

    def relocate_individual_hotkey_presets(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
        keymap_set_path: str,
    ) -> str:
        """別名保存先の個別プリセットパスを返し、必要な場合だけ実体を複製する。"""
        if runtime.get("hotkey_presets_individual") is not True:
            return ""

        destination_path = save_path_resolution.default_individual_hotkey_presets_path(
            self,
            keymap_set_path,
            config_root=config_root,
        )
        stored_destination_path = self.to_config_relative_or_absolute(
            destination_path,
            config_root,
        )
        stored_source_path = hotkey_presets_files.resolve_individual_hotkey_presets_path(
            self,
            runtime,
            config_root=config_root,
        )
        if not stored_source_path:
            return stored_destination_path

        source_path = self.resolve_config_path(stored_source_path, config_root)
        if self.canonical_path(source_path, config_root) == self.canonical_path(
            destination_path,
            config_root,
        ):
            return stored_destination_path
        if os.path.exists(source_path) and not os.path.exists(destination_path):
            os.makedirs(os.path.dirname(destination_path), exist_ok=True)
            shutil.copyfile(source_path, destination_path)
        return stored_destination_path

    def save_global_hotkey_presets(
        self,
        presets: list[Any],
        *,
        config_root: str,
    ) -> None:
        """config.json が指すグローバルプリセットファイルへ書き出す。"""
        stored_path = hotkey_presets_files.load_global_hotkey_presets_path(
            self,
            config_root=config_root,
        )
        self.save_hotkey_presets(
            presets,
            config_root=config_root,
            stored_path=stored_path,
        )

    def save_hotkey_presets(
        self,
        presets: list[Any],
        *,
        config_root: str,
        stored_path: str,
    ) -> None:
        resolved_path = self.resolve_config_path(stored_path, config_root)
        self.repository.save_json(
            resolved_path,
            {"hotkey_presets": safe_deepcopy(presets)},
        )

    def load_keymap_set_history(self, *, config_root: str) -> tuple[dict[str, Any], str]:
        return keymap_set_history.load_history(self, config_root=config_root)

    def save_keymap_set_history(self, history: dict[str, Any], *, config_root: str) -> tuple[bool, str]:
        return keymap_set_history.save_history(self, history, config_root=config_root)

    def record_keymap_set_history(self, path: str, *, config_root: str) -> tuple[bool, str]:
        return keymap_set_history.record(self, path, config_root=config_root)

    def resolve_hotkey_presets_save_path(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
        keymap_set_path: str,
        individual: bool | None = None,
    ) -> str:
        return hotkey_presets_files.resolve_hotkey_presets_save_path(
            self,
            runtime,
            config_root=config_root,
            keymap_set_path=keymap_set_path,
            individual=individual,
        )

    def individual_hotkey_presets_save_rejection_reason(
        self,
        stored_path: str,
        *,
        config_root: str,
    ) -> str:
        return hotkey_presets_files.individual_hotkey_presets_save_rejection_reason(
            self,
            stored_path,
            config_root=config_root,
        )

    def describe_individual_hotkey_presets_overwrite(
        self,
        stored_path: str,
        loaded_presets: list[Any] | None,
        *,
        config_root: str,
    ) -> dict[str, bool | list[Any] | None]:
        return hotkey_presets_files.describe_individual_hotkey_presets_overwrite(
            self,
            stored_path,
            loaded_presets,
            config_root=config_root,
        )

    def load_global_hotkey_presets_path(self, *, config_root: str) -> str:
        return hotkey_presets_files.load_global_hotkey_presets_path(self, config_root=config_root)

    def load_global_hotkey_presets(self, *, config_root: str) -> list[Any] | None:
        return hotkey_presets_files.load_global_hotkey_presets(self, config_root=config_root)

    def load_individual_hotkey_presets(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
    ) -> list | None:
        stored_path = hotkey_presets_files.resolve_individual_hotkey_presets_read_path(runtime)
        return hotkey_presets_files.load_hotkey_presets_file(
            self,
            stored_path,
            config_root=config_root,
        )

    def describe_hotkey_presets_source(
        self,
        runtime: dict[str, Any],
        *,
        config_root: str,
    ) -> dict[str, str]:
        return hotkey_presets_files.describe_hotkey_presets_source(
            self,
            runtime,
            config_root=config_root,
        )

    def _startup_entry_path(self, config_root: str) -> str:
        return os.path.join(config_root, "config.json")

    def _default_keymap_set_path(self, config_root: str) -> str:
        return self._resolve_config_relative_path(self.KEYMAP_SET_RELATIVE_PATH, config_root)

    def _default_legacy_config_path(self, config_root: str) -> str:
        return self._resolve_config_relative_path(self.LEGACY_CONFIG_RELATIVE_PATH, config_root)

    def _infer_config_root_from_keymap_set_path(self, keymap_set_path: str) -> str:
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(keymap_set_path))))

    def resolve_config_path(self, path: str, config_root: str) -> str:
        """記録用の表記（config 相対を含む）を書き込み・存在確認に使える形へ解決する。"""
        return self._resolve_config_relative_path(path, config_root)

    def to_config_relative_or_absolute(self, path: str, config_root: str) -> str:
        absolute_path = os.path.abspath(self._resolve_config_relative_path(path, config_root))
        absolute_config_root = os.path.abspath(config_root)
        if self.is_path_within(absolute_path, absolute_config_root, config_root):
            relative_path = os.path.relpath(absolute_path, absolute_config_root)
            return self._normalize_path_separators(relative_path)
        return self._normalize_path_separators(absolute_path)

    def canonical_path(self, path: str, config_root: str) -> str:
        """比較専用の正規形。相対は config_root から解決し、normpath → normcase を適用する。

        戻り値を保存値や表示値には使用しない。
        """
        if not path:
            return ""
        resolved_path = path
        if not os.path.isabs(resolved_path) and config_root:
            resolved_path = os.path.join(config_root, resolved_path)
        return os.path.normcase(os.path.normpath(os.path.abspath(resolved_path)))

    def is_path_within(self, path: str, ancestor_dir: str, config_root: str = "") -> bool:
        """path が ancestor_dir 配下（同一パスを含む）かを canonical identity で判定する。"""
        canonical_path = self.canonical_path(path, config_root)
        canonical_ancestor = self.canonical_path(ancestor_dir, config_root)
        if not canonical_path or not canonical_ancestor:
            return False
        try:
            return os.path.commonpath([canonical_path, canonical_ancestor]) == canonical_ancestor
        except Exception:
            return False


    def _resolve_config_relative_path(self, path: str, config_root: str) -> str:
        normalized = str(path or "").strip()
        if not normalized:
            return ""
        if os.path.isabs(normalized):
            return normalized
        return os.path.normpath(os.path.join(config_root, normalized))

    def _normalize_path_separators(self, path: str) -> str:
        return str(path or "").replace("\\", "/")

    def _normalize_parent_refs(self, value: Any) -> list[str] | None:
        if not isinstance(value, list):
            return None
        normalized: list[str] = []
        for item in value:
            if not isinstance(item, str):
                continue
            parent_ref = item.strip()
            if parent_ref and parent_ref not in normalized:
                normalized.append(parent_ref)
        return normalized

    def _merge_parent_ref(
        self,
        refs: list[str] | None,
        parent_path: str,
        *,
        config_root: str,
    ) -> list[str]:
        merged = list(refs) if refs is not None else []
        if not parent_path:
            return merged
        parent_ref = self.to_config_relative_or_absolute(parent_path, config_root)
        canonical_parent_ref = self.canonical_path(parent_ref, config_root)
        if not any(
            self.canonical_path(existing, config_root) == canonical_parent_ref
            for existing in merged
        ):
            merged.append(parent_ref)
        return merged

    def _parent_refs_for_save(
        self,
        refs: list[str] | None,
        *,
        target_path: str,
        parent_ref: str,
        config_root: str,
    ) -> list[str] | None:
        if not parent_ref:
            return refs
        # §4「現在の上位パスを集合へ追加」= 追加先は **保存先ファイル**の集合。
        # 保存元（in-memory）の旧参照元は足さない（別名保存で他所の所有記録を捏造しないため）。
        existing_refs = self.read_parent_refs(target_path) if target_path else None
        merged = list(existing_refs) if existing_refs is not None else []
        return self._merge_parent_ref(merged, parent_ref, config_root=config_root)

    def slugify_file_stem(self, value: Any) -> str:
        return save_path_resolution.slugify_file_stem(value)

    def _coerce_nonnegative_int(self, value: Any, default: int) -> int:
        return coerce_nonnegative_int(value, default)

    def _load_optional_json(self, path: str) -> Any:
        if not path or not os.path.exists(path):
            return None
        try:
            return self.repository.load_json(path)
        except Exception:
            return None
