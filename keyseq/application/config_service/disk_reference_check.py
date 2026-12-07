"""Protect disk references that remain readable after a planned save."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

from keyseq.application.save_plan import (
    CHILD_KEYMAP, CHILD_SEQUENCE, CHILD_TRIGGER_SET, SavePlanError,
)
from keyseq.shared.i18n import tr

from . import vacated_paths
from .disk_reference_chain import (
    DiskReferenceChain, WrittenFile, collect_disk_references, reads_written_payload,
)
from .vacated_paths import VacatedPath


@dataclass(frozen=True)
class WriteTarget:
    path: str
    kind: str
    source_path: str


def validate_disk_references(
    service: Any, *, writes: Sequence[WriteTarget], chain: DiskReferenceChain,
    vacated: Sequence[VacatedPath], config_root: str,
) -> None:
    def canonical(path: str) -> str:
        return service.canonical_path(path, config_root)

    leaves = {(canonical(item.path), item.kind, canonical(item.parent_path))
              for item in vacated}
    for write in writes:
        for ref in chain.references:
            if not reads_written_payload(ref.path, write.path):
                continue
            left = (canonical(ref.path), ref.kind, canonical(ref.parent_path)) in leaves
            own = (write.kind == ref.kind and bool(write.source_path)
                   and canonical(write.source_path) == canonical(ref.path))
            if left or not own:
                raise SavePlanError(tr(
                    "application.save_plan_execution.destination_overlaps_disk_reference",
                    path=write.path, parent=ref.parent_path,
                ))


def planned_vacated(
    service: Any, runtime: dict[str, Any], payloads: dict[str, Any], *,
    keymap_set_path: str, config_root: str,
) -> tuple[VacatedPath, ...]:
    from .save_plan_execution import _record_saved_child_leaves

    planned = _copy_vacated_runtime(service, runtime)
    _record_saved_child_leaves(service, planned, payloads, config_root, keymap_set_path)
    return vacated_paths.vacated_entries(service, planned)


def _copy_vacated_runtime(service: Any, runtime: dict[str, Any]) -> dict[str, Any]:
    planned = dict(runtime)
    values = runtime.get(service.INTERNAL_VACATED_PATHS)
    planned[service.INTERNAL_VACATED_PATHS] = list(values) if isinstance(values, list) else []
    return planned


def prepare_disk_check(
    service: Any, runtime: dict[str, Any], payloads: dict[str, Any], *,
    root_path: str, root_payload: dict[str, Any] | None, keymap_set_path: str,
    config_root: str, additional_paths: Sequence[str] = (),
    vacated: Sequence[VacatedPath] | None = None,
) -> tuple[DiskReferenceChain, Callable[[], None]]:
    children = [(kind, item) for collection, kind in (
        ("sequences", CHILD_SEQUENCE), ("trigger_sets", CHILD_TRIGGER_SET),
        ("keymaps", CHILD_KEYMAP),
    ) for item in payloads[collection] if not item["skip"]]
    written = [WrittenFile(item["resolved_path"], kind, item["payload"])
               for kind, item in children]
    writes = [WriteTarget(item["resolved_path"], kind,
                          service.resolve_config_path(item["source_path"], config_root)
                          if item.get("source_path") else "") for kind, item in children]
    writes.extend(WriteTarget(path, "", "") for path in additional_paths)
    chain = collect_disk_references(service, root_path=root_path, root_payload=root_payload,
                                    written=written, config_root=config_root)
    leaves = vacated if vacated is not None else planned_vacated(
        service, runtime, payloads, keymap_set_path=keymap_set_path, config_root=config_root)
    return chain, lambda: validate_disk_references(
        service, writes=writes, chain=chain, vacated=leaves, config_root=config_root)
