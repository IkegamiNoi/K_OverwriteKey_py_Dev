# idea_78_entry_undo_shortcut.md

## 概要

**入力欄で Cmd+Z（macOS）/ Ctrl+Z（Windows）の取り消しを使えるようにするか**を決める。今は入力欄に取り消しの仕組みが無く、押しても何も起きない。

## 起票経緯（2026-11-30）

phase 87 task_04 の Mac 目視（ユーザー）。暫定 66 §4 M4・§6 の 5 が「Cmd+C/V/X/A/Z が退行しない」と Z を含めていたが、取り消しは元から未実装だった（暫定 66 v0.6 で Z を外した・decisions phase 87）。

## 現状

- `keyseq/` に入力欄の取り消し（`<<Undo>>`・`undo=True`・Cmd+Z / Ctrl+Z の bind）は無い（`undo` はシーケンスの実行履歴 `application/sequence_history.py` のみ）。
- Tk の Entry / ttk.Entry は取り消しの機能を持たない（Text は `undo=True` で持てる）。

## 提案（方向性・要設計）

- A: Entry 向けに小さな取り消しの履歴（変更前の値の記録）を共通の部品で持ち、Cmd+Z / Ctrl+Z（とやり直し）を bind する。
- B: Text を使う欄だけ `undo=True` にする（Entry は対象外）。
- C: 今のまま（取り消しは無い）を仕様とし、正本に明記する。

## 想定スコープ

- 含む: 入力欄のキーの割り当て・取り消しの履歴。影響レイヤ = presentation。仕様変更 = あり（入力欄の操作の節）。
- 含まない: キーマップ・シーケンスの編集の取り消し（別の話）。
