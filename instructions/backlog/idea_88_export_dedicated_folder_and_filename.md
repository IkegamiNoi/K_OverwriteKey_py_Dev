# idea_88_export_dedicated_folder_and_filename.md

## 概要

**Export に専用のフォルダを用意し、既定のファイル名を「構成セットの名前 + export」にする。**
今は保存先の既定が `user/` 直下・ファイル名が固定の `config.json` で、どの構成セットの書き出しか分かりにくく、起動設定（`config/config.json`）と同じ名前になる。

## 起票経緯（2026-12-06）

phase 91 task_05 の実機目視（ユーザー）で出た要望。phase 91 の範囲（種類の違うフォルダへ保存するときの確認）の外なので分けた。

## 現状

- `keyseq/presentation/controllers/config_io/keymap_set_io.py` の `export_config`: `initialdir` = `user_root`（無ければ `base_dir`）・`initialfile` = `"config.json"` 固定。
- 種類は `FOLDER_KIND_EXPORT`（`keyseq/presentation/config_paths.py`）があるが、対応する既定のフォルダは無い（`classify_save_destination` の既定のフォルダ一覧に Export は無い）。

## 提案（方向性・要設計）

- 専用フォルダ（例: `user/exports/`）を既定の保存先にする。無ければ作る（作る時機 = ダイアログを開く前か・保存時か）。
- 既定のファイル名 = `<構成セットのファイル名の stem>_export.json`（例: `default_export.json`）。構成セットが未保存のときの名前は要検討。
- 専用フォルダを既定のフォルダの種類（`export`）として `classify_save_destination` に加えるか（加えると phase 91 の確認が他の種類の保存でもそのフォルダに効く）。

## 想定スコープ

- presentation（`keymap_set_io.py`・`config_paths.py`）が中心。スキーマ変更なし。
- 正本 `spec_detail` の Export・フォルダ構成の記述の改訂が要る見込み（直接改訂モードで足りる規模か要判断）。
