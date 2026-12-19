# decisions_archive: phase 113 一時停止を始めるときの停止処理が例外なら一時停止を巻き戻す

直接改訂モード・presentation のみ（`hook_controller.py`・`key_capture.py`・`keyboard_window.py`・`help/help_window.py`）+ テスト・保存の形と文言は不変・起票元 = [idea_97](../../../instructions/backlog/idea_97_suspend_rollback_on_stop_failure.md)（phase 112 の Codex 敵対的レビュー指摘 1）。
正本 = `key_input.md` §7.2「停止要求を始めるときの停止処理（`stop_hook`）が例外なら、その要求は無かったことにする」（33-35 行）・終了の流れの項（44 行）。

要点: 一時停止を始めるときの停止処理が例外なら、増やした数・止める前の記録を戻し、ボタンを同期し、窓の破棄での解除は登録せず、例外を上へ送る。呼び出し元は取得・編集・所有を始めない（#1 取得・#7 キーボードUI は記録の開始を戻す・ヘルプの絞り込み欄はフォーカスを窓へ移す・終了の流れは成功したときだけ印）。

## 判断と経緯

### 【起票・task_01・task_02】（2026-12-19）
- 起票: 巻き戻す案（ユーザー判断。数を残して解除を保証する案は不採用）・直接改訂モード。呼び出し元 24 か所の監査（codex-explorer）で直すのは #1 取得・#7 キーボードUI・hold_for_quit の 3 か所。
- task_01: 正本 `key_input.md` §7.2 に新項（33-35 行）・44 行の終了の流れを「成功したときだけ持つ」へ。reviewer = 修正して採用。
- task_02: `codex-delegating-implementer`（目安「既存のテストの期待値を変える」で delegating）。**サブエージェントは起動されず Sol medium 単独**（rollout の `model` が gpt-6.1-sol のみ・`thread_source` なし で実測）。reviewer = 採用・verifier 8 項目 pass。参考指摘（`hook_active` 不変の assert・空行）は見送り。

### 【task_03 の完了判定】（2026-12-19）
- deep-reviewer = 完了可（低 5）。Codex 敵対的 = needs-attention（high 1・medium 1）。
- **Codex medium（ヘルプの絞り込み欄で失敗しても欄にフォーカスが残り、巻き戻しで数 0 → フックが動いていれば欄の打鍵が流れる。phase 113 で悪くなる経路）→ 直す（ユーザー判断）= task_02b**: 失敗時に `focus_set` で窓へ移して例外を上へ送る。正本 §7.2 の新項に 1 句（メインで改訂）。`codex-implementer`（Luna high）・reviewer 採用。
- **Codex high / deep L1（窓を作った後に一時停止するダイアログ 10 種以上で、失敗すると途中の窓が残り閉じると例外。以前から）→ [idea_98](../../../instructions/backlog/idea_98_partial_dialog_on_suspend_failure.md) に分離（ユーザー判断）**。
- deep L2（巻き戻し中の同期の例外の `pass`）→ ログへ（採用・task_02b）。L4（途中まで進んだ停止処理の例外のテスト・`hook_active` 不変の assert）→ 採用・task_02b。L3（`startup_io.py:62-67` で元の保存エラーが隠れる・以前から）・L4 の終了の流れの通しのテスト・L5（空行）→ 保留。
- 全体テスト（Mac・task_02b の前）: compile clean / tests 2665 OK（skip 36）/ tests_ui 106 モジュール 1631 件・失敗 3（既知の `test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` 1）/ smoke OK。task_02b の後: test_help_window 37・teardown 17・test_help_follow 26 OK。
- 【/refactor_check】**不要**（本体 4 ファイル +39/-8・`keyboard_window.py` 671 行は +5 のみ・M1〜M6 該当なし）。

## 残件

- Windows での全体テスト。
- 窓を作った後の一時停止の失敗で途中の窓が残る（idea_98）。
