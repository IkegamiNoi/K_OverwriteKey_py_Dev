# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 106（macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）の task_02（本体）まで完了。task_03 は実測が済み（変更前 4/5 が異常終了・変更後 0/5）、目視も M4 の 1 以外は期待どおり。

## 次アクション
- ユーザーに頼むこと: ①グリッドの編集の窓の間 Cmd+Q が効かない件の扱い（推奨 = idea_93 として別に起票 / phase 106 に足す。原因は `decisions.md`「phase 106」の末尾）②編集の窓を開いたまま Dock の「終了」→ 日本語へ戻るか（`manual_check.md` M4 の注）。
- そろったら記録 → reviewer → task_04（正本反映・締め）。
- ローカルの main への取り込みと push はユーザーが行う（phase 104・105 の分から）。取り込みの後、Windows で全体テストと目視（`decisions_archive/105`「残件」）。

## blockers
- task_03 はユーザーの操作待ち（判断と M4 の 1 の代わりの確認）。

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
