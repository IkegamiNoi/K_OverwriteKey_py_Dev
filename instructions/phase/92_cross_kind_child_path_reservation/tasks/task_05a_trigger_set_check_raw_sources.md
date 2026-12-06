# task_05a_trigger_set_check_raw_sources

## 目的

phase 92 の完了判定前の Codex 敵対的レビューの指摘 1（高・task_04a で入った退行）を直す（ユーザー判断 2026-12-06 = 推奨どおり）。
トリガーセットの個別保存の照合（`_validate_trigger_set_destinations`）が正規化後の runtime だけから K を作るため、正規化で落ちる入力の項目（ID が文字列でないキーマップなど）の source_path が K から外れ、そのファイルへの書き込みが中止されなくなった。phase 92 の前は生の入力で照合していたので中止していた。
**application 限定**（`child_file_io.py`）とテスト 1 件。予約・採番・presentation・正本は変えない。

## 対象範囲（application 限定）

### `keyseq/application/config_service/child_file_io.py` の `save_trigger_set_file` / `_validate_trigger_set_destinations`

- 照合の K（保存する構成セット以外の子の source_path）は、**生の入力 `data` の子からも集める**。正規化後の runtime から集めた元パスと合わせる（重複はかまわない）。
- 「保存する構成セット」（K から外す持ち主のグループ）の判断は、今の正規化後の持ち主（task_04a の C2）のまま。生の入力の側で持ち主のグループを見分けるときは、ID を `normalize_identifier` でそろえて比べる（文字列でない ID は持ち主ではない＝K に残す）。
- 予約（`_trigger_set_save_reservations`）は変えない（文字列でない ID は予約しない規定のまま）。

### テスト（`tests/test_trigger_set_individual_save_cross_kind.py` の末尾に 1 件）

- 有効な持ち主のキーマップに加えて、`id` が数値（例: `23`）で `_keymap_source_path` = P を持つキーマップの項目を含む data で `save_trigger_set_file` を呼び、配下の出力シーケンスの別名保存先に P を選ぶ → `SavePlanError`（文言 `destination_overlaps_unsaved_child` を確かめる）・P の中身が変わらない・ほかに何も書かれない。

### 設計メモ / 制約

- phase 92 より前からある既存テストと、このフェーズで作ったテストの期待値は変えない（task_04a のテスト 2〜4 が通り続けること）。

## 読むファイル

- `keyseq/application/config_service/child_file_io.py:125-260`（編集対象）
- `keyseq/application/config_service/save_plan_execution.py:617-631`（`outside_child_source_paths`）
- `keyseq/domain/config.py:127-129`・`:390-440`（ID の正規化と、正規化で落ちる項目）
- `tests/test_trigger_set_individual_save_cross_kind.py`（末尾のテストの組み立て）

## 含まない

- 一時ファイル名の固定（idea_85・Codex 指摘 2）
- 表示側（`individual_save_recheck.resolve_targets`）の予約の runtime の正規化
- 正本の文言（task_05）

## 確認

- `-m unittest tests.test_trigger_set_individual_save_cross_kind tests.test_cross_kind_child_path_reservation tests.test_individual_sequence_save_cross_kind` が全 pass
- `-m unittest discover -s tests` が全 pass（基準 2444 件 + 1）
- tests_ui 3 モジュール（`test_trigger_set_recheck_keymap_rows`・`test_individual_save_recheck`・`test_individual_save_destination_kind`）と smoke が OK
- 差分が `child_file_io.py` と上のテストファイルだけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。
