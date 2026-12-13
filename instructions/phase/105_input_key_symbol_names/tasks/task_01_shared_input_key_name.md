# task_01_shared_input_key_name

## 目的

トリガー・停止 / トグル・切替キーの記録で、記号キーの名前をフックの振り分けと同じ名前（`.` `,` `/` 等）にする（正本 `key_input.md` §7.4「カーソルグリッドの編集の窓のキーの記録」・phase 105 で改訂済み）。
グリッドだけが持つ名前の決め方を共通の関数にして使う。**presentation 限定・domain / application / infrastructure 不変・JSON スキーマ不変。出力側（置換先・hotkey・key_hold）の記録は変えない。**

## 対象範囲（presentation 限定・既存 6 ファイル）

### `keyseq/presentation/tk_keys.py`

- `resolve_input_key_name(event: object, resolve_name: Callable[[object], str] | None) -> str` を足す。順に:
  1. `numpad_name_from_tk_event(keycode, state)` があればその名前。
  2. `keycode` が整数でない・0（属性が無い場合を含む）なら `normalize_tk_key_event(event)` を返す。
     **Mac では keycode 0 を引くと vk 0 = `a` になるため必ず先に除く。**
  3. `get_backend().tk_keys.vk_to_scan_code(keycode)` があり `resolve_name` があれば `normalize_key_name(resolve_name(scan_code))`。
     空でなく、テンキーのキー名でもない（`is_numpad_key_name`）ならその名前（`input_router._extract_key_name` と同じ扱い）。
  4. `normalize_tk_key_event(event)` が `??`（`is_unresolved_capture_key`）なら、それを返す（IME が処理中のキー〔Windows の VK 229〕や Mac の fn を文字で決めない）。
  5. `normalize_key_name(get_backend().tk_keys.vk_to_char(keycode))` があればその名前（Shift なしの文字）。
  6. `normalize_tk_key_event(event)`。
- 既存の関数は変えない。

### `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py`

- `_grid_key_name_from_event` の中身を `resolve_input_key_name(event, self._app.layout.resolve_key_name_from_scan_code)` の呼び出しに替える（メソッドは残す）。不要になった import を外す。

### 記録の 4 か所（`normalize_tk_key_event(event)` → `resolve_input_key_name(event, …)`）

| ファイル | 箇所 | `resolve_name` |
|---|---|---|
| `keyseq/presentation/controllers/key_capture.py` | `on_keypress` | `self._app` の `layout` |
| `keyseq/presentation/dialogs/trigger_dialog.py` | `_on_capture_keypress` | `self.parent` の `layout` |
| `keyseq/presentation/dialogs/keymap_edit_dialog.py` | `_on_capture_keypress` | `self.parent` の `layout` |
| `keyseq/presentation/dialogs/keymap_switch_batch_dialog.py` | `_on_capture_keypress` | `self.parent` の `layout` |

- `layout` が無い親（テストの偽の root）でも落ちないよう、`action_dialog.py:481-484` と同じ形（`getattr(getattr(親, "layout", None), "resolve_key_name_from_scan_code", None)`）で渡す。
  3 つのダイアログはどれも `self.parent` を持っている。
- `??`（`is_unresolved_capture_key`）・Esc・修飾キー・割り当て禁止キーの判定と、記録用のフックの経路（`_record_key`）は変えない。

### テスト

- `tests/test_tk_keys.py` に足す（`get_backend` を偽装）:
  - 記号（`period` `comma` `slash` `semicolon` `equal` `bracketleft` `grave`）が `.` `,` `/` `;` `=` `[` `` ` `` になる。Shift 付きの keysym（`greater`・keycode は同じ）でも `.` になる。
  - 配列に登録がある走査コードは配列の名前が先。配列がテンキーの名前を返したら採らずに文字へ進む。`resolve_name` が None でも文字で決まる。
  - テンキーはテンキーの名前。英字は小文字 1 文字。`Return`・`Escape`・`F1`・`Left`・`Control_L` は `normalize_tk_key_event` と同じ（`vk_to_char` は空）。
  - keycode が無い・0・整数でないイベントは `normalize_tk_key_event` と同じで、`vk_to_char` / `vk_to_scan_code` を呼ばない。
  - 実物の Mac の変換（`MacTkKeyTranslator`。既存のテストの作り方に倣う）で、`.` の keycode（**`47 << 24`**。Mac の keycode は上位 8 ビットが vk。`47` のままだと vk 0 = `a` になる）が `.`、keycode 0 の `??` が `??` のまま。
  - `??` で keycode が 0 でない（229）とき、`vk_to_char` が文字を返す偽の backend でも `??` のまま。配列に登録がある走査コードなら配列の名前。
- 記録の 4 か所が `.` を記録すること（`keysym="period"`・vk を偽装したイベントで、結果が `.`）。既存の記録のテスト（`tests_ui/test_capture_ime_entries.py` か `tests_ui/test_capture_hook_entries.py`）の作りに合わせて 1 クラスにまとめる。
  **`tk.Tk()` / `App()` はクラスで 1 つ共有する**（`pitfalls/testing.md`「書き方」）。
- 既存テストの直し: `tests_ui/test_task06_keymap_management_ui.py:543-570`（`test_keymap_panel_resolves_grid_key_through_scan_code_with_tk_fallback`）は、`get_backend` の差し替え先を `keyseq.presentation.tk_keys` へ移し、偽の `tk_keys` にテンキーの関数を足す。期待する名前は変えない。
- 既存テストの直し: `tests_ui/test_capture_hook_entries.py:77`・`105`・`129` の `patch("….normalize_tk_key_event", …)` は、4 か所の import が変わるので、同じモジュールの `resolve_input_key_name` へ差し替え先を移す（戻り値・検査は変えない）。
- 既存テストの直し: `tests_ui/test_keymap_switch_batch_dialog.py:106-115`（`test_capture_keeps_extended_end_as_main_keyboard_key`）は Windows の VK（35）を渡しており、Mac の実物の変換では `a` になる。
  `keyseq.presentation.tk_keys.get_backend` を、テンキーでない（`numpad_name` は空）・走査コードは 0x4F・文字は空を返し、修飾キーの名前は None を返す偽物に差し替える。期待値 `end` は変えない。
  ほかの既存テストは変えない（見込み）。

### 設計メモ / 制約

- `resolve_tk_event_key_name`（キーボードUI 用）・`resolve_modified_char_key_name`（hotkey / key_hold 用）は出力側なので統合しない。
- 保存済みの `period` 等を読み替える処理、`_KEY_NAME_ALIASES` への追加はしない（ユーザー決定）。

## 読むファイル

- `instructions/common/spec_detail/key_input.md:139-150`
- `keyseq/presentation/tk_keys.py`（全体）
- `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:1-40`・`515-535`
- `keyseq/application/input_router.py:186-201`（揃える相手）
- `keyseq/presentation/dialogs/action_dialog.py:478-490`（layout の渡し方の手本）
- `keyseq/infrastructure/os_backend/macos/tk_key_translator.py:14-40`
- 記録の 4 ファイルの該当メソッドと import
- `tests/test_tk_keys.py:1-110`・`tests_ui/test_capture_ime_entries.py:1-100`・`tests_ui/test_task06_keymap_management_ui.py:540-572`

## 含まない

- 実機目視・`codebase_map.md`・idea_45 の更新（task_02）
- 出力側の記録・送信・表示、保存済みの名前の読み替え
- `grid_editor_window.py`・`keyboard_window.py`・`action_dialog.py`・`action_key_hold_fields.py` の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` が clean
- `tests/` 全体が pass（基準線 `instructions/common/rules_detail/pitfalls/test_baseline.md`）
- tests_ui（Mac はモジュール指定）: `test_capture_ime_entries`・`test_capture_hook_entries`・`test_capture_field_clipboard`・`test_prohibited_assign_keys_ui`・`test_fixed_hint`・`test_keymap_switch_batch_dialog`・`test_task06_keymap_management_ui`・`test_grid_editor_window`・`test_app_ui_flows` が pass
- `git diff --stat` に出力側の 3 ファイルが無い

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_02 で行う。
