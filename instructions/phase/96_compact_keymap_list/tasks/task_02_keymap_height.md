# task_02_keymap_height

## 目的

簡易表示のキーマップ一覧の高さを、境界のドラッグで変えられるようにし、希望の高さを保存する（正本 `features.md` §4.6「簡易表示のキーマップ一覧」の「大きさ」・「簡易表示のウィンドウ」の最小の高さ・`data_schema.md` §5.4 `compact_keymap_view`。いずれも phase 96 で改訂済み）。
**presentation 層とテストに限る。domain / application は変えない。config.json に `compact_keymap_view` を足す（構成セットの JSON は変えない）。文言は増やさない。**

## 対象範囲（presentation 限定・新規 2 ファイル + 既存ファイルの変更）

### 新規 `keyseq/presentation/compact_keymap_view.py`（tkinter 非依存・`compact_pane_heights.py` の作りに合わせる）

- `COMPACT_KEYMAP_VIEW_KEY = "compact_keymap_view"`
- `parse_compact_keymap_view(raw: object) -> int | None`: dict の `height` が bool でない int で 1 以上ならその値、それ以外（dict でない・欠け・非 int・bool・0 以下）は `None`
- `fit_keymap_list_height(desired: int, minimum: int, maximum: int) -> int`: `max(minimum, min(desired, maximum))`（`maximum < minimum` でも `minimum` を返す）

### `keyseq/presentation/views/compact_view/keymap_frame.py`

- 一覧とスクロールバーを `self.list_area = ttk.Frame(self)`（`pack_propagate(False)`・`fill="x"`）の中へ移す。一覧の `height=4` はそのまま（既定の高さ・行の高さを測るため）
- 一覧の下に境界のつまみ `self.sash = ttk.Frame(self, height=<数 px>, cursor="sb_v_double_arrow")`（`fill="x"`）。結び付けは `app.compact_keymap_layout` の `on_sash_press` / `on_sash_drag` / `on_sash_release`（`<Button-1>` / `<B1-Motion>` / `<ButtonRelease-1>`）
- 欄を閉じると枠ごと外れるため、閉じているときは境界も出ない

### 新規 `keyseq/presentation/controllers/compact_keymap_layout.py`（`CompactKeymapLayout`・`app.compact_keymap_layout`）

- 状態: `desired_height: int | None`（起動時に `parse_compact_keymap_view(app._startup_settings.get(COMPACT_KEYMAP_VIEW_KEY))`）
- `default_height()` = 4 行の一覧の要求の高さ（`keymap_listbox.winfo_reqheight()`・`height=4` のまま）/ `minimum_height()` = 2 行の高さ（`list_minimum_height`〔`call_view_frame.py:73`〕と同じ測り方で 2 行 + 枠線）
- `is_open()` = 簡易表示中かつ `app.compact_header.open["keymap"]`
- `apply()`: 開いていなければ何もしない。`maximum = minimum + max(0, app.winfo_height() - app.compact_window.minimum_height)`、
  `list_area` の高さ = `fit_keymap_list_height(desired or default, minimum, maximum)`。**保存値は書き換えない**
- `extra_height()`: 開いていれば `list_area` の今の高さ − `minimum_height()`（0 未満は 0）、閉じていれば 0（最小の高さの計算用）
- ドラッグ: press で押した位置（`y_root`）と今の高さを覚える / drag で `list_area` の高さ = `fit(押した時の高さ + 動いた量, minimum, maximum)`（トリガー一覧の欄が伸び縮みする・ウィンドウの大きさは変えない）/
  release で今の高さが押した時と違えば `desired_height` にして `app.startup_io.write_startup({COMPACT_KEYMAP_VIEW_KEY: {"height": desired}})` を 1 回。同じなら書かない
- 当て直す契機: 簡易表示へ入ったとき（`compact_window.apply()` の後）・簡易表示中のウィンドウの高さの変化（`app` の `<Configure>`・`add="+"`）・キーマップの欄を開いたとき・簡易表示中のフォントの変更。ドラッグ中は当て直さない

### `keyseq/presentation/controllers/compact_window_controller.py`

- `_measure` の戻り値から `app.compact_keymap_layout.extra_height()` を引く（開いた欄は見出し + 一覧の最小 2 行で数える・正本「簡易表示のウィンドウ」）。`compact_keymap_layout` が無いとき（テストのフェイク）は 0 とする

### `keyseq/presentation/controllers/compact_header_controller.py`

- `toggle` の最小の高さの測り直しの前に、`keymap` を開いたときは `app.compact_keymap_layout.apply()` で一覧の高さを当てる（順序: 高さを当てる → `refresh_minimum_height`）。他の欄・閉じたときは変えない

### `keyseq/presentation/app.py`

- `CompactKeymapLayout` の生成（`compact_pane_layout` の隣・344-345 行付近）と `install()`（388 行付近・`<Configure>` の結び付け）
- `_apply_compact_geometry`（777 行付近）で `compact_window.apply()` の後に `compact_keymap_layout.apply()`
- フォントの変更（628 行付近）で `compact_window.on_font_changed()` の前に `compact_keymap_layout.apply()`

### テスト

- 新規 `tests/test_compact_keymap_view.py`: `parse_compact_keymap_view`（正の int・0・負・bool・文字列・欠け・dict でない）/ `fit_keymap_list_height`（範囲内・最小未満・最大超過・最大 < 最小）
- 新規 `tests_ui/test_compact_keymap_height.py`:
  - 保存値なしで開くと一覧の高さが 4 行（`default_height()`）/ 保存値があればその高さ（入るとき）
  - 境界を下へドラッグすると一覧が伸び、トリガー一覧の欄が同じだけ縮み、ウィンドウの大きさは変わらない / 離すと `compact_keymap_view` を 1 回書く / 動かさずに離すと書かない
  - 最小（2 行）より小さくはならない / トリガー一覧の欄の最小を割るほどは伸びない
  - 窓を低くすると一覧が最小まで縮み、保存値（`desired_height`）は変わらない・書かない
  - キーマップの欄を開いているときの簡易表示の最小の高さが、閉じているときより「見出し + 2 行」の分だけ高い（4 行分ではない）
- 既存の `tests_ui/test_compact_header_view.py`・`tests_ui/test_compact_keymap_list.py`・`tests_ui/test_compact_sequence_view.py` は期待値を変えない想定（変わるなら止めて報告）

### 設計メモ / 制約

- 高さの配置はこのコントローラ 1 か所に集める（`CompactPaneLayout`〔トリガー一覧の縦の PanedWindow〕は変えない。`main_area` が残りを受けるので、トリガー一覧の欄の中の配置は今の仕組みで決まる）
- `apply()` と `_measure` が互いを呼んで回り続けないこと（`apply()` は `compact_window.minimum_height` を読むだけで測り直さない）
- 詳細表示中・簡易表示で欄を閉じているときは何もしない

## 読むファイル

1. 正本 `instructions/common/spec_detail/features.md` §4.6「簡易表示の上部の開閉」〜「簡易表示のウィンドウ」（668-710 行付近）
2. 正本 `instructions/common/spec_detail/data_schema.md` §5.4 の `compact_keymap_view`（`compact_header_view` の直後）
3. 編集対象（全体）: `views/compact_view/keymap_frame.py`・`controllers/compact_window_controller.py`・`controllers/compact_header_controller.py`
4. `keyseq/presentation/app.py`: 340-390 行（生成と install）・620-630 行（フォント）・770-780 行（簡易表示へ入る）
5. 手本: `keyseq/presentation/compact_pane_heights.py:1-20`（保存値の検証）・`keyseq/presentation/views/full_view/call_view_frame.py:73-81`（`list_minimum_height`）
6. テストの手本: `tests_ui/test_compact_header_view.py`（起動・簡易表示の組み方）・`tests_ui/test_compact_sequence_view.py:484-530`（境界のドラッグの組み方）

## 含まない

- `codebase_map.md` の追従・decisions_archive・実機目視・フェーズの締め（task_03）
- トリガー一覧の縦の PanedWindow（出力シーケンス欄・呼び出し先の枠）の規則の変更
- 詳細表示のキーマップ管理の変更

## 確認

- verifier が `.venv` の python で実行:
  - `python -m compileall -q keyseq`
  - `python -m unittest tests.test_compact_keymap_view tests.test_compact_header_view`
  - `python -m unittest tests_ui.test_compact_keymap_height tests_ui.test_compact_header_view tests_ui.test_compact_keymap_list tests_ui.test_compact_sequence_view`
  - `python -m unittest discover -s tests` / `python -m unittest discover -s tests_ui`（tests_ui は単独で 1 回）。既存の失敗（tests 39 件・tests_ui の `test_save_nearby_relocation_rows` 2 件・パス区切り）以外が増えないこと

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて行う。
