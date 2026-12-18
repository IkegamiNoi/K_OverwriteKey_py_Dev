# task_04_spec_promotion

## 目的

暫定 77 を正本へ昇格し、phase 107 を締める（暫定 77 §7・`.claude/rules/task_execution.md`「フェーズ完了時」）。**文書だけ。`keyseq/` は変えない。**

## 対象範囲

- 正本: `features.md` §4.6（既知の制限を消す）・§4.7「編集の窓」（Command 付きのキー）・§4.8「OS からの終了の要求」（判定 2・ホットキーの記録中）/ `key_input.md` §7.4「記録用のフック」（Command 付きのキー・同梱のレイアウトの行数）/ `codebase_map.md`
- 暫定 77 の凍結・`history/README.md`
- `decisions_archive/107_mac_command_key_in_capture.md`・`decisions.md` の索引・`current.md`（直近の領域・完了フェーズのリンクは直近 3 件・次採番）・`residuals.md`
- idea_93 の行を `backlog/INDEX.md` から `INDEX_done.md` へ
- フェーズ完了前のレビュー（deep-reviewer ＋ Codex 敵対的）・`/refactor_check`（計測は verifier）
- `/save_state` → `/save_handoff`・試験用のレイアウト（git の対象外）の削除

## 読むファイル

- 暫定 77 §7 / 正本の該当節 / `.claude/skills/refactor_check/SKILL.md`・`save_handoff/SKILL.md`

## 含まない

- コードの変更（レビューで要るとなれば枝番を起票してユーザーに確認）

## 確認

- 正本に暫定 77 §2・§3 の内容が漏れなく入り、矛盾が無い（レビューで確かめる）
- 台帳の番号とリンクが正しい

## 完了条件

- 上記確認・フェーズ完了前のレビューの採否をユーザーが決めた・`/refactor_check` の判定を記録した。

## 結果（2026-12-18）

- 正本へ反映（`features.md` §4.6〜§4.8・`key_input.md` §7.4・`codebase_map.md`）・暫定 77 を凍結・台帳と記録を更新・idea_93 を完了。
- 完了前のレビュー（deep-reviewer ＋ Codex 敵対的）の採否はユーザー判断（パネルの Esc = task_02c で直す）と推奨どおり。`decisions_archive/107`。
- `/refactor_check` = 不要。
