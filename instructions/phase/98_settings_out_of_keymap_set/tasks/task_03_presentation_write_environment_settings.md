# task_03_presentation_write_environment_settings

## 目的

配列の選択・外部配列の追加 / 削除・物理キー名の表示・全トリガーを選んでから実行の操作で、**config.json だけに書いてから当てる**（暫定 74 §5・受け入れ条件 2・3・10・11）。
構成セットは保存も未保存化もしない。書き込みに失敗したら runtime・選んでいるレイアウトは操作の前のまま、画面の部品だけ前の値へ戻す。
**presentation 限定。application・domain は不変（task_01 の `normalize_environment_settings` / `apply_environment_settings` を使う）。文言の追加なし（§7）。**

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/config_io/startup_io.py`

- 新メソッド `StartupIo.write_environment_settings(self, updates: dict[str, Any]) -> bool`:
  1. 比較相手 = `config_service.normalize_environment_settings(self._app._startup_settings, config_root=...)`。`updates` のうち値がそれと違うキーだけ残す。残りが無ければ書かずに `True`。
  2. 残ったキーを **1 回の** `write_startup(...)` で書く。失敗なら `False`（知らせは `write_startup` のエラー表示のまま・runtime に触らない）。
  3. 成功したら `config_service.apply_environment_settings(self._app.data, self._app._startup_settings, config_root=...)` で runtime に当てて `True`。
  - 画面の部品・レイアウトの作り直しは呼び出し側が行う。

### `keyseq/presentation/controllers/layout_controller.py`

- **配列の選択** `on_keyboard_layout_selected`: ドロップダウンの表示から id を決める（今の決め方のまま）→ `write_environment_settings({"keyboard_layout": selected})`。
  成功 → `reload_keyboard_layouts(refresh_window=False)` + `_refresh_lists_after_layout_change()`。
  失敗 → runtime・`keyboard_layout_id`・レイアウトは変えず、`keyboard_layout_var` と各ドロップダウンの表示を今の `keyboard_layout_id` の表示名へ戻す。戻り値は成否。
- **外部配列の追加** `add_external_keyboard_layout`: ファイルの検証（`load_layout_from_json`・登録済みの判定）は今のまま書く前に行う。
  新しい登録の一覧 = `normalize_environment_settings(_startup_settings)` の `external_keyboard_layouts` + 新しい `{"path": stored_path}`（runtime の一覧を直接書き換えない）→ `write_environment_settings({"external_keyboard_layouts": ...})`。
  成功 → 今の再読込・一覧の更新・知らせ（`added` / `added_key_symbols_ignored`）。失敗 → 登録しない（再読込もしない・知らせも出さない）。
- **外部配列の削除** `delete_keyboard_layout`: 確認のダイアログまでは今のまま。新しい一覧 = 比較相手の一覧から対象の path を除いたもの。
  対象が選んでいる配列（`target_id == self.keyboard_layout_id`）なら `keyboard_layout` = `get_fallback_keyboard_layout_id(exclude=target_id)` も同じ 1 回の書き込みに入れる。
  成功 → `reload_keyboard_layouts(refresh_window=False)` + `_refresh_lists_after_layout_change()` + 削除の知らせ。失敗 → 一覧に残す（runtime・レイアウト不変・知らせなし）。
- **物理キー名の表示**:
  - `apply_keyboard_show_physical_key_labels` から `set_dirty(True)` を消す。`toggle_keyboard_show_physical_key_labels` は下の新メソッドへ置き換えるか削除する（呼び出し元が無ければ削除）。
  - 新メソッド `persist_keyboard_show_physical_key_labels(self, value: bool) -> bool`: `write_environment_settings({"keyboard_show_physical_key_labels": value})`。
    成功 → `keyboard_show_physical_key_labels_var.set(value)` と `refresh_keyboard_window()`（runtime は `write_environment_settings` が当て済み）。
    失敗 → チェックを保存済みの値（`normalize_environment_settings(_startup_settings)` の値）へ戻す。
- `persist_keyboard_layout_selection` を削除する（構成セットの保存・`set_dirty` をやめる）。`set_keyboard_layout_selection` の `persist` 引数も、呼び出し元が無くなるなら削除する。
- `sync_keyboard_layout_controls` の「登録の無い id を既定へ落として runtime に書く」は変えない（§3「落とした値は書き戻さない」）。

### `keyseq/presentation/views/menu_bar.py`

- `_toggle_physical_labels`: **切り替えた時点のチェックの値**を取り（`bool(app.ui_vars.keyboard_show_physical_key_labels_var.get())`）、その値を渡す処理を `app.menu_commands.defer(...)` で遅らせる → `app.layout.persist_keyboard_show_physical_key_labels(value)`。
  構成セットのパスが変わっていない場合だけ保存するガードは外す。切り替えた時点では runtime・キーボードUIに当てない（保存が成功してから当てる・その間の表示は前の値のまま＝受容）。

### `keyseq/presentation/app.py`

- `toggle_select_before_run`（963 行付近）: `value = bool(select_before_run_var.get())` → `startup_io.write_environment_settings({"select_before_run": value})`。失敗 → `select_before_run_var` を保存済みの値へ戻す。`set_dirty(True)` を消す。

### i18n

- `keyboard.layout.save_failed_message` / `save_failed_title` は他の箇所（`keymap_set_io.py:254-255` 等）でも使っているので消さない。

### テスト（追加・修正）

- 既存のテストの修正: `tests/test_layout_controller_physical_labels.py`・`tests/test_layout_controller_registration.py`・`tests/test_layout_controller_scan_code.py`・`tests/test_menu_bar_deferral.py` ほか、`persist_keyboard_layout_selection`・構成セットの保存・`set_dirty(True)` を期待しているテストを新しい挙動へ直す（手掛かり: `grep -rln "persist_keyboard_layout_selection\|toggle_select_before_run\|_toggle_physical_labels\|toggle_keyboard_show_physical_key_labels\|on_keyboard_layout_selected\|add_external_keyboard_layout\|delete_keyboard_layout\|set_dirty" tests tests_ui`）。
  **期待を弱めて通さない**（「保存される」を「config.json に書かれ、構成セットは保存されず dirty にならない」へ置き換える）。直したテストは `ファイル:行` で報告する。
- 新規（`tests/` に置けるものは `tests/`、App が要るものは `tests_ui/test_environment_settings_write.py`。tests_ui は `tests_ui/test_keymap_set_history_flow.py:17-34` の ExitStack 手法・import 直後に `fix_language("ja")`・messagebox は差し替える）:
  - `write_environment_settings`: 値が同じなら書かない / 違うキーだけ 1 回で書く / 成功で `_startup_settings` と runtime が新しい値 / 失敗で runtime 不変・`False`。
  - 4 つの操作それぞれ: 成功で config.json に該当キー・構成セットのファイルは書かれず `dirty` にならない（受け入れ条件 2）。
  - 書き込み失敗（`config_service.save_startup` を例外にする）: 配列の選択・追加・削除・物理キー名で runtime・`keyboard_layout_id`・登録の一覧が操作の前のまま、ドロップダウン / チェックが前の値（受け入れ条件 3・10）。選んでから実行も チェックが前の値・runtime 不変。
  - 削除で選んでいる配列を消すと `keyboard_layout` と `external_keyboard_layouts` が 1 回の書き込みで変わる。
  - 物理キー名: `menu_commands` の待ち行列に、先に構成セットの読込（チェックを保存済みの値へ同期する処理）、後に切り替えの保存を積んで直接回すと、切り替えた値が保存される（受け入れ条件 11。is_aqua を真にして待ち行列を使う・待ち行列は直接回す）。

## 設計メモ / 制約

- 5 つの値の正は `_startup_settings`。runtime だけを書き換える経路を残さない（task_02 の `replace_runtime_data` と合わせて、runtime は常に `_startup_settings` の値）。
- 書き込みの共通処理は `StartupIo.write_environment_settings` 1 か所（`scroll_invert` の `App.set_scroll_invert` の形〔app.py:673-685〕が手本）。
- 編集は apply_patch で行い、Python で既存ファイルを編集しない。既存のテストの途中に新しいテストを差し込まない。本番のコードに互換のための getattr / inspect の逃げ道を足さない。

## 読むファイル

- `instructions/history/74_settings_out_of_keymap_set.md` §5・§9
- `keyseq/presentation/controllers/layout_controller.py:222-456`
- `keyseq/presentation/controllers/config_io/startup_io.py`（全体・77 行）
- `keyseq/presentation/views/menu_bar.py:30-40・125-132`・`keyseq/presentation/views/menu_command_queue.py`
- `keyseq/presentation/app.py:670-690・874-890・960-965`
- `keyseq/application/config_service/environment_settings.py`
- 上記の既存のテスト 4 ファイル

## 含まない

- 正本の改訂・codebase_map・統合レビュー・実機目視（task_04）。
- 文言の追加・画面の配置の変更（§7）。
- 複数起動での config.json の上書き（idea_70・受容）。

## 確認

- `-m compileall -q keyseq tests tests_ui main.py` が clean。
- 新規と修正したテストのモジュールが pass。
- `tests` 全体の失敗が既知の 39 件だけ。`tests_ui` 全体の失敗が既知の 2 件（`test_save_nearby_relocation_rows`）だけ。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて実施。
