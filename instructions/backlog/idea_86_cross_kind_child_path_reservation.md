# idea_86_cross_kind_child_path_reservation.md

## 概要

**子の保存先の予約を、種類（キーマップ・トリガーセット・出力シーケンス）をまたいで持つ。**
今は予約が種類ごとなので、新しい子が採番で別の種類の既存の子と同じパスを取りうる。書き込み前の照合（W の重複）で中止になるため、データは壊れない。ただし、利用者には理由の分かりにくい中止になる。

## 起票経緯（2026-12-05）

phase 90 task_05 の統合レビュー（codex-reviewer P2）の指摘。この作りは phase 90 より前からある。採否はユーザー（2026-12-05・推奨どおり別 idea）が決めた。[暫定 69](../history/69_save_destination_check_covers_all_writes.md) の §2・§9 に記録。

## 現状

- `keyseq/application/config_service/split_payloads.py` の `_reserve_existing_children` / `_reserve_sources`: 種類ごとに `PathReservations` を作る。
- 採番（`save_path_resolution.py`）は、同じ種類の予約と使用済みの印しか見ない。
- 書き込み前の照合（`save_plan_execution._validate_destination_overlaps`）は種類をまたいで W・K を見るので、重なれば中止になる。

## 提案（方向性・要設計）

- 案 1: 3 種の予約を 1 つの `PathReservations` に統合する。識別子は `(kind, key)` にする。
- 案 2: 採番のときだけ、他の種類の予約済みのパスを避ける集合として渡す。

## 想定スコープ

- application の予約・採番に限られ、presentation は変えない見込み。
- 仕様変更（正本 data_schema §5.8.3 の予約の範囲）を伴う見込み。
