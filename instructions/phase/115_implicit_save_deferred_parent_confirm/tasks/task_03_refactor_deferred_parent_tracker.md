# task_03_refactor_deferred_parent_tracker

## 目的

[提案書 38](../../../modified_proposal/38_refactor_deferred_parent_tracker.md) の項目 1 を実施する（2026-12-19 ユーザー判断・phase 115 内で実施）。`keymap_set_io.py` から、見送った親の持ち越しと確認（正本 §5.8.6 の「見送りの持ち越しと、保存確認での確認」）を兄弟モジュールへ移す。
**挙動不変（移動のみ）。presentation 限定・文言・戻り値・正本は変えない。**

## 対象範囲（presentation・移動のみ）

### 新規 `keyseq/presentation/controllers/config_io/keymap_set_deferred_parents.py`

- `DeferredParentTracker` を置く（兄弟モジュール。テストがモジュールの属性を差し替えるためパッケージ化しない・提案書 32 と同じ）。
- 移すもの（中身は変えない）: 状態 `_deferred_parents`・`_deferred_flash`、`_remove_resolved_deferred_parents`・`_deferred_parent_name`・`_remember_deferred_parent`・`_deferred_notice`・`_replay_deferred_flash`、`confirm_save_if_dirty` の中の確認の窓（未解消の刈り取り → 並べる → `ask_choice` → 「やめる」で出し直す）。
- 公開するメソッドの目安: `clear()`・`record_save(deferred_parents, *, completion, had_notice, failure_reason)`（今の `save_keymap_set_to` の刈り取り → 覚える → 出し直す文を覚える）・`confirm_continue(action_name) -> bool`・`notice(parents) -> str`（静的。`save_keymap_set_to` の通知の選び方からも使う）。名前は実装に合わせて変えてよい。
- `choice_dialog` はモジュール経由で呼ぶ（`choice_dialog.ask_choice(...)`。テストが差し替えるため）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `__init__` で `self._deferred = DeferredParentTracker(app)`。上の移したものを消し、呼び出しを置き換える（`confirm_save_if_dirty` の保存の後・`save_keymap_set_to` の通知と成功時・`_start_new_data`・`restore_default`・`apply_loaded_data_to_ui`）。
- 使わなくなった import を消す。

### テスト（`tests_ui/test_keymap_set_deferred_parent_confirm.py`・`tests/test_per_keymap_bulk_save.py`）

- 私的属性（`io._deferred_parents`・`io._deferred_flash`・移したメソッド）を直に触るところを、移した先（例: `io._deferred._deferred_parents`）へ書き換える。**期待値・場合は変えない。**
- `choice_dialog.ask_choice` の差し替え先が新しいモジュールから呼ばれても効くことを確かめる（`patch` の対象のモジュールの属性を必要なら直す）。

## 読むファイル

1. `instructions/modified_proposal/38_refactor_deferred_parent_tracker.md`
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象・全体）
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:1-60`（兄弟モジュールの手本）
4. `tests_ui/test_keymap_set_deferred_parent_confirm.py`（編集対象・全体）
5. `tests/test_per_keymap_bulk_save.py:1230-1330`（見送りのテスト）

## 含まない

- 挙動・文言・正本の変更。M3 の表示名の組み立ての共通化（`deferred_tasks.md` へ送った）。保留したレビューの指摘。

## 確認

- verifier: `compileall -q keyseq`・`tests_ui.test_keymap_set_deferred_parent_confirm`・`tests.test_per_keymap_bulk_save`・`tests.test_app_on_close`・`tests_ui.test_config_io_characterization_keymap_set_startup -k confirm_save_if_dirty -k save_keymap_set`・`tests` 全体が pass（移動の前と同じ件数）
- `keymap_set_io.py` がおおむね 500 行。新しいモジュールは 300 行以内

## 完了条件

- 上記確認 pass・**reviewer 採用**。
