# task_01_spec_key_input

## 目的

正本 `instructions/common/spec_detail/key_input.md` §7.4 に「記録中の記録欄のクリップボード」の項目を足す
（phase.md「確定」のとおり。直接改訂モードのため実装〔task_02〕より先に確定する）。
**文書のみ・コード不変・スキーマ不変。**

## 対象範囲（正本 1 ファイル・1 項目の追加のみ）

### `instructions/common/spec_detail/key_input.md` §7.4

「記録中の IME」の項の直前に 1 項目を足す。書くこと:

- 対象の入口（#1・#2・#5・#6）と止める仮想イベント（`<<Paste>>`・`<<Cut>>`・`<<Copy>>`）
- 理由（クラスの bind が窓の bind より先に走る・貼り付けではクリップボード全体を読む・Cut / Copy はクリップボードを書き換える）
- 期間（記録の開始から終了まで・終了後は戻る・開始 / 終了の重複）
- 記録の結果は変えないこと
- 対象外（#3・#4・#7・#8・記録欄以外の入力欄）

## 読むファイル

- `instructions/common/spec_detail/key_input.md` §7.4 の「記録の入口」「記録中の IME」の項（164〜171 行付近）
- `instructions/phase/94_capture_field_clipboard_guard/phase.md`

## 含まない

- 実装・テスト（task_02）
- `codebase_map.md` の更新・decisions_archive（task_03）

## 確認

- 追加した項目が phase.md「確定」「スコープ」と食い違わないこと
- §7.4 の既存の項目の番号（#1〜#8）・用語と一致すること

## 完了条件

- 上記確認・**reviewer 採用**。
- 実機目視なし（文書のみ）。
