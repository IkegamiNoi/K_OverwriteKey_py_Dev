# session.md

> 中断した作業の続きをするときに読む「現在状態」（開始時には注入されない）。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-17
phase: phase 107（macOS のキーの記録中の Command 付きのキー・idea_93・主入力 = 暫定 77 v0.4）。次採番 = phase 108 / 暫定 78 / decisions 108 / 提案書 36 / idea 94
直前の完了フェーズ = **phase 106**（macOS の記録中の入力ソースの切替・2026-12-17・`decisions_archive/106_mac_input_source_switch.md`）
last_commit_location: worktree `claude/clever-roentgen-0078ad`。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: phase 107 task_03（Mac の実機目視）= ユーザーの目視待ち（本体 task_02 は完了）
mode: pending_review

## last_action
ts: 2026-12-18
who: main
summary: |
  task_02 完了（reviewer 採用・verifier pass）。task_03 と目視の手順 `manual_check.md`、試験用のレイアウト（git の対象外）を用意した。
verified: compile clean / tests 2661 OK（skip 36）/ 関係する tests_ui 4 本 OK / smoke OK。実機の目視は未実施

## next_action
- `instructions/phase/107_mac_command_key_in_capture/manual_check.md` をユーザーが開発実行で行い、結果を Claude が転記する。
- 開発実行で問題がなければ `.app` を作って M1・M2 を見る（ビルドにはソースのアーカイブのダウンロードが要るので、先にユーザーへ確認）。
- M5 の結果を見て、ホットキーの記録中の Cmd+Q をこのフェーズで直すか分けるかをユーザーに聞く。
- その後 task_04（正本反映・締め。起票から）。
- phase 104〜106 の分: ローカルの main への取り込みと push はユーザー。取り込みの後、Windows で全体テストと記号キーの記録の目視（`decisions_archive/105`・`106`「残件」）。

## blockers
- なし

## resume_hints
- 試験用のレイアウト = `config/user/keylayout/zz_command_test.json`（git の対象外）。目視が終わったら消す。
