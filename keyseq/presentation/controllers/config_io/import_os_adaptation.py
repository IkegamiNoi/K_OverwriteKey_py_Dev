from keyseq.domain.os_adaptation import (
    OS_MACOS,
    OS_WINDOWS,
    REASON_ABSOLUTE_PATH,
    REASON_HOTKEY_SYNTAX,
    REASON_OVERLAP,
    REASON_UNMAPPED,
    AdaptationDecision,
    AdaptationReport,
    ItemLocation,
)
from keyseq.infrastructure.os_backend import get_backend
from keyseq.presentation import message_box as messagebox
from keyseq.shared.i18n import tr


_REASON_KEYS = {
    REASON_UNMAPPED: "config_io.import_os.reason.unmapped",
    REASON_ABSOLUTE_PATH: "config_io.import_os.reason.absolute_path",
    REASON_OVERLAP: "config_io.import_os.reason.overlap",
    REASON_HOTKEY_SYNTAX: "config_io.import_os.reason.hotkey_syntax",
}
_MAX_SKIPPED_LINES = 10


def current_os_name() -> str:
    return {"win32": OS_WINDOWS, "darwin": OS_MACOS}.get(get_backend().platform_key, "")


def confirm_adaptation(decision: AdaptationDecision, current_os: str) -> bool | None:
    prompt = "prompt_inferred" if decision.inferred else "prompt_created"
    return messagebox.askyesnocancel(
        tr("config_io.import_os.title"),
        tr(
            f"config_io.import_os.{prompt}",
            source_os=tr(f"config_io.import_os.os.{decision.source_os}"),
            current_os=tr(f"config_io.import_os.os.{current_os}"),
        ),
    )


def _format_location(location: ItemLocation) -> str:
    return tr(
        f"config_io.import_os.location.{location.kind}",
        name=location.keymap_label or location.keymap_id,
        key=location.trigger_key,
        line=location.line,
    )


def _single_line_display(value: str) -> str:
    return value.replace("\r", "\\r").replace("\n", "\\n")


def format_adaptation_report(report: AdaptationReport) -> str:
    lines = [tr("config_io.import_os.counts", keys=report.converted_keys, paths=report.converted_paths)]
    for item in report.skipped[:_MAX_SKIPPED_LINES]:
        lines.append(tr(
            "config_io.import_os.skipped_item",
            location=_single_line_display(_format_location(item.location)),
            value=_single_line_display(item.value),
            reason=tr(_REASON_KEYS[item.reason]),
        ))
    remaining = len(report.skipped) - _MAX_SKIPPED_LINES
    if remaining > 0:
        lines.append(tr("config_io.import_os.more", count=remaining))
    return "\n".join(lines)
