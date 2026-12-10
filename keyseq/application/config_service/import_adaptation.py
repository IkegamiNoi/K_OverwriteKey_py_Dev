from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from keyseq.domain.os_adaptation import AdaptationDecision, AdaptationReport, adapt_runtime, decide_adaptation, parse_source_os


@dataclass(frozen=True)
class ImportCandidate:
    data: dict[str, Any]
    decision: AdaptationDecision | None


def load_import_candidate(service, path: str, current_os: str) -> ImportCandidate:
    data = service.load_legacy_runtime_data(path)
    source_os = data.pop("source_os", None)
    return ImportCandidate(data, decide_adaptation(data, source_os, current_os))


def adapt_import_data(data: dict[str, Any], decision: AdaptationDecision, current_os: str) -> tuple[dict, AdaptationReport]:
    return adapt_runtime(data, decision, current_os)


def apply_export_source_os(payload: dict, source_os: str) -> None:
    parsed = parse_source_os(source_os)
    if parsed is None:
        payload.pop("source_os", None)
    else:
        payload["source_os"] = parsed
