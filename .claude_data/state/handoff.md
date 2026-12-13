# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 106（macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）の task_02（本体）まで完了。task_03（実物での実測と Mac の実機目視）の待ち。

## 次アクション
- ユーザーに頼むこと: ①画面のロックを解いて知らせる（Claude が数分間の実測をする。入力が切り替わり窓が出る）②`instructions/phase/106_mac_input_source_switch/manual_check.md` の M1〜M6 の目視。
- 実測の手順と条件 = 同じフォルダの `tasks/task_03_real_switch_check.md`（変更前 58a2544a と変更後を交互に 5 回ずつ・日本語入力で始める）。
- そろったら記録 → reviewer → task_04（正本反映・締め）。
- ローカルの main への取り込みと push はユーザーが行う（phase 104・105 の分から）。取り込みの後、Windows で全体テストと目視（`decisions_archive/105`「残件」）。

## blockers
- task_03 はユーザーの操作待ち（画面のロックの解除と目視）。

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
