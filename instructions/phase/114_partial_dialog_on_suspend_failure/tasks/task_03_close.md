# task_03_close

## 目的

phase 114 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書作業のみ（メインセッション）。コードは変えない（レビューの指摘で直す場合はユーザー判断の後に別途）。**

## 対象範囲（文書のみ）

- 全体テスト（Mac）を verifier で実測（tests 全体・tests_ui はモジュールごと・compileall・smoke）
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer → 指摘の採否はユーザー
- `.claude_data/state/decisions_archive/114_partial_dialog_on_suspend_failure.md` の作成（`decisions.md` 末尾の phase 114 節を移す）と「アーカイブ索引」への 1 行
- `instructions/phase/current.md`（アクティブなフェーズ = なし・直近の領域・完了フェーズのリンクは直近 3 件・次採番 115）
- idea_98 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `codebase_map.md` は変更不要か確かめる（ファイル構成は変えないため）
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- `/save_state` → `/save_handoff`

## 読むファイル

1. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`
2. `instructions/phase/current.md`
3. `instructions/common/rules_detail/pitfalls/test_baseline.md`

## 含まない

- コードの変更
- Windows の全体テスト（残件として decisions_archive に書く。例外の注入でしか起きない経路のため実機目視はなし）

## 確認

- 全体テストの失敗が `test_baseline.md` の既知のものだけであること
- current.md の次採番（115）・リンク・INDEX / INDEX_done の移動が正しいこと

## 完了条件

- 上記確認・deep-reviewer と Codex 敵対的レビューの指摘の採否をユーザーが決めたこと（deep-reviewer を reviewer 採用相当とする）。
