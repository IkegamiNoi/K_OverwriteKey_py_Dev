"""Nearby saves expose relocated children and required parents in the save dialog."""
from __future__ import annotations

import os
import tempfile
import tkinter
import unittest
from pathlib import Path
from unittest.mock import patch

from keyseq.application.save_plan import (
    ACTION_SAVE,
    ACTION_SAVE_AS,
    ACTION_SKIP,
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
    compose_sequence_key,
)
from keyseq.application.config_service import save_path_resolution
from keyseq.domain.keymap_triggers import INTERNAL_TRIGGER_SET_DIRTY
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.presentation.controllers.config_io import child_save_dialog as child_save_dialog_module
from keyseq.presentation.controllers.config_io.child_save_rows import (
    SHARE_NEW_COLLIDES,
    SHARE_SHARED,
    collect_child_save_rows,
    judge_share_state,
)
from keyseq.shared.i18n import fix_language, tr

fix_language("ja")


class SaveNearbyRelocationRowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._startup_patch = patch.object(app_module.ConfigService, "load_startup", return_value={})
        cls._makedirs_patch = patch.object(app_module.os, "makedirs")
        cls._startup_patch.start()
        cls._makedirs_patch.start()
        try:
            cls.app = app_module.App()
            cls.app.update_idletasks()
        finally:
            cls._makedirs_patch.stop()
            cls._startup_patch.stop()

    @classmethod
    def tearDownClass(cls):
        cls.app.update()
        cls.app.destroy()

    def setUp(self):
        self._patches = []
        for target, attribute, value in (
            (message_box_module, "_default_parent", None),
            (modal_module.state, "_active_modals", []),
            (modal_module.state, "_modal_help_follow", {}),
            (modal_module.state, "_modal_last_inputs", {}),
        ):
            p = patch.object(target, attribute, value)
            p.start()
            self._patches.append(p)
        self.addCleanup(self._stop_patches)
        self.app.data = {"keymaps": [], "triggers": [], "active_keymap_id": ""}
        self.app.config_root = os.getcwd()
        self.app.keymap_set_path = ""
        self.app._startup_settings = {}
        self.app.startup_io.entry_loaded = False
        self.app.dirty_tracker.set_trigger_set_source_path("")
        self.app.dirty_tracker.trigger_set_imported = False
        self.app.dirty_tracker.trigger_set_dirty = False
        self.app.dirty_tracker.is_dirty = False
        self.app.dirty_tracker.config_dirty = False

    def _stop_patches(self):
        for p in reversed(self._patches):
            p.stop()

    def _make_data(self, root, *, two_keymaps=False):
        """Persist a normal set first so the service supplies its real source metadata."""
        set_path = os.path.join(root, "user", "keymap_sets", "main.json")
        keymaps = [{
            "id": "map1", "label": "Map 1", "mappings": {},
            "triggers": [{"key": "f1", "label": "Run", "sequence_path": "user/sequences/run.json"}],
        }]
        if two_keymaps:
            keymaps.append({"id": "map2", "label": "Map 2", "mappings": {}, "triggers": []})
        self.app.config_root = root
        sequence_path = os.path.join(root, "user", "sequences", "run.json")
        Path(sequence_path).parent.mkdir(parents=True, exist_ok=True)
        self.app.config_service.repository.save_json(
            sequence_path,
            {"actions": [{"type": "text", "value": "x"}], "_parent_refs": ["user/trigger_sets/map1.json"]},
        )
        self.app.data, self.app._startup_settings = self.app.config_service.save_runtime_data(
            set_path,
            {"keymaps": keymaps, "triggers": [], "active_keymap_id": "map1"},
            config_root=root,
            startup_data={},
        )
        self.app.keymap_set_path = set_path
        return set_path

    def _nearby_rows(self, set_path, split_base):
        relocation = self.app.config_service.resolve_relocation(
            self.app.data,
            config_root=self.app.config_root,
            keymap_set_path=set_path,
            split_base_dir=split_base,
        )
        return relocation, collect_child_save_rows(
            data=self.app.data,
            dirty_tracker=self.app.dirty_tracker,
            config_service=self.app.config_service,
            config_root=self.app.config_root,
            keymap_set_path=set_path,
            split_base_dir=split_base,
            relocation=relocation,
            relocate_existing=True,
        )

    def test_nearby_rows_include_clean_children_from_outside_and_show_nearby_targets(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root)
            destination = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(destination)
            _relocation, rows = self._nearby_rows(destination, split_base)
            by_kind = {row.kind: row for row in rows}

            self.assertEqual(set(by_kind), {CHILD_KEYMAP, CHILD_TRIGGER_SET, CHILD_SEQUENCE})
            for kind, folder in (
                (CHILD_KEYMAP, "keymaps"),
                (CHILD_TRIGGER_SET, "trigger_sets"),
                (CHILD_SEQUENCE, "sequences"),
            ):
                with self.subTest(kind=kind):
                    self.assertFalse(by_kind[kind].allow_skip)
                    self.assertEqual(os.path.dirname(by_kind[kind].target_path), os.path.join(split_base, folder))

    def test_nearby_rows_include_required_direct_parent_and_disable_skip(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            split_base = os.path.join(root, "nearby")
            # map1 already resides at the destination; the external trigger set requires it as parent.
            km = self.app.data["keymaps"][0]
            km[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH] = os.path.join(split_base, "keymaps", "map1.json")
            Path(km[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]).parent.mkdir(parents=True, exist_ok=True)
            Path(km[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]).write_text("{}", encoding="utf-8")
            _relocation, rows = self._nearby_rows(set_path, split_base)
            parent = next(row for row in rows if row.kind == CHILD_KEYMAP)
            self.assertFalse(parent.allow_skip)

    def test_existing_destination_children_are_omitted_when_clean_and_skippable_when_dirty(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            split_base = os.path.join(root, "nearby")
            # Put all three source files directly in their destination folders: none needs relocation.
            for kind, key, folder, suffix in (
                (CHILD_KEYMAP, "map1", "keymaps", ".json"),
                (CHILD_TRIGGER_SET, "map1", "trigger_sets", ".json"),
                (CHILD_SEQUENCE, "map1\x1ff1", "sequences", ".json"),
            ):
                source = os.path.join(split_base, folder, key.replace("\x1f", "_") + suffix)
                Path(source).parent.mkdir(parents=True, exist_ok=True)
                Path(source).write_text("{}", encoding="utf-8")
                if kind == CHILD_KEYMAP:
                    self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH] = source
                elif kind == CHILD_TRIGGER_SET:
                    owner = next(iter(self.app.data["keymaps"]))
                    owner[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = source
                else:
                    trigger = self.app.data["keymaps"][0]["triggers"][0]
                    trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH] = source
            _relocation, clean_rows = self._nearby_rows(set_path, split_base)
            self.assertFalse(clean_rows)
            self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY] = True
            _relocation, dirty_rows = self._nearby_rows(set_path, split_base)
            dirty_keymap = next(row for row in dirty_rows if row.kind == CHILD_KEYMAP)
            self.assertTrue(dirty_keymap.allow_skip)

    def test_single_parent_collision_is_shown_as_new_collides_with_save_as_default(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            split_base = os.path.join(root, "nearby")
            source = self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            target = os.path.join(split_base, "keymaps", os.path.basename(source))
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            self.app.config_service.repository.save_json(target, {"_parent_refs": [set_path]})
            _relocation, rows = self._nearby_rows(set_path, split_base)
            row = next(row for row in rows if row.kind == CHILD_KEYMAP)
            self.assertEqual(row.share_state, SHARE_NEW_COLLIDES)
            self.assertEqual(row.default_action, "save_as")

    def test_default_save_matches_collect_without_relocation(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            kwargs = dict(
                data=self.app.data,
                dirty_tracker=self.app.dirty_tracker,
                config_service=self.app.config_service,
                config_root=root,
                keymap_set_path=set_path,
            )
            baseline = collect_child_save_rows(**kwargs)
            explicitly_default = collect_child_save_rows(**kwargs, relocate_existing=False)
            self.assertEqual(baseline, explicitly_default)

    def test_nearby_save_wires_relocation_and_writes_children_to_nearby_folder(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            save_runtime = self.app.config_service.save_runtime_data
            resolve_relocation = self.app.config_service.resolve_relocation
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog,
                "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as save_runtime_spy, patch.object(
                self.app.config_service, "resolve_relocation", wraps=resolve_relocation
            ) as resolve_spy, patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(self.app, "_set_flash_message"), patch.object(
                child_save_dialog_module.ChildSaveDialog, "confirm_trigger_set_dependency", return_value=ACTION_SAVE
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))

            self.assertTrue(save_runtime_spy.call_args.kwargs.get("relocate_existing", False))
            resolve_spy.assert_called_once()
            for kind, folder, field in (
                (CHILD_KEYMAP, "keymaps", self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH),
                (CHILD_TRIGGER_SET, "trigger_sets", self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH),
            ):
                child = self.app.data["keymaps"][0]
                stored = self.app.config_service._resolve_config_relative_path(str(child[field]), root)
                self.assertEqual(os.path.dirname(stored), os.path.join(split_base, folder), kind)
            self.assertTrue(Path(save_path).is_file())

            # An ordinary in-root save keeps relocation disabled (omitting the option is False).
            with tempfile.TemporaryDirectory() as default_root:
                self._make_data(default_root)
                default_path = os.path.join(default_root, "user", "keymap_sets", "saved.json")
                default_save_runtime = self.app.config_service.save_runtime_data
                with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                    self.app.keymap_set_io, "ask_save_location", return_value="default"
                ), patch.object(
                    self.app.config_service, "save_runtime_data", wraps=default_save_runtime
                ) as default_save_spy, patch.object(
                    self.app, "_set_flash_message"
                ):
                    self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                        default_path, flash_message="saved", show_success_dialog=False
                    ))
                self.assertFalse(default_save_spy.call_args.kwargs.get("relocate_existing", False))

    def test_relocated_alias_collision_prompts_for_recalculated_overwrite_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root, two_keymaps=True)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            initial_targets = self.app.config_service.resolve_child_save_targets(
                self.app.data,
                config_root=root,
                keymap_set_path=save_path,
                split_base_dir=split_base,
                relocate_existing=True,
            )
            aliased_target = initial_targets[(CHILD_KEYMAP, "map2")]
            shifted_target = os.path.splitext(aliased_target)[0] + "_2.json"
            Path(shifted_target).parent.mkdir(parents=True, exist_ok=True)
            self.app.config_service.repository.save_json(
                shifted_target, {"_parent_refs": [save_path, os.path.join(root, "other", "profile.json")]}
            )
            original_bytes = Path(shifted_target).read_bytes()

            save_runtime = self.app.config_service.save_runtime_data
            resolve_relocation = self.app.config_service.resolve_relocation
            def choose_alias(rows):
                return {
                    (row.kind, row.key): (
                        ACTION_SAVE_AS if (row.kind, row.key) == (CHILD_KEYMAP, "map1") else ACTION_SAVE,
                        aliased_target if (row.kind, row.key) == (CHILD_KEYMAP, "map1") else "",
                    )
                    for row in rows
                }

            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=choose_alias
            ), patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None
            ) as confirm_spy, patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as save_spy, patch.object(
                self.app.config_service, "resolve_relocation", wraps=resolve_relocation
            ), patch.object(tkinter.messagebox, "showerror"), patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))

            confirm_spy.assert_called_once()
            confirmed_rows = confirm_spy.call_args.args[0]
            self.assertTrue(any(
                row.kind == CHILD_KEYMAP and row.key == "map2" and row.target_path == shifted_target
                for row in confirmed_rows
            ))
            self.assertTrue(Path(shifted_target).is_file())
            self.assertEqual(Path(shifted_target).read_bytes(), original_bytes)
            save_spy.assert_not_called()
            self.assertFalse(Path(save_path).exists())

    def test_relocated_trigger_collision_is_new_collision_and_confirms_before_overwriting(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root, two_keymaps=True)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            for keymap_id, sequence_name in (("map1", "one.json"), ("map2", "two.json")):
                keymap = next(item for item in self.app.data["keymaps"] if item["id"] == keymap_id)
                source_dir = os.path.join(root, "originals", keymap_id)
                trigger_set_source = os.path.join(source_dir, "set.json")
                sequence_source = os.path.join(source_dir, sequence_name)
                Path(source_dir).mkdir(parents=True, exist_ok=True)
                keymap["triggers"] = [{
                    "key": "f1", "label": "Run", "sequence_path": sequence_source,
                    self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH: sequence_source,
                }]
                keymap[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = trigger_set_source
                self.app.config_service.repository.save_json(trigger_set_source, {
                    "triggers": [{"key": "f1", "sequence_path": sequence_source}],
                })
                self.app.config_service.repository.save_json(sequence_source, {"actions": []})

            targets = self.app.config_service.resolve_child_save_targets(
                self.app.data,
                config_root=root,
                keymap_set_path=save_path,
                split_base_dir=split_base,
                relocate_existing=True,
            )
            first_trigger_target = targets[(CHILD_TRIGGER_SET, "map1")]
            second_keymap_target = targets[(CHILD_KEYMAP, "map2")]
            Path(first_trigger_target).parent.mkdir(parents=True, exist_ok=True)
            self.app.config_service.repository.save_json(
                first_trigger_target, {"_parent_refs": [second_keymap_target]}
            )
            original_target_bytes = Path(first_trigger_target).read_bytes()
            alternate_trigger_path = os.path.join(split_base, "trigger_sets", "chosen.json")

            def choose_first_as_and_save_rest(rows):
                choices = {}
                for row in rows:
                    child_id = (row.kind, row.key)
                    if child_id == (CHILD_TRIGGER_SET, "map1"):
                        choices[child_id] = (ACTION_SAVE_AS, alternate_trigger_path)
                    else:
                        choices[child_id] = (ACTION_SAVE, "")
                return choices

            save_runtime = self.app.config_service.save_runtime_data
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=choose_first_as_and_save_rest
            ), patch.object(
                self.app.child_save_dialog, "_ask_save_as_path", return_value=None
            ) as ask_save_as_spy, patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value=None
            ) as confirm_spy, patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as save_spy, patch.object(message_box_module, "showerror"), patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))

            ask_save_as_spy.assert_not_called()
            confirm_spy.assert_called_once()
            recalculated_row = next(
                row for row in confirm_spy.call_args.args[0] if (row.kind, row.key) == (CHILD_TRIGGER_SET, "map2")
            )
            self.assertEqual(recalculated_row.target_path, first_trigger_target)
            self.assertEqual(recalculated_row.share_state, SHARE_NEW_COLLIDES)
            save_spy.assert_not_called()
            self.assertTrue(Path(first_trigger_target).is_file())
            self.assertEqual(Path(first_trigger_target).read_bytes(), original_target_bytes)

    def test_nearby_preset_copy_is_not_left_behind_when_relocation_validation_aborts(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root)
            split_base = os.path.join(root, "nearby")
            save_path = os.path.join(split_base, "profile.json")
            # The set would overwrite a child source even though its destination is nearby.
            self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH] = save_path
            self.app.config_service.repository.save_json(save_path, {"id": "map1", "mappings": {}})
            source_presets = os.path.join(root, "user", "hotkey_presets", "individual.json")
            Path(source_presets).parent.mkdir(parents=True, exist_ok=True)
            Path(source_presets).write_text('{"hotkey_presets": []}', encoding="utf-8")
            self.app.data["hotkey_presets_individual"] = True
            self.app.data["hotkey_presets_path"] = os.path.relpath(source_presets, root)
            self.app.data["hotkey_presets"] = []
            destination_presets = save_path_resolution.default_individual_hotkey_presets_path(
                self.app.config_service, save_path, config_root=root,
            )
            old_stored_path = self.app.data["hotkey_presets_path"]
            preview_payloads = self.app.config_service.preview_child_payloads

            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(
                self.app.config_service, "preview_child_payloads", wraps=preview_payloads
            ) as preview_spy, patch.object(
                message_box_module, "showerror"
            ) as showerror_spy, patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))

            preview_spy.assert_called_once()
            showerror_spy.assert_called_once()
            self.assertEqual(showerror_spy.call_args.args[1], tr(
                "application.save_plan_execution.relocation_source_overwrite", path=save_path,
            ))
            self.assertEqual(self.app.data["hotkey_presets_path"], old_stored_path)
            self.assertTrue(Path(source_presets).is_file())
            self.assertFalse(Path(destination_presets).exists())

    def test_trigger_dependency_recalculation_reuses_the_initial_relocation_plan(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            alternate_trigger_path = os.path.join(split_base, "trigger_sets", "alternate.json")
            original_resolve_relocation = self.app.config_service.resolve_relocation
            relocation_plans = []
            def resolve_relocation(*args, **kwargs):
                plan = original_resolve_relocation(*args, **kwargs)
                relocation_plans.append(plan)
                return plan

            original_recalculated_rows = self.app.keymap_set_io._child_save._recalculated_existing_rows
            original_recalculate = self.app.keymap_set_io._child_save._recalculate_for_trigger_target
            choose_save_as = lambda rows: {
                (row.kind, row.key): (
                    ACTION_SAVE_AS if row.kind == CHILD_TRIGGER_SET else ACTION_SAVE,
                    alternate_trigger_path if row.kind == CHILD_TRIGGER_SET else "",
                )
                for row in rows
            }

            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=choose_save_as
            ), patch.object(
                self.app.config_service, "resolve_relocation", side_effect=resolve_relocation
            ) as resolve_spy, patch.object(
                self.app.keymap_set_io._child_save, "_recalculate_for_trigger_target", wraps=original_recalculate
            ) as recalculate_spy, patch.object(
                self.app.keymap_set_io._child_save, "_recalculated_existing_rows", wraps=original_recalculated_rows
            ) as rows_spy, patch.object(tkinter.messagebox, "showerror"), patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(self.app, "_set_flash_message"):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))

            resolve_spy.assert_called_once()
            recalculate_spy.assert_called_once()
            rows_spy.assert_called_once()
            self.assertEqual(len(relocation_plans), 1)
            self.assertIs(rows_spy.call_args.kwargs["relocation"], relocation_plans[0])

    def test_empty_existing_trigger_set_is_present_and_cannot_be_skipped_when_relocated(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            keymap = self.app.data["keymaps"][0]
            keymap["triggers"] = []
            trigger_set_source = os.path.join(root, "user", "trigger_sets", "map1.json")
            Path(trigger_set_source).parent.mkdir(parents=True, exist_ok=True)
            self.app.config_service.repository.save_json(trigger_set_source, {"triggers": []})
            keymap[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = trigger_set_source

            split_base = os.path.join(root, "nearby")
            relocation, rows = self._nearby_rows(set_path, split_base)
            self.assertIn((CHILD_TRIGGER_SET, "map1"), relocation.moved)
            row = next(row for row in rows if row.kind == CHILD_TRIGGER_SET)
            self.assertEqual(row.key, "map1")
            self.assertFalse(row.allow_skip)

    def test_nearby_save_writes_sequences_and_default_save_skips_relocation_resolution(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            resolve_relocation = self.app.config_service.resolve_relocation
            save_runtime = self.app.config_service.save_runtime_data
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(
                self.app.config_service, "resolve_relocation", wraps=resolve_relocation
            ) as nearby_resolve_spy, patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as nearby_save_spy, patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency",
                return_value=ACTION_SAVE,
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False
                ))
            nearby_resolve_spy.assert_called_once()
            nearby_save_spy.assert_called_once()
            sequence = self.app.data["keymaps"][0]["triggers"][0]
            stored_sequence = self.app.config_service._resolve_config_relative_path(
                str(sequence[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH]), root
            )
            self.assertEqual(os.path.dirname(stored_sequence), os.path.join(split_base, "sequences"))

            with tempfile.TemporaryDirectory() as default_root:
                self._make_data(default_root)
                default_path = os.path.join(default_root, "outside", "saved.json")
                default_save_runtime = self.app.config_service.save_runtime_data
                with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                    self.app.keymap_set_io, "ask_save_location", return_value="default"
                ), patch.object(
                    self.app.config_service, "resolve_relocation", wraps=resolve_relocation
                ) as default_resolve_spy, patch.object(
                    self.app.config_service, "save_runtime_data", wraps=default_save_runtime
                ) as default_save_spy, patch.object(
                    self.app, "_set_flash_message"
                ):
                    self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                        default_path, flash_message="saved", show_success_dialog=False
                    ))
                default_resolve_spy.assert_not_called()
                default_save_spy.assert_called_once()

    def test_shared_parent_collision_is_shown_as_new_collides_with_save_as_default(self):
        with tempfile.TemporaryDirectory() as root:
            set_path = self._make_data(root)
            split_base = os.path.join(root, "nearby")
            source = self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]
            target = os.path.join(split_base, "keymaps", os.path.basename(source))
            parent_refs = [set_path, os.path.join(root, "other", "profile.json")]
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            self.app.config_service.repository.save_json(target, {"_parent_refs": parent_refs})
            self.assertEqual(judge_share_state(
                self.app.config_service.read_parent_refs(target), set_path,
                target_exists=True, config_service=self.app.config_service, config_root=root,
            ), SHARE_SHARED)

            _relocation, rows = self._nearby_rows(set_path, split_base)

            row = next(row for row in rows if row.kind == CHILD_KEYMAP)
            self.assertEqual(row.share_state, SHARE_NEW_COLLIDES)
            self.assertEqual(row.default_action, ACTION_SAVE_AS)

    def test_second_alias_recalculation_confirms_third_child_and_cancel_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root, two_keymaps=True)
            self.app.data["keymaps"].append({
                "id": "map3", "label": "Map 3", "mappings": {}, "triggers": [],
            })
            for keymap in self.app.data["keymaps"]:
                source = os.path.join(root, "originals", keymap["id"], "x.json")
                keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH] = source
                self.app.config_service.repository.save_json(source, {"id": keymap["id"], "mappings": {}})
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            target = os.path.join(split_base, "keymaps", "x.json")
            alias_a = os.path.join(split_base, "keymaps", "x_2.json")
            alias_b = os.path.join(split_base, "keymaps", "x_3.json")
            self.app.config_service.repository.save_json(target, {"_parent_refs": [save_path]})
            original_bytes = Path(target).read_bytes()
            original_files = {path.relative_to(split_base) for path in Path(split_base).rglob("*") if path.is_file()}

            def choose_alias(rows):
                return {
                    (row.kind, row.key): (ACTION_SAVE_AS, alias_a)
                    if (row.kind, row.key) == (CHILD_KEYMAP, "map1") else (ACTION_SAVE, "")
                    for row in rows
                }

            def confirm_shifted_child(rows):
                expected_key = "map2" if confirm_spy.call_count == 1 else "map3"
                self.assertEqual([(row.kind, row.key, row.target_path) for row in rows], [
                    (CHILD_KEYMAP, expected_key, target),
                ])
                if confirm_spy.call_count == 1:
                    return {(CHILD_KEYMAP, "map2"): (ACTION_SAVE_AS, alias_b)}
                return None

            save_runtime = self.app.config_service.save_runtime_data
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=choose_alias
            ), patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", side_effect=confirm_shifted_child
            ) as confirm_spy, patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as save_spy, patch.object(message_box_module, "showerror"), patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            self.assertEqual(confirm_spy.call_count, 2)
            save_spy.assert_not_called()
            self.assertEqual(Path(target).read_bytes(), original_bytes)
            self.assertEqual(
                {path.relative_to(split_base) for path in Path(split_base).rglob("*") if path.is_file()},
                original_files,
            )
            self.assertFalse(Path(save_path).exists())

    def test_dependency_confirmation_does_not_repeat_same_row_target_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_data(root, two_keymaps=True)
            save_path = os.path.join(root, "outside", "profile.json")
            split_base = os.path.dirname(save_path)
            target = os.path.join(split_base, "keymaps", "x.json")
            alias = os.path.join(split_base, "keymaps", "x_2.json")
            for keymap in self.app.data["keymaps"]:
                source = os.path.join(root, "originals", keymap["id"], "x.json")
                keymap[self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH] = source
                self.app.config_service.repository.save_json(source, {"id": keymap["id"], "mappings": {}})
            self.app.config_service.repository.save_json(target, {"_parent_refs": [save_path]})
            keymap = self.app.data["keymaps"][0]
            trigger = keymap["triggers"][0]
            trigger_source = os.path.join(split_base, "trigger_sets", "map1.json")
            sequence_source = os.path.join(split_base, "sequences", "run.json")
            sequence_alias = os.path.join(split_base, "sequences", "chosen.json")
            keymap[self.app.config_service.INTERNAL_TRIGGER_SET_SOURCE_PATH] = trigger_source
            keymap[INTERNAL_TRIGGER_SET_DIRTY] = True
            trigger[self.app.config_service.INTERNAL_SEQUENCE_SOURCE_PATH] = sequence_source
            trigger["sequence_path"] = sequence_source
            trigger[self.app.config_service.INTERNAL_SEQUENCE_DIRTY] = True
            self.app.config_service.repository.save_json(sequence_source, {"actions": []})
            self.app.config_service.repository.save_json(trigger_source, {
                "triggers": [{"key": "f1", "sequence_path": sequence_source}],
                "_parent_refs": [target, alias, os.path.join(root, "other", "keymap.json")],
            })

            def choose_actions(rows):
                choices = {(row.kind, row.key): (ACTION_SAVE, "") for row in rows}
                parent = next(row for row in rows if (row.kind, row.key) == (CHILD_TRIGGER_SET, "map1"))
                self.assertTrue(parent.allow_skip)
                choices[(CHILD_KEYMAP, "map1")] = (ACTION_SAVE_AS, alias)
                choices[(CHILD_TRIGGER_SET, "map1")] = (ACTION_SKIP, "")
                choices[(CHILD_SEQUENCE, compose_sequence_key("map1", "f1"))] = (ACTION_SAVE_AS, sequence_alias)
                return choices

            def confirm_dependency(**kwargs):
                self.assertEqual(kwargs["trigger_set_row"].share_state, SHARE_SHARED)
                self.assertGreater(confirm_spy.call_count, 0)
                return ACTION_SAVE

            recalculate = self.app.keymap_set_io._child_save._recalculate_for_trigger_target
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ), patch.object(self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", side_effect=choose_actions
            ), patch.object(
                self.app.child_save_dialog, "confirm_recalculated_overwrite", return_value={}
            ) as confirm_spy, patch.object(
                self.app.child_save_dialog, "confirm_trigger_set_dependency", side_effect=confirm_dependency
            ) as dependency_spy, patch.object(
                self.app.keymap_set_io._child_save, "_recalculate_for_trigger_target", wraps=recalculate
            ) as recalculate_spy, patch.object(message_box_module, "showerror"), patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(self.app, "_set_flash_message"):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            dependency_spy.assert_called_once()
            self.assertGreater(recalculate_spy.call_count, 0)
            confirmed_pairs = [
                (row.kind, row.key, self.app.config_service.canonical_path(row.target_path, root))
                for call in confirm_spy.call_args_list for row in call.args[0]
            ]
            self.assertGreater(confirm_spy.call_count, 0)
            self.assertEqual(confirmed_pairs, [
                (CHILD_KEYMAP, "map2", self.app.config_service.canonical_path(target, root)),
            ])
            self.assertTrue(Path(save_path).is_file())

    def test_save_as_nearby_records_child_save_location(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ) as ask_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False, save_as=True,
                ))

            ask_spy.assert_called_once_with()
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "nearby",
            )

    def test_recorded_nearby_overwrite_skips_prompt_and_keeps_existing_children(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "nearby"})
            self.app.keymap_set_path = save_path
            existing_source = self.app.config_service._resolve_config_relative_path(
                str(self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]),
                config_root,
            )
            self.app.data["keymaps"].append({
                "id": "new-map", "label": "New Map", "mappings": {}, "triggers": [],
            })
            dialog_rows = []
            read_record = self.app.config_service.read_child_save_location
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location"
            ) as ask_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: (dialog_rows.extend(rows) or {
                    (row.kind, row.key): (ACTION_SAVE, "") for row in rows
                }),
            ) as child_dialog_spy, patch.object(
                self.app.config_service, "read_child_save_location", wraps=read_record
            ) as read_spy, patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_not_called()
            read_spy.assert_called_once_with(save_path)
            child_dialog_spy.assert_called_once()
            self.assertFalse(any(not row.allow_skip for row in dialog_rows))
            self.assertEqual(
                self.app.config_service._resolve_config_relative_path(
                    str(self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]),
                    config_root,
                ),
                existing_source,
            )
            new_source = self.app.config_service._resolve_config_relative_path(
                str(self.app.data["keymaps"][1][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]),
                config_root,
            )
            self.assertEqual(os.path.dirname(new_source), os.path.join(os.path.dirname(save_path), "keymaps"))
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "nearby",
            )

    def test_recorded_default_overwrite_skips_prompt_and_preserves_record(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "default"})
            self.app.keymap_set_path = save_path
            read_record = self.app.config_service.read_child_save_location
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location"
            ) as ask_spy, patch.object(
                self.app.config_service, "read_child_save_location", wraps=read_record
            ) as read_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_not_called()
            read_spy.assert_called_once_with(save_path)
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "default",
            )

    def test_unrecorded_overwrite_nearby_moves_existing_child_and_records_choice(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"legacy": True})
            self.app.keymap_set_path = save_path
            old_source = self.app.config_service._resolve_config_relative_path(
                str(self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]),
                config_root,
            )
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ) as ask_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_called_once_with()
            moved_source = self.app.config_service._resolve_config_relative_path(
                str(self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_SOURCE_PATH]),
                config_root,
            )
            self.assertNotEqual(moved_source, old_source)
            self.assertEqual(os.path.dirname(moved_source), os.path.join(os.path.dirname(save_path), "keymaps"))
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "nearby",
            )

    def test_dismissed_choice_preserves_or_omits_child_save_record(self) -> None:
        for recorded in ("default", ""):
            with self.subTest(recorded=recorded), tempfile.TemporaryDirectory() as root:
                config_root = os.path.join(root, "config")
                self._make_data(config_root)
                self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
                self.app.paths.config_root = config_root
                save_path = os.path.join(root, "outside", "profile.json")
                initial_payload = {"child_save_location": recorded} if recorded else {"legacy": True}
                self.app.config_service.repository.save_json(save_path, initial_payload)
                if not recorded:
                    self.app.keymap_set_path = save_path
                save_runtime = self.app.config_service.save_runtime_data
                with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                    self.app.keymap_set_io, "ask_save_location", return_value="dismissed"
                ) as ask_spy, patch.object(
                    self.app.child_save_dialog, "ask_child_save_actions",
                    side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
                ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                    self.app, "_set_flash_message"
                ), patch.object(
                    self.app.config_service, "save_runtime_data", wraps=save_runtime
                ) as save_spy:
                    self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                        save_path, flash_message="saved", show_success_dialog=False,
                        save_as=bool(recorded),
                    ))

                ask_spy.assert_called_once_with()
                save_spy.assert_called_once()
                self.assertEqual(save_spy.call_args.kwargs["split_base_dir"], "")
                self.assertFalse(save_spy.call_args.kwargs.get("relocate_existing", False))
                saved_payload = self.app.config_service.repository.load_json(save_path)
                if recorded:
                    self.assertEqual(saved_payload.get("child_save_location"), "default")
                else:
                    self.assertNotIn("child_save_location", saved_payload)

    def test_in_config_root_save_skips_prompt_and_drops_existing_record(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(config_root, "user", "keymap_sets", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "nearby"})
            self.app.keymap_set_path = save_path
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location"
            ) as ask_spy, patch.object(
                self.app.config_service, "read_child_save_location"
            ) as read_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_not_called()
            read_spy.assert_not_called()
            self.assertNotIn(
                "child_save_location", self.app.config_service.repository.load_json(save_path),
            )

    def test_child_save_dialog_abort_keeps_existing_child_save_record(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "default"})
            self.app.keymap_set_path = save_path
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ) as ask_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions", return_value=None
            ) as child_dialog_spy, patch.object(self.app, "_set_flash_message"):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False, save_as=True,
                ))

            ask_spy.assert_called_once_with()
            child_dialog_spy.assert_called_once()
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "default",
            )

    def test_recorded_nearby_overwrite_uses_no_relocation_for_rows_or_writes(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "nearby"})
            self.app.keymap_set_path = save_path
            self.app.data["keymaps"].append({
                "id": "new-map", "label": "New Map", "mappings": {}, "triggers": [],
            })
            save_runtime = self.app.config_service.save_runtime_data
            resolve_targets = self.app.config_service.resolve_child_save_targets
            find_blocked = self.app.config_service.find_dependency_blocked_parents
            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(self.app.keymap_set_io, "ask_save_location") as ask_spy, patch.object(
                self.app.config_service, "resolve_relocation"
            ) as relocation_spy, patch.object(
                self.app.config_service, "resolve_child_save_targets", wraps=resolve_targets
            ) as targets_spy, patch.object(
                self.app.config_service, "find_dependency_blocked_parents", wraps=find_blocked
            ) as blocked_spy, patch.object(
                self.app.config_service, "save_runtime_data", wraps=save_runtime
            ) as save_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(tkinter.messagebox, "showinfo"), patch.object(
                self.app, "_set_flash_message"
            ), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_not_called()
            relocation_spy.assert_not_called()
            for spy in (targets_spy, blocked_spy, save_spy):
                self.assertGreater(spy.call_count, 0)
                self.assertFalse(any(
                    call.kwargs.get("relocate_existing") is True
                    for call in spy.call_args_list
                ))

    def test_recorded_default_child_write_failure_does_not_change_record(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            self.app.config_service.repository.save_json(save_path, {"child_save_location": "default"})
            self.app.keymap_set_path = save_path
            self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY] = True
            original_save_json = self.app.config_service.repository.save_json

            def fail_child_write(path: str, payload: object) -> None:
                if os.path.basename(os.path.dirname(path)) in {"keymaps", "trigger_sets", "sequences"}:
                    raise OSError("simulated child write failure")
                original_save_json(path, payload)

            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(self.app.keymap_set_io, "ask_save_location") as ask_spy, patch.object(
                self.app.config_service.repository, "save_json", side_effect=fail_child_write
            ) as save_json_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(message_box_module, "showerror"), patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(self.app, "_set_flash_message"), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False,
                ))

            ask_spy.assert_not_called()
            self.assertGreater(save_json_spy.call_count, 0)
            self.assertTrue(any(
                os.path.basename(os.path.dirname(call.args[0])) in {"keymaps", "trigger_sets", "sequences"}
                for call in save_json_spy.call_args_list
            ))
            self.assertEqual(
                self.app.config_service.repository.load_json(save_path).get("child_save_location"),
                "default",
            )

    def test_loaded_keymap_set_does_not_expose_record_or_dirty_export(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            save_path = self._make_data(config_root)
            payload = self.app.config_service.repository.load_json(save_path)
            payload["child_save_location"] = "nearby"
            self.app.config_service.repository.save_json(save_path, payload)
            with patch.object(message_box_module, "showinfo"), patch.object(
                message_box_module, "showerror"
            ) as showerror_spy, patch.object(self.app, "_set_flash_message"):
                self.assertEqual(
                    self.app.keymap_set_io.load_keymap_set_path(save_path),
                    "ok",
                )
            showerror_spy.assert_not_called()

            self.assertNotIn("child_save_location", self.app.data)
            self.assertFalse(self.app.dirty_tracker.has_unsaved_changes())
            export_path = os.path.join(root, "export.json")
            self.app.config_service.export_runtime_data(export_path, self.app.data)
            self.assertNotIn(
                "child_save_location",
                self.app.config_service.repository.load_json(export_path),
            )


    def test_save_as_nearby_child_write_failure_does_not_change_recorded_default(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            config_root = os.path.join(root, "config")
            self._make_data(config_root)
            self.addCleanup(setattr, self.app.paths, "config_root", self.app.paths.config_root)
            self.app.paths.config_root = config_root
            save_path = os.path.join(root, "outside", "profile.json")
            initial_payload = {"child_save_location": "default"}
            self.app.config_service.repository.save_json(save_path, initial_payload)
            self.app.keymap_set_path = save_path
            self.app.data["keymaps"][0][self.app.config_service.INTERNAL_KEYMAP_DIRTY] = True
            original_save_json = self.app.config_service.repository.save_json

            def fail_child_write(path: str, payload: object) -> None:
                if os.path.basename(os.path.dirname(path)) in {"keymaps", "trigger_sets", "sequences"}:
                    raise OSError("simulated child write failure")
                original_save_json(path, payload)

            with patch.object(self.app.paths, "normalize_keymap_set_save_path", side_effect=lambda value: value), patch.object(
                self.app.paths, "is_within_config_root", return_value=False
            ), patch.object(
                self.app.keymap_set_io, "ask_save_location", return_value="nearby"
            ) as ask_spy, patch.object(
                self.app.child_save_dialog, "ask_child_save_actions",
                side_effect=lambda rows: {(row.kind, row.key): (ACTION_SAVE, "") for row in rows},
            ), patch.object(
                self.app.config_service.repository, "save_json", side_effect=fail_child_write
            ) as save_json_spy, patch.object(message_box_module, "showerror"), patch.object(
                tkinter.messagebox, "showinfo"
            ), patch.object(self.app, "_set_flash_message"), patch.object(
                child_save_dialog_module.ChildSaveDialog,
                "confirm_trigger_set_dependency", return_value=ACTION_SAVE,
            ):
                self.assertFalse(self.app.keymap_set_io.save_keymap_set_to(
                    save_path, flash_message="saved", show_success_dialog=False, save_as=True,
                ))

            ask_spy.assert_called_once_with()
            self.assertGreater(save_json_spy.call_count, 0)
            self.assertTrue(any(
                os.path.basename(os.path.dirname(call.args[0])) in {"keymaps", "trigger_sets", "sequences"}
                for call in save_json_spy.call_args_list
            ))
            self.assertFalse(any(call.args[0] == save_path for call in save_json_spy.call_args_list))
            self.assertEqual(self.app.config_service.repository.load_json(save_path), initial_payload)
