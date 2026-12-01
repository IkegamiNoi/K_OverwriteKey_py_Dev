# task_05_refactor

## 目的

[提案書 32](../../../modified_proposal/32_refactor_keymap_set_child_save_collection.md) を実施する（ユーザー 2026-12-02「phase 88 で実施」）。
`keymap_set_io.py`（886 行）から、子ファイル保存の計画の収集・計算し直し・依存の確認を別クラスへ移す。
**挙動不変・presentation の `config_io/` 限定・application / domain / JSON は不変・文言は不変**。

### 提案書からの変更（修正して採用）

提案書の「`config_io/keymap_set_io/` パッケージにする」は採らず、**同じフォルダに兄弟モジュールを足す**。
テストが `patch("keyseq.presentation.controllers.config_io.keymap_set_io.messagebox.showinfo")` や
`keymap_set_io_module.filedialog` のようにモジュールの属性を差し替えており、パッケージ化すると差し替え先が変わるため。
同じフォルダには既に `child_save_plan.py`・`save_target_snapshot.py` などの補助モジュールが並んでいる。

## 対象範囲（presentation/controllers/config_io のみ）

### 新規 `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`

- `class KeymapSetChildSaveCollector:` `__init__(self, app)` で `self._app = app`。
- `keymap_set_io.py` の次のメソッドを**名前・引数・中身を変えずに**移す（`:243-639` 付近）:
  `_collect_child_save_plan` / `_blocked_parents` / `_build_plan` / `_collect_rows_and_targets` / `_recalculate_for_trigger_target` /
  `_rebuild_plan_with_targets` / `_confirm_recalculated_overwrites` / `_defaulted_save_as_rows` / `_recalculated_overwrite_rows` /
  `_recalculated_choice` / `_selected_recalculated_choice` / `_recalculated_existing_rows` / `_recalculation_notice` /
  `_relocation_targets_changed` / `_trigger_target_changed` / `_dependency_parent_row` / `_has_source_path` / `_blocked_labels`。
- import は移したメソッドが使うものだけ（`keymap_set_io.py` から使われなくなった import は消す）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `__init__` で `self._child_save = KeymapSetChildSaveCollector(app)`。
- `save_keymap_set_to` からの呼び出し `self._collect_child_save_plan(...)` と `self._blocked_parents(...)` を `self._child_save.…` に変える。
  **`KeymapSetIo` に転送用のメソッドを残さない**（恒久の互換レイヤー禁止・`.claude/rules/file_organization_rules.md`）。
- 残すもの: `_show_save_target_changed` / `_skipped_dirty_children` / `_clear_saved_child_dirty_flags` / `_is_skipped`（保存後の印）と、それ以外の既存メソッド。

### テストの差し替え先の修正（期待値は変えない）

次のテストは `KeymapSetIo` のインスタンスの上記メソッドを呼ぶ / 差し替える。`<io>._child_save.<メソッド>` に変える:

- `tests/test_per_keymap_bulk_save.py:246`（`_trigger_target_changed`）・`:979-980`（`_has_source_path`）
- `tests_ui/test_save_nearby_relocation_rows.py:457-476`・`:682-692`（`_recalculated_existing_rows`・`_recalculate_for_trigger_target` の `wraps` 付き `patch.object`）
- `tests_ui/test_keymap_set_save_abort.py:87-113`（`_collect_rows_and_targets`・`_build_plan`・`_blocked_parents`・`_dependency_parent_row` の差し替え）
- 上のほかに `_collect_child_save_plan` などを `KeymapSetIo` から呼ぶ / 差し替えるテストがあれば同じく直す（`grep -rn "_collect_child_save_plan" tests tests_ui` で 8 ファイル。差し替える対象のオブジェクトだけを変え、期待値・手順は変えない）

### 設計メモ / 制約

- メソッドの中身は変えない（`self._app` はそのまま使える）。移したメソッドどうしの `self.` 呼び出しもそのまま。
- `codebase_map.md` の更新は main が行う（このタスクの実装範囲外）。

## 読むファイル

- `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象・全体）
- 上に挙げたテストの該当行
- `instructions/modified_proposal/32_refactor_keymap_set_child_save_collection.md`

## 含まない

- メソッドの分割・名前の変更・`relocate_existing` の条件つき展開の整理（H5 除外）・`split_payloads.py` の分割
- 挙動・文言の変更

## 確認

- `compileall` clean / `tests` 2343（skip 35）/ tests_ui モジュール指定: `test_save_nearby_relocation_rows`・`test_keymap_set_save_abort`・`test_app_ui_flows`・`test_config_io_characterization`・
  `test_config_io_characterization_keymap_set_startup`・`test_keymap_set_history_record`・`test_reference_cleanup_flow`・`test_keymap_set_history_flow`・`test_capture_hook_entries`・`test_pane_window_width_persistence` / smoke pass
- `keymap_set_io.py` と新しいファイルがそれぞれ 500 行未満

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は不要（挙動不変）。
