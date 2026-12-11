# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 98（構成セットの設定値を config.json へ）完了。アクティブなフェーズなし・次フェーズ未確定。

## 次アクション
- 開始時の読み込みの整理（2026-12-11）の確認: `keyseq/` のファイルを Read したとき条件付きルールが読み込まれるかを見る。確認できたらこの行を消す。
- 次フェーズをユーザーに確認する。候補は `instructions/phase/current.md`「次フェーズ候補」と `instructions/backlog/INDEX.md`。決まったら `/phase_start`（暫定仕様先行なら先に `/spec_draft`）。

## blockers
- なし

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
