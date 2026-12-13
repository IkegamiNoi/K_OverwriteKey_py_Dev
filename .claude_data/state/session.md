# session.md

> 中断した作業の続きをするときに読む「現在状態」（開始時には注入されない）。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-14T02:00:00
phase: `instructions/phase/106_mac_input_source_switch`（task_01 完了・task_02 完了・task_03 起票済み）。主入力 = 暫定 76 v0.2（ユーザー確定済）。次採番 = phase 107 / 暫定 77 / decisions 107 / 提案書 36 / idea 93
直前の完了フェーズ = **phase 105**（記録した記号キーの名前・入力側・2026-12-13・`decisions_archive/105_input_key_symbol_names.md`）
last_commit_location: worktree `claude/ecstatic-diffie-dc6257`。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: phase 106（macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）の task_02（本体）まで完了。task_03（実物での実測と Mac の実機目視）の待ち。
mode: implementing
presence: away（戻る予定 未定）

## last_action
ts: 2026-12-14T04:50:00
who: main
summary: |
  task_02 完了（入力ソースの切替をメインの実行待ちへ・終了時に戻す口）。task_03 の定義と `manual_check.md`（M1〜M6）を起票。`.app` のビルドを verifier に依頼。
verified: tests 2640 OK（skip 36）/ 関係する tests_ui 6 本 OK / smoke OK。実物の切替は未確認

## next_action
- **ユーザー**: 画面のロックを解いたら知らせる → Claude が task_03 の実測（変更前と変更後を交互に 5 回ずつ・`test_action_dialog_control`）を行う。数分間、入力が切り替わり窓が出る。
- **ユーザー**: `instructions/phase/106_mac_input_source_switch/manual_check.md` の M1〜M6 を目視（開発実行で全部・`.app` で M1 と M4 の 1）。
- 結果を記録 → reviewer → task_04（正本反映・締め）。
- ローカルの main への取り込みと push はユーザーが行う（phase 104・105 の分から）。取り込みの後、Windows で全体テストと記号キーの記録の目視（`decisions_archive/105`「残件」）。

## blockers
- task_03 はユーザーの操作待ち（画面のロックの解除と実機目視）

## resume_hints
- なし
