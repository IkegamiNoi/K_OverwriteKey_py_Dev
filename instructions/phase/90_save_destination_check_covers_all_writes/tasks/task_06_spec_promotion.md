# task_06_spec_promotion

## 目的

暫定 69（最終 v0.9）を正本へ昇格し、フェーズを閉じる（`.claude/rules/task_execution.md`「フェーズ完了時」）。文書作業で、メインセッションが直接行う（`agent_selection.md`）。**コード・JSON スキーマは変えない。**

## 対象範囲（文書のみ）

- 正本 `instructions/common/spec_detail/data_schema/` を更新する。
  - `5_08_03_save_plan.md`: 既定規則（元パスの実在）、既存の子の保存先の予約（全保存・子ごと・外し方・明示先の印）、書き込み前の照合（W・K・規則・理由の順・例外・帰結・対象外）
  - `5_08_05_confirm_dialog.md`: 確認後のずれの再確認（付け替えの無い保存・一覧外の行・個別保存）、通知の条件
  - `5_08_07_individual_save.md`: 個別保存 3 経路の照合と予約、アプリのファイル、呼び出し側が runtime を渡すこと（deep 3）、ラベルの戻し、idea_84 の既知の制約
  - `5_08_10_nearby_relocation.md`: ずれの再確認と予約を §5.8.3・§5.8.5 へ寄せる。元ファイルの保護は K の一部として扱う。既知の制約から idea_80 の部分を削る（idea_81 は残す）
  - 親の INDEX `data_schema.md` の §5.8.3・§5.8.7 の 1 行要約
- `instructions/common/codebase_map.md` を更新する（deep 8）。`individual_save_recheck.py`・`child_save_plan`・`keymap_set_child_save_collection`・`keymap_file_io`・`sequence_file_io`・`save_plan_execution`・`split_payloads`・`keymap_save_plan`・`child_file_io` の phase 90 の責務を反映する。
- 暫定 69 の整理（deep 6）と凍結を行う。
  - §3.4 を §3.5 の前へ移す。
  - §10 に実装ファイルを足す。
  - `phase.md:16` の版を直す。
  - `history/README.md` の 69 の行を更新する。
- `.claude_data/state/decisions_archive/90_save_destination_check_covers_all_writes.md` を作る。`decisions.md` の phase 90 節は移し、索引に 1 行を残す。
- `instructions/phase/current.md` に完了を記載する。
- `backlog/INDEX.md` の idea_80・idea_87 を完了にし、`INDEX_done.md` へ移す。
- `/refactor_check` を行う。計測は verifier、判定と提案書の起票はメインセッション。

## 含まない

- 提案書 33 の実施（ユーザー承認の後に `task_06_refactor` などで行う）
- idea_81・83・84・85・86 の内容

## 確認

- 昇格した節が暫定 69 §2〜§5.1 と食い違わない（reviewer の整合確認）。
- `grep idea_80 instructions/common/spec_detail` で既知の制約の残りが無い。

## 完了条件

- 上記確認・**reviewer 採用**・`/refactor_check` の判定を完了報告に記載。
