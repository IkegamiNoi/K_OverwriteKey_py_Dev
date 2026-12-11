# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 99（使われていないキー別フック `register_key_hook` の削除・idea_31）完了。アクティブなフェーズなし・次フェーズ未確定。

## 次アクション
- 次フェーズをユーザーに確認する。不具合で直した方がよい順 = idea_45・75・82・70・48（2026-12-11 の分類）。ほかの候補は `instructions/phase/current.md`「次フェーズ候補」と `instructions/backlog/INDEX.md`。決まったら `/phase_start`（暫定仕様先行なら先に `/spec_draft`）。
- 正本 `key_input.md` §7.1 の「キーを個別にフックする」設定の古い記述を直すかをユーザーに確認する。

## blockers
- なし

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
