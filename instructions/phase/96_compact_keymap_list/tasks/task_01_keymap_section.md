# task_01_keymap_section

## 目的

簡易表示に「キーマップ」の欄を足す（正本 `features.md` §4.6「簡易表示の上部の開閉」「簡易表示のキーマップ一覧」・`data_schema.md` §5.4 `compact_header_view`。いずれも phase 96 で改訂済み）。
欄の開閉と `compact_header_view` の `keymap`、一覧の描画と詳細表示との同期、行を選ぶと有効化、を作る。
**presentation 層・文言（ja.json / en.json）・テストに限る。domain / application は変えない。構成セットの JSON は変えない。**
一覧の高さは**既定の 4 行で固定**とし、境界のドラッグ・高さの保存（`compact_keymap_view`）は task_02 で行う。

## 対象範囲（presentation 限定・新規 1 ファイル + 既存ファイルの変更）

### 新規 `keyseq/presentation/views/compact_view/keymap_frame.py`

- `CompactKeymapFrame(ttk.LabelFrame)`。作りは `display_frame.py` に合わせる（`padding=(10, 6)`・見出しの `ttk.Label` を `labelwidget` にする・`style="TLabelframe.Label"`・`cursor="hand2"`）。
  見出しの初期の文言 = `tr("view.compact_keymap.heading_open")`
- 中身 = `self.keymap_listbox`（`tk.Listbox`・`height=4`・`exportselection=False`・`selectmode="browse"`）+ 縦のスクロールバー（`keymap_box.py:23-44` の並べ方と同じ）
- 結び付け（`app.keymap_panel` の新しい公開メソッドへ渡す。下記）:
  - `<<ListboxSelect>>` → `app.keymap_panel.on_compact_keymap_list_select`
  - `<B1-Motion>`・`<Shift-Button-1>`・`<Control-Button-1>`・`<Double-Button-1>` と、Ctrl+C / V（`primary_modifier(app)` で詳細表示と同じ組）・`<Delete>` は `"break"` を返して何もしない（範囲選択・ドラッグ・コピー / 貼り付け・編集をしない）

### `keyseq/presentation/views/compact_view/compact_view.py`

- `display_frame` の後に `self.keymap_frame = CompactKeymapFrame(self.header_area, app)` を `pack(side="top", fill="x", expand=False, pady=(8, 0))`
- 閉じた見出し `self.keymap_heading = ttk.Label(self.header_area, text=tr("view.compact_keymap.heading_closed"), anchor="w", cursor="hand2")`（`display_heading` と同じ作り）

### `keyseq/presentation/app.py`（`_build_ui`・530-538 行）

- `display` の登録の後・`apply_initial_state()` の前に `register_section("keymap", view.keymap_frame, view.keymap_frame.heading, view.keymap_heading, tr("view.compact_keymap.title"))` を足す（登録順 = 並び順）

### `keyseq/presentation/compact_header_view.py`

- `parse_compact_header_view` が `{"hook", "display", "keymap"}` の 3 つを返す。`keymap` だけは bool 以外・欠けている・`raw` が dict でないとき **`False`**（`hook` / `display` は今どおり `True`）

### `keyseq/presentation/controllers/compact_header_controller.py`

- 原則変更なし（`open` は 3 つになり、`toggle` は `dict(self.open)` で 3 つを書く・`apply_initial_state` が閉じた `keymap` を畳む）。
  起動時に閉じた状態を当てても書かないこと・閉じるときフォーカスを `trigger_list` へ逃がすことが `keymap` でも成り立つか確かめ、足りなければ直す

### `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py`

- `refresh_keymap_list_ui` で、詳細表示の一覧と同じ行（`format_keymap_list_entry`・`_set_keymap_row_color`・空なら `keymap_panel.empty`）を簡易表示の一覧（`app.compact_view.keymap_frame.keymap_listbox`）にも描く。
  - 簡易表示の一覧の選択 = 有効なキーマップの行だけ（`preferred_index` / `select` の範囲は当てない）・`see` でその行を見せる
  - 詳細表示の一覧が無い / 描けないときも、簡易表示の一覧は描く（今の早期 return で簡易表示まで止めない）。簡易表示の一覧が無い（`compact_view` 未生成・テストのフェイク）ときは何もしない
  - 行を描く部分は 2 つの一覧で共通の非公開の補助にしてよい（関数 30 行目安）
- 新しい公開メソッド `on_compact_keymap_list_select(self, _event=None) -> None`:
  簡易表示の一覧の選んだ行（`curselection` の 1 つ目）のキーマップを `activate_keymap_by_id(key, preferred_index=index, show_flash=False)` で有効にする（詳細表示の `commit_selection` と同じ呼び方）。
  既に有効なら何もしない。範囲外・空の一覧では何もしない。拒否されたときは `activate_keymap_by_id` が一覧を描き直す（選択が有効な行へ戻る）

### `keyseq/shared/i18n/locales/ja.json` / `en.json`（両方・`ui_terms.md` A2「キーマップ」）

- `view.compact_keymap.title` = 「キーマップ」/ "Keymaps"
- `view.compact_keymap.heading_open` = 「▾ キーマップ」/ "▾ Keymaps"
- `view.compact_keymap.heading_closed` = 「▸ キーマップ」/ "▸ Keymaps"

### テスト

- `tests/test_compact_header_view.py`（**既存の期待値の変更あり**）: 14・18・26・32・38・42・48 行の期待値に `"keymap": False` を足す。
  追加: `keymap` が `True` / `False` ならその値・bool 以外（`"x"`・`1`・`None`）や欠けているときは `False`・dict でないときは `False`
- `tests_ui/test_compact_header_view.py`（**既存の期待値の変更あり**）: 100・162・167 行の書き込みの期待値に `"keymap": False` を足す。
  61・72 行の `("hook", "display")` のループ、245-246 行の一覧に `keymap` が要るか確かめて合わせる。79 行のテストは「フック・表示は開・キーマップは閉」にする
  追加: 既定でキーマップの欄が閉じて見出し `▸ キーマップ` が「表示」の後・トリガー一覧の前にあること / 開くと `▾ キーマップ` + 一覧で、並びがフック → 表示 → キーマップ / 開閉で 3 つの値を 1 回書く / 開いていてフォーカスが一覧にあるとき閉じるとトリガー一覧へフォーカスが移る
- 一覧のテスト（新規 `tests_ui/test_compact_keymap_list.py`）:
  - キーマップの有効の切替・追加・削除の後、簡易表示の一覧の行の文字列が詳細表示の一覧と同じで、選択が有効な行だけ
  - 簡易表示の一覧で別の行を選ぶとそのキーマップが有効になり、構成セットが未保存にならない
  - 切り替えられないとき（`state.can_switch_keymap` が False）は有効のまま変わらず、選択が元の行へ戻る
  - Ctrl+C・ダブルクリックで何も起きない（キーマップの数・有効が変わらない）

### 設計メモ / 制約

- 詳細表示の一覧の経路（`commit_selection`・範囲選択・ドラッグ・コピー / 貼り付け・ダブルクリック）は変えない。`keymap_list_edit.py` は触らない
- 簡易表示の一覧は詳細表示の一覧の選択・ドラッグ状態を読まない
- 最小の高さ（`compact_window_controller.py`）は `header_area` の要求の高さで測っているため、本タスクでは変えない（開いた欄の 4 行がそのまま入る。最小 2 行への変更は task_02）

## 読むファイル

1. 正本 `instructions/common/spec_detail/features.md` §4.6「簡易表示の上部の開閉」「簡易表示のキーマップ一覧」（668-705 行付近）
2. 正本 `instructions/common/spec_detail/data_schema.md` §5.4 の `compact_header_view`（174 行付近）
3. 編集対象（全体）: `views/compact_view/compact_view.py`・`views/compact_view/display_frame.py`（手本）・`compact_header_view.py`・`controllers/compact_header_controller.py`
4. `keyseq/presentation/app.py:523-540`（`_build_ui`）
5. `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:33-152`（整形・描画・選択）と `:571-622`（`activate_keymap_by_id`）
6. `keyseq/presentation/views/full_view/keymap_box.py:20-44`（一覧の作りと結び付けの手本）
7. テスト: `tests/test_compact_header_view.py`（全体）・`tests_ui/test_compact_header_view.py`（全体）・`tests_ui/test_keymap_list_operations.py`（一覧のテストの組み方の手本・必要な範囲のみ）
8. 文言: `keyseq/shared/i18n/locales/ja.json` / `en.json` の `view.display.*`（372-376 行付近）

## 含まない

- 境界のドラッグ・希望の高さの保存（`compact_keymap_view`）・最小 2 行・収まらないときの縮め方・最小の高さの測り方の変更（task_02）
- `codebase_map.md` の追従・decisions_archive・実機目視（task_03）
- 詳細表示のキーマップ管理の変更・簡易表示からのキーマップの編集・割り当ての中身の表示

## 確認

- verifier が `.venv` の python で実行:
  - `python -m compileall -q keyseq`
  - `python -m unittest tests.test_compact_header_view`
  - `python -m unittest tests_ui.test_compact_header_view tests_ui.test_compact_keymap_list tests_ui.test_keymap_list_operations tests_ui.test_task06_keymap_management_ui`
  - `python -m unittest discover -s tests`（全 pass）
  - `python -m unittest discover -s tests_ui`（全 pass・単独で 1 回だけ流す）
- 文言キーが ja.json / en.json の両方にあること（i18n のキー整合のテストが通ること）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて行う。
