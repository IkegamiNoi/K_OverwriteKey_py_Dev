# session.md

> 中断した作業の続きをするときに読む「現在状態」（開始時には注入されない）。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-21T12:00:00
phase: 118_windows_key_names_locale_independent（起票済・task_01 未着手）。次採番 = phase 119 / 暫定 84 / decisions 119 / 提案書 39 / idea 100
直前の完了フェーズ = **phase 117**（同じ設定のルートでの多重起動を止める・2026-12-20・`decisions_archive/117_single_instance_per_config_root.md`）
last_commit_location: worktree `claude/admiring-wright-06b097`（phase 117 task_03・Windows で実施）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: phase 118（Windows のキー名を入力配列の言語に依らず揃える・主入力 暫定 83 v0.4 ユーザー確定済）。起票の整合チェック（reviewer）待ち
mode: implementing

## last_action
ts: 2026-12-21T12:00:00
who: main
summary: |
  ユーザーが暫定 83 v0.3 を推奨どおり確定 → v0.4（§6 の 1〜4 を §2 へ）。/phase_start で phase 118 を起票（phase.md・task_01・current.md・INDEX・history/README）。
  タスク = task_01 フックの名前の置き換え（codex-implementer）/ task_02 記録の名前（codex-delegating-implementer）/ task_03 締め。
result_files: instructions/history/83_*.md・instructions/phase/118_*/・idea_45 追記（すべて未コミット）
verified: 文書のみ

## next_action
- phase 118 の起票の整合チェック（reviewer）の指摘を反映 → 起票をコミット → task_01 を codex-implementer へ委任。
- Windows の目視の残り（phase 108〜116）は residuals.md。push はユーザー。

## blockers
- なし

## resume_hints
- なし
