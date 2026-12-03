import os
import unittest
from unittest.mock import Mock

from keyseq.presentation.controllers.config_io.save_location_decision import (
    SAVE_LOCATION_ABORT,
    SAVE_LOCATION_DEFAULT,
    SAVE_LOCATION_DISMISSED,
    SAVE_LOCATION_NEARBY,
    SaveLocationDecision,
    decide_save_location,
)


class SaveLocationDecisionTest(unittest.TestCase):
    def test_within_config_root_never_asks_or_records(self) -> None:
        for save_as in (False, True):
            for recorded in ("", SAVE_LOCATION_NEARBY, SAVE_LOCATION_DEFAULT):
                with self.subTest(save_as=save_as, recorded=recorded):
                    ask = Mock(return_value=SAVE_LOCATION_NEARBY)
                    decision = decide_save_location(
                        "profile.json", within_config_root=True, save_as=save_as,
                        recorded=recorded, ask=ask,
                    )
                    self.assertEqual(decision, SaveLocationDecision("", False, ""))
                    ask.assert_not_called()

    def test_overwrite_with_record_never_asks_or_relocates(self) -> None:
        for recorded in (SAVE_LOCATION_NEARBY, SAVE_LOCATION_DEFAULT):
            with self.subTest(recorded=recorded):
                ask = Mock(return_value=SAVE_LOCATION_ABORT)
                decision = decide_save_location(
                    "profile.json", within_config_root=False, save_as=False,
                    recorded=recorded, ask=ask,
                )
                self.assertEqual(decision, SaveLocationDecision(
                    os.path.dirname(os.path.abspath("profile.json"))
                    if recorded == SAVE_LOCATION_NEARBY else "",
                    False, recorded,
                ))
                ask.assert_not_called()

    def test_prompted_decisions_cover_all_choices_and_records(self) -> None:
        folder = os.path.dirname(os.path.abspath("relative/profile.json"))
        for save_as, records in (
            (False, ("",)),
            (True, ("", SAVE_LOCATION_NEARBY, SAVE_LOCATION_DEFAULT)),
        ):
            for recorded in records:
                for choice, expected in (
                    (SAVE_LOCATION_NEARBY, SaveLocationDecision(folder, True, SAVE_LOCATION_NEARBY)),
                    (SAVE_LOCATION_DEFAULT, SaveLocationDecision("", False, SAVE_LOCATION_DEFAULT)),
                    (SAVE_LOCATION_DISMISSED, SaveLocationDecision("", False, recorded)),
                    (SAVE_LOCATION_ABORT, None),
                ):
                    with self.subTest(save_as=save_as, recorded=recorded, choice=choice):
                        ask = Mock(return_value=choice)
                        decision = decide_save_location(
                            "relative/profile.json", within_config_root=False,
                            save_as=save_as, recorded=recorded, ask=ask,
                        )
                        self.assertEqual(decision, expected)
                        ask.assert_called_once_with()

    def test_invalid_record_is_treated_as_unrecorded(self) -> None:
        for recorded in ("unknown", " nearby "):
            for save_as in (False, True):
                with self.subTest(recorded=recorded, save_as=save_as):
                    ask = Mock(return_value=SAVE_LOCATION_DISMISSED)
                    decision = decide_save_location(
                        "profile.json", within_config_root=False, save_as=save_as,
                        recorded=recorded, ask=ask,
                    )
                    self.assertEqual(decision, SaveLocationDecision("", False, ""))
                    ask.assert_called_once_with()
