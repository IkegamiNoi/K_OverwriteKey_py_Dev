# task_06_spec_promotion

## 目的

暫定 70（最終 v0.6）を正本へ昇格し、フェーズを閉じる（`.claude/rules/task_execution.md`「フェーズ完了時」）。文書作業で、メインセッションが直接行う（`agent_selection.md`）。**コード・JSON スキーマは変えない。**

## 対象範囲（文書のみ）

- 正本 `instructions/common/spec_detail/`:
  - 新節 `data_schema/5_08_11_default_folder_kind_confirm.md`（暫定 70 §2〜§4・§10 の規則・入口 E1〜E7・既定のフォルダとその種類・基準の構成セット〔E2 = 開いている構成セット〕・判定の順・確認ダイアログ・Export の既定・既知の制約）と親 INDEX `data_schema.md` の 1 行
  - `data_schema.md` §5.4 の起動時に作るフォルダの一覧へ `exports`（作れなくても続ける）
  - `data_schema/5_08_09_orphan_sweep.md`: `user/exports/` は走査しない（R11）
  - `features.md` §4.4（Export の初期値・確認ダイアログの参照）・§4.6「選ばずに消えたダイアログの結果」の該当に本確認を足す
  - `ui_terms.md` A23 キーレイアウト
- `instructions/common/codebase_map.md`: `ConfigPaths` の phase 91 の責務・`destination_kind_confirm.py`・`io_dialogs.py`・起動時に作るフォルダの一覧
- 暫定 70 の凍結（ヘッダ）・`phase.md`（版・task_05b で application を 1 か所変えたこと）・`history/README.md` の 70 の行
- `.claude_data/state/decisions_archive/91_default_folder_kind_confirm.md` の作成と `decisions.md` の phase 91 節の移動・索引に 1 行
- `instructions/phase/current.md` の完了記載・次採番
- `backlog/INDEX.md` の idea_88 を完了にして `INDEX_done.md` へ移す
- `/refactor_check`（計測 = verifier・判定と提案書の起票 = メイン）

## 含まない

- idea_86 の内容・提案書の実施（ユーザー承認の後）

## 確認

- 昇格した節が暫定 70 §2〜§4・§10 と食い違わない（reviewer の整合確認）。

## 完了条件

- 上記確認・**reviewer 採用**・`/refactor_check` の判定を完了報告に記載。
