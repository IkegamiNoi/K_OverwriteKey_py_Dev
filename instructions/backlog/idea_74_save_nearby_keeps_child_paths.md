# idea_74_save_nearby_keeps_child_paths.md

## 概要

構成セットを「名前を付けて保存」で構成フォルダの外へ保存し、「保存場所の選択」で**「構成セットと同じフォルダ」を選んでも、保存されるのは構成セットだけ**で、子ファイル（キーマップ・トリガーセット等）は**既存の参照先のまま**になる。問いかけの文言と結果が合っていないので、選んだとおりに子ファイルも同じフォルダへ保存されるようにする（または問いかけの意味を結果に合わせる）。

## 起票経緯（2026-11-29）

phase 85 task_04 の Mac 開発実行の目視（ユーザー）。phase 85 が保存場所の選択に入れた変更は、選ばずに消えたときの「中止」の分岐だけ（`keymap_set_io.py:800-801`）で、「同じフォルダ」を選んだときの処理には触れていない → 既存の欠陥。ユーザー判断「別途修正の必要がある」。

## 現状

- `keyseq/presentation/controllers/config_io/keymap_set_io.py:786-804` の `choose_split_base_dir_for_keymap_set`: 構成フォルダの外なら `ask_choice` で「同じフォルダ（nearby）/ 既定の場所（default）」を聞き、nearby なら保存先のフォルダを `split_base_dir` として返す。
- `split_base_dir` は `save_keymap_set_to`（同 `:131-`）から子ファイルの保存の計画（`_collect_child_save_plan`・`application/config_service/keymap_save_plan.py`・`save_path_resolution.py`・`split_payloads.py`）へ渡る。
- **未調査**: `split_base_dir` が既に保存先のある子ファイル（既存の参照先を持つもの）にも効くのか、新しい子ファイルだけに効くのか。実際の挙動からは、既存の参照先を持つ子ファイルには効いていないとみられる（`source_path` の尊重・idea_12 の記述と関係しうる）。
- 正本: `instructions/common/spec_detail/` の構成セットの保存・子ファイルの保存先の節（未特定。着手時に特定する）。

## 提案（方向性・要設計）

- A: 「同じフォルダ」を選んだら、既存の参照先を持つ子ファイルも同じフォルダへ写して参照を付け替える（既存のファイルは残す / 動かさない、の扱いを決める）。
- B: 今の挙動（既存の子ファイルは参照先のまま・新しい子ファイルだけ同じフォルダ）を仕様とし、問いかけの文言をそれに合わせる。
- 他の構成セットと共有している子ファイル（共有の状態 `SHARE_SHARED` 等）をどう扱うかを決める必要がある。

## 想定スコープ

- 含む: 保存場所の選択の結果と子ファイルの保存先の対応・必要なら文言（`ja.json` / `en.json`）。
- 影響レイヤ: presentation（config_io）と application（config_service の保存の計画）。
- 仕様変更の見込み: あり（保存先の規則）。`spec_change_workflow.md` に従い、着手時にモードを選ぶ。
