# task_01_layout_table_and_all_language_checks

## 目的

Welcome のキーボード配列の選択肢・言語との対応・登録するパスを 1 つの表にまとめ、言語を足すときに触る所を 1 か所にする。
あわせて、言語ファイル・ヘルプ本文などの検査を同梱の全言語に広げる（正本 `features.md` §4.6「言語」「ヘルプの窓」と Welcome の節・phase.md「正本の改訂」）。
**presentation とテストのみ・日英での挙動不変・JSON スキーマ不変。**

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/presentation/welcome/welcome_result.py`
- 変更不可のデータクラス `WelcomeLayout(layout_id: str, display_name: str, path: str = "")` を足す。`path` は起動設定に登録する見本のパスで、空 = 内蔵
- 表 `WELCOME_LAYOUTS`（`WelcomeLayout` のタプル・表示の順）= `WelcomeLayout("us_tkl", "US TKL")`、`WelcomeLayout(JIS_LAYOUT_ID, "JIS", JIS_LAYOUT_PATH)`
- 表 `LANGUAGE_LAYOUT_IDS`（言語コード → layout_id）= `{"ja": JIS_LAYOUT_ID}`。無い言語は `us_tkl`
- `estimate_layout_id(language)` は `LANGUAGE_LAYOUT_IDS` を引く形にする（名前・引数は変えない）
- `external_layout_entries(layout_id: str) -> list[dict[str, str]]`: 表で `path` があれば `[{"path": path}]`、無ければ（表に無い id も）`[]`。呼ぶたびに新しいリストを返す
- `JIS_LAYOUT_ID` / `JIS_LAYOUT_PATH` は残す（テストが使う）

### `keyseq/presentation/welcome/__init__.py`
- `WELCOME_LAYOUTS`・`LANGUAGE_LAYOUT_IDS`・`external_layout_entries` を公開する

### `keyseq/presentation/welcome/welcome_window.py`
- 22 行の `self._layouts` を `WELCOME_LAYOUTS` から作る（`(id, 表示名)` の組の並びという形は変えない）

### `keyseq/presentation/app.py`
- `_prepare_first_launch` の 434〜436 行を `external_layout_entries(result.layout_id)` にする。使わなくなった import を外す

### テスト
- `tests/test_first_launch.py`
  - `test_estimate_layout_id`: 対応づけの無い言語の例を `fr` から、足されることのない `zz` にする
  - 追加: `external_layout_entries` が `jis` → `[{"path": "user/keylayout/jis.json"}]`、`us_tkl`・未知の id → `[]`
  - 追加（表の全件）: layout_id に重複が無い / `LANGUAGE_LAYOUT_IDS` の値が `WELCOME_LAYOUTS` にある・言語コードが `available_languages()` にある /
    `path` のある行は、`config/` の下に実在し、`load_layout_from_json` で読め、`layout_id` と `display_name` が表と一致し、
    サンプルが使うキー（`tests/test_keyboard_layout_files.py` の `welcome_keys` と同じ集合。テストの中へ書き写してよい・元のテストは変えない）を全部持ち、
    `packaging/windows/keyseq.spec` と `packaging/macos/keyseq.spec` の `layout_names` にファイル名がある（spec は実行せず `ast` で代入の値を読む）
- `tests/test_i18n.py:148-175` `test_bundled_catalogs_have_valid_keys_placeholders_and_names`
  - `available_languages()` の期待を「先頭 2 件が `("ja", "日本語")`・`("en", "English")`」かつ「コードの集合が `locales/*.json` のファイル名と一致（= 読めずに落ちたものが無い）」にする
  - キーの集合と並び・差し込みの一致・空でないこと・「…」の有無の一致・値が文字列であることを、`ja` 以外の全言語について `ja` と比べる
  - 「英語に日本語・漢字が無い」検査は英語のまま残す。英語以外には「ひらがな・カタカナが無い」検査をかける（`japanese_allowed` は共通）
- `tests/test_help_content.py`
  - 追加: `help_*.json` の言語コードの集合が `locales/*.json` と一致する
  - `test_english_content_preserves_japanese_structure`: `ja` 以外の全言語を対象にする（名前も合わせる）
  - `find_text_issues` の同梱本文の検査（69 行 = 日本語・80 行 = 英語）を全言語に広げる（今の 2 件は残してよい）
  - 英語の日本語混入の検査は残し、英語以外には「ひらがな・カタカナが無い」検査を足す
- `tests/test_sample_config.py`
  - `test_language_changes_only_labels_and_guide_text` と `test_welcome_sample_copy_and_guides_reference_display_keyboard_ui` を `ja` 以外の全言語について確かめる（`"Sample Settings"` の一致は英語だけ・ラベルが `ja` と違うことの確認は全言語）
- `tests_ui/test_welcome_window.py:57-60`: 選択肢の期待を、表の表示名の並びと一致 + 先頭 2 件が `US TKL`・`JIS` にする。日英の初期値の確認は変えない

### 設計メモ / 制約
- 言語の一覧をテストに書くときは `available_languages()` か `locales/*.json` から作り、コードを並べない
- 総当たりは `subTest(language=...)` で、どの言語のどのキーかが失敗の表示で分かるようにする
- 今は 3 言語目が無いので、英語以外の検査は空回りになる。検査の本体を補助関数に分け、テストの中で作った小さな不正データ（キー不足・差し込みの違い・かなの混入）で検出できることを 1 回ずつ確かめる
- 言語を `("ja", "en")` で固定しているほかのテスト（`tests/test_disk_reference_check.py:301`・`tests/test_keyboard_layout_files.py:491` 等）は変えない（キーと差し込みの一致は `test_i18n` の総当たりで見る）
- spec の `layout_names` は glob にしない（`jis_test.json` を配布物に入れないため）

## 読むファイル

- `keyseq/presentation/welcome/welcome_result.py`・`__init__.py`・`welcome_window.py:1-90,150-165`
- `keyseq/presentation/app.py:30-40,429-450`
- `keyseq/presentation/keyboard_layouts.py` の `load_layout_from_json`（位置は検索）
- `keyseq/shared/i18n/catalog.py:43-65`
- `packaging/windows/keyseq.spec:51-67`・`packaging/macos/keyseq.spec:50-64`
- テスト: 上に書いた 5 ファイル（範囲のあるものはその範囲）と `tests/test_keyboard_layout_files.py:262-282`

## 含まない

- 言語・配列のデータの追加・変更（`de.json` を含む）・`.spec` の変更
- `bundled_layouts.py`（見本のコピー）の変更
- 手順書・正本・`codebase_map.md`・記録（メイン）

## 確認

- verifier（`.venv` の python）: `python -m compileall -q keyseq tests tests_ui`
- `python -m unittest tests.test_first_launch tests.test_i18n tests.test_help_content tests.test_sample_config tests.test_keyboard_layout_files tests.test_no_japanese_ui_literals` が全 pass
- `python -m unittest tests_ui.test_welcome_window tests_ui.test_first_launch_flow` が全 pass（tests_ui は同時に 1 本だけ）
- 全体: tests・tests_ui・smoke を順に流し、失敗が `pitfalls/test_baseline.md` の既知分だけ
- `grep -n "JIS_LAYOUT" keyseq/presentation/app.py keyseq/presentation/welcome/welcome_window.py` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（日英の挙動不変）。
