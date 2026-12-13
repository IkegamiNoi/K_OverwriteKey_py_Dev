# session.md

> 中断した作業の続きをするときに読む「現在状態」（開始時には注入されない）。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-14T02:00:00
phase: `instructions/phase/106_mac_input_source_switch`（task_01 完了・task_02 実装済み・未コミット・確認中）。主入力 = 暫定 76 v0.2（ユーザー確定済）。次採番 = phase 107 / 暫定 77 / decisions 107 / 提案書 36 / idea 93
直前の完了フェーズ = **phase 105**（記録した記号キーの名前・入力側・2026-12-13・`decisions_archive/105_input_key_symbol_names.md`）
last_commit_location: worktree `claude/ecstatic-diffie-dc6257`。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: phase 106（macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）の task_02（本体）は実装済みで、テストとレビュー中。
mode: implementing
presence: away（戻る予定 未定）

## last_action
ts: 2026-12-14T04:35:00
who: main
summary: |
  task_02 を codex-delegating-implementer で実装（未コミット: `macos/input_source.py`・`macos/ime_backend.py`・`contracts.py`・`windows/backend.py`・`main.py`・テスト 3 本）。メインの直読みでは定義どおり。verifier と reviewer に依頼中。
verified: 未実測

## next_action
- task_02 の verifier / reviewer の結果を見て、通ればコミット。
- **画面のロックが解けてから**: ① `tests_ui.test_action_dialog_control` ② 実際に入力ソースを切り替えて落ちないことの実測（暫定 76 §4「実物」。ロック中は描画が動かず証拠にならない。直す前のコードと並べる・日本語入力の状態で始める・終わったら元の入力ソースへ戻す）。
- task_03 の手順書を用意し、実機目視をユーザーに依頼して止まる。
- ローカルの main への取り込みと push はユーザーが行う（phase 104・105 の分から）。取り込みの後、Windows で全体テストと記号キーの記録の目視（`decisions_archive/105`「残件」）。

## blockers
- なし

## resume_hints
- なし
