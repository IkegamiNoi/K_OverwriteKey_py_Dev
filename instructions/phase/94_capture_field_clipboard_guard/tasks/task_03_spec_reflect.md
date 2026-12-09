# task_03_spec_reflect

## 目的

phase 94 の正本反映と記録（`.claude/rules/task_execution.md`「フェーズ完了時」）。直接改訂モードのため正本 `key_input.md` §7.4 は task_01 で改訂済み。
**文書のみ・コード不変。**

## 対象範囲（文書のみ）

- `instructions/common/codebase_map.md`: presentation の一覧に `capture_field_clipboard.py` の行を足し、phase 94 の節（仕様・部品・入口・テスト）を phase 60 / 66 の節の近くに足す
- `.claude_data/state/decisions_archive/94_capture_field_clipboard_guard.md` の作成と、`decisions.md` の索引の 1 行（phase 94 の節は索引へ移して消す）
- `instructions/phase/current.md`: アクティブなフェーズ = なし・直近の領域・完了フェーズのリンク（直近 3 件）
- `/refactor_check`（測定 = verifier・判定 = メイン）
- 起票元 idea・暫定仕様・提案書はないため、`backlog/INDEX.md`・`history/README.md`・`modified_proposal/INDEX.md` は更新しない（refactor_check が推奨なら提案書の台帳だけ更新）

## 読むファイル

- `instructions/common/codebase_map.md` の presentation の一覧（`key_capture_ime.py` の行）と phase 60 / 66 の節
- `.claude_data/state/decisions.md` の phase 94 の節・`decisions_archive/93_disk_reference_chain_protection.md`（書式の手本）

## 含まない

- コードとテストの変更（task_02 で完了）

## 確認

- current.md の番号・リンクが実在する / codebase_map の記述が実装（`capture_field_clipboard.py` の関数名・4 入口の関数名）と一致する

## 完了条件

- フェーズ完了判定前のレビュー（`deep-reviewer` + `codex-adversarial-reviewer`）の指摘をユーザー判断のうえ反映・refactor_check の判定を記録。
- 実機目視なし（task_02 で macOS / Windows とも OK・2026-12-09）。
