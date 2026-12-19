# decisions_archive: phase 114 窓を作ってから一時停止するダイアログで、一時停止が失敗したら途中の窓を壊す

直接改訂モード・presentation のみ（`hook_controller.py`・`dialogs/action_dialog.py`・`dialogs/orphan_sweep_dialog.py`）+ テスト・保存の形と文言は不変・起票元 = [idea_98](../../../instructions/backlog/idea_98_partial_dialog_on_suspend_failure.md)（phase 113 の Codex 敵対的レビュー high・deep-reviewer L1）。
正本 = `key_input.md` §7.2「窓を渡した停止要求（ダイアログ）では、その窓を壊してから例外を上へ送る」（36-37 行）。

要点: `suspend_hook_for_dialog(window)` の停止処理が例外なら、phase 113 の巻き戻しの後で窓を壊し（壊す処理の例外はログに残して握る）、元の例外を上へ送る。作りかけで閉じると落ちる `ActionDialog._stop_recording`・`OrphanSweepDialog.destroy` は、まだ作っていない部品を飛ばす。ほかの窓を渡す 10 か所は不変。

## 判断と経緯

### 【起票・task_01・task_02】（2026-12-19）
- 起票: 一時停止の入口（`suspend_hook_for_dialog`）で窓を壊す案（ユーザー判断。各ダイアログで try を書く案は不採用）・直接改訂モード。監査（codex-explorer）の裏取りで、作りかけで閉じると落ちるのは `ActionDialog`・`OrphanSweepDialog` の 2 つ（Codex の preset_manager の grab・`_dialog_counter_start` の主張は誤り）。
- task_01: 正本 `key_input.md` §7.2 に入れ子の 1 項（36-37 行）。reviewer = 修正して採用（destroy の規定に条件を付けた）。
- task_02: `codex-delegating-implementer`（目安「テスト 3 ファイル」で delegating）。**サブエージェントは起動されず Sol 単独**（rollout 実測）。既存テスト 1 本（`test_failed_suspend_rolls_back_without_destroy_resume`）の期待値を「窓は壊れる」へ変更。ActionDialog のテストは代替の形（作りかけの destroy 単体）。reviewer = 採用・verifier 6 項目 pass。
- 訂正（deep-reviewer L2）: task_02 の定義の「`_recording` は一時停止の前に初期化済み」は誤り（実際は一時停止〔`action_dialog.py:57`〕の後の 60 行）。実装は `getattr(self, "_recording", False)` で守られ害なし。

### 【task_03 の完了判定】（2026-12-19）
- Codex 敵対的 = **approve**（重大な指摘なし）。deep-reviewer = 完了可（低 4）。
- ユーザー判断: L1（ActionDialog のテストが本物のコンストラクタを通らない）→ **直す = task_02b**（`codex-implementer`・reviewer 採用。参考指摘の `update()` 1 行は見送り）/ L2 → 上の訂正 / L3（今後のダイアログで同じ落ち方を防ぐ守りが無い）→ `pitfalls/tk_gui.md` に 1 行 / L4（`destroy` の上書きが途中で落ちれば窓は残る・今の 12 か所では起きない）→ 保留。
- 全体テスト（Mac・task_02b の前）: compile clean / tests 2665 OK（skip 36）/ tests_ui 106 モジュール 1637 件・失敗 6 = 既知の 3（`test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` 1）+ `test_action_dialog_control` のフォーカス 3（単独で 2 回流し直して 51 件すべて pass = 既知のフォーカスの揺れ・`test_baseline.md` の Mac の既知の失敗と同類）/ smoke OK。task_02b の後: test_action_dialog_key_hold 28 OK（skip 3）。
- 【/refactor_check】**不要**（本体 3 ファイル +13/-2・`action_dialog.py` 690 行は +2 のみ・M1〜M6 該当なし）。

## 残件

- Windows での全体テスト。
