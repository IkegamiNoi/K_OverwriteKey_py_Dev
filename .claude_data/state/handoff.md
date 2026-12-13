# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 106（macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）の task_01（テストの側）を実装中に、利用上限で中断。

## 次アクション
- `instructions/phase/106_mac_input_source_switch/tasks/task_01_tests_ui_cleanup.md` の差分（tests_ui だけ・未コミット）が、そろっているか途中かを `git status` / `git diff` で確かめる。Codex の結果は受け取っていない。そろっていれば verifier → reviewer → コミット。
- 続けて task_02（本体）を起票・実装。**task_01 より先に本体を変えない**（テストの後に入力ソースが英字のまま残りうる）。設計の正 = `instructions/history/76_mac_input_source_switch.md`（v0.2・ユーザー確定済）。
- task_03（Mac の実機目視）はユーザーが行う。
- ローカルの main への取り込みと push はユーザーが行う（phase 104・105 の分から）。取り込みの後、Windows で全体テストと目視（`decisions_archive/105`「残件」）。

## blockers
- なし

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
