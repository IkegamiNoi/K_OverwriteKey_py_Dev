# phase.md

## フェーズ名

保存の書き込み前検証の照合範囲と既存の子の予約の範囲（save_destination_check_covers_all_writes）

## フェーズの目的

構成セットの保存（と個別保存）で、**この保存で書く先が、他の書く先・書かない子の参照先と重なったら最初の書き込み前に中止する**。
**既存の子のファイル名を、保存先の領域に関わらず子ごとに先に予約**して、新しい子に押し出されて `_2` へずれないようにする。
**付け替えの無い保存・個別保存でも、確認した保存先から既存ファイルへずれた行を再確認する**。
**対象は application 層（`config_service` の照合・予約・個別保存の検証）と presentation 層（`config_io` の一覧外の行の判定・再確認の条件・個別保存の経路）。
JSON スキーマ変更なし。文言キー 1 つ追加（`ja.json` / `en.json`）**。

- 起票元: [idea_80](../../backlog/idea_80_save_destination_check_covers_all_writes.md)（2026-12-02・phase 88〜89 の Codex / deep レビューの指摘の集約）。
- 主入力（暫定仕様）: [69_save_destination_check_covers_all_writes.md](../../history/69_save_destination_check_covers_all_writes.md)（v0.4 でユーザー確定 2026-12-05 → 最終 v0.9・2026-12-05 に凍結）
- モード: **暫定仕様先行モード**（決める事項が多く探索的・正本 `data_schema` §5.8.3・§5.8.5・§5.8.7・§5.8.10 に跨るため）。番号対応: phase 90 / 暫定 69 / decisions 90。

## 確定（ユーザー 2026-12-04〜05）

- 暫定 69 §7 の確認事項 6 点はすべて推奨案（書く子と書かない子の共有は書く子を別名へずらす・個別のトリガーセットを保存も対象・構成セットの子でないファイルは扱わない・付け替えの無い保存の再確認で通知を出さない・新しい文言キー・選べなくする UX は入れない）（暫定 69 §2・v0.3）。
- 起票時の deep-reviewer（修正して採用・12 件）を反映（v0.2）。
- Codex 敵対的レビュー（needs-attention・5 件）: 1・2・5 = 採用（一覧外の行は元の source_path の実在で判定・個別保存の再確認・明示先は採用し中止は W/K の照合だけ）/ 3 = [idea_84](../../backlog/idea_84_individual_save_as_old_parent_path_protection.md)・4 = [idea_85](../../backlog/idea_85_json_write_unique_temp_file.md) へ分離（v0.4）。

## スコープ

### 含む

- 暫定 69 §3（W・K の照合・例外・共有の扱い・一覧外の行の判定・文言）・§4（付け替えの無い保存の再確認）・§5（全保存・全領域・子ごとの予約と外し方）・§5.1（個別のキーマップ / トリガーセットを保存）
- tests / tests_ui のテスト（暫定 69 §8 の受け入れ条件）・Windows / macOS の目視（ユーザー）
- 正本 `data_schema/5_08_03_save_plan.md`・`5_08_05_confirm_dialog.md`・`5_08_07_individual_save.md`・`5_08_10_nearby_relocation.md`・`ui_terms.md` に沿った文言・必要なら `codebase_map.md` への昇格と暫定 69 の凍結

### 含まない（後送り）

- 暫定 69 §9（idea_81 = startup の書き込み失敗 / idea_83 = 大文字と小文字だけ違うパス / 構成セットの子でないファイルとの重なり / 選べなくする UX / §5.8.10 の他の既知の制約 / idea_84 = 個別の別名保存後の旧パス / idea_85 = 固定名の一時ファイル）

## このフェーズで読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md`（主入力）
2. `keyseq/application/config_service/save_plan_execution.py`（`:95-119` payload の組み立てと検証・`:484-547` `validate_save_plan`・`:550-574` `_validate_relocation_sources` / `_paths_refer_to_same_file`）
3. `keyseq/application/config_service/split_payloads.py`（`:24-85` 分割の入口・`:88-124` `_reserve_sources` / `_reserve_existing_children` / `_release_reserved_source`・`:209-250` トリガーセットの行・`:270-` `build_keymap_payloads`・`:384-` `build_trigger_set_payloads`）・`save_path_resolution.py`（`:40-100` 保存先の解決と採番）
4. `keyseq/application/config_service/keymap_save_plan.py`（`:90-104`）・`child_file_io.py`（`:88-121` `save_trigger_set_file`）・`__init__.py`（`:365-375` プレビュー）
5. `keyseq/presentation/controllers/config_io/child_save_plan.py`（`:81-97` `_entry_for`）・`keymap_set_child_save_collection.py`（`:200-260` 計算し直しの繰り返し・`:321-352` 通知と `_relocation_targets_changed`）・`keymap_file_io.py`（`:101-158`）・`trigger_set_file_io.py`（`:72-137`）
6. 正本 `instructions/common/spec_detail/data_schema/5_08_03_save_plan.md`・`5_08_05_confirm_dialog.md`・`5_08_07_individual_save.md`・`5_08_10_nearby_relocation.md`
7. テスト: `tests/test_per_keymap_bulk_save.py`・`tests/test_save_nearby_relocation.py`・`tests_ui/test_save_nearby_relocation_rows.py`・`tests/test_sample_install.py`（期待値が変わりうる。task_01 の起票前に verifier で現状を確認し、変わる期待値を `ファイル:行` で列挙する）

## タスク

（タスク定義ファイルは着手するタスクから順に `/task_new` で `tasks/` へ起票する。各タスクの実装エージェントは `agent_selection.md` の「量が多い」目安で選ぶ）

- task_01: application の予約（暫定 69 §5: 全保存・全領域・3 種・子ごとの予約・外し方〔上書き保存だけ外す・使用済みの印は消さない〕・明示先は採用）とテスト（§8 の 9・10 と予約の順序依存）
- task_01b: task_01 の追補（暫定 69 v0.5 §5: 上書き保存する既存の子は明示先の印より自分の source_path を優先・ユーザー 2026-12-05）とテスト（3 種 × 行の順序 2 通り）
- task_02: application の照合（暫定 69 §3.1〜§3.5: W・K・優先順位・既存 2 か所の拡張・プレビューでの照合・新しい文言キー〔`ja.json` / `en.json`〕）とテスト（§8 の 1〜5・8）
- task_03: presentation の一覧外の行の判定と再確認（暫定 69 §3.6・§4: `child_save_plan._entry_for` を元の source_path の実在で判定・`_relocation_targets_changed` を付け替えの無い保存へ・同じ `relocate_existing`・通知を出さない）とテスト（§8 の 7・8a）
- task_04: 個別保存の application 側（暫定 69 §5.1: キーマップを保存は絞り込み前の runtime で照合と予約・トリガーセットを保存に照合と予約を通す・予約つきの保存先の解決）とテスト（§8-6）
- task_04b: task_04 の presentation 側（2026-12-05 に task_04 から分割・量が多いため）: キーマップを保存・トリガーセットを保存へ絞り込み前の runtime を渡す配線と、両方での確認後のずれの再確認（§5.1・§8-8b）とテスト
- task_05: 統合確認（verifier で tests / tests_ui〔Mac はモジュール指定〕/ smoke）・暫定 69 §8 の 11（phase 88・89 の既存テストが通る・期待値の変更が §8 の範囲）の確認・Windows / macOS の目視（ユーザー）・統合レビュー
- task_05a: 統合レビューの指摘 A〜E の修正（暫定 69 v0.6 §3.6・§4・§5.1・依存の親の予約・書き込みの採番・予約の識別子・個別保存の一覧外の行・通知の条件）
- task_05b: 実機目視（macOS）で見つかった穴の修正: 個別保存（キーマップ・トリガーセット）の照合で、開いている構成セット本体と startup を W に加える（暫定 69 v0.7 §5.1・8f）
- task_05c: 個別の出力シーケンスの保存の照合（idea_87 の取り込み・暫定 69 v0.8 §5.1・8g）: W = 保存先 + 構成セット本体 + startup / K = runtime 全体の子（自分の元ファイルを除く）
- task_05d: 完了判定前レビューの application の修正（暫定 69 v0.9）: 親を書かない別名保存の子の旧パスを K へ・履歴ファイルを W へ・キーマップの明示先を常に先に使用済み・依存の親の検証に予約
- task_05e: 完了判定前レビューの presentation の修正（暫定 69 v0.9）: 一覧外の自動保存の行も再確認・出力シーケンスの別名保存の中止でラベルを戻す
- task_06: 正本反映（暫定 69 §10 の `data_schema` 4 ファイル・必要なら `codebase_map.md` への昇格・暫定 69 の凍結と `instructions/history/README.md` の 69 の行の更新）・`decisions_archive/90_save_destination_check_covers_all_writes.md`・current.md の完了記載・`backlog/INDEX.md` の idea_80 の行を完了にして `INDEX_done.md` へ移す・`/refactor_check`
- task_06_refactor: 提案書 33 の実施（ユーザー判断 2026-12-05）: 予約の 5 関数を `config_service/child_path_reservation.py` へ・個別保存の「アプリのファイル」のタプルを `save_plan_execution.app_file_destinations` へ・挙動不変

## レビュー方針

- 正当な保存（上書き保存・共有トリガーセット・書かない子どうしの共有・別名保存で空いた元のパスの再利用）が中止にならないか（暫定 69 §3.3・§5 の帰結）。
- 結果が行の順序に依存しないか（§3.5・§3.6・§5。順序を入れ替えたテストがあるか）。
- 行の組み立て・依存の親・プレビュー・書き込みが同じ予約で計算されているか（§5）。
- 依存方向: 照合と予約は application、一覧外の行の判定・再確認の条件は presentation に置かれているか。
- 既存テストの期待値の変更が §8 の範囲（中止への変化・採番の入れ替わり）に収まっているか。
