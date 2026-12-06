# task_05_spec_promotion

## 目的

phase 92 の最終タスク。暫定 71（v0.6）を正本へ反映して凍結し、フェーズの完了記録をまとめる（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書作業のみ**（コードは変えない）。

## 対象範囲（文書のみ）

- 正本 `instructions/common/spec_detail/data_schema/5_08_03_save_plan.md`「既存の子の保存先の予約」: 「予約は子の種類ごと（既知の制約・idea_86）」を 3 種共有の規定へ置き換え（判定の分け方・`(種類, キー)`・種類の違う子が同じ source_path のときは照合で決める・パスの同一性は比較用表記）。括弧書きを「同じ種類の他の子」へ。
- 正本 `5_08_07_individual_save.md`: トリガーセットの保存の採番を 3 種共有へ・表示の保存先と書き込み先の一致（持ち主のキーマップの項目の補完・正規化後の runtime・文字列でない ID）・確認と再確認は出力シーケンスの行だけ・**既知の制約**（旧形式から移行した直後の持ち主のキーマップの規則を書き込み側は持たない・ユーザー判断 2026-12-06）。出力シーケンスの保存の K から外すのは出力シーケンスの参照だけ（R1）。
- `5_08_10_nearby_relocation.md`: 文言の確認のみ（「同じ保存の別の子」は種類をまたいで読めるので変更なし）。
- `instructions/common/codebase_map.md`: `child_file_io.py`・`split_payloads.py`・`child_path_reservation.py`・`save_path_resolution.py` の行。
- 暫定 71 の凍結（ヘッダ）と `instructions/history/README.md` の行。
- `.claude_data/state/decisions_archive/92_cross_kind_child_path_reservation.md` の作成と `decisions.md` からの移動・アーカイブ索引の 1 行。
- `instructions/phase/current.md` の完了記載（アクティブなフェーズ = なし・次採番 phase 93 / 暫定 72 / decisions 93）。
- idea_86 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ。
- `/refactor_check`（D5 = 元パスの集め方の重複を判定材料に入れる）。

## 読むファイル

- [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §7
- 正本の上記 3 ファイル・`codebase_map.md` の該当行

## 含まない

- コードの変更（`/refactor_check` が推奨なら提案書の起票まで・実施はユーザー承認後）
- idea_84・idea_83

## 確認

- 正本の改訂が暫定 71 §3・§4・§7 と食い違わない（フェーズ完了判定前のレビュー: `deep-reviewer` + `codex-adversarial-reviewer`）
- 台帳（history/README・INDEX / INDEX_done・current.md・decisions 索引）のリンクが実在する

## 完了条件

- 上記確認 pass・フェーズ完了判定前のレビューの指摘の処置済み。
