# decisions_archive: phase 90 保存の書き込み前検証の照合範囲と既存の子の予約の範囲

暫定仕様先行モード（暫定 69 v0.9・凍結）・JSON スキーマ不変・起票元 [idea_80](../../../instructions/backlog/idea_80_save_destination_check_covers_all_writes.md)・途中で [idea_87](../../../instructions/backlog/idea_87_individual_sequence_save_destination_check.md) を取り込み。

要点: 構成セットの保存と個別保存（キーマップ・トリガーセット・出力シーケンス）で、書く先 W（書く子・構成セット本体・起動設定・構成セットの履歴・複製するプリセット）と残す参照先 K（書かない子・移す子の元ファイル・親を書かない別名保存の子の旧パス）を書き込み前に照合し、重なれば何も書かずに中止する。既存の子の source_path は全保存で、絞り込み前の runtime 全体から子ごとに予約する。確認後のずれ（付け替えの無い保存・一覧外の自動保存の行・個別保存）も上書き確認へ回す。正本 = `data_schema/5_08_03_save_plan.md`・`5_08_05_confirm_dialog.md`・`5_08_07_individual_save.md`・`5_08_10_nearby_relocation.md`・`codebase_map.md`。分離 = idea_84（個別の別名保存の後の旧パス）・idea_85（固定名の一時ファイル）・idea_86（種類をまたぐ予約）。

## 判断の経緯

### 起票（2026-12-04〜05・ユーザー判断）
- idea_80 を phase 90 とし、暫定仕様先行モードで暫定 69 を起票（v0.1）。起票時の deep-reviewer「修正して採用」（12 件・指摘 1〜3・5・7 をコードで裏取り）→ v0.2。
- §7 の確認事項 6 点をすべて推奨案で確定（2026-12-04）→ v0.3。書く子と書かない子の共有 = 書く子を別名へずらす / 個別のトリガーセットを保存も対象 / 構成セットの子でないファイルは扱わない / 付け替えの無い保存の再確認で通知を出さない / 新しい文言キー / 選べなくする UX は入れない。
- 敵対的レビュー: Codex の利用上限（2026-12-04）で一度失敗。ユーザー判断 = deep-reviewer へ縮退せず回復を待つ → 2026-12-05 に再実行（needs-attention・5 件・事実主張はコードで裏取り済）。
- 採否（2026-12-05・推奨どおり）: 1 = 採用（一覧外の行は元の source_path の実在で判定）/ 2 = 採用（個別保存でも確認後のずれを再確認）/ 5 = 採用・許可側（明示先は採用し、中止は W/K の照合だけで決める）/ 3 → idea_84（個別の別名保存後の旧パス）/ 4 → idea_85（固定名の一時ファイル）。→ v0.4・ユーザー確定済・実装着手可。
- 運用（2026-12-05・ユーザー「taskの連続実行を許可する」）: phase 90 の task_01〜04 を、実装 → 差分の直読み → verifier → reviewer → `/task_commit` の順で確認なしに続けて進める。止まるのは task_05 の目視・仕様変更の要否・reviewer の指摘が設計に及ぶとき・Codex が使えないとき（フォールバックの許可）。
- task_01: codex-implementer（Luna high）は変更を戻して未実装で終了（「予約を子ごとにすると既存の呼び出しと整合しない」）→ 残った空白 1 文字の差分を戻し、codex-delegating-implementer（Sol medium）へ再依頼（判断が要るタスクのため）。
- task_01 完了（2026-12-05）: codex-delegating-implementer で実装（**Luna のサブエージェントを使用**〔テスト作成と静的レビュー・自己申告〕・試行の記録）。新規テストの比較ヘルパーを main が修正（正規化で付く label を比較から外す）。verifier = compileall clean・新規 9 件 OK・既存の基準線どおり・tests 2365 件。reviewer = 採用（参考の空行のみ反映）。残る確認 = 実装を外した状態で新規テストが落ちることは未確認（reviewer の参考提案・定義外の追加検証のため実施せず）。書かない子のキーマップの保存先が衝突時も source のままになる（以前は未実体の別名）挙動の変化は reviewer が妥当と判定。
- task_02 途中（2026-12-05）: 暫定 69 §5 の条項間の矛盾を発見（「明示先の使用済みの印は消さない」と「既存の子 B は ずれず中止」・§8-8）。task_01 の実装で B が黙ってずれる（トリガーセットは常に・キーマップは行の順序で）。spec_change_workflow の B として停止しユーザー判断待ち（推奨 A = 上書き保存の既存の子は自分の source を明示先の印より優先・§5 を v0.5 で限定）。task_02 のテストは codex-implementer（4〜7 が空）→ codex-delegating-implementer（Sol・Luna 不使用）で書き直し。
- §5 の食い違いの判断（2026-12-05・ユーザー「A（推奨）で直す」）: **上書き保存する既存の子は、他の子の別名保存の明示先の印より優先して自分の source_path を取る**（W の中の重複で中止）。印が避けさせるのは採番で自動に決まる保存先だけ → 暫定 69 v0.5（§2・§5）。task_01 の追補として予約の判定を直し、task_02 で両方の順序を確かめる。
- task_01b・task_02 完了（2026-12-05）: task_01b = codex-delegating-implementer（Sol・サブエージェント不使用）/ task_02 のテスト修正 = codex-implementer。verifier = tests 2379 件 OK・新規 23 件・既存の基準線どおり。reviewer = 採用（参考: W の重複照合が全ペアの比較で O(n²)〔仕様 §3.2-3 の判定の統一のため不備ではない・タスク外〕/ 関数の docstring / 既存テスト 1 件の差し替えは妥当）。task_01b は task_02 のテスト 6 の前提のためまとめてコミット。
- task_03 完了（2026-12-05）: codex-delegating-implementer（Sol・サブエージェント不使用）。verifier で既存 tests_ui の test_keymap_set_save_abort が 2 失敗（スタブに config_root が無く、付け替えの無い保存でも照合するようになった `_relocation_targets_changed` が例外）→ main が差し替え一覧に 1 行追加（期待値不変・reviewer が妥当と判定）。新規テストは保存場所のダイアログで停止・label 比較で失敗 → main がテスト側を修正。reviewer = 採用（参考のみ）。
- task_04 の分割（2026-12-05・main 判断）: 個別保存は application（予約と照合に全体 runtime・トリガーセットを保存の照合と予約）と presentation（配線と確認後のずれの再確認）にまたがり量が多いため、task_04（application）と task_04b（presentation）に分けた（phase.md 更新）。
- task_04 完了（2026-12-05）: codex-delegating-implementer（Sol・**Luna のサブエージェントを使用**〔テスト作成と静的確認・自己申告〕）。verifier = tests 2385 件 OK・新規 6 件。reviewer = 採用（任意の改善 4 件は task_04b で扱うか判断）。
- task_04b 完了（2026-12-05）: codex-delegating-implementer（Sol・**Luna をテスト草案に使用**・自己申告）。reviewer = 修正して採用（中 1 件 = 移行したトリガーセットの行の共有状態の判定が旧来と食い違いうる → codex-implementer で修正・テスト 1 件追加）。verifier = tests 2385 件・tests_ui 関連モジュール OK。既存テストの変更 = tests_ui/test_config_io_characterization.py の保存スタブに引数を 1 つ追加のみ（期待値不変）。
- task_05 統合の検証・統合レビュー（2026-12-05）: verifier pass（tests_ui の test_preset_manager_range_drag 1 件は 728f6ab4 でも失敗 = 以前から）。deep-reviewer 条件付き完了可 / codex-reviewer P1 1・P2 3。指摘 A〜G の採否はユーザー判断待ち（session.md の next_action）。deep 1 は暫定 69 §1 の前提（通知の文言）の誤り = main の起票時の監査ミス。
- 統合レビューの採否（2026-12-05・ユーザー「推奨どおり進めて」）: A〜E を採用 → 暫定 69 v0.6（§3.6・§4・§5.1・§1 の監査の訂正・受け入れ条件 8c〜8e）・task_05a で修正。F = idea_86（種類をまたぐ予約）・G = task_06 の /refactor_check。
- task_05a 完了（2026-12-05）: codex-delegating-implementer（Sol・**Luna をテスト作成に使用**・自己申告）。本体 7 ファイル・新規テスト 8 件・既存の期待値の変更なし。verifier: compileall clean・新規 8 件・関連 tests_ui 15 モジュール pass・tests 2388 OK。reviewer = 完了可（参考 3 件・対応不要: 短絡評価の外に出た `_trigger_target_changed`〔副作用なし〕・E の区切り文字 2 個の前置はトークンの形に依存・D の付け替えのみの空通知は task_03 の既存テストが担う）。
- 実機目視（macOS・2026-12-05・ユーザー）: 手順 2 で「キーマップを名前を付けて保存」が開いている構成セット本体を上書きできた（phase 90 前からの穴・個別保存の W が書く子だけ）。他の手順は問題なし。ユーザー「A（推奨）で直して」→ 暫定 69 v0.7（§5.1 個別保存の W に構成セット本体と startup・8f）・task_05b。個別の出力シーケンスの保存も照合なし → idea_87。
- task_05b 完了（2026-12-05）: codex-implementer（Luna）は本体 4 ファイルで止まり、テストは 2 回目の依頼で追加。新規テストのうち 3 件はトリガーセットの保存の呼び方を誤っていた（本体の保存先は第 1 引数・出力シーケンスの計画キーは行トークン）→ main が修正。修正を外すと全件落ちることを確認。スタブ `tests_ui/test_config_io_characterization.py:326` に `keymap_set_path=""` を追加（期待値は不変）。tests 2392 OK・関連 tests_ui 7 モジュール pass。reviewer = 完了可（参考: child_file_io の入れ子のタプル展開は読みにくい → /refactor_check で判断）。
- macOS の再確認（2026-12-05・ユーザー）: 手順 2 のキーマップ・トリガーセットの個別の別名保存は構成セット本体へ上書きできないことを確認。出力シーケンスの別名保存では構成セット本体・キーマップ・トリガーセットへ上書きできた → ユーザー「推奨案で進めて」: idea_87 を phase 90 へ取り込み・暫定 69 v0.8（§5.1 出力シーケンスを保存・8g・自分の元ファイルへの上書きは共有相手がいても止めない）・task_05c。
- task_05c 完了（2026-12-05）: codex-implementer（Luna）。本体 3 ファイル・新規 4 件・スタブ `tests_ui/test_config_io_characterization.py:338` に引数を追加（期待値は不変）。保存先は payload の sequences 側（`_validate_destination_overlaps` は additional どうしの重複も見る）。verifier: tests 2396 OK・修正を外すと新規テストが落ちる。reviewer = 採用（参考: K の絞り込みの 1 行が読みにくい・共有のテストが同一 dict → /refactor_check で判断）。
- 目視完了（2026-12-05・ユーザー）: 出力シーケンスの別名保存は構成セット本体・キーマップへ保存できないことを確認。トリガーセットへ上書きできたのは参照されていないファイル（構成セットの子ではない = 暫定 69 §6 の範囲外）。Windows も問題なし。
- 完了判定前レビュー（2026-12-05）: deep-reviewer = 条件付き（10 件）/ Codex 敵対的 = needs-attention（high 3・medium 1）。主張は main がコードで裏取り。ユーザー「推奨どおり進めて」→ 暫定 69 v0.9・task_05d（Codex 1・3・4/deep 9・deep 1）・task_05e（Codex 2・deep 2）。deep 6・7・8 は task_06、deep 3 は正本に注記、deep 4・5 は参考、deep 10 は /refactor_check。
- task_05d 完了（2026-12-05）: codex-delegating-implementer（Sol・Luna をテスト作成に使用と自己申告）。新規 9 件のうち 1 件は場面が衝突しない組み方の誤り → codex-implementer で直した。verifier: tests 2405 OK・修正を外すと新規テストが落ちる。reviewer = 完了可（任意: 別名保存の保存先が自分の旧パスで親を書かないと中止する誤検知の余地・安全側 → /refactor_check の参考）。
- task_05e 完了（2026-12-05）: codex-delegating-implementer（Sol・Luna をテスト作成に使用と自己申告）。初回は child_save_plan._choices_by_child を dict(choices) に変えて tests_ui/test_child_save_dialog.py:1511 が退行 → 戻して一覧外の確認行を build_save_plan の rows へ渡す形に（codex-implementer）。reviewer「修正要」（save_as の行と一覧外の行が同じ反復で action_missing）→ codex-implementer で確認した枝だけ plan_rows へ追加・構成セット側は list(rows) で複製。複製で抜けた早期 return の rows=plan_rows と、新規テストの戻り値の比較（result[0]）は main が直した。verifier: tests 2405・保存系 tests_ui 18 本・smoke pass・修正を外すと新規テストが落ちる。reviewer 再レビュー = 完了可（参考: individual_save_recheck は rebuild の閉包が呼び出し元の rows のその場の書き換えに依存 → /refactor_check）。

### 完了（2026-12-05・task_06）
- 正本へ昇格（5_08_03・05・07・10・INDEX・codebase_map）・暫定 69 を凍結（§3.4 の位置と §10 の実装ファイルを整理・deep 6）・idea_80 と idea_87 を完了。
- /refactor_check: **推奨**（M1 = `split_payloads.py` 713 行・+153 / M3 = 個別保存の「アプリのファイル」のタプル 3 か所 + 構成セットの保存 1 か所）→ [提案書 33](../../../instructions/modified_proposal/33_refactor_child_path_reservation.md)（予約の 5 関数を `child_path_reservation.py` へ・タプルを 1 関数へ）・ユーザー判断待ち。項目にしなかったものは `deferred_tasks.md`「保存先の照合・予約（phase 90 由来）」。
- 残る既知: tests_ui.test_preset_manager_range_drag の `test_escape_closes_dialog_when_not_dragging` は phase 90 の前から Mac で失敗（mac_test_baseline に未記載）。
- task_06 の reviewer（整合確認）= 完了可。軽微な 3 点（5_08_07 に起動設定を常に W に入れる非対称と出力シーケンスの K の理由キー・5_08_03 にプリセットの複製前の照合と採番のずれの再確認・提案書 33 の行番号）は main が直した。
