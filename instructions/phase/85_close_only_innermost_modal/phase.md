# phase.md

## フェーズ名

モーダルの間は、いちばん内側のダイアログだけを閉じられるようにする（close_only_innermost_modal）

## フェーズの目的

モーダルの間に、途中のダイアログやメインの閉じる操作（✕）が効いてしまい、①待っていた処理が破棄済みの窓に触れて `TclError` を出す ②途中のダイアログだけが閉じて子が残る、を直す。
**途中のダイアログの ✕ は効かせず、App の終了の要求はダイアログを内側から全部閉じてから未保存の確認・終了へ進め、`wait_window()` の後の処理を保護する。対象は presentation 層のみ・JSON スキーマ不変・OS backend 不変**。

- 起票元: [idea_59](../../backlog/idea_59_close_app_during_wait_window.md)（2026-11-17・phase 75 task_11c / 11f の Mac 目視）。
- 主入力（暫定仕様）: [65_close_only_innermost_modal.md](../../history/65_close_only_innermost_modal.md)（v0.9・ユーザー確定済 2026-11-28〜29。v0.7 = 復元の完了を待つ / v0.8 = モーダルでなくても最小化の間の終了は流れに入る / v0.9 = フェーズ完了判定前のレビューの採用分）。
- モード: **暫定仕様先行モード**。番号対応: phase 85 / 暫定 65 / decisions 85。

## 確定（ユーザー 2026-11-28）

暫定 65 §2 が正。要点:

- 途中のダイアログの ✕ は効かせず、いちばん内側を前に出す（音なし）。キーボードの窓・ヘルプ・ライセンスの ✕ は今のまま。
- App の ✕・メニューの「終了」は止めない。ダイアログを内側から全部閉じ（最小化の間は隠れたまま）→ App を復元 → 未保存の確認 → 終了。保存の処理が開くダイアログは閉じず、保存が終わったかで終了を判定する。確認でキャンセルしたら終了をやめ、閉じたダイアログは閉じたまま。
- 利用者が選ばずに消えたダイアログ（終了の流れで閉じた・親ごと破棄された）は「中止」を返し、書き込みなどへ進まない。
- macOS のメニューの「終了」は待ち行列で待たせず、`after(0)` で始める。
- `wait_window()` の後の保護（案 A）を 4 か所に入れる。
- 敵対的レビューは 3 回で打ち切り、残る境目は task のテストと目視で押さえる。

## スコープ

### 含む

- `grab_modal` での閉じる操作の包み・グリッド編集の操作パネル・破棄された台帳の窓の記録の掃除（暫定 65 §3.1・§3.3・§3.5）
- `wait_window()` の後の保護（§4）
- 利用者が選ばずに消えたダイアログの結果の洗い出しと直し（§3.4）
- App の終了の流れ（§3.2。待ち行列の保留・フックの一時停止・閉じる段・復元・確認）
- tests_ui のテスト・既存テストの期待値の追随・Windows / macOS の目視（ユーザー）
- フェーズ末の正本反映（`features.md` §4.6・§4.8・`codebase_map.md`）と、macOS の Cmd+Q の idea 起票

### 含まない（後送り）

- 暫定 65 §7 のスコープ外（終了で閉じたダイアログの編集の保存・開き直し / `filedialog` の間の終了 / Cmd+Q の修正そのもの / 開いた順と違う順で閉じたときの grab）

## このフェーズで読むファイル

1. [暫定 65](../../history/65_close_only_innermost_modal.md)（主入力・§1 の現状監査に `ファイル:行` あり）
2. `keyseq/presentation/modal.py`（`grab_modal`・台帳・最小化の預かり・`_detached_transients`）
3. `keyseq/presentation/app.py`（`on_close` 949〜・391・836・`restart` 647・`cancel_all` 1009）
4. `keyseq/presentation/views/menu_command_queue.py` / `views/menu_bar.py`
5. `keyseq/presentation/controllers/hook_controller.py`（`suspend_hook_for_dialog` / `resume_hook_after_dialog` / `start_hook` / `begin_shutdown`）
6. `keyseq/presentation/message_box.py` / `controllers/config_io/choice_dialog.py` / `child_save_dialog.py` / `keymap_set_io.py`
7. `keyseq/presentation/screen_grid/grid_editor_panel.py` / `dialogs/action_dialog.py:669` / `dialogs/keymap_edit_dialog.py:137` / `controllers/config_io/orphan_sweep_io.py:29`
8. 正本 `instructions/common/spec_detail/features.md` §4.6「モーダルダイアログの作法」（1155 行〜）・§4.8「メニューの処理」（1410 行付近）
9. `instructions/common/codebase_map.md` の `presentation/modal.py` 節
10. `tests_ui/test_modal_grab.py` / `test_nested_modal_grab.py` / `test_minimize_grab_custody.py` / `test_choice_dialog.py` / `test_child_save_dialog.py` / `test_config_io_characterization.py` ほか `WM_DELETE_WINDOW` を直接呼ぶテスト（task 起票時に `ファイル:行` で列挙）

## タスク

- task_01（完了・2026-11-28）: ダイアログの閉じる操作と待ちの後の保護（暫定 65 §3.1・§3.3・§3.5・§4）= `grab_modal` での包みと元のコマンドの記憶・グリッド編集の操作パネル・メッセージボックスの間の判定・前に出す・破棄された窓を預かりと付け外しの記録から外す・`window_alive` と 4 か所の保護。テスト（偽物の窓の `protocol` の追随を含む）
- task_02（完了・2026-11-29）: 利用者が選ばずに消えたダイアログの結果（§3.4）= 台帳の窓 21 か所・`ask_choice` の全呼び出し・子ファイルの保存 / 依存の確認・名前の連動・プリセットの上書き・Welcome の洗い出しの表 → 結果の初期値を「中止」に・窓ごとの印の口・保存場所の選択と依存の確認の中止。テスト
- task_03（完了・2026-11-29）: App の終了の流れ（§3.2）= 入口と進行状態（`_closing` を含む）・メッセージボックスの間の受け付け・待ち行列の保留と再開と並んだ「終了」の除去・フックの一時停止と開始の拒否・閉じる段（予約の順・1 回だけ・拒んだら中止）・復元・確認。macOS のメニューの「終了」。テスト
- task_04（完了・2026-11-29）: 統合確認と実機目視（verifier・deep-reviewer + codex-reviewer・Windows / macOS〔開発実行と `.app`〕の目視 = 暫定 65 §6・フェーズ完了判定前の `deep-reviewer` + Codex 敵対的レビュー）
- task_04a（完了・2026-11-29）: 統合レビューの採用分の修正（C1・C2・M1・L1・L3 + テスト M2 (a)(b)・ユーザー 2026-11-29「推奨どおり採る」・`tasks/task_04a_review_fixes.md`）
- task_04b（完了・2026-11-29）: 終了の流れで復元の完了を待ってから確認へ（暫定 65 v0.7 §3.2 の 3・Mac の目視・ユーザー 2026-11-29「A で進めて」・`tasks/task_04b_wait_restore.md`）
- task_04c（完了・2026-11-29）: モーダルでなくても最小化の間の終了は流れに入り、復元してから確認へ（暫定 65 v0.8 §3.2・Mac の目視の DEBUG のログ・ユーザー 2026-11-29「v0.8 で進めて」・`tasks/task_04c_quit_from_minimized.md`）
- task_04d（完了・2026-11-29）: フェーズ完了判定前のレビューの採用分（X2 = macOS のモーダルの間のメニューの「終了」を押した時点で判定・X3 = フックの一時停止の印・暫定 65 v0.9 の文言・`tasks/task_04d_phase_end_review_fixes.md`。X1 は除外の方向）
- task_05_refactor（完了・2026-11-29）: 提案書 31 の実施（`modal.py` を `presentation/modal/` パッケージへ分け、最小化の預かりを `minimize_custody.py` へ・ユーザー 2026-11-29「このフェーズで」・`tasks/task_05_refactor.md`）
- task_05（最終タスク・完了・2026-11-29）: 正本反映と記録（暫定 65 の正本への昇格と凍結〔`features.md` §4.6・§4.8〕・`codebase_map.md`・`decisions_archive/85`・current.md の完了記載・`instructions/history/README.md`・idea_59 の行を完了にして `INDEX_done.md` へ移動・macOS の Cmd+Q の idea 起票と current.md の次採番〔idea〕の更新・`/refactor_check`）

タスク定義ファイルは着手するタスクから順に `tasks/` へ起票する（`/task_new`）。

## レビュー方針

- 共通観点は `.claude/rules/review.md`。各タスクは `reviewer`、統合確認は `deep-reviewer` + `codex-reviewer`、フェーズ完了判定前は `deep-reviewer` + Codex 敵対的レビュー
- 固有の観点: 途中のダイアログを閉じられる経路が残っていないか（既定の `destroy` のダイアログを含む）/ `grab_modal` の後に `WM_DELETE_WINDOW` を登録し直していないか / 終了の流れで App を破棄する前に台帳が空か / 選ばずに消えたダイアログで書き込みへ進まないか / フックの一時停止の数・メニューの待ち行列が中止で元に戻るか / 最小化の預かりが破棄済みの窓を指さないか / 正本 §4.6 の「Escape は × と同じ結果」・ネストの条項・最小化の条項を崩していないか
