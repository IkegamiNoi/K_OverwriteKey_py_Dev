# idea_81_startup_write_failure_runtime_paths.md

## 概要

構成セットの保存で、子と構成セット本体を書き終えた後に **startup の書き込みだけが失敗すると、画面が持つ子の source_path が更新されない**。
ディスク上の構成セットは新しい子を指すのに、画面は古い子を指したままになり、その後の個別保存が**元の（他の構成セットと共有の）ファイル**を書き換えうる。
**構成セット本体の書き込みを確定点**とし、それ以降の失敗でも画面の保存先をディスクに合わせる。

## 起票経緯（2026-12-02）

phase 88 のフェーズ完了判定前の Codex 敵対的レビューの指摘 5（high）。phase 88 より前からある穴のため、ユーザー判断（2026-12-02）で分離した。
phase 88 の nearby 保存（既存の子を写して付け替える）で、元ファイルが他の構成セットと共有のまま残るため影響が出やすくなった。

## 現状

- `keyseq/application/config_service/save_plan_execution.py:163-189` `_write_runtime_payloads`: 子 → 構成セット本体（`:187`）→ startup（`:189`）の順に書く。
- `:245-272`: startup で例外が出ると `_apply_runtime_save_state`（`apply_saved_child_paths` を含む）に到達しない。
- 正本: `data_schema/5_08_06_dependency_index.md`（§5.8.6 依存関係と保存先の記録の更新）。

## 提案（方向性・要設計）

- 構成セット本体を書けた時点で `apply_saved_child_paths` 相当の画面の保存先の更新を行い、startup の失敗は別に通知する（保存自体は成功扱いか、部分成功の扱いかは要検討）。
- 代替: startup を先に書く（失敗時に何も書いていない状態にする）。ただし startup が新しい構成セットのパスを指すため、順序の意味の再検討が要る。

## 想定スコープ

- 含む: application の書き込み順序・失敗時の画面の状態・通知・テスト（startup の失敗を差し込み、その後の個別保存先を確かめる）。
- 含まない: 書き込み前検証の対象の拡張（[idea_80](idea_80_save_destination_check_covers_all_writes.md)）。
- 仕様変更あり（§5.8.6）。
