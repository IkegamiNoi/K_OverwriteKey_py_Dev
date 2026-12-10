# idea_90_import_os_adaptation.md

## 概要

**Export した構成セットを別の OS で Import したとき、その OS に合わせて読み替えられるようにする**
（例: Windows で作ったものを macOS で読む・その逆）。

## 起票経緯（2026-12-10）

出所: ユーザー要望（idea 追加の相談）。

## 現状

- Import / Export は単一 JSON 互換（`data_schema.md` §5.2・§5.4・`features.md` §4.4）。
  中身はそのまま読み込み、OS による変換は無い
- OS で違いが出うるもの（要調査）: キー名（Ctrl / Cmd・Alt / Option・Windows キー等。両 OS 共通の割り当て禁止キーは `features.md` §4.4 付近）、
  `keyboard_layout` / `external_keyboard_layouts`（配列・外部レイアウトのパス）、`file_line` 等のファイルパス、
  出力シーケンスのショートカット（コピー・貼り付けの修飾キー）
- キー名の正規化は `key_input.md` §7（phase 75 で両 OS の名前を整理）

## 提案（方向性・要設計）

- Export 時に作成元の OS を書く任意の項目を足し、Import 時に今の OS と違えば変換するか確認する案
- 変換の範囲を決める: 修飾キーの読み替え（ctrl ⇔ cmd 等）だけか、パス・レイアウトまで含むか
- 変換できない・意味が変わるものは警告して残す（既存データは消さない方針・`data_schema.md` §5.1）
- 変換の向き・対応表は domain 側の純関数に置く

## 想定スコープ

- 含む: Import / Export の経路、変換の規則、確認・警告の文言
- 含まない: 通常の保存 / 読込（split）の変換（要否は設計時に判断）
- 仕様変更あり（JSON に任意キー追加の可能性・`data_schema.md` / `features.md` / `key_input.md`）。複数ファイルに跨るため暫定仕様先行の見込み
- 関連: [idea_91](idea_91_settings_out_of_keymap_set.md)（設定を config.json へ移すと Import で持ち込む範囲が変わる）
