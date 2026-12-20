# session.md

> 中断した作業の続きをするときに読む「現在状態」（開始時には注入されない）。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-21T03:00:00
phase: 118_windows_key_names_locale_independent（task_01・02 完了・task_03 締めへ）。次採番 = phase 119 / 暫定 84 / decisions 119 / 提案書 39 / idea 100
直前の完了フェーズ = **phase 117**（同じ設定のルートでの多重起動を止める・2026-12-20・`decisions_archive/117_single_instance_per_config_root.md`）
last_commit_location: worktree `claude/admiring-wright-06b097`（phase 117 task_03・Windows で実施）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: phase 118 task_03（締め: 正本反映・統合テスト・完了判定レビュー）
mode: implementing
presence: away（戻る予定 未定）

## last_action
ts: 2026-12-21T03:00:00
who: main
summary: |
  task_02 完了（codex-delegating-implementer・Sol medium・サブエージェントなし）: TkKeyTranslator.input_key_name（Windows = Scroll_Lock / Num_Lock / App → scroll lock / num lock / menu・macOS = None）・resolve_input_key_name がレイアウト解決の後・Tk の正規化の前に使う・codebase_map に 1 行（採用）。
  メインの修正: (keysym or "").lower()・tests_ui の偽 translator 3 か所に input_key_name を足す。reviewer = 完了可（参考: keycode 0 の早期 return には効かない＝実害低い見込み）。
result_files: contracts.py・windows/tk_key_translator.py・windows/backend.py・macos/tk_key_translator.py・presentation/tk_keys.py・tests（test_tk_keys・test_macos_tk_key_translator・test_os_backend_contracts）・tests_ui 3 ファイル・codebase_map.md
verified: Windows: 関係 4 モジュール 72 OK / tests 2761・failures 既知 39 / tests_ui 1775・既知 2 + 偽物の 9 件 → 修正後に該当 3 モジュール 69 OK（メイン実行）/ smoke OK。macOS は未実行

## next_action
- task_03 締め: 正本 key_input.md §7.1・§7.4 へ昇格・暫定 83 凍結・全体テスト（verifier）・deep-reviewer + Codex 敵対的レビュー（指摘の採否はユーザー → 不在なら止める）・decisions_archive/118・current.md・history/README・idea_45 の状態・/refactor_check・実機目視の依頼。
- 不在モード（presence: away）: 判断が要る所で止め、/away の終了処理。

## blockers
- なし

## resume_hints
- なし
