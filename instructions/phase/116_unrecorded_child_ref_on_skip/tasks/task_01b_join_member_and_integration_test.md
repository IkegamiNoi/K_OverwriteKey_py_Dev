# task_01b_join_member_and_integration_test

## 目的

task_02 の完了判定レビュー（deep-reviewer「完了可」・Codex 敵対的 needs-attention）のうち、ユーザーが直すと決めた 3 点を実装する（2026-12-20 ユーザー判断）。
根拠 = 正本 `spec_detail/data_schema/5_08_06_dependency_index.md` の「見送りの持ち越しと、保存確認での確認」（task_02 で改訂済み。暫定 81 は凍結済みなので根拠に引かない）。

**presentation 限定とテスト。locales・domain / application・戻り値は変えない。**

## 対象範囲

### 1. 共有に加わったメンバーを足す（Codex high）

- `keymap_set_deferred_parents.py`: 公開メソッドを足す（例: `add_trigger_set_member(existing_member_id, new_member_id)`）。覚えているトリガーセットの項のうち、`existing_member_id` を含む（または `existing_member_id` と今の一覧を共有するメンバーを含む）項に `new_member_id` を足す（重ねない・順を保つ）。
- `keymap_set_io.py`: 委譲の口を 1 つ足す。
- `trigger_set_file_io.py` の個別読込（`joins_existing_set` が真の箇所・260-281 付近）: 既存の一覧を共有する既存メンバーの id と、その時のキーマップの id で上の口を呼ぶ。

### 2. 呼ぶ順序に頼らない（deep L3）

- `keymap_set_deferred_parents.py:64-72` 付近（`_deferred_parent_name` のトリガーセットの分岐）: 一覧が未保存のメンバーが見つからない（解けている）項では落ちないようにする（その項を飛ばす・`confirm_continue` の行に出さない）。`_remember_deferred_parent` でメンバーが 0 人の場合も落ちないこと。

### 3. 結合テスト（deep M1・ユーザー判断で追加）

- 本物の App と保存処理を通すテストを 1 本足す（`tests_ui/test_config_io_characterization.py` の `test_individual_trigger_alias_save_marks_keymap_and_bulk_updates_index`〔2280 行付近〕の準備・`_save_trigger_set_to_path` の形を手本にする。置き場所は同ファイルか新規 `tests_ui/test_unrecorded_child_ref_integration.py`）。
  - 流れ: 構成セットを読み込む → トリガー一覧を別名保存（本物の `TriggerSetFileIo`）→ `confirm_save_if_dirty` で「はい」→ 子ファイルの一覧でキーマップを「保存しない」にする（一覧のダイアログだけ差し替え・保存処理は本物）→ `choice_dialog.ask_choice` が呼ばれ、「やめる」で `confirm_save_if_dirty` が偽を返す。
  - 対: 一覧でキーマップを「保存」にした場合は `ask_choice` が呼ばれず真を返す。
- 1 の単体テスト: 共有一覧（a・b）が未解消のとき c が個別読込で加わる → a・b を削除しても、c の一覧が未保存なら解けない。
- 2 の単体テスト: 解けたトリガーセットの項で表示名を求めても落ちない。

## 読むファイル

1. `instructions/common/spec_detail/data_schema/5_08_06_dependency_index.md:11-35`（根拠）
2. `keyseq/presentation/controllers/config_io/keymap_set_deferred_parents.py`（編集対象・全体）
3. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（委譲の箇所）
4. `keyseq/presentation/controllers/config_io/trigger_set_file_io.py:231-290`
5. `tests_ui/test_config_io_characterization.py` の準備の関数（`_prepare_loaded_keymap_set`・`_save_trigger_set_to_path`・`_bulk_save_current_runtime`）と 2263-2295
6. `tests_ui/test_unrecorded_child_ref_on_skip.py`・`tests_ui/test_keymap_set_deferred_parent_confirm.py`（手本）

## 含まない

- 保留にした指摘（Codex medium・deep M2・L4〜L6）→ decisions_archive の残件（task_02）
- 正本・暫定仕様・state の文書・codebase_map（task_02）

## 確認

- verifier: `compileall -q keyseq`・追加テスト・`tests_ui.test_unrecorded_child_ref_on_skip`・`tests_ui.test_keymap_set_deferred_parent_confirm`・`tests_ui.test_config_io_characterization`・`tests.test_per_keymap_bulk_save`・`tests` 全体が pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
