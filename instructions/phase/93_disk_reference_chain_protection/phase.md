# phase.md

## フェーズ名

保存後も読まれるディスク上の参照を照合で守る（disk_reference_chain_protection）

## フェーズの目的

子を個別に別名保存すると、親を保存するまでディスク上の親ファイルは古いパスを指し続ける。その古いパスへ別の子が書き込み、再読込で親が別の中身を読むことを防ぐ。
書き込み前に開いている構成セットから参照の鎖を辿り、**保存後も読まれる古いパスへの、別の子による書き込みを止める**。
**対象は application 層（鎖の辿り・照合・離れたパスの記録）。presentation は記録を足す呼び出し（保存・削除・個別読込の箇所）に限って変える。JSON スキーマ変更なし・runtime の内部キーを 1 つ追加・文言キーを 1 つ追加（ja / en）**。

- 起票元: [idea_84](../../backlog/idea_84_individual_save_as_old_parent_path_protection.md)（暫定 69 の Codex 敵対的レビューの指摘 3・暫定 71 から戻した R2・R5・R7・R8）。
- 主入力（暫定仕様）: [72_disk_reference_chain_protection.md](../../history/72_disk_reference_chain_protection.md)（v0.6・ユーザー確定済 2026-12-07）
- モード: **暫定仕様先行モード**（正本 §5.8.2・§5.8.3・§5.8.7 に跨り、探索的でタスクが 3 以上のため）。番号対応: phase 93 / 暫定 72 / decisions 93。

## 確定（ユーザー 2026-12-07）

- 暫定 72 §2 のとおり。要点:
  - UX は変えない（親の同時保存・確認の追加はしない）。
  - 「保存後も読まれるか」は保存のたびにディスクから辿って判定する。
  - 古い参照は、runtime 全体で 1 つ持つ「離れたパス」の記録 V（離れたパス・種類・親のファイル）で判定する。子とディスク上の参照を対応づけない。
  - 中止の理由 `destination_overlaps_disk_reference` を新設する。今の 1 段の補い（`_save_as_sources_with_unsaved_parents`）は削除する。
  - 既知の制約（暫定 72 §3.8 の全項目）: 元のパスへ戻す保存は親を保存するまで止まる / 親のファイルの候補を区別しない止めすぎ / 採番が古いパスに当たれば中止 / 保存の途中の失敗は今どおり / 再起動で V は消える / Undo で V を戻さない。
- 起票時の deep-reviewer（修正要）を v0.2 で反映。Codex 敵対的レビュー 4 回（v0.2・v0.3・v0.4・v0.5）を反映して v0.6 で確定。持ち主の判定方式はユーザー判断で 2 回切り替えた（子ごとの記録 → パス単位の V）。

## スコープ

### 含む

- 暫定 72 §3.1・§3.6（保存後の参照の鎖と D・読まれる中身の判定・辿るときの扱い）
- 暫定 72 §3.2（離れたパスの記録 V の内部キー・足す時・親のファイルの候補・消す時）
- 暫定 72 §3.3〜§3.5（照合の規則・1 段の補いの削除・4 つの保存と複製前のプレビューへの適用・理由キー）
- 暫定 72 §3.7（配置・V に足す呼び出し箇所）・§3.8（既知の制約。正本へ反映する）
- tests / tests_ui のテスト（暫定 72 §5 の受け入れ条件 1〜26）

### 含まない（後送り）

- 個別の別名保存で親を自動保存すること・確認を増やすこと
- 予約で D を避けること（採番が古いパスに当たれば中止のまま・暫定 72 §3.8）
- 他の構成セット・外部レイアウト・個別プリセットのファイルを守ること
- 大文字小文字だけが違うパスの衝突（[idea_83](../../backlog/idea_83_case_insensitive_child_path_collision.md)）・JSON の書き込みの一時ファイル名（[idea_85](../../backlog/idea_85_json_write_unique_temp_file.md)）

## このフェーズで読むファイル

1. [暫定 72](../../history/72_disk_reference_chain_protection.md)（全体。§1 の現状監査・§3.7 に `ファイル:行` あり）
2. `keyseq/application/config_service/save_plan_execution.py`（`validate_save_plan`・`_save_as_sources_with_unsaved_parents`・`_validate_destination_overlaps`・`apply_saved_child_paths`・書き込み順 `:183-203`）
3. `keyseq/application/config_service/child_file_io.py`（`_validate_sequence_destination`・`_validate_trigger_set_destinations`・`save_trigger_set_file`）
4. `keyseq/application/config_service/split_loading.py`（読込が辿る参照と解決規則）・`reference_scan.py`（鎖を辿る既存処理）
5. `keyseq/application/config_service/split_payloads.py`（payload の構造）・`keymap_save_plan.py`
6. `keyseq/infrastructure/json_repository.py`（`os.replace`）
7. presentation の呼び出し箇所（task_02 のみ）: `controllers/config_io/trigger_set_file_io.py`・`sequence_file_io.py`・`keymap_file_io.py`・`controllers/trigger_panel/trigger_row_edit.py`・`trigger_list_edit.py`・`keyseq/application/keymap_service.py`
8. 正本 `instructions/common/spec_detail/data_schema/5_08_02_runtime_internal_keys.md`・`5_08_03_save_plan.md`・`5_08_07_individual_save.md`・`5_08_10_nearby_relocation.md`
9. 既存テスト: `tests/test_final_review_application_fixes.py`（`:100`・`:146`・`:166`・`:194` の期待値が変わる）ほか照合・予約・個別保存のテスト

## タスク

1. task_01: 保存後の参照の鎖と D の算出（暫定 72 §3.1・§3.6・§3.7 前半。`reference_scan` との共有か新しいモジュールかを決める）。テスト = 受け入れ条件 8・13・16・19・24 の D の部分
2. task_02: 離れたパスの記録 V（§3.2・§3.7 後半）。内部キー・足す処理と全呼び出し箇所（保存・単一 / 範囲の削除・キーマップの削除・個別読込）・消す処理。テスト = 受け入れ条件 20・22・23・25 の V の部分（22・23 の中止の確認は task_03）
3. task_03: 照合の規則と適用（§3.3〜§3.5）。4 つの保存と複製前のプレビュー・トリガーセットを書く子として渡す・1 段の補いの削除・理由キー（ja / en）・既存テストの期待値の見直し。テスト = 受け入れ条件 1〜7・9〜12・14・15・17・18・21・26、22・23 の中止の確認
4. task_04: 統合テスト（verifier）・統合レビュー（deep-reviewer + codex-reviewer）
4a. task_04a: 統合レビューの指摘の反映（H1 掃除の読めない祖先の判定・M1 個別保存の記録の二重化・M2 条件 11 のテスト・名前付きパイプを開かない〔暫定 72 v0.8〕・M3 未確認の受け入れ条件のテスト・L2 記録処理の置き場）
5. task_05: 正本反映（暫定 72 §3.8 の既知の制約の全項目を含む。§5.8.2 = V の内部キー / §5.8.3 = 照合の D・理由の優先順位・既知の制約・1 段の補いの削除 / §5.8.7 = 各個別保存への D・既知の制約〔idea_84〕の削除 / codebase_map）・暫定 72 の凍結（history/README.md の行更新を含む）・decisions_archive/93・idea_84 の完了（INDEX → INDEX_done）・current.md の完了記載・`/refactor_check`

## レビュー方針

- 共通観点は `.claude/rules/review.md`。各タスクは `reviewer`。
- 固有の観点:
  - 今の照合（W・K・移す子の元ファイル・W の中の重複）の挙動が、1 段の補いの削除以外で変わっていないか（期待値を変えたテストが暫定 72 §5-26 の列挙に収まるか）。
  - V に足す呼び出しの漏れ（子と親の結び付きが切れる・離れる経路すべて。単一 / 範囲の削除・共有の解除・個別読込）。
  - D との照合は「読まれる中身が変わるか」で、W・K は今どおり `_paths_refer_to_same_file` で判定しているか（混ぜていないか）。
  - 失敗した保存で V を変えていないか・確かめられない V の要素を消していないか。
  - presentation の変更が呼び出しの追加に限られているか。
