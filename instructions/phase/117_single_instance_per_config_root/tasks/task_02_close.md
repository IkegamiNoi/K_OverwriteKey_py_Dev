# task_02_close

## 目的

phase 117 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。暫定 82 を正本へ昇格して凍結する（暫定 82 §6）。
**文書作業のみ（メインセッション）。コードは変えない（レビューの指摘で直す場合はユーザー判断の後に別途）。**

## 対象範囲（文書のみ）

- 正本反映: `architecture.md` §3.6 に `AppIdentity.acquire_instance_lock`・ロックファイルの置き場所・起動の流れ（3 通りの分岐・再起動の前の解放）・受容を入れる。`ui_terms.md` §2「用語表」に知らせの文言。`data_schema.md:175`・`features.md:1065` の「受容（idea_70）」の行を、残る場面（ロックが取れなかったとき・旧版が起動中）だけに書き換える。
- 暫定 82 の凍結・`instructions/history/README.md` の 82 の行
- 全体テスト（Mac）を verifier で実測（tests 全体・tests_ui はモジュールごと・compileall・smoke）
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer → 指摘の採否はユーザー
- `.claude_data/state/decisions_archive/117_single_instance_per_config_root.md` の作成と `decisions.md`「アーカイブ索引」への 1 行
- `instructions/phase/current.md`（アクティブ = なし・直近の領域・完了フェーズのリンクは直近 3 件・前の領域の残件を `residuals.md` へ）
- idea_70 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `codebase_map.md` に新しいモジュール（ロック・知らせ）を 1 句ずつ
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- `/save_state` → `/save_handoff`

## 読むファイル

1. `instructions/history/82_single_instance_per_config_root.md` §3・§6
2. `instructions/common/spec_detail/architecture.md:65-82`・`data_schema.md:170-177`・`features.md:1060-1067`・`ui_terms.md` §2「用語表」（知らせの文言を足す行の位置）
3. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`
4. `instructions/common/rules_detail/pitfalls/test_baseline.md`

## 含まない

- コードの変更
- Windows の全体テストと実機目視（残件として decisions_archive に書き、ユーザーへ依頼する）

## 確認

- 全体テストの失敗が `test_baseline.md` の既知のものだけであること
- 正本の改訂が暫定 82 §3 と食い違わないこと（deep-reviewer の観点に含める）
- current.md の次採番（118）・リンク・INDEX / INDEX_done の移動が正しいこと

## 完了条件

- 上記確認・deep-reviewer と Codex 敵対的レビューの指摘の採否をユーザーが決めたこと（deep-reviewer を reviewer 採用相当とする）。
