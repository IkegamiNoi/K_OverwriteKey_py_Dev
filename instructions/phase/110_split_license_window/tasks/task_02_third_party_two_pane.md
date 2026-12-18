# task_02_third_party_two_pane

## 目的

「サードパーティ」の窓を、左に一覧（名前・版）・右に選んだ 1 件の全文の 2 ペインにする。文字の大きさの変更で一覧の行の高さと版の列の幅を合わせ直す。
根拠 = 暫定 79 §5・§6（文字の大きさの通知）・§7（`help.license.third_party_list_title` の削除）。

**presentation 限定 + 文言。domain / application・`third_party.json` と全文・`third_party.py` の読込は不変。「このアプリ」の窓・メニュー・README は task_01 で済み（触らない）。**

## 対象範囲（presentation・文言）

### `keyseq/presentation/help/license_window.py`

- `_LicenseWindow` の大きさを引数にする（今の 720 × 560・最小 420 × 300 は `AppLicenseWindow` の値として残す）。本文の組み立て（`_build_text`）はサブクラスごとに持てる形にする
- `ThirdPartyLicenseWindow`（大きさ = `min(960, 画面幅)` × `min(600, 画面高さ)`・最小 600 × 360）:
  - `tk.PanedWindow(orient="horizontal")` で左右に分ける。左 `minsize=200`・初期 `width=320`・`stretch="never"`、右 `minsize=300`・`stretch="always"`（余りの幅は右。背景は `full_view.py:46-53` と同じく `ttk.Style` の背景に合わせる）
  - **左**: `ttk.Treeview(columns=("name", "version"), show="headings", selectmode="browse", style="License.Treeview")` + 縦の `ttk.Scrollbar`。見出し = `tr("help.license.column_name")` / `tr("help.license.column_version")`。`name` は `stretch=True`・`minwidth=80`、`version` は `stretch=False` で幅 = 見出しと最も長い版の文字列の `TkDefaultFont.measure` の大きいほう + 16。行は `load_third_party()` の順、iid は行の番号の文字列。横スクロールは無し
  - **右**: 読み取り専用の `tk.Text(wrap="word", font="TkDefaultFont")` + 縦の `ttk.Scrollbar`。選んだ行の内容 = `f"{name} {version}"` / ライセンス名 / 空行 / 全文（`notice.text` が None なら `tr("help.license.third_party_text_error", error=notice.error)`）。`<<TreeviewSelect>>` で差し替え、先頭へスクロール
  - 開いたとき: 行があれば先頭を `selection_set` と `focus(iid)` で選び、一覧に `focus_set`。行が 0 件（エラーなし）なら右は空
  - `load_third_party()` がエラーを返したとき: 一覧は空・右に `tr("help.license.third_party_list_error", error=error)`
  - **行の高さ**: `ttk.Style(self).configure("License.Treeview", rowheight=<TkDefaultFont の linespace + 6>)` と `"License.Treeview.Heading"` の `font=TkDefaultFont`。**大域の `"Treeview"` / `"Treeview.Heading"` を書き換えない**
  - `on_font_changed()`: 行の高さと版の列の幅を合わせ直す
  - 一覧での Ctrl+C に何も割り当てない。右の `Text` のコピーは Tk の既定のまま（明示のバインドを足さない）
- `LicenseWindowController.on_font_changed()`: 窓があり `on_font_changed` を持つときだけ呼ぶ（「このアプリ」の窓は持たない＝通知を受けない）
- `LicenseWindowController.open()` の既存の窓の前面化（task_01 の `deiconify` の条件）の後に、窓が `focus_list()` のような口を持てばそれを呼んで一覧へフォーカスを戻す（選択は保つ）。名前は実装に任せる
- ファイルが 300 行を超えるなら、サードパーティの窓を同じパッケージの `third_party_license_window.py` へ分けてよい

### `keyseq/presentation/app.py`

- `_apply_font_delta`（:636 付近）の `self.help.on_font_changed()` の次に `self.third_party_license.on_font_changed()` を足す

### 文言 `keyseq/shared/i18n/locales/{ja,en,de}.json`

| キー | ja | en | de |
|---|---|---|---|
| `help.license.column_name`（新） | 名前 | Name | Name |
| `help.license.column_version`（新） | 版 | Version | Version |

- `help.license.third_party_list_title` を 3 言語から消す（使う箇所が無くなる）

### テスト `tests_ui/test_help_window.py`

- `test_third_party_license_window_displays_only_third_party_notices`（:718 付近）を 2 ペインの形に直す:
  - 題名・一覧の行数 = `load_third_party()` の件数・各行の値 = (名前, 版)
  - 開いた直後は先頭の行が選ばれ（`selection()` と `focus()`）、右の 1 行目 =「先頭の名前 版」・2 行目 = ライセンス名・全文を含む
  - 別の行を `selection_set` して `update` すると右がその行に替わる
  - 本体の著作権表記を含まない・grab と transient なし・再度開くと同じ窓で選択が保たれる
- 新しく足す:
  - `load_third_party` を patch して `([], "boom")` を返すと、一覧は空・右に `third_party_list_error` の文言（`boom` を含む）
  - 全文が None の notice を返すと、右に `third_party_text_error` の文言
  - `self.app.set_ui_font_delta(1)` の後、`ttk.Style().lookup("License.Treeview", "rowheight")` が新しい `TkDefaultFont` の `linespace + 6` になり、大域の `"Treeview"` の `rowheight` は変わらない（テストの後で文字の大きさを元に戻す）
- task_01 の他のテスト（メニュー・最前面・終了時の close・`deiconify`）は通るように保つ

### 設計メモ / 制約

- 手本: `keymap_set_history_dialog.py:35-55`（Treeview と列の設定）。ただし同ファイルのように大域の `"Treeview"` を書かない
- `tk.PanedWindow` は既存の `full_view.py:46` と同じ `tk` 版を使う（ttk 版は使わない）
- `third_party.py` は変えない

## 読むファイル

1. 暫定仕様 `instructions/history/79_split_license_window.md` §5・§6
2. `keyseq/presentation/help/license_window.py`（全体）
3. `keyseq/presentation/app.py:620-640`
4. `keyseq/presentation/dialogs/keymap_set_history_dialog.py:35-60`（手本・Treeview）
5. `keyseq/presentation/views/full_view/full_view.py:40-60`（手本・tk.PanedWindow）
6. `keyseq/shared/i18n/locales/{ja,en,de}.json` の `help.license.*`（:708-716 付近）
7. `tests_ui/test_help_window.py:1-60`・`:240-320`・`:700-780`
8. `instructions/common/rules_detail/pitfalls/tk_gui.md`「部品・配置」節

## 含まない

- 正本 `spec_detail/`・`codebase_map.md` の改訂・暫定 79 の凍結（task_03）
- 一覧の並べ替え・絞り込み・全文の検索（暫定 79 §10）
- 最小化からの作り直しの方式

## 確認

- verifier（Mac・`../../../.venv/bin/python`）:
  - `-m compileall -q keyseq tests tests_ui`
  - `-m unittest tests.test_i18n tests.test_help_content tests.test_third_party tests.test_menu_bar_deferral tests.test_app_on_close`
  - `-m unittest tests_ui.test_help_window`（単独）
  - `-m unittest discover -s tests`（全体・`pitfalls/test_baseline.md` と比べて退行なし）
- `grep -rn "third_party_list_title" keyseq tests tests_ui` が 0 件
- `grep -n 'configure("Treeview"' keyseq/presentation/help/` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（左右の境目のドラッグ・最小の幅と最大の文字での版の列・Command+C）は task_03 でまとめて（Mac・ユーザー）。
