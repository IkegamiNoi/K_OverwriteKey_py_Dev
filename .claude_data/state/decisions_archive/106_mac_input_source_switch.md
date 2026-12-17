# decisions_archive: phase 106 macOS の記録中の入力ソースの切替で落ちないようにする

暫定仕様先行モード・infrastructure（os_backend）と `main.py`・JSON スキーマ不変・Windows の挙動不変・起票元 = [idea_92](../../../instructions/backlog/idea_92_mac_native_crashes_on_capture_and_grid_editor.md)。主入力 = [暫定 76](../../../instructions/history/76_mac_input_source_switch.md)（凍結）。正本 = `key_input.md` §7.9「記録中の入力ソース」・§7.4、`architecture.md` §3.6。

要点: 日本語入力への `TISSelectInputSource` は返事を待つ間に画面の処理を回す。Python のコールバックの中から呼ぶと Python が二重に呼ばれてアプリごと落ちた（`PyEval_RestoreThread`・SIGABRT）。メインキューへネイティブの番地で直接渡す形（`dispatch_group_async_f`）に変え、終了時だけ `mainloop` を抜けた後に同期で戻す。

## 判断の経緯（ユーザー）

- 2026-12-14: 記録中に終了したときも元の入力ソースへ戻す → 採用。切替が済むまでの一瞬の打鍵・その間の手動の変更・戻す切替の失敗は受容。
- 起票時に補った決まり: 今の入力ソースが切替先と違うと分かったら記録の控えを捨てる（後の終了時に古い元へ戻さないため）。
- 2026-12-17: グリッドの編集の窓の間 Cmd+Q が効かない件（phase 86 のグローバル grab が原因）は [idea_93](../../../instructions/backlog/idea_93_mac_cmd_q_blocked_in_grid_editor.md) へ分離。
- 2026-12-17 完了前レビューの採否（推奨どおり）: Codex の「終了時に残った英字への要求が後で動く」は**コードを変えない**（窓の破棄で記録が終わり、元への要求が最後に並ぶ。暫定 76 §3.4 の理由を直した）/ 正本 §4.6 に Cmd+Q の既知の制限を 1 行 / ほかの記録の間の Cmd+Q は残件 / 文書の細部は反映 / テストの不足と pyobjc の経路は残件。

## 実装と検証

- task_01（テストの側）= codex-delegating-implementer（Sol medium・**サブエージェントの起動なし**・自己申告）。窓を壊すテストは後始末で root の `update()` を呼ぶ・記録を始めるテストは利用者の入力ソースを切り替えない。reviewer = 採用。
- task_02（本体）= codex-delegating-implementer（Sol medium・**サブエージェントを使用** = テスト 3 ファイル・自己申告）。reviewer = 採用。
- task_03 実測（日本語入力・ロックなし・`test_grid_editor_window` を実際の切替で）: **変更前 5 回中 4 回が異常終了 / 変更後 0 回**。reviewer = 修正して採用（記録の書き足し）。
- task_03 目視（Mac・`manual_check.md`）: Cmd+Q を除き期待どおり。
- Cmd+Q の切り分け（実測・実験用の小さな窓）: グローバル grab の間だけ `::tk::mac::Quit` に届かない。Dock の「終了」の口は届く。
- 完了判定前のレビュー: deep-reviewer = 修正要（文書だけ）→ 反映 / codex-adversarial-reviewer = needs-attention 1 件 → 上の採否。
- 検証（Mac）: compileall clean / tests 2640 OK（skip 36）/ 関係する tests_ui 9 本 OK / smoke OK。**Windows では未実行**。
- `/refactor_check` = 不要（M1〜M6 該当なし・5 ファイル。M3 は参照を放す補助 2 つが似た形だが 3 箇所に満たない）。

## 残件

- Windows での全体テスト（`WindowsImeBackend` の何もしない口のテストは Mac では skip）。
- 目視していない場面: グリッド以外の記録の間の Cmd+Q / `.app` の ✕・再起動 / 停止キーへの **a** の登録（重複エラーのため）。
- 残存リスク: `macos/window_backend.py` の pyobjc の呼び出し（`activateIgnoringOtherApps_`・`orderOut_`）が Python のコールバックの中で画面の処理を回すと、待ちの切替がそこで実行されて同じ落ち方をしうる（未実測・出ていない）。まれな落ち方までは否定できない（実物は 5 回 × 47 件）。
- テストの不足 = [deferred_tasks](../../../instructions/backlog/deferred_tasks.md)「macOS の入力ソースの切替」。
- 編集の窓の間の Cmd+Q = idea_93。
