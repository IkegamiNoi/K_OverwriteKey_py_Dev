# task_02_close

## 目的

phase 116 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。暫定 81 を正本へ昇格して凍結する（暫定 81 §7）。
**文書作業のみ（メインセッション）。コードは変えない（レビューの指摘で直す場合はユーザー判断の後に別途）。**

## 対象範囲（文書のみ）

- 正本反映: `spec_detail/data_schema/5_08_06_dependency_index.md` の「見送りの持ち越しと、保存確認での確認」に暫定 81 §3（加わる経路・刈り取りの時・共有一覧の判定・本文・「保存しない」の線引き・既知の限界）を入れる。`5_08_07_individual_save.md` の直接の親を未保存にする項に 1 句。
- 暫定 81 の凍結・`instructions/history/README.md` の 81 の行
- 全体テスト（Mac）を verifier で実測（tests 全体・tests_ui はモジュールごと・compileall・smoke）
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer → 指摘の採否はユーザー
- `.claude_data/state/decisions_archive/116_unrecorded_child_ref_on_skip.md` の作成と `decisions.md`「アーカイブ索引」への 1 行
- `instructions/phase/current.md`（アクティブ = なし・直近の領域・完了フェーズのリンクは直近 3 件・前の領域の残件を `residuals.md` へ）
- idea_99 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `codebase_map.md` は必要なら 1 句（`keymap_set_deferred_parents.py` の説明に個別保存からの追加）
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- `/save_state` → `/save_handoff`

## 読むファイル

1. `instructions/history/81_unrecorded_child_ref_on_skip.md` §3・§7
2. `instructions/common/spec_detail/data_schema/5_08_06_dependency_index.md`・`5_08_07_individual_save.md:45-46`
3. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`
4. `instructions/common/rules_detail/pitfalls/test_baseline.md`

## 含まない

- コードの変更
- Windows の全体テストと実機目視（残件として decisions_archive に書く。実機目視は phase 115 の残件とまとめてユーザーへ依頼）

## 確認

- 全体テストの失敗が `test_baseline.md` の既知のものだけであること
- 正本の改訂が暫定 81 §3 と食い違わないこと（deep-reviewer の観点に含める）
- current.md の次採番（117）・リンク・INDEX / INDEX_done の移動が正しいこと

## 完了条件

- 上記確認・deep-reviewer と Codex 敵対的レビューの指摘の採否をユーザーが決めたこと（deep-reviewer を reviewer 採用相当とする）。
