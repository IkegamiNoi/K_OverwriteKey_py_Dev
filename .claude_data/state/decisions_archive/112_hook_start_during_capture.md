# decisions_archive: phase 112 キーの取得中にフックの開始を受け付けない

直接改訂モード・presentation のみ（`keyseq/presentation/controllers/hook_controller.py`）+ テスト・保存の形と文言は不変・起票元 = [idea_48](../../../instructions/backlog/idea_48_hook_resume_during_key_capture.md)（2026-10-16 暫定 44 の Codex 敵対的レビューから分離）。
正本 = `key_input.md` §7.2「停止要求が残っている間はフックを開始しない」（35-37 行）・終了の流れの項（40 行）・`features.md` §4.5（537 行）。

要点: 一時停止中（`hook_suspend_count > 0`）でフックが止まっている間は、詳細表示・簡易表示の開始ボタンを無効にし、`start_hook` も開始を断る（案内なし）。すべて解除されたらボタンを有効に戻し、止める前に動いていたフックを再開する（再開が例外で止まってもボタンは戻す）。

## 判断と経緯

### 【起票】一時停止中の開始は受け付けない（2026-12-19・ユーザー判断）
- 断る場所 = 開始ボタンの無効化 + `start_hook` の拒否。不採用: 「取得の後に開始する」予約 / 「取得を終えて開始する」。
- 直接改訂モード。モーダル・ヘルプの絞り込み欄の間もボタンが灰色になるのは受容。
- 起票時の reviewer 整合確認: 軽微 4 件を phase.md へ反映（`key_input.md:37` の括弧書きの理由の書き換え等）。

### 【task_01・task_02 完了】reviewer 採用（2026-12-19）
- task_01: 正本 `key_input.md` §7.2 に新項・終了の流れの項の括弧書きを書き換え・`features.md` §4.5 に 1 句。
- task_02: `codex-implementer`（Luna high）。`start_hook` の拒否・`sync_hook_toggle_buttons` の無効化（フック停止中かつ一時停止中のみ）・一時停止の開始（元から停止）と解除（`was_on` 偽）での同期。テスト 5 本。

### 【task_03 の完了判定】（2026-12-19）
- deep-reviewer = 完了可（中 1・低 5）。Codex 敵対的 = needs-attention（medium 2）。
- **共通の指摘（解除の再開 `start_hook` が例外だとボタンが無効のまま）→ 直す（ユーザー判断）= task_02b**（`try`/`finally` で同期・テスト 1 本 + assert 1 行。`codex-implementer`・reviewer 採用）。終了確定後に灰色が残る低の指摘も同時に解消。
- Codex 指摘 1（一時停止を始めるときの `stop_hook` が例外だと数だけ残り解除不能。phase 112 以降は手での開始も断られる）→ **残件（ユーザー判断）= [idea_97](../../../instructions/backlog/idea_97_suspend_rollback_on_stop_failure.md)**。
- 低: フック動作中の一時停止直後に無効になる assert（採用・task_02b）/ ヘルプの絞り込み欄からの 1 クリック目（実機目視の残件へ）/ #7 キーボードUI の実 App テスト・`_shutting_down` 時のテスト（保留）/ `stop_hook` 途中の例外で `hook_active` が真のまま残る経路（除外・既存・停止ボタンは押せる）。
- 全体テスト（Mac・task_02b の前）: compile clean / tests 2665 OK（skip 36）/ tests_ui 106 モジュール 1626 件・失敗 3 = `test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` 1（どちらも既知）/ smoke OK。task_02b の後: teardown 14・app_ui_flows 110・test_hook_coordinator 26 OK。
- 【/refactor_check】**不要**（対象 `hook_controller.py` のみ・540 行・+13/-5・M1〜M6 該当なし）。

## 残件

- Windows での全体テスト。
- 実機目視（Windows / Mac）: 停止 / トグルキーの取得中・キーボードUI の編集中に開始ボタンが灰色で押せず、終われば戻ること / ヘルプの絞り込み欄にフォーカスがある状態で開始ボタンの 1 回目のクリックが効くか。
- 一時停止を始めるときの `stop_hook` の例外で数が残る（idea_97）。
