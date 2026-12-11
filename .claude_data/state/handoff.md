# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 102（言語追加の準備・手順書 `instructions/common/rules_detail/add_language.md`）完了。アクティブなフェーズなし・次フェーズ未確定。

## 次アクション
- 毎回の発言で注入される「セッション状態」が、この worktree の `session.md` と同じ内容かを確かめる（2026-12-11 にフックを修正）。古ければ、メイン側の `.claude/settings.json` に修正が入っているかを見る。確認できたらこの行を消す。
- 次フェーズをユーザーに確認する。候補 = 言語の追加（idea_56・手順書の依頼文で Codex に頼む・1 言語目はドイツ語を推奨）/ 不具合で直した方がよい順 = idea_45・75・82・70・48。ほかは `instructions/phase/current.md`「次フェーズ候補」と `instructions/backlog/INDEX.md`。決まったら `/phase_start`（暫定仕様先行なら先に `/spec_draft`）。
- ユーザーへ確認: ローカルの main へ取り込むか（push はユーザー）。

## blockers
- なし

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
