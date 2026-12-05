# task_05d_final_review_application_fixes

## 目的

完了判定前レビューの指摘のうち、application の 4 件を直す（暫定 69 v0.9 §3.1・§5・§5.1・受け入れ条件 8h・8i・8k）。
**application 限定（`save_plan_execution.py`・`split_payloads.py`・`keymap_save_plan.py`・`child_file_io.py`）。presentation は task_05e。JSON スキーマは変えない。文言は足さない。**

## 対象範囲（application 限定）

### Codex 1: 親を書かない、別名保存した子の旧パスを K へ（§3.1・8h）

- `save_plan_execution._validate_destination_overlaps`（`:549-`）の K（`skipped_sources`）に、次の子の元の source_path を足す。
  - 対象は、別名保存（`ACTION_SAVE_AS`）で、かつ直接の親をこの保存で書かない（payload で `skip`）子。
  - 出力シーケンスの親は、同じトリガーセット（payload の `trigger_sets` の `key` = 合成キーの先頭）。
  - トリガーセットの親は、`parent_ids` のキーマップのどれか。payload の `keymaps` で `skip` のものが 1 つでもあれば、旧パスを足す。
  - 親が payload に無い場合（個別保存で絞り込みの外にいる親）は、書かない親として扱う。
- 親も書く場合は足さない（旧パスの再利用を認める）。キーマップの親は構成セット本体で、構成セットの保存では必ず書くので対象外。
- 判定に必要な情報（子の action が別名保存か・元の source_path）が payload の項目に無ければ、`split_payloads.py` の payload の項目に最小限で足す。何を足したかを報告する。
- 関数が長くなるなら、旧パスを集める補助関数に分ける。

### Codex 3: 構成セットの履歴を W へ（§3.1・§5.1・8i）

- 履歴のパスは `keymap_set_history.history_absolute_path(service, config_root=...)` で得る。
- これを W に足す場所:
  - 構成セットの保存: `save_plan_execution.py:109-111` の `destinations`
  - プレビューの検証: `preview_child_payloads` の経路。同じ `destinations` を通っていればそのまま
  - キーマップを保存: `keymap_save_plan._validate_keymap_save_plan` の `additional_destination_paths`
  - トリガーセットを保存: `child_file_io._validate_trigger_set_destinations`
  - 出力シーケンスを保存: `child_file_io._validate_sequence_destination`
- 構成セット本体・startup と同じく、`destination_duplicate` で中止する。

### Codex 4・deep 9: キーマップの明示先を常に先に使用済みにする（§5・8k）

- `split_payloads.py:383-384` の `if relocate_existing and keymaps_dir:` の条件を外し、トリガーセットと出力シーケンス（`:59-60`）と同じく、常に `_used_save_as_paths(..., CHILD_KEYMAP)` を `used_relative_paths` へ入れる。
- 既存テストの採番の期待値が変わる場合は、変えずに `ファイル:行` と理由を報告する。

### deep 1: キーマップを保存の依存の親の検証にも予約を（§5.1）

- `keymap_save_plan.py:101-104` の `find_dependency_blocked_parents` の呼び出しに、`reservation_runtime=reservation_runtime` を渡す。

### テスト（新規 `tests/test_final_review_application_fixes.py`）

`tests/test_save_destination_overlap.py`（構成セットの保存の `reject` の手本）と `tests/test_individual_save_protects_keymap_set.py` の setUp を手本にしてよい。
1. 8h: 構成セットの保存。出力シーケンス B を別名保存し、親のトリガーセットを SKIP にする（`allow_deferred_index=True`）。他の出力シーケンス A の別名保存先に B の元のパスを選ぶと、`destination_overlaps_unsaved_child` で中止し、何も書かない。親のトリガーセットも保存するときは中止しない。
2. 8h（トリガーセット）: トリガーセット T を別名保存し、親のキーマップを SKIP にする。他のトリガーセットの別名保存先に T の元のパスを選ぶと中止する。
3. 8i: 構成セットの保存の子の別名保存先に `keymap_set_history.json` を選ぶと、`destination_duplicate` で中止する。キーマップを保存・トリガーセットを保存・出力シーケンスを保存の 3 経路でも同じ（subTest でよい）。
4. 8k: 付け替えの無い構成セットの保存。キーマップ A の明示先に新しいキーマップ B の採番の候補（`resolve_child_save_targets` で求めた B の保存先）を選ぶ。B を先に置いても後に置いても、A がその明示先を取り、B は `_2` 等へずれ、中止しない。
5. deep 1: `_validate_keymap_save_plan`（または `save_keymap_with_plan`）で、`reservation_runtime` を渡したとき、出力シーケンスが予約で `_2` へずれる場面で、親のトリガーセットが SKIP のままなら `trigger_set_save_required` で中止する。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` と理由を報告する。
- 関数はおおむね 30 行以内。互換の工夫や未使用の旧関数を残さない。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §3.1・§5・§5.1（v0.9 の追記）・§8 の 8h〜8k
2. `keyseq/application/config_service/save_plan_execution.py:80-130`・`:500-615`
3. `keyseq/application/config_service/split_payloads.py:40-80`・`:290-310`（trigger_set の payload）・`:370-420`・`:500-530`（sequence の payload）
4. `keyseq/application/config_service/keymap_save_plan.py`（全体）
5. `keyseq/application/config_service/child_file_io.py:60-110`・`:190-215`
6. `keyseq/application/config_service/keymap_set_history.py:12-20`
7. テストの手本: `tests/test_save_destination_overlap.py:1-160`・`tests/test_individual_save_protects_keymap_set.py`

## 含まない

- presentation の再確認とラベルの戻し（task_05e）
- 正本反映・文書の修正（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_final_review_application_fixes -v` が全件 pass
- `../../../.venv/bin/python -m unittest tests.test_save_destination_overlap tests.test_child_path_reservation tests.test_per_keymap_bulk_save tests.test_individual_save_reservation tests.test_save_nearby_relocation` が全件 pass
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_05c 後 = 2396 件 + 新規）
- tests_ui の保存系（`test_save_nearby_relocation_rows`・`test_config_io_characterization`・`test_config_io_characterization_keymap_set_startup`・`test_save_unlisted_rows_and_recheck`・`test_individual_save_recheck`・`test_integration_review_fixes_ui`）を 1 本ずつ流して全件 pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
