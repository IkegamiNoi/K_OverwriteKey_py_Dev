import os
from collections.abc import Callable
from dataclasses import dataclass


SAVE_LOCATION_NEARBY = "nearby"
SAVE_LOCATION_DEFAULT = "default"
SAVE_LOCATION_DISMISSED = "dismissed"
SAVE_LOCATION_ABORT = "abort"


@dataclass(frozen=True)
class SaveLocationDecision:
    split_base_dir: str
    relocate: bool
    record: str


def decide_save_location(
    save_path: str, *, within_config_root: bool, save_as: bool,
    recorded: str, ask: Callable[[], str],
) -> SaveLocationDecision | None:
    if within_config_root:
        return SaveLocationDecision("", False, "")
    if recorded not in (SAVE_LOCATION_NEARBY, SAVE_LOCATION_DEFAULT):
        recorded = ""
    folder = os.path.dirname(os.path.abspath(save_path))
    if not save_as and recorded:
        return SaveLocationDecision(
            folder if recorded == SAVE_LOCATION_NEARBY else "", False, recorded,
        )
    choice = ask()
    if choice == SAVE_LOCATION_NEARBY:
        return SaveLocationDecision(folder, True, SAVE_LOCATION_NEARBY)
    if choice == SAVE_LOCATION_DEFAULT:
        return SaveLocationDecision("", False, SAVE_LOCATION_DEFAULT)
    if choice == SAVE_LOCATION_DISMISSED:
        return SaveLocationDecision("", False, recorded)
    return None
