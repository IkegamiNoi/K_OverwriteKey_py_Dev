# idea_85_json_write_unique_temp_file.md

## 概要

JSON の書き込みは固定名の一時ファイル `<path>.tmp` を `w` で開いて切り詰めてから `<path>` へ置き換える。
**別の子が `<path>.tmp` を参照していると、保存先の照合を通っても、その中身が消えて参照が切れる**。
一時ファイルを**保存先と同じフォルダに排他的に作る一意名**にする。

## 起票経緯（2026-12-05）

暫定 69（phase 90）の確定前の Codex 敵対的レビューの指摘 4（high）。保存先の照合ではなく infrastructure の書き込み方式の問題で、
`.tmp` を参照する子は通常の操作では生まれないため、ユーザー判断（2026-12-05）で暫定 69 から分離した（[暫定 69](../history/69_save_destination_check_covers_all_writes.md) §2・§9）。

## 現状

- `keyseq/infrastructure/json_repository.py:13-20` の `save_json`: `temp_path = f"{path}.tmp"` を `open(..., "w")` → `os.replace(temp_path, path)`。
- 読込は `.tmp` の名前を拒否せず `sequence_path` としてそのまま解決する（`keyseq/application/config_service/split_loading.py:520-536`・Codex の申告・要確認）。
- 前回の書き込みが途中で落ちて `.tmp` が残った場合も、次の保存で黙って上書きされる。

## 提案（方向性・要設計）

- `tempfile.NamedTemporaryFile(dir=<保存先のフォルダ>, delete=False)` 等で一意名を排他的に作り、書き終えてから `os.replace`。失敗時は一時ファイルを消す。
- 両 OS（Windows の `os.replace` の制約・権限）で確認する。

## 想定スコープ

- 含む: infrastructure の `JsonRepository.save_json`・テスト（`a.json` の保存後も、別の子が参照する既存の `a.json.tmp` の内容とパスが保たれる）。
- 含まない: 保存計画の照合（暫定 69）。
- 仕様変更: ほぼ無し（書き込みの原子性の規定があれば追記）。
