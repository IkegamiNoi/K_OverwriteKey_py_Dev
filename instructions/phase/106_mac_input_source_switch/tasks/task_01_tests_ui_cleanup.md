# task_01_tests_ui_cleanup

## 目的

tests_ui の 2 点を直す（暫定 76 §3.5）。①編集の窓のテストが、壊した窓を画面に残したまま溜めて Tk 9.1 の中で落ちるのを防ぐ ②記録を始めるテストが、利用者の入力ソース（日本語入力）を実際に切り替えないようにする。
**テストだけ。`keyseq/` は変えない。検査の中身と期待値は変えない。**

## 対象範囲（tests_ui 限定・新規 1 ファイル + 既存 17 ファイル）

### `tests_ui/capture_tracker_stub.py`（新規）

- `use_stub_capture_tracker() -> None`: `keyseq.presentation.key_capture_ime._default_tracker` を、何も切り替えない `KeyCaptureImeTracker(get_open=lambda _window: False, set_open=lambda _window, _is_open: True)` にする。
- docstring に理由を 1〜2 行（Mac では切替が非同期で、テストの終わりに英字のまま残りうるため）。

### 記録を始めるテスト 17 ファイル

モジュールの先頭（`fix_language("ja")` がある場合はその次の行）で `use_stub_capture_tracker()` を呼ぶ。import は `tests_ui.` の import の並びに合わせる。ほかは変えない。

`test_dialog_escape_binding`・`test_task05_overlap_ui`・`test_action_dialog_control`・`test_app_ui_flows`・`test_action_dialog_labels`・`test_action_dialog_mouse_scroll`・`test_action_dialog_key_hold`・`test_internal_value_codes`・`test_header_button_widths`・`test_modal_wait_guard`・`test_grid_editor_window`・`test_task06_keymap_management_ui`・`test_full_view_header_width`・`test_prohibited_assign_keys_ui`・`test_dialog_help_buttons`・`test_fixed_hint`・`test_keymap_switch_batch_dialog`

- 自分で `_default_tracker` を差し替えている 4 ファイル（`test_capture_hook_entries`・`test_capture_field_clipboard`・`test_capture_input_key_names`・`test_capture_ime_entries`）は変えない。

### `tests_ui/test_grid_editor_window.py`

- `GridEditorWindowTest.setUp` の**最初**で `self.addCleanup(self.__class__.root.update)` を登録する（`addCleanup` は新しい順に実行されるので、各テストの `addCleanup(editor.destroy)` の後に走る。`tearDown` には書かない）。
- `GridEditorWindowPointerFocusTest` は `setUp` で自分の `tk.Tk()` を作っている。作り直さず、クラスで共有する形（`setUpClass` / `tearDownClass`）にして、同じく `setUp` の最初で `update` を登録する（`pitfalls/testing.md`「書き方」の先頭）。このクラスの検査が root の作り直しに依存していて共有できない場合は、変えずに理由を報告する。

## 読むファイル

- `instructions/history/76_mac_input_source_switch.md` §3.5
- `instructions/common/rules_detail/pitfalls/testing.md`「書き方」の先頭 2 項
- `keyseq/presentation/key_capture_ime.py:40-60`・`155-165`
- `tests_ui/test_grid_editor_window.py:1-60`・`750-870`、ほかの 16 ファイルは先頭の import の部分だけ

## 含まない

- `keyseq/` の変更（task_02）・検査の追加や期待値の変更・上に無いテスト

## 確認

- `-m compileall -q tests_ui`・`tests/` 全体が pass（`test_i18n_test_language_fixed` を含む）
- 上の 17 ファイルを 1 本ずつ流して pass。`test_grid_editor_window` は 5 回続けて、シグナル終了なしで全件 pass
- 17 ファイルを流す前と後で、入力ソースの id が同じ（流す前は日本語入力の状態にしておく）

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_03。
