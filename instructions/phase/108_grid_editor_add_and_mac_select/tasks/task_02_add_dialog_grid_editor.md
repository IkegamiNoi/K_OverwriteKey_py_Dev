# task_02_add_dialog_grid_editor

## 目的

キーマップの追加（切替キーのまとめて設定のダイアログ）の新規の行から、カーソルグリッドの形を編集できるようにする。
根拠は正本 `features.md` §4.3 のカーソルグリッドの行・§4.7「ダイアログ」「OK の検査」（phase 108 で改訂済み）。

**presentation 限定（`keymap_switch_batch_dialog.py`・`keymap_add_flow.py`）。domain / application・JSON スキーマ・i18n の文言は変えない（ボタンとエラーは既存の `keymap_edit.*` の文言を使う）。**

## 対象範囲（presentation 限定）

### `keyseq/presentation/dialogs/keymap_switch_batch_dialog.py`

- `KeymapSwitchBatchDialog.__init__` に次の引数を足す（どちらも既定 None）:
  - `grid_editor_context: Callable[[], tuple[list[MonitorInfo], str, set[str]]] | None`（`KeymapEditDialog` と同じ型）
  - `key_name_from_event: Callable[[object], str] | None`
- `grid_option_rows` の行で、`grid_editor_context` が None でないときだけ、チェックの横に `ttk.Button(text=tr("keymap_edit.grid_edit"))` を置く（チェックが偽でも押せる）。行ごとのボタンは `self.grid_editor_buttons: dict[int, ttk.Button]` で持つ。
- 行ごとの形の下書きを `self._grid_drafts: dict[int, dict]` で持つ（初めは空）。
- ボタンを押したとき（`_edit_grid(index)`）。`KeymapEditDialog._edit_grid` を手本にする:
  1. 記録中なら `_stop_capture()` で止める。
  2. `monitors, start_monitor_id, reserved = grid_editor_context()`。`monitors` が空なら `keymap_edit.grid_unavailable.title` / `.message` で `messagebox.showerror(parent=self)` を出して終わる。
  3. 予約キー = `reserved` ∪ **全行の切替キー欄の今の値**（`normalize_key_name` し、空は除く）。
  4. `GridEditorWindow(self, grid=deepcopy(self._grid_drafts.get(index)), monitors=..., start_monitor_id=..., reserved=..., key_name_from_event=self._key_name_from_event)` を開き、`wait_window()` で待つ。
  5. 待っている間にダイアログが破棄されていたら（`modal.window_alive(self)` が偽）、何もせず終わる。
  6. その行のボタンへ `focus_force()` する（編集ダイアログと同じ理由。入力フォーカスが戻らず Esc が届かなくなるため）。
  7. `editor.result` が None でなければ `self._grid_drafts[index] = deepcopy(editor.result)`。
- `_ok` で、下書きのある行の値に `"grid": deepcopy(下書き)` を足す（`grid_enabled` はチェックの値のまま）。キャンセルでは何も返さない（今のまま）。

### `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py`

- `_run_batch` で `kind == "new"` のときだけ、`KeymapSwitchBatchDialog` に次を渡す:
  - `grid_editor_context=lambda: self._keymap_panel._grid_editor_context("")`
  - `key_name_from_event=self._keymap_panel._grid_key_name_from_event`
  - 読込・貼り付けでは渡さない（行にチェックが無いため、ボタンも出ない）。
- `_commit_batch` の新規の行の扱いを次に変える:
  - 値に `"grid"` があれば、その形から `grid` を作る: `{"enabled": bool(value.get("grid_enabled")), "monitors": deepcopy(shapes["monitors"]), "sub": deepcopy(shapes["sub"])}`。`shapes` に `"label_position"` があれば `"label_position": "top_left"`、`"ops"` があれば `"ops": deepcopy(shapes["ops"])` を足す（`keymap_panel_controller.apply_keymap_edit` の形の反映と同じ結果になるように）。
  - `"grid"` が無く、`grid_enabled` が真なら、今のとおり `new_enabled_grid()`。
  - どちらでもなければ `grid` を作らない（今のまま）。
- 形を作る処理は `keymap_add_flow.py` の中の小さな関数にまとめる（ほかへ移さない・共通化しない）。

### 設計メモ / 制約

- `_grid_editor_context("")` は、停止 / トグルのキーと既存の全キーマップの切替キーを予約に入れる。これにダイアログの全行の今の値を足すと、正本 §4.7「OK の検査」の「まとめて設定のダイアログから開いたとき」になる。
- `GridEditorWindow` は自分でフックを止めない子のダイアログ（`tests_ui/test_dialog_teardown_flows.py` の `NESTED_CHILD_DIALOGS`）。まとめて設定のダイアログはフックを止めているので、そのまま開いてよい。
- まとめて設定のダイアログの Esc の処理（`_on_escape`）は変えない。
- 切替キーを形の編集の後に変えたときに、マスのキーとの重なりを検査し直すことはしない（編集ダイアログと同じ）。

## 読むファイル

- `keyseq/presentation/dialogs/keymap_switch_batch_dialog.py`（編集対象・全体）
- `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py`（編集対象・全体）
- `keyseq/presentation/dialogs/keymap_edit_dialog.py:1-35`（import）・`:84-90`（ボタンの配置）・`:118-145`（`_edit_grid` の手本）
- `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:488-517`（`_grid_editor_context`・`_grid_key_name_from_event`）・`:556-583`（形の反映の手本）
- テストの手本: `tests_ui/test_keymap_switch_batch_dialog.py:206-245`・`tests_ui/test_task06_keymap_management_ui.py:255-330`（追加の流れ）・`:412-470`（編集ダイアログの形の編集のテスト）

## 含まない

- 正本・ヘルプの改訂（正本は改訂済み。ヘルプと §4.7「編集の窓」は task_03）
- 1 つ目の追加（ダイアログなし）での形の編集（正本のスコープ外）
- 編集ダイアログ・`GridEditorWindow` の変更

## 確認

- `tests_ui/test_keymap_switch_batch_dialog.py` にテストを足す:
  1. `grid_editor_context` を渡すと `grid_option_rows` の行にだけボタンがあり、渡さないとどの行にも無い
  2. ボタンを押すと（`GridEditorWindow` を patch）、予約キーが「context の予約 ∪ 全行の切替キー欄の今の値（空は除く）」で渡り、`editor.result` が下書きになって、OK の結果のその行に `"grid"` が入る（チェックが偽でも入る）
  3. `editor.result` が None なら下書きは変わらない / 2 回目に開くと 1 回目の下書きが `grid=` に渡る
  4. `monitors` が空なら `showerror` を出し、`GridEditorWindow` を開かない
  5. 待っている間にダイアログが破棄されたら、フォーカスも下書きも触らない
- `tests_ui/test_task06_keymap_management_ui.py` にテストを足す:
  6. 追加（新規）の流れで `KeymapSwitchBatchDialog` に `grid_editor_context` と `key_name_from_event` が渡り、読込・貼り付けでは渡らない
  7. 値に `"grid"` がある新規の行は、上の形の `grid` で追加される（`enabled` はチェックの値・`label_position`・`ops` の有無も）。`"grid"` が無くチェックが真なら今のとおり既定の形
- 既存の `tests_ui/test_keymap_switch_batch_dialog.py`・`tests_ui/test_task06_keymap_management_ui.py`・`tests_ui/test_dialog_teardown_flows.py`・`tests_ui/test_modal_wait_guard.py`・`tests/test_keymap_switch_batch.py` が通る

## 完了条件

- 上記の確認が通り、**reviewer が採用**と判定する。
- **実機目視は本タスクで行う**（ユーザー・Mac）: キーマップが 1 つ以上ある状態で追加し、新規の行の「カーソルグリッドを編集…」で形を変えて OK → 追加されたキーマップの編集ダイアログで「カーソルグリッドを編集…」を開くと、その形になっていること。編集の窓を閉じた後、追加の画面で Esc が効くこと。
