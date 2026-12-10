# task_04_integration_and_promotion

## 目的

phase 97 の統合の確認と締め（暫定 73 §10・§12・`.claude/rules/task_execution.md`「フェーズ完了時」）。**文書作業が中心。本体のコードは統合レビューの指摘の修正だけ。**

## 対象範囲

### 統合の確認

- `deep-reviewer` + `codex-reviewer`（対象 = `be92c042..HEAD` の差分・暫定 73 §10 の受け入れ条件 1〜8 を観点に）。指摘は採否をユーザーに確認してから直す。

### 正本反映（暫定 73 §12）

- `data_schema.md` §5.2・§5.4・§5.11.6 / `features.md` §4.4・§4.8 / `key_input.md` §7.7・§7.9。
- `ui_terms.md` §4 に意図を追記（ユーザー 2026-12-10）:「問いの文から読み取れない別の操作を、本文で はい / いいえ に割り当てない（例: 『いいえ』で別名保存）。問いのとおりの意味の はい / いいえ は使ってよい」+ 経緯（暫定 51 §3.5）。
- `codebase_map.md`: domain の `os_adaptation`・application の `import_adaptation`・presentation の `import_os_adaptation`・Import の流れ。
- 「キー置換の 1 対」（暫定 73 §5.5 v0.5）・件数の数え方（変更した文字列フィールド数）も正本に入れる。

### 締め

- 暫定 73 を凍結・`instructions/history/README.md` の 73 を凍結に。
- `decisions_archive/97_import_os_adaptation.md`・decisions.md の索引。
- `instructions/phase/current.md` の完了記載（次採番・直近 3 件）。
- idea_90 を `INDEX_done.md` へ。
- `/refactor_check`（`PHASE_BASE` = `be92c042`）。
- 実機目視（ユーザー）: Windows で Export → ファイルの `source_os` / 確認の はい・いいえ・キャンセル / 結果の知らせ。可能なら macOS で Import。
- `/save_state` → `/save_handoff`。

## 読むファイル

1. `instructions/history/73_import_os_adaptation.md`（§10・§12）
2. 正本の各節（上の一覧）・`instructions/common/codebase_map.md` の config_io / config_service / domain の節

## 含まない

- 新しい機能・読み替えの規則の変更。

## 確認

- 統合レビュー 2 本の結果と採否・正本反映後の reviewer（整合確認）・tests / tests_ui は統合レビューで修正が入ったときだけ再実行。

## 完了条件

- 上記の締めの項目すべて・実機目視 OK・**reviewer 採用**（正本反映の整合）。
