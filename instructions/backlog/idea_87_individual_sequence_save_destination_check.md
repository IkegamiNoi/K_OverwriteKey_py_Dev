# idea_87_individual_sequence_save_destination_check.md

## 概要

**個別の「出力シーケンスを保存」にも、書き込み前の照合を入れる。**
今は照合をせずにそのまま書くので、保存先に開いている構成セット本体・startup・他の子（キーマップ・トリガーセット・他の出力シーケンス）のファイルを選ぶと、それらを上書きできてしまう。

## 起票経緯（2026-12-05）

phase 90 task_05 の実機目視（macOS）で、「キーマップを名前を付けて保存」が構成セット本体を上書きできると分かった。その対処（[暫定 69](../history/69_save_destination_check_covers_all_writes.md) v0.7 §5.1）を調べる中で、出力シーケンスの個別保存も照合をまったく持たないことが分かった。phase 90 ではキーマップとトリガーセットの個別保存だけを直すことにし（ユーザー 2026-12-05・案 A）、こちらは分けた（暫定 69 §9）。

## 現状

- `keyseq/application/config_service/child_file_io.py` の `save_sequence_file`: `build_sequence_payload` で作った内容を、照合をせずに `repository.save_json` で書く。
- 呼び出し元: `keyseq/presentation/controllers/config_io/sequence_file_io.py:62`。

## 提案（方向性・要設計）

- キーマップとトリガーセットの個別保存（暫定 69 §5.1）と同じ照合を通してから書く。照合の中身:
  - W: 保存先 + 構成セット本体 + startup
  - K: runtime 全体の、保存しない子の source_path（自分自身の source_path は除く）
- 文言は既存の `destination_duplicate` と `destination_overlaps_unsaved_child` を使う。

## 想定スコープ

- application（`child_file_io.py`）と、構成セットのパス・runtime 全体を渡す presentation の配線。
- 正本 data_schema §5.8.7（個別保存）を改訂する見込み。
