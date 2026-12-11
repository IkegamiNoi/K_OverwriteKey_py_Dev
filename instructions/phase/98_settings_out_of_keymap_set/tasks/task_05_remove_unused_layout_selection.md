# task_05_remove_unused_layout_selection

## 目的

`LayoutController.set_keyboard_layout_selection` は task_03 で本番の呼び出し元が無くなった（統合レビュー Q6・ユーザー判断 2026-12-11「修正したい」）。関数を削除し、使っているテストを本番の経路（`sync_keyboard_layout_controls` / `on_keyboard_layout_selected`）へ書き換える。
**presentation 限定・挙動不変・スキーマ不変・正本の規則は不変。** フェーズ完了後の追加タスク。

## 対象範囲（本体 1 ファイルの削除のみ + テスト 3 ファイル）

### `keyseq/presentation/controllers/layout_controller.py`

- `set_keyboard_layout_selection`（331-353 行）を丸ごと削除する。ほかは変えない。

### 置き換えの形

「id を選んだ状態にする」は、`app.data["keyboard_layout"] = "<id>"` を書いてから `controller.sync_keyboard_layout_controls()` を呼ぶ（本番で読込・選択の後に通る経路）。新しいテスト用の補助関数は作らない。

### `tests/test_layout_controller_registration.py`（行は変更前）

- `test_set_selection_refreshes_without_persist`（168-）・`test_set_selection_does_not_write_environment_settings`（176-）・`test_set_selection_can_skip_refresh_without_writing_environment_settings`（416-）: 削除（関数そのものの契約。描き直し 1 回は `test_dropdown_selection_refreshes_after_reload`、`refresh_window=False` は `test_control_sync_can_skip_keyboard_refresh_and_refreshes_by_default` が確かめている）。
- `test_set_selection_refreshes_keyboard_once_without_trigger_panel`（370-）: `test_dropdown_selection_refreshes_keyboard_once_without_trigger_panel` へ改名し、ドロップダウンで External を選ぶ形にする（`_keyboard_layout_display_to_id["External"] = "external"`・`keyboard_layout_var.get` が `"External"` を返す → `on_keyboard_layout_selected()`）。assert は今の 3 つを保つ。
- `test_active_layout_warning_is_set_and_cleared`（533・549）・`test_current_key_symbols_returns_selected_layout_map`（677・679）: 「置き換えの形」へ。assert は変えない。

### `tests/test_layout_controller_scan_code.py`（行は変更前）

- `test_refresh_notifies_backend_on_selection_and_logs_notification_failure`（33・42）・`test_release_errors_are_reported_and_selection_continues`（231）・`test_selection_continues_when_app_has_no_held_inputs`（243）: 「置き換えの形」へ。assert は変えない。
- `test_selection_and_sync_refresh_snapshot_even_for_same_id`（128-）: `test_sync_refreshes_snapshot_even_for_same_id` へ改名。最初の 2 回の選択を sync に替え、3 回目（Synced の塊）は同じ確認の繰り返しになるので消す。
- `test_set_selection_releases_before_changing_id`（190-）: `test_sync_releases_before_changing_id` へ改名し「置き換えの形」へ。assert（release_all の時点で id が old・1 回・id と写しが new）は変えない。
- `test_set_selection_does_not_release_when_id_is_unchanged`（204-）: 削除（`test_sync_releases_only_when_selected_id_changes` の後半と同じ）。

### `tests_ui/test_prohibited_assign_keys_ui.py`（`test_de_alt_gr_key_is_prohibited_and_has_no_right_alt_frame`）

- 123 行: `self.app.data["keyboard_layout"] = "de"` → `controller.sync_keyboard_layout_controls()`。
- 136 行: `self.app.data["keyboard_layout"] = previous_layout_id` → `controller.sync_keyboard_layout_controls()`。続く `previous_data_layout_id` の戻しと `update_layout` は残す。

## 読むファイル

- 上の 4 ファイルの該当箇所と、`layout_controller.py` の `sync_keyboard_layout_controls`・`on_keyboard_layout_selected`。

## 含まない

- `normalize_environment_settings` の呼び出しの共通化（`deferred_tasks.md` に記録済み）
- `sync_keyboard_layout_controls` ほか本体の変更・列挙していないテストの変更
- codebase_map・記録の更新（メインが行う）

## 確認

- `keyseq/`・`tests/`・`tests_ui/` の `.py` に `set_keyboard_layout_selection` が残っていない。
- verifier: compileall / 上の 3 モジュール / tests 全体（失敗は既知の 39 件のみ・件数は 2670 − 4 = 2666）/ `tests_ui` の layout・keyboard 関係のモジュール。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視なし（本番の挙動は変わらない）。
