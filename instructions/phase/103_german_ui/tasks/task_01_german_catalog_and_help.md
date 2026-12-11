# task_01_german_catalog_and_help

## 目的

画面の言語にドイツ語を足す。**規範は手順書 `instructions/common/rules_detail/add_language.md`**。本書は依頼文と、この言語で先に決めたことだけを書く。同梱データの追加のみ・コードとテストは不変。

## 依頼

`instructions/common/rules_detail/add_language.md` に従って、画面の言語を 1 つ足してください。
- 言語: ドイツ語   コード: `de`   `_meta.name`: `Deutsch`
- キーボード配列: 足さない（US TKL を使う）

手順書の「変えてよいファイル」以外は変えず、最後に「報告」の項目を書いてください。

## 対象範囲（新規 2 ファイルのみ）

- `keyseq/shared/i18n/locales/de.json`
- `keyseq/presentation/help/content/help_de.json`

### 設計メモ / 制約（この言語で先に決めたこと）

- 呼びかけは **Sie**。ボタン・メニューは不定詞か名詞の短い形（`Speichern`・`Abbrechen`・`Beenden`）。
- 引用符は `„…“`。ウムラウトと `ß` はそのまま書く（`ae`・`ss` に置き換えない）。
- JSON の文字列の中に `"` を生で書かない（閉じの引用符は `“` U+201C）。
- キー名は訳さない（`Ctrl` を `Strg` にしない。画面のキー名と照らせるようにするため）。
- 複合語で長くなるボタン・見出しは短い言い方を選ぶ。目安は英語の 1.3 倍まで。超えるものは報告に載せる。
- 分担するときは、用語表を先に全部決めてから分ける。最後に主担当が、文言とヘルプの用語と部品名の一致を通しで確かめる。

## 読むファイル

手順書 §3「読むもの」のとおり（配列の行は不要）。

## 含まない

- キーボード配列・`welcome_result.py`・`.spec`・`config/`
- 正本と手順書の修正（気づいた点は報告する。手順書で迷った所・足りなかった所も報告する）
- コード・既存テスト・`ja.json`・`en.json` の変更

## 確認（実測は verifier）

- 手順書 §6 の 2 行のテストが通る
- tests / tests_ui 全体の失敗が既知の分だけ・smoke OK
- `git status --short` の新規が対象の 2 ファイルだけ

## メモ
