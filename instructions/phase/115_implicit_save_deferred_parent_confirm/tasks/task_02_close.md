# task_02_close

## 目的

phase 115 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。暫定 80 を正本へ昇格して凍結する（暫定 80 §9）。
**文書作業のみ（メインセッション）。コードは変えない（レビューの指摘で直す場合はユーザー判断の後に別途）。**

## 対象範囲（文書のみ）

- 正本反映: `spec_detail/data_schema/5_08_06_dependency_index.md` の deferred index の項に、暫定 80 §3（未解消の見送り・続けるかの確認・やめるときの扱い・対象外）を入れる。`features.md` には保存確認の総論の節が無い（`grep` で確認済み）ため、§5.8.6 を正とし、`features.md` は変えない。`ui_terms.md` は変えない（ボタンの文字は個別の文言）。
- 暫定 80 の凍結（ヘッダ）・`instructions/history/README.md` の 80 の行
- 全体テスト（Mac）を verifier で実測（tests 全体・tests_ui はモジュールごと・compileall・smoke）
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer → 指摘の採否はユーザー
- `.claude_data/state/decisions_archive/115_implicit_save_deferred_parent_confirm.md` の作成と `decisions.md`「アーカイブ索引」への 1 行
- `instructions/phase/current.md`（アクティブ = なし・直近の領域・完了フェーズのリンクは直近 3 件・前の領域の残件を `residuals.md` へ）
- idea_82 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `codebase_map.md` は変更不要か確かめる（ファイル構成は変えないため）
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- `/save_state` → `/save_handoff`
- 完了報告に残す: `data_schema.md:244`（キーボード配列の変更の前の保存）と実装の食い違い・保存が成功したときの通知の出し直しの中身を確かめる assert が無いこと

## 読むファイル

1. `instructions/history/80_implicit_save_deferred_parent_confirm.md` §3・§9
2. `instructions/common/spec_detail/data_schema/5_08_06_dependency_index.md`
3. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`
4. `instructions/common/rules_detail/pitfalls/test_baseline.md`

## 含まない

- コードの変更
- Windows の全体テストと実機目視（残件として decisions_archive に書く）

## 確認

- 全体テストの失敗が `test_baseline.md` の既知のものだけであること
- 正本の改訂が暫定 80 §3 と食い違わないこと（deep-reviewer の観点に含める）
- current.md の次採番（116）・リンク・INDEX / INDEX_done の移動が正しいこと
- 実機目視（Windows / macOS: 確認の既定が「やめる」で、Enter・×・Esc のどれでも操作が中止される）をユーザーへ依頼したこと

## 完了条件

- 上記確認・deep-reviewer と Codex 敵対的レビューの指摘の採否をユーザーが決めたこと（deep-reviewer を reviewer 採用相当とする）。
