# task_02_trigger_set_imported

## 目的

トリガーセットの「読み込んだもの」の印（`DirtyStateTracker.trigger_set_imported` と runtime の内部キー `_trigger_set_imported`）を削除する。
書く・運ぶ・消すだけで、値で動作を変える所が無い（phase.md の表）。
**domain / application / presentation にまたがる・挙動不変・保存するファイルの内容は不変（内部キーは元から保存されない）。**
正本は `data_schema/5_08_02_runtime_internal_keys.md:7`・`data_schema.md:886,959` から印の名前を外す（メインが行う・ユーザー承認 2026-12-11）。

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/domain/keymap_triggers.py:15`・`keyseq/domain/config.py:450,474`
- 定数 `INTERNAL_TRIGGER_SET_IMPORTED` と、`ensure_config_compatibility` の import・残す内部キーの列から削除。列をほどく `_normalize_keymap_compat_fields` / `_normalize_keymaps`（357・359・369・387 行）も 3 つ組に合わせる

### `keyseq/application/config_service/__init__.py`
- import（29 行）と、保存用に内部キーを外す列（646 行）から削除
- `load_keymap_file` の `trigger_set_cache` の型を 4 つ組 `tuple[list[dict[str, Any]], list[str] | None, str, bool | None]` にする

### `keyseq/application/config_service/split_loading.py`
- `attach_trigger_set`（382 行）と型の別名 `TriggerSetCache`・キャッシュを作る / 読む所（396・397 行）を 4 つ組（triggers, refs, source_path, dirty）にし、`if imported is not None:` の 2 行（402〜403 行）と import を削除

### `keyseq/application/config_service/keymap_save_plan.py:193`
- `member[INTERNAL_TRIGGER_SET_IMPORTED] = False` と import を削除

### `keyseq/presentation/controllers/dirty_state.py`
- `trigger_set_imported` のプロパティと setter（49〜55 行）・`reset_trigger_set_state`（63 行）/ `sync_trigger_set_source_path_from_data`（69 行）/ `clear_individual_dirty_flags`（155 行）の中の扱い・import（7 行）を削除

### `keyseq/presentation/controllers/config_io/`
- `keymap_set_io.py:491`・`trigger_set_file_io.py:149,319` の代入を削除
- `trigger_set_file_io.py:324` の引き継ぎと import を削除
- `keymap_file_io.py:313` のキャッシュの 5 つ目と import（22 行）を削除

### テスト（印の設定・確認の行だけを外し、他の確認は残す）
- `tests/test_dirty_state.py:72,79,99,110,116`
- `tests/test_per_keymap_bulk_save.py:19`（import）・`:370`・`:380`・`:439,450,456`
- `tests/test_child_save_rows.py:8`（import）・`:301`
- `tests/test_per_keymap_triggers_load.py:46,370`（内部キーの辞書から `_trigger_set_imported` を外す）
- `tests_ui/test_config_io_characterization.py:251,852,1436,1468,1602`
- `tests_ui/test_config_io_characterization_keymap_set_startup.py:236,722,737,1267,1284,1387,1411`
- `tests_ui/test_final_review_presentation_fixes.py:56`・`test_import_os_adaptation_flow.py:48`・`test_individual_save_recheck.py:56`・`test_integration_review_fixes_ui.py:53`・`test_save_nearby_relocation_rows.py:74`・`test_save_unlisted_rows_and_recheck.py:56`

### 設計メモ / 制約

- **名前が似た別物を消さない**: `INTERNAL_KEYMAP_IMPORTED` / `INTERNAL_SEQUENCE_IMPORTED` と、読み込み関数の `imported` 引数は使われている
- 隣の `trigger_set_dirty`・保存先・親の参照の扱いは変えない

## 読むファイル

- 上に書いた各ファイルの該当行の前後と、`keyseq/presentation/controllers/dirty_state.py`（全体）・`keyseq/application/config_service/split_loading.py:30-50`・`:185-260`・`:285-410`

## 含まない

- キーマップ・シーケンスの `_imported`・他のデッドコード
- 文書・記録の更新（メインが行う）

## 確認

- verifier: `python -m compileall -q keyseq tests tests_ui` / `python -m unittest discover -s tests`（失敗は既知の 39 件だけ・件数は task_01 で消した `CanMoveTest` の 4 件分だけ減る = 2658）/ `python -m unittest discover -s tests_ui`（失敗は既知の 2 件だけ・1665 件から減らない）
- `grep -rniE "trigger_set_imported" keyseq tests tests_ui --include=*.py` と `grep -n imported_key keyseq/domain/config.py` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（挙動不変・保存の内容は既存のテストで確かめる）。
- 記録（メイン）: `codebase_map.md` の runtime の形の行から `_imported` を外す・`deferred_tasks.md` から片付けた項目と古くなった項目を消す・decisions_archive/100・decisions.md の索引・current.md・`/refactor_check` は挙動不変のデッドコード整理のためスキップ・`/save_state` → `/save_handoff`。
