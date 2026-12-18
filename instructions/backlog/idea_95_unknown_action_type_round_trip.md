# idea_95_unknown_action_type_round_trip.md

## 概要

**知らない種類のアクションの行を開いて何も変えずに OK すると、行の中身が変わる**。
ラベルの前後の空白が削られ、`value` が数値や null なら文字（空文字）になる。**変えていなければ元の dict をそのまま返す**ようにしたい。

## 起票経緯（2026-12-18）

出所: phase 109 の完了判定の Codex 敵対的レビュー（high）。phase 109 の変更ではなく、phase 72 からある動き（ユーザー判断「idea に起票して後で」）。

## 現状

- `keyseq/presentation/dialogs/action_dialog.py:258-264`: 未知の種類は元の dict を写したうえで、`value` / `label` をダイアログの欄の値で上書きする（`label` は `strip()` 済み・`value` は StringVar を通る）。
- 正本 `features.md` §4.6「カウンター」の既存の行の項に「元の dict に値・ラベルの欄の内容だけを写して保存し直す」と書いた（phase 109）。
- テスト: `tests_ui/test_action_dialog_labels.py` の `test_unknown_type_is_displayed_and_saved_unchanged` は `value` / `label` を持たない行だけを見る。

## 提案（方向性・要設計）

- 欄の値が開いたときから変わっていなければ、元の dict をそのまま返す。変えたときだけ写す（ラベルの trim の扱いも決める）。
- 空白つきのラベル・null / 数値の `value`・ほかのキーを持つ行の往復テストを足す。

## 想定スコープ

- presentation（`action_dialog.py`）とテストのみ。正本 §4.6 の 1 文。保存の形は変えない。
