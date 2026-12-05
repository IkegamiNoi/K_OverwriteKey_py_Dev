# task_04b_individual_save_recheck

## 目的

task_04 の presentation 側（暫定 69 v0.5 §5.1・受け入れ条件 §8-6・§8-8b）。個別保存の 2 経路（キーマップを保存・トリガーセットを保存）で:
- 行の組み立て・最終の保存先の計算・書き込みに、絞り込み前の runtime（`self._app.data`）を予約の元として渡す（task_04 の `reservation_runtime`）。
- 確認後のずれの再確認: 表示した保存先から**既存ファイルへずれた「保存」の行**を、書く前に §5.8.5 の再計算後の上書き確認（`child_save_dialog.confirm_recalculated_overwrite`）へ回す。

**presentation 限定（`keymap_file_io.py` / `trigger_set_file_io.py`。共通化が要るなら `config_io/` 内の新しい小さなモジュール 1 つまで）。application・構成セットの保存の収集（`keymap_set_child_save_collection.py`）・JSON スキーマは不変。文言の追加なし。**

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/config_io/keymap_file_io.py`

- `_collect_keymap_save_plan`（`:141-`）の `resolve_child_save_targets` と、`_save_keymap_file`（`:124-`）の `save_keymap_file` に `reservation_runtime=self._app.data` を渡す（絞り込んだ `runtime_data` はそのまま行・payload の対象）。
- 計画を組んだ後（`build_save_plan` の後・`_save_required_trigger_sets` の前後どちらが自然かは実装者が判断）、`reservation_runtime` つきで計画の最終の保存先を解決し、行の `target_path` と比べる。
  action が保存（`ACTION_SAVE`）で、保存先がずれ、ずれ先が既存ファイルの行があれば、ずれ先を `target_path` にした行（`build_row` で作り直す。手本 = `keymap_set_child_save_collection._recalculated_existing_rows`）で `confirm_recalculated_overwrite` を呼ぶ。
  - 戻り値が None → 保存を取り消す（何も書かない・既存の取り消しの通知）。
  - 置き換え（選択の上書き）が返ったら計画を作り直して再び比べる。繰り返しは行の数 + 1 回まで（§5.8.5 と同じ上限。確認済みの「行 × 保存先」は再度聞かない）。
  - ずれ先が存在しない・共有でない（`SHARE_SOLE`）行は聞かない（構成セットの保存の `_recalculated_overwrite_rows` と同じ条件）。

### `keyseq/presentation/controllers/config_io/trigger_set_file_io.py`

- `_collect_sequence_save_plan`（`:156-`）の `resolve_child_save_targets` に `reservation_runtime=self._app.data` を渡す（`scoped_data` は行の対象のまま）。
- 計画を組んだ後、上と同じ再確認を行う（出力シーケンスの行。行の key は `sequence_row_token` 形式・targets の key は `compose_sequence_key` 形式である点に注意）。
- application の `save_trigger_set_file` は task_04 で全体の `data` から予約と照合を作るので、呼び出し（`_save_trigger_set`）は変えない。

### 共通化（任意）

- 2 経路で同じ再確認のループを書くなら、`keyseq/presentation/controllers/config_io/` に小さなモジュールを 1 つ作って共有してよい（構成セットの保存の収集クラスは変えない・そこから流用するなら関数を移さず手本として写す）。

### テスト（新規 `tests_ui/test_individual_save_recheck.py`）

`tests_ui/test_save_unlisted_rows_and_recheck.py` の setUp（`paths.is_within_config_root` などの差し替え・`fix_language("ja")`）を手本にしてよい。
1. §8-8b キーマップを保存: 別名保存の指定で、新しい出力シーケンスの保存先が表示から既存ファイル（runtime の子ではないファイル）へずれると `confirm_recalculated_overwrite` が 1 回呼ばれ、取り消すと何も書かない。
2. §8-8b トリガーセットを保存: 同じ（出力シーケンスの行）。
3. §8-6 キーマップを保存: 新しい出力シーケンスが他のキーマップの既存の出力シーケンスのファイル名を取らない（表示の保存先が `_2` 等・保存後に他のキーマップのファイルの中身が不変）。
4. ずれが無い・ずれ先が存在しないときは確認が出ない（2 経路とも）。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら変えずに `ファイル:行` と理由を報告する。テストのスタブが新しい引数・呼び出しに対応していないだけなら、期待値を変えない範囲でスタブを足してよい（何を足したか報告する）。
- 関数はおおむね 30 行以内。互換の工夫・未使用の旧関数を残さない。既存の日本語のコメントを書き換えない。ソースに日本語の文言を書かない。
- task_04 の reviewer の任意指摘（application の非公開関数の公開名化ほか）は本タスクに含めない（application 不変）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §4・§5.1（`:104-137`）
2. `keyseq/presentation/controllers/config_io/keymap_file_io.py`（全体・編集対象）
3. `keyseq/presentation/controllers/config_io/trigger_set_file_io.py`（全体・編集対象）
4. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:230-345`（再確認の手本: `_confirm_recalculated_overwrites`・`_recalculated_existing_rows`・`_recalculated_overwrite_rows`）
5. `tests_ui/test_save_unlisted_rows_and_recheck.py:1-120`（テストの手本）

## 含まない

- application の変更（task_04 で済）
- 構成セットの保存の収集の変更（task_03 で済）
- 個別保存の一覧外の行の判定（§3.6 は構成セットの保存の規定）
- 統合確認・目視（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests_ui.test_individual_save_recheck -v` が全件 pass
- `tests_ui.test_config_io_characterization`（54 件）・`tests_ui.test_config_io_characterization_keymap_set_startup`（69 件）・`tests_ui.test_save_unlisted_rows_and_recheck`・`tests_ui.test_keymap_set_save_abort` を 1 本ずつ流して全件 pass
- `grep -l "keymap_file_io\|trigger_set_file_io\|save_keymap_to_path\|save_trigger_set_to_path" tests_ui/*.py` で選んだモジュールを 1 本ずつ流して全件 pass
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_04 後 = 2385 件）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
