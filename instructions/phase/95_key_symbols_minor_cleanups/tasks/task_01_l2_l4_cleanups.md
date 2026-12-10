# task_01_l2_l4_cleanups

## 目的

idea_73 の L2〜L4 を直す（phase.md「確定」）。
**presentation 限定・domain / application 不変・JSON スキーマ不変・文言キー（ja.json / en.json）不変。**
表示が変わるのは L4（警告の中のレイアウトの名前）だけ。L2・L3 は挙動を変えない。

直接改訂モードのため、**実装の前にメインが正本 `features.md` §4.6「レイアウトの JSON の `key_symbols`」の「警告」の項を改訂する**
（下の「正本の改訂」）。

## 対象範囲（presentation 限定・既存ファイルの変更のみ）

### 正本の改訂（メインが実装の委任より先に行う）

`instructions/common/spec_detail/features.md` §4.6 の「警告」の項（775 行付近）で、
`「レイアウト「<表示名>」のkey_symbolsを使っていません: <理由>」` の `<表示名>` を `<名前>` に改め、直後に次を足す:
「（`<名前>` はレイアウトのドロップダウンの表示と同じ: 表示名・空なら id・他のレイアウトと表示名が重なれば `表示名 [id]`。追加のときの一時メッセージの名前も同じ・phase 95）」

### `keyseq/presentation/controllers/layout_controller.py`

- **L3**: 公開メソッド `current_key_symbols(self) -> Mapping[str, str] | None` を足す。
  選んでいるレイアウト（`self._active_layout`）の `key_symbol_map` を返す。例外は `_LOG.exception(...)` で記録してから `None`。
- **L4**: レイアウトの名前をドロップダウンと同じに作る非公開の補助（例: `_layout_display_label(layout) -> str`）を足す。
  `self._keyboard_layout_id_to_display.get(layout.layout_id)` があればそれ、無ければ `(layout.display_name or "").strip() or layout.layout_id`。
  - `_refresh_active_layout` の `tr("keyboard.layout.key_symbols.ignored", name=...)` の `name` をこの補助の結果にする
  - `add_external_keyboard_layout` の `tr("keyboard.layout.added_key_symbols_ignored", ..., name=...)` の `name` も同じ
    （`reload_keyboard_layouts` の後なので、追加したレイアウトも表に入っている）
  - `_refresh_active_layout` は `sync_keyboard_layout_controls` では `rebuild_keyboard_layout_display_maps` の後に呼ばれるため表は新しい。順序は変えない

### `keyseq/presentation/controllers/trigger_panel/trigger_panel_controller.py`

- **L3**: `_current_key_symbols` は残し、中身を「`getattr(self._app, "layout", None)` が無ければ `None`、あれば `layout.current_key_symbols()`」へ差し替える
  （`try/except` で例外を黙って捨てる書き方をやめる。例外の記録は `LayoutController.current_key_symbols` が持つ）。呼び出し 3 箇所は変えない

### `keyseq/presentation/controllers/call_view_controller.py`

- **L3**: `_render_rows` の `getattr(self.app.trigger_panel, "_current_key_symbols", lambda: None)()` を、
  「`getattr(self.app, "layout", None)` が無ければ `None`、あれば `layout.current_key_symbols()`」に替える
  （別のコントローラの非公開の補助を呼ばない。`app` に `layout` が無い場面〔テストのフェイク〕で今どおり `None` に落とす）

### `keyseq/presentation/keyboard_window.py`

- **L2**: 枠の描画のループ（480 行付近の `display_key_name(display, self._layout.key_symbol_map)`）の前で
  `key_symbols = self._layout.key_symbol_map` を 1 回だけ作り、ループの中ではそれを使う

### テスト（`tests/test_layout_controller_registration.py` に追加）

- L4: 表示名が他のレイアウトと重なるレイアウトを選ぶと、下敷きの警告の名前が `表示名 [id]` になる
- L4: 表示名が重なるレイアウトを追加すると、追加の一時メッセージの名前も `表示名 [id]` になる
- L3: `current_key_symbols()` が選んでいるレイアウトの表を返す / `key_symbol_map` の取得で例外が出たら `None` を返し `_LOG.exception` で記録する（`assertLogs`）
- 既存の `test_active_layout_warning_is_set_and_cleared`（301 行）・`test_add_invalid_layout_reports_added_and_warning`（371 行）の期待値は、名前が重ならないため**変わらない想定**（変わるなら止めて報告）

- L4 の追加のテストの組み方: `_add_layout`（346 行）は `reload_keyboard_layouts` を Mock にして `_keyboard_layout_entries = {}` にするため、
  `_keyboard_layout_id_to_display` は更新されない。重なる表示名のテストでは、この表（`{"new_external": "New external [new_external]"}` 等）を手で用意する
- L3 の `assertLogs` のロガー名は `keyseq.presentation.controllers.layout_controller`

### テスト（`tests_ui/test_key_hold_presentation.py` の既存のテストの修正・期待値の変更あり）

- `_panel` のフィクスチャ（245 行）の `layout=SimpleNamespace(...)` に `current_key_symbols=Mock(return_value=<layout の key_symbol_map か None>)` を足す
- `test_missing_or_failing_layout_keeps_existing_action_and_call_view_text`（288-305 行）の `"error"` のケースは、
  `get_current_keyboard_layout.side_effect` ではなく `current_key_symbols` が `None` を返す形に替える
  （例外の記録は `LayoutController.current_key_symbols` の責務になり、その確かめは上の `tests/test_layout_controller_registration.py` の L3 のテストが持つ）。
  `"missing"`（`del app.layout`）のケースは期待値を変えない（`_current_key_symbols` / `_render_rows` とも `None` に落ちる）
- `test_call_view_uses_same_key_hold_row`（21-33 行・`app` に `layout` が無い）は変えない（`_render_rows` の `None` への落ち方で通る）

### 設計メモ / 制約

- `KeyboardLayout`（`keyboard_layouts.py`）は変えない（キャッシュを持たせない・phase.md「含まない」）
- 上に挙げた以外のテストのフェイクは触らない（`tests/test_call_link_lifecycle.py` は `_render_rows` を通らない）
- 実装エージェント = `codex-delegating-implementer`（既存のテストの期待値を変えるため・`agent_selection.md` の量の目安）

## 読むファイル

- `keyseq/presentation/controllers/layout_controller.py`（編集対象・全体）
- `keyseq/presentation/controllers/trigger_panel/trigger_panel_controller.py:180-192`（`_current_key_symbols`）と呼び出し 222・314・523 行付近
- `keyseq/presentation/controllers/call_view_controller.py:222-235`
- `keyseq/presentation/keyboard_window.py:460-490`
- `keyseq/presentation/keyboard_layouts.py:20-40`
- `tests/test_layout_controller_registration.py`（編集対象・`_controller` / `_add_layout` の作り方と 260-400 行）
- `tests_ui/test_key_hold_presentation.py:18-36`・`:225-310`（編集対象）
- 正本 `instructions/common/spec_detail/features.md` 771-777 行（§4.6 の `key_symbols` の項）

## 含まない

- L1（二重の描き直し）・`codebase_map.md` の追従・decisions_archive・current.md の完了記載（task_02）
- 警告の文（ja.json / en.json）の変更
- ドロップダウンの表示名の作り方（`rebuild_keyboard_layout_display_maps`）自体の変更

## 確認

- verifier が `.venv` の python で実行:
  - `python -m compileall -q keyseq`
  - `python -m unittest tests.test_layout_controller_registration`（追加したテストを含め全 pass）
  - `python -m unittest discover -s tests`（全 pass）
  - `python -m unittest tests_ui.test_key_hold_presentation tests_ui.test_call_view_frame tests_ui.test_action_list_rendering`（全 pass）
- `grep -rn "_current_key_symbols" keyseq/presentation/controllers/call_view_controller.py` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（表示が変わるのは表示名が重なる / 空の外部レイアウトの警告だけで、単体テストで確かめる）。
