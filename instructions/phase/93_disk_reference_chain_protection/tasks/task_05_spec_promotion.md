# task_05_spec_promotion

## 目的

phase 93 の最終タスク。暫定 72（v0.8）を正本へ反映して凍結し、フェーズの完了記録をまとめる（`.claude/rules/task_execution.md`「フェーズ完了時」・暫定 72 §7）。
task_04 の統合レビューで「task_05 で直す」とした M4（§3.8 の v0.7 の既知の制約の書き方）と deep-reviewer の正本への提案を反映する。
**文書作業のみ**（コードは変えない）。

## 対象範囲（文書のみ）

- 正本 `instructions/common/spec_detail/data_schema/5_08_02_runtime_internal_keys.md`: 離れたパスの一覧 V（`_vacated_paths`・runtime データの直下・要素 `{path, kind, parent_path}`）を追加。足す時・親のファイルの候補・出力シーケンスの例外（v0.7）・消す時（掃除の 2 条件・`unread_files` による「読めない祖先」）・開く / 新規 / Import で空にする・Export に出さない・正規化で落とさない（暫定 72 §3.2）。Import が JSON 中の `_vacated_paths` を読む件（L6）は止めすぎ側として既知の制約に書く。
- 正本 `5_08_03_save_plan.md`「書き込み前の照合」:
  - K の「別名保存する子のうち直接の親を書かない子の元の source_path」を削除。
  - 用語（実際に書く先・根・保存後の参照の鎖・Q の項目と「読まれる」判定・D）・照合の規則 (a)(b)・V*・W / K は `_paths_refer_to_same_file`、D は「読まれるか」で判定することの明記・辿るときの扱い（§3.6・v0.8 の通常のファイルでないもの）・理由の優先順位（relocation → unsaved → disk_reference → duplicate）と文言（F を出す）・複製前のプレビューにも適用。
  - 「帰結」の書き換え（B の親も書くなら通る / 書かないなら D と V* で中止）。
  - 既知の制約（暫定 72 §3.8 の全項目。v0.7 の項は M4 の書き方「同じ実体の中に X を元パスに持つ行が残っている間に、別の行が X を離れた場合」）。
- 正本 `5_08_07_individual_save.md`: 各個別保存（キーマップ・トリガーセット・出力シーケンス）の照合に D を追加（根 = 開いている構成セットのファイル・根なしでは D を作らない・書かないアプリのファイルは D と照らさない〔W6〕・トリガーセットを書く子として渡す）。末尾の既知の制約（idea_84）を削除。
- 正本 `5_08_10_nearby_relocation.md`: 予約は D を避けず採番先が D に当たると中止すること・移す子の元ファイルの照合が D より先に効くこと。
- `instructions/common/codebase_map.md`: `disk_reference_chain.py`・`vacated_paths.py`・`disk_reference_check.py` の追加と、`save_plan_execution.py`・`child_file_io.py`・`keymap_save_plan.py`・ConfigService の委譲メソッド・presentation の記録呼び出しの行。
- 暫定 72 の凍結（ヘッダ）と `instructions/history/README.md` の行。
- `.claude_data/state/decisions_archive/93_disk_reference_chain_protection.md` の作成と `decisions.md` からの移動・アーカイブ索引の 1 行。保留した指摘（Codex P2 `..` を含むリンク・M5・L3〜L6）は `instructions/backlog/deferred_tasks.md` へ。
- idea_84 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ。
- `instructions/phase/current.md` の完了記載（アクティブなフェーズ = なし・直近の領域を phase 93 に差し替え・完了フェーズのリンクは直近 3 件・次採番 phase 94 / 暫定 73 / decisions 94 は据え置き）。
- `/refactor_check`（L1 = `save_plan_execution.py` 734 行・`__init__.py`・`collect_disk_references` の関数長を判定材料に入れる）。

## 読むファイル

- [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3・§7
- 正本の上記 4 ファイル・`codebase_map.md` の config_service の節
- `.claude_data/state/decisions.md` の phase 93 節

## 含まない

- コードの変更（`/refactor_check` が推奨なら提案書の起票まで・実施はユーザー承認後）
- 保留した指摘の修正（deferred_tasks への記録のみ）・idea_83・idea_85

## 確認

- 正本の改訂が暫定 72 §2・§3 と食い違わない（フェーズ完了判定前のレビュー: `deep-reviewer` + `codex-adversarial-reviewer`）
- 台帳（history/README・INDEX / INDEX_done・current.md・decisions 索引・deferred_tasks）のリンクが実在する

## 完了条件

- 上記確認 pass・フェーズ完了判定前のレビューの指摘の処置済み。
- 実機目視は task_04 で実施済み（ユーザー OK 2026-12-09）。
