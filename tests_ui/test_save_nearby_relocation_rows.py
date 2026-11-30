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
    CHILD_KEYMAP,
    CHILD_SEQUENCE,
    CHILD_TRIGGER_SET,
)
from keyseq.presentation import app as app_module
from keyseq.presentation import message_box as message_box_module
from keyseq.presentation import modal as modal_module
from keyseq.presentation.controllers.config_io import child_save_dialog as child_save_dialog_module
from keyseq.presentation.controllers.config_io.child_save_rows import (
    SHARE_NEW_COLLIDES,
    collect_child_save_rows,
)
from keyseq.shared.i18n import fix_language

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
                self.app.keymap_set_io, "choose_split_base_dir_for_keymap_set", return_value=split_base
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
                    self.app.keymap_set_io, "choose_split_base_dir_for_keymap_set", return_value=""
                ), patch.object(
                    self.app.config_service, "save_runtime_data", wraps=default_save_runtime
                ) as default_save_spy, patch.object(
                    self.app, "_set_flash_message"
                ):
                    self.assertTrue(self.app.keymap_set_io.save_keymap_set_to(
                        default_path, flash_message="saved", show_success_dialog=False
                    ))
                self.assertFalse(default_save_spy.call_args.kwargs.get("relocate_existing", False))

