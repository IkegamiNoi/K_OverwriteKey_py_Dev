# task_02_help_counter_actions

## 目的

ヘルプのアクションの説明を、task_01 で変えたダイアログ（種類「カウンター」の中で 増やす / リセット / 値を入力 / ファイルの行 を選ぶ・制御にカウンターが無い）に合わせる。根拠 = 暫定 78 §6「ヘルプ」。

**ヘルプの本文 `keyseq/presentation/help/content/help_{ja,en,de}.json` の文字列だけ。コード・locales・テストの期待値は変えない。**

## 対象範囲（help_{ja,en,de}.json の 2 項目と 1 項目の追加）

3 言語とも同じ構造で直す（`tests/test_help_content.py` の `test_non_japanese_content_preserves_japanese_structure` は、ja と同じキー・同じ並び・同じ件数を求める）。

### `sequence.actions`（アクションの種類）

- `file_line:` と `counter_text:` の 2 行を消し、`system:` の行の後に**カウンターの 1 行**を置く。ja の文（目安）:
  「カウンター: 名前を付けた数を増やす・リセットするほか、その値やファイルの行を入力します（増やす / リセット / 値を入力 / ファイルの行。下の「カウンターのアクション」）。」
- `system:` の行の括弧から「カウンター」を抜く（ja: 「ループ・待機・停止・戻す・先頭へ・呼び出し」）。en / de も同じく counters を抜く。
- ほかの行はそのまま。行頭の内部名（`hotkey:` 等）の書き方は今のまま。

### `sequence.system`（systemのアクション）

- `カウンター / カウンターリセット: …` の行を消す（説明は下の新しい項目へ移す）。ほかの行はそのまま。

### 新しい項目 `sequence.counter`（`sequence.system` の直後）

- 題 = ja「カウンターのアクション」/ en「Counter Actions」/ de「Zähler-Aktionen」（目安・既存の題の書き方に合わせてよい）。
- 本文 = 1 段落 + 4 行のリスト。ja の文（目安。今の `sequence.system` のカウンターの行と `sequence.actions` の file_line / counter_text の行の内容を移す）:
  - 段落: 「種類がカウンターのアクションは、名前を付けた数（カウンター）を使います。次の操作から選びます。カウンター名は操作を切り替えても引き継がれます。」
  - 「増やす: カウンターに増やす量を足します。増やす量は負の数・0も指定できます。開始値は構成セットに保存され、同じ名前のすべての行に効きます。」
  - 「リセット: カウンターを開始値に戻します。」
  - 「値を入力: カウンターの今の値をそのまま入力します（counter_text）。」
  - 「ファイルの行: テキストファイルの1行を入力します。何行目かはカウンターで決めます（file_line）。」
  - 今の値はアプリを終えるまで保たれる旨は、段落か「増やす」の行のどちらかに残す。
- en / de の操作名はダイアログの文言と同じ: Increase / Reset / Type value / File line・Erhöhen / Zurücksetzen / Wert eingeben / Dateizeile。種類名は Counter / Zähler。

### 設計メモ / 制約

- en / de に日本語（かな）を入れない（`test_all_bundled_help_has_no_text_issues_or_kana_in_translations`・`test_english_display_strings_contain_no_japanese`）。空の文字列を作らない。
- 新しい項目 `sequence.counter` は guide のカテゴリの中の項目なので、カテゴリの並び（`GUIDE_IDS`）は変わらない。項目 id は全タブで重複させない。
- 文言の作法は `instructions/common/rules_detail/pitfalls/ui_text.md`。en / de の調子は同じファイルの既存の項目に合わせる。

## 読むファイル

1. `instructions/history/78_counter_action_group.md` §2・§6
2. `keyseq/presentation/help/content/help_ja.json:295-345`（`sequence.actions` / `sequence.system` の前後）
3. `keyseq/presentation/help/content/help_en.json:170-200`・`help_de.json:170-200`（同じ項目）
4. `tests/test_help_content.py:84-105`・`:359-440`（構造と文字の検査）
5. `keyseq/shared/i18n/locales/ja.json` の `action.type.counter_group`・`action_dialog.counter.*`（task_01 で足した文言。名前を合わせる）
6. `instructions/common/rules_detail/pitfalls/ui_text.md`

## 含まない

- ダイアログ・locales の変更（task_01 で完了）
- 正本 `features.md` / `ui_terms.md` / `codebase_map.md`（task_03）
- ヘルプのほかの項目・FAQ

## 確認

verifier が worktree で実行する（python は `../../../.venv/bin/python`）:

1. `python -m unittest tests.test_help_content tests.test_i18n` が pass
2. `python -m unittest discover -s tests` が pass（退行なし）
3. 3 ファイルとも JSON として読める（1 で読込を検査する）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- ヘルプの表示の目視（Mac）は task_01 の目視と合わせてユーザーが行う。
