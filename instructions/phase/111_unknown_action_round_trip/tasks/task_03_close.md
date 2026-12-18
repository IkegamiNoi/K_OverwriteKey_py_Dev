# task_03_close

## 目的

phase 111 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書作業のみ（メインセッション）。コードは変えない。**

## 対象範囲（文書のみ）

- `.claude_data/state/decisions_archive/111_unknown_action_round_trip.md`（`decisions.md` の phase 111 節を移し、本体の「アーカイブ索引」に 1 行）
- `instructions/phase/current.md`（アクティブなフェーズ = なし・直近の領域・完了フェーズのリンクは直近 3 件・次採番 112）
- idea_95 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `codebase_map.md` は変更不要か確かめる（ファイル構成は変えないため）
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- `/save_state` → `/save_handoff`

## 読むファイル

1. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`
2. `instructions/phase/current.md`

## 含まない

- コードの変更
- Windows の全体テスト（残件として decisions_archive に書く）

## 確認

- current.md の次採番・リンク・INDEX / INDEX_done の移動が正しいこと

## 完了条件

- 上記確認・deep-reviewer と Codex 敵対的レビューの指摘の採否をユーザーが決めたこと・**reviewer 採用**相当（deep-reviewer）。
