# task_03_windows_test_regressions

## 目的

phase 117 の完了後、Windows で全体テストを流して見つかった退行 2 件を直す（ユーザー判断 2026-12-20）。
アプリの挙動は変わらない。**テストが Windows で走る状態に戻すだけ**。挙動・文言・スキーマ・正本は変えない。

1. tests の errors 5（`ModuleNotFoundError: No module named 'fcntl'`）: task_01 で `macos/instance_lock.py:3` がモジュールの先頭で `fcntl` を読み込み、`macos/app_identity.py:8` → `macos/backend.py` 経由で、Windows で macOS の backend を読み込むテスト（`tests/test_macos_keyboard_backend.py` 1・`tests/test_os_backend_contracts.py` 4）が落ちる。
2. tests_ui の errors 45（`AttributeError: keyseq.presentation.app does not have the attribute 'load_startup_settings'`）: task_01b で `app.py` の読み込みが `load_startup_language` に変わり、tests_ui の 17 ファイルが `patch.object(app_module, "load_startup_settings", ...)` で差し替えられなくなった。setUpClass で落ちたクラスはまるごと走らず、tests_ui の実行件数が 1666 → 1576 に減った。

## 対象範囲

### `keyseq/infrastructure/os_backend/macos/instance_lock.py`

- `import fcntl` をモジュールの先頭から、`fcntl` を使う関数（`_close` の解放と `acquire_instance_lock` のロック）の中へ移す。挙動は変えない。

### tests_ui の差し替え先（17 ファイル）

- `(app_module, "load_startup_settings", ...)` / `patch.object(app_module, "load_startup_settings", ...)` の差し替え先を `keyseq.presentation.startup_settings` モジュールの `load_startup_settings` に変える（`from keyseq.presentation import startup_settings as startup_settings_module` を足す）。`load_startup_language` はこのモジュールの `load_startup_settings` を呼ぶので、返す dict の形は今のままでよい。
- 対象: `test_call_view_compact` / `test_call_view_frame` / `test_compact_header_view` / `test_compact_keymap_height` / `test_compact_keymap_list` / `test_compact_sequence_view` / `test_compact_window` / `test_dialog_help_buttons` / `test_environment_settings_apply` / `test_environment_settings_write` / `test_first_launch_flow` / `test_help_follow` / `test_help_window` / `test_scroll_invert_menu` / `test_status_icon` / `test_status_tooltip` / `test_ui_language`（`grep -rn 'app_module, "load_startup_settings"' tests_ui` で全件）。
- `app_module` が差し替え以外で使われなくなったファイルでは、その import を消す。

## 対象外

- `app.py`・`startup_settings.py` の変更（`app.py` に使わない import を戻して差し替えを通すことはしない）。
- tests の既知の失敗（パス区切り 39 件）・tests_ui の既知の 2 件。

## 完了条件

- Windows で tests の errors 0・failures は既知の 39 件のみ / tests_ui の errors 0・failures は既知の 2 件のみ・実行件数が 1666 前後に戻る / compileall clean / smoke OK。
- `reviewer` のレビュー。
