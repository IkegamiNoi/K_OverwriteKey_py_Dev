# phase.md

## フェーズ名

子の保存先の予約を種類をまたいで持つ（cross_kind_child_path_reservation）

## フェーズの目的

保存の採番が、別の種類（キーマップ・トリガーセット・出力シーケンス）の既存の子と同じパスを選ばないようにする。今は重なると書き込み前の照合で中止になり、利用者には理由が分からない。
あわせて、出力シーケンスの個別保存が他の種類の子のファイルを上書きしうる既存の穴（R1）を塞ぐ。
**対象は application 層（予約・採番・個別保存の照合）。presentation はトリガーセットの個別保存の再確認の対象の絞り込み（R6）だけを最小限変える。JSON スキーマ変更なし・文言キーの追加なし**。

- 起票元: [idea_86](../../backlog/idea_86_cross_kind_child_path_reservation.md)（案 1・ユーザー判断 2026-12-06）。
- 主入力（暫定仕様）: [71_cross_kind_child_path_reservation.md](../../history/71_cross_kind_child_path_reservation.md)（v0.5・ユーザー確定済 2026-12-06）
- モード: **暫定仕様先行モード**（正本 §5.8.3・§5.8.7 に跨り、タスクが 3 以上のため）。番号対応: phase 92 / 暫定 71 / decisions 92。

## 確定（ユーザー 2026-12-06）

- 暫定 71 §2: 案 1（3 種の予約・印を 1 つにまとめ、識別子を `(種類, キー)` にし、印に種類を持たせる）。案 2 へは切り替えない。
- 暫定 71 §4 案 A: 種類の違う子が同じ source_path を持つとき、採番や予約の都合で子を黙って動かさない。中止するかは今の書き込み前の照合だけで決める。
- R1（出力シーケンスの個別保存の照合）はこのフェーズで直す。R2・R5・R7・R8（ディスク上の親の古い参照）は [idea_84](../../backlog/idea_84_individual_save_as_old_parent_path_protection.md) へ戻す。
- 起票時の deep-reviewer（修正して採用・9 件）を v0.2 で反映。Codex 敵対的レビュー 3 回（R1〜R4 → v0.3・R5〜R8 → v0.4・R9〜R11 → v0.5）を反映して確定。

## スコープ

### 含む

- 暫定 71 §3.1〜§3.3（予約・印の統合・判定の分け方・予約を作る順序・パスの同一性は `canonical_path` のまま）
- 暫定 71 §3.4（トリガーセットの個別保存: 3 種の予約・3 種の明示先・保存先の一致・R6 のキーマップの行の扱い）
- 暫定 71 §3.6（出力シーケンスの個別保存の照合 R1）
- tests / tests_ui のテスト（暫定 71 §5 の受け入れ条件 1〜11）

### 含まない（後送り）

- ディスク上の親の古い参照の保護（idea_84）
- 大文字小文字・シンボリックリンク越しの同じファイルを採番で避けること（idea_83・照合で中止のまま）
- 照合の中止メッセージの改善・JSON スキーマの変更

## このフェーズで読むファイル

1. [暫定 71](../../history/71_cross_kind_child_path_reservation.md)（全体。§1 の現状監査に `ファイル:行` あり）
2. `keyseq/application/config_service/save_path_resolution.py`（`PathReservations`・`can_use_*`・`mark_used_path`・`allocate_unique_*`）
3. `keyseq/application/config_service/child_path_reservation.py`
4. `keyseq/application/config_service/split_payloads.py`（`build_split_save_payloads`・`build_keymap_payloads`・`build_trigger_set_payloads`）
5. `keyseq/application/config_service/child_file_io.py`（`save_trigger_set_file`・`_individual_sequence_reservations`・`_validate_sequence_destination`）
6. `keyseq/presentation/controllers/config_io/individual_save_recheck.py`・`trigger_set_file_io.py`（task_02 の R6 のみ）
7. 正本 `instructions/common/spec_detail/data_schema/5_08_03_save_plan.md`・`5_08_07_individual_save.md`・`5_08_10_nearby_relocation.md`
8. 既存テスト: `tests/test_save_nearby_relocation.py` ほか予約・採番・個別保存のテスト（期待値は変えない = 受け入れ条件 11）

## タスク

1. task_01: 予約・印の統合と判定の分け方（暫定 71 §3.1〜§3.3）。構成セットの保存とキーマップの個別保存に効く。テスト = 受け入れ条件 1〜3・6〜8・11
2. task_02: トリガーセットの個別保存（§3.4）。3 種の予約・3 種の明示先・保存先の一致・R6。テスト = 受け入れ条件 4・5・10
3. task_03: 出力シーケンスの個別保存の照合 R1（§3.6）。テスト = 受け入れ条件 9
4. task_04: 統合テスト（verifier・tests_ui のずれ確認〔§5.8.5〕の期待値への影響の確認を含む）・統合レビュー（deep-reviewer + codex-reviewer）
4a. task_04a: 統合レビューの指摘の反映（D1 = 書き込み側に持ち主のキーマップの項目を補う〔暫定 71 v0.6 §3.4〕・C1〜C3・テストの補強）
5. task_05: 正本反映（§5.8.3 = 予約の範囲・「同じ種類の」他の子 / §5.8.7 = 予約と明示先を 3 種へ・保存先の一致の定義・R1 の K・R6 / §5.8.10 = 文言確認 / codebase_map）・暫定 71 の凍結（history/README.md の行更新を含む）・decisions_archive/92・current.md の完了記載・idea_86 の完了（INDEX_done へ）・`/refactor_check`
5a. task_05a: フェーズ完了判定前の Codex 敵対的レビューの指摘 1（task_04a で入った退行）の修正 = トリガーセットの個別保存の照合の K に生の入力の子の source_path も入れる

## レビュー方針

- 共通観点は `.claude/rules/review.md`。各タスクは `reviewer`。
- 固有の観点: 同じ種類の中の既存挙動が変わっていないか（既存テストの期待値を変えていないか）／案 A のとおり、他の種類の予約・印で上書き保存の子がずれていないか／トリガーセットの個別保存で表示と書き込みが同じ計算になっているか／presentation の変更が R6 の絞り込みだけか／idea_84 の範囲を先取りしていないか。
