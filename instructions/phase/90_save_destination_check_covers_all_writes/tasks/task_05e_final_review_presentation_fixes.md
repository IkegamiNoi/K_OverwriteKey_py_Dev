# task_05e_final_review_presentation_fixes

## 目的

完了判定前レビューの指摘のうち、presentation の 2 件を直す（暫定 69 v0.9 §4・§5.1・受け入れ条件 8j）。
**presentation 限定（`keymap_set_child_save_collection.py`・`individual_save_recheck.py`・`sequence_file_io.py`。必要なら `child_save_plan.py`）。application は変えない（task_05d）。JSON スキーマは変えない。文言は足さない。**

## 対象範囲（presentation 限定）

### Codex 2: 一覧に出ない行も再確認の対象にする（§4・8j）

- 構成セットの保存（`keymap_set_child_save_collection.py` の `_confirm_recalculated_overwrites`・`_recalculated_existing_rows`・`:240-` 付近）と、個別保存（`individual_save_recheck.confirm_recalculated_overwrites`）を直す。
  - 今は、一覧に出ている行（`rows`）だけを見て、確認に回すかを決めている。
  - 直した後は、最終の計画（`plan.entries`）で `ACTION_SAVE` になった一覧外の子も見る。次の 2 つを両方満たす子は、確認に回す。
    - 保存先（`targets[child_id]`）が実在する。
    - 保存先が自分の元の source_path（`_original_source_paths` / `original_source_paths`）と同じファイルでない。
  - 確認に出す行は、`build_row` で作る（手本は `_recalculated_existing_rows`）。`display_name` には、一覧の行の作り方（`collect_child_save_rows`）と同じ名前を使う。名前の作り方が他に無ければ、`child_save_rows` 側の既存の関数を使う。
- 確認の戻り値の扱いは、一覧の行と同じにする。
  - 取り消し（None）なら、何も書かない。
  - 選択が返ったら、計画を作り直す。
  - 上限（行の数 + 1）・確認済みの「行 × 保存先」を再度聞かない扱い・`SHARE_SOLE` の除外も、一覧の行と同じ。一覧外の行も上限の数に含める。
- 一覧外の行で、元のパスが実在して `ACTION_SKIP` になったものは対象外（§3.6）。

### deep 2: 出力シーケンスの別名保存の中止でラベルを戻す（§5.1）

- `sequence_file_io.py` の `save_selected_sequence_as`（`:28-55`）を直す。
  - `ask_link_label_to_filename` で書き換える前の `trigger["label"]` を残しておく。
  - `save_sequence_to_path` が False を返したら、元に戻す。
  - 手本は `keymap_file_io.save_selected_keymap_as`（`previous_label`）。

### テスト（新規 `tests_ui/test_final_review_presentation_fixes.py`）

`tests_ui/test_save_unlisted_rows_and_recheck.py`・`tests_ui/test_individual_save_recheck.py` の setUp を手本にしてよい。
1. 8j（構成セットの保存）: 一覧に出ない、変更の無い出力シーケンス B の元ファイルを消しておく（自動で「保存」になる）。B の保存先が予約で既存ファイル（runtime の子ではないファイル）へずれる場面を作る。`confirm_recalculated_overwrite` に B の行が渡ること、取り消すと何も書かないことを確かめる。
2. 8j（個別保存のどちらか 1 経路）: 同じ。
3. 一覧外の行の保存先が自分の元ファイルのとき（通常の上書き）は確認が出ない。
4. deep 2: 出力シーケンスの別名保存で「ラベルをファイル名に合わせる」を選び、保存が中止（`save_sequence_file` が `SavePlanError`）になったら、ラベルが元に戻る。保存が成功したらファイル名のラベルになる。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` と理由を報告する。スタブに新しい呼び出しの差し替えを足すだけなら、期待値を変えない範囲で足してよい（何を足したかを報告する）。
- 関数はおおむね 30 行以内。互換の工夫や未使用の旧関数を残さない。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。
- 構成セットの保存と個別保存で再確認の判定が 2 か所にある（既知の G）。本タスクでは共通化しない（task_06 の `/refactor_check`）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §4（v0.9 の「再確認の対象は一覧に出ない行も含む」）
2. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:130-360`（編集対象）
3. `keyseq/presentation/controllers/config_io/individual_save_recheck.py`（全体・編集対象）
4. `keyseq/presentation/controllers/config_io/sequence_file_io.py:28-60`（編集対象）・`keymap_file_io.py:65-95`（ラベルの戻しの手本）
5. `keyseq/presentation/controllers/config_io/child_save_plan.py`・`child_save_rows.py`（`build_row`・行の名前の作り方）
6. テストの手本: `tests_ui/test_save_unlisted_rows_and_recheck.py`・`tests_ui/test_individual_save_recheck.py`

## 含まない

- application の照合・予約（task_05d）
- 正本反映・文書の修正（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests_ui.test_final_review_presentation_fixes -v` が全件 pass
- 次を 1 本ずつ流して全件 pass: `tests_ui.test_save_unlisted_rows_and_recheck`・`test_individual_save_recheck`・`test_integration_review_fixes_ui`・`test_save_nearby_relocation_rows`・`test_config_io_characterization`・`test_config_io_characterization_keymap_set_startup`・`test_keymap_set_save_abort`・`test_child_save_dialog`・`test_app_ui_flows`
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
