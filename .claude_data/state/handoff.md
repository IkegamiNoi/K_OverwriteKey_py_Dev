# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 115（暗黙の保存で親の保存を見送ったら続けるかを確かめる）まで完了。アクティブなフェーズなし。

## 次アクション
- 実機目視をユーザーへ依頼（phase 115 = `decisions_archive/115`「残件」・phase 109・112 = `residuals.md`）。
- 次フェーズはユーザーに確認する（候補 = `instructions/phase/current.md`・`instructions/backlog/INDEX.md`）。
- ローカルの main への取り込みと push はユーザーが行う（phase 104〜115 の分）。
- 取り込みの後、Windows で全体テストと目視（`instructions/phase/residuals.md`・`decisions_archive/115`「残件」）。

## blockers
- なし

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
