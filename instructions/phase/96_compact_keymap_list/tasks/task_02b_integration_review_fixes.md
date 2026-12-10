# task_02b_integration_review_fixes

## 目的

phase 96 の統合レビュー（task_03 の工程・deep-reviewer + codex-reviewer）で挙がった 4 点 A〜D を直す（ユーザー判断 2026-12-10「A〜D を直してよい」）。
正本 `features.md` §4.6「簡易表示のキーマップ一覧」「簡易表示のウィンドウ」の最小の高さ（一覧は 2 行で数える・トリガー一覧の欄の最小を先に確保・ドラッグは何もしない）への適合を直すもので、**正本の変更はない。presentation 層とテストに限る。**

## 対象範囲（presentation 限定・既存ファイルの変更のみ）

### A: 最小の高さを一覧の高さに関係なく正しく測る（`keyseq/presentation/controllers/compact_keymap_layout.py`）

- 起きること: 欄を開いたまま詳細表示でフォントを大きくして簡易表示へ入ると、`_measure` が古いフォントの一覧の高さで測り、`extra_height()` の `max(0, …)` で差が切り捨てられて最小が足りなくなる（実測 12px 不足・トリガー一覧が 3 行を割る）
- `extra_height()` を「開いていれば `list_area.winfo_reqheight()` − `minimum_height()`（**負も含めてそのまま返す**）・閉じていれば 0」にする（`winfo_ismapped` による `winfo_height` との使い分けをやめ、要求の高さに統一する）
- これで測る前の当て直しが要らなくなるため、`keyseq/presentation/controllers/compact_header_controller.py` の `toggle` の 1 回目の `apply()`（`refresh_minimum_height` の前）と、`keyseq/presentation/app.py` のフォントの変更の 1 回目の `apply()`（`compact_window.on_font_changed()` の前）を消す。測った後の 1 回は残す

### B: どの欄の開閉でも一覧を当て直す（`compact_header_controller.py` の `toggle`）

- `refresh_minimum_height()` の後の `apply()` を、`name == "keymap" and self.open[name]` の条件なしで毎回呼ぶ（`apply()` は欄が閉じている / 詳細表示中なら何もしない）。キーマップの欄を開いたまま「フック」「表示」を開いて空きが減ったとき、一覧が縮んでトリガー一覧の欄の最小が保たれる

### C: 一覧の外へのドラッグで選択を動かさない（`keyseq/presentation/views/compact_view/keymap_frame.py`）

- `_bind_disabled_operations` の対象に `<B1-Leave>`（Tk の Listbox の自動スクロールの開始）を足す（`"break"`）。必要なら `<B1-Enter>` も

### D: クリックの後の上下キーの起点を有効な行に合わせる（`keymap_frame.py` と `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py`）

- Tk の Listbox の既定の `<ButtonRelease-1>` はポインタの下の行を `activate` するため、拒否されたクリックや描き直しの後に上下キーの起点がずれる
- `keymap_panel_controller.py` に公開メソッド `sync_compact_keymap_active_row()` を足す（簡易表示の一覧があれば、有効なキーマップの行を `activate` する。行が無ければ何もしない）
- `keymap_frame.py` で一覧の `<ButtonRelease-1>` に、既定の処理の**後**でこれを呼ぶ結び付けを足す（例: `after_idle` で呼ぶ。既定の処理を `"break"` で止めない）

### テスト

- `tests_ui/test_compact_keymap_height.py` に追加:
  - A: 欄を開いたまま詳細表示へ戻り、フォントを大きくしてから簡易表示へ入ると `app.compact_window.minimum_height == app.compact_window._measure()` かつウィンドウの高さ ≥ 最小（回帰）
  - A: 一覧を最小の 2 行にした状態でも、4 行の状態でも、`_measure()` が同じ値になる
  - B: キーマップの欄を開いて低い窓で「フック」を閉じた状態から開くと、一覧が縮み、トリガー一覧の欄が最小を割らない
- `tests_ui/test_compact_keymap_list.py` に追加:
  - C: 一覧で `<B1-Leave>` を起こしても有効なキーマップが変わらない
  - D: 切り替えが拒否される行をクリック（押して離す）した後、一覧の `index("active")` が有効なキーマップの行
- 既存のテストの期待値は変えない想定（変わるなら止めて報告）

## 読むファイル

1. 正本 `instructions/common/spec_detail/features.md` §4.6「簡易表示のキーマップ一覧」「簡易表示のウィンドウ」（682-715 行付近）
2. 編集対象（全体）: `controllers/compact_keymap_layout.py`・`views/compact_view/keymap_frame.py`
3. `controllers/compact_header_controller.py:100-127`・`app.py:626-636`・`controllers/compact_window_controller.py:50-70`
4. `controllers/keymap_panel/keymap_panel_controller.py:136-180`（簡易表示の一覧の描画と選択）
5. テスト: `tests_ui/test_compact_keymap_height.py`・`tests_ui/test_compact_keymap_list.py`（全体・追加先）

## 含まない

- 保留にした指摘（開閉コントローラが欄の名前を知っている点・`_press_y` が残りうる点・`activate_keymap_by_id` の早期 return で帯が戻らない点・境界のつまみの見た目）
- 正本の文言の揃え（`data_schema.md` と `features.md` の書き込み条件の言い方・task_03）

## 確認

- verifier が `.venv` の python で実行:
  - `python -m compileall -q keyseq`
  - `python -m unittest tests.test_compact_keymap_view tests.test_compact_header_view tests.test_i18n_test_language_fixed`
  - `python -m unittest tests_ui.test_compact_keymap_height tests_ui.test_compact_keymap_list tests_ui.test_compact_header_view tests_ui.test_compact_sequence_view tests_ui.test_keymap_list_operations`
  - `python -m unittest discover -s tests_ui`（単独で 1 回）。既存の失敗（`test_save_nearby_relocation_rows` 2 件）以外が増えないこと

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて行う。
