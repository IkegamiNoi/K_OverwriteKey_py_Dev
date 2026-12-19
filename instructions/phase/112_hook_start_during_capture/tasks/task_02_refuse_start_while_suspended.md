# task_02_refuse_start_while_suspended

## 目的

正本 `key_input.md` §7.2「停止要求が残っている間はフックを開始しない」（phase 112）を実装する。一時停止中（`hook_suspend_count > 0`）でフックが止まっている間は、開始ボタン（詳細表示・簡易表示）を無効にし、`start_hook` も開始を断る。
**presentation 限定（`keyseq/presentation/controllers/hook_controller.py` のみ）。domain / application・保存の形・文言は変えない。**

## 対象範囲（hook_controller.py 1 ファイル + テスト 2 ファイル）

### `keyseq/presentation/controllers/hook_controller.py`

- `start_hook`: 冒頭の拒否（今の `if self._shutting_down or self._hold_start_for_quit: return`）に `self.hook_suspend_count > 0` を足す。`self._overloaded.clear()` の位置は今のまま（拒否より前）。案内は出さない。
- `sync_hook_toggle_buttons`: `state` を `"disabled"` にするのは `not self.hook_active and self.hook_suspend_count > 0` のときだけ。それ以外は今どおり `"normal"`。文言の決め方は変えない。
- `suspend_hook_for_dialog`: 数が 0 → 1 になったとき、フックが動いていなかった（`stop_hook` を通らない）場合も `sync_hook_toggle_buttons()` を呼んでボタンを無効にする（動いていた場合は `stop_hook` の中の同期で足りる）。
- `resume_hook_after_dialog`: 数が 0 になったとき、`was_on` が偽の経路でも `sync_hook_toggle_buttons()` を呼んでボタンを有効に戻す（`_shutting_down` でも呼んでよい。`refresh_triggers` の条件は今のまま）。`was_on` が真の経路は `start_hook` の中の同期で足りる（開始に失敗しても `start_hook` が同期する）。

### 設計メモ / 制約

- `resume_hook_after_dialog` は数を 0 にしてから `start_hook` を呼ぶので、新しい拒否に当たらない。順序を変えない。
- 他の `start_hook` の呼び出し元（`trigger_row_edit.py`・`keymap_list_edit.py`・`trigger_panel_controller.py:560`・`trigger_list_edit.py:102`）は `if hook_active` で守られており変えない。
- `toggle_hook`・ボタンの生成（`views/*/hook_frame.py`）・`sync_trigger_toggle_buttons` は変えない。
- 終了の流れ（`hold_for_quit` / `release_for_quit`）の `_hold_start_for_quit` の拒否は残す。

### テスト

- `tests_ui/test_hook_controller_teardown.py`（既存の `HookControllerTeardownTest` の土台を使う。ボタンは `register_hook_buttons(Mock(), Mock())` で登録し、`configure` の `state` を確かめる）に次を足す:
  1. フックが止まっている状態で `suspend_hook_for_dialog()` → ボタンが `state="disabled"`、`start_hook()` を呼んでも `hook_coordinator.start` が呼ばれず `hook_active` が偽
  2. フックが止まっている状態で一時停止 → `resume_hook_after_dialog()` で数 0 → ボタンが `state="normal"`（`was_on` 偽の経路）
  3. ネスト: 2 つ一時停止 → 1 つ解除ではボタンが無効のまま・`start_hook()` は断る → 最後の解除で有効
  4. フックが動いている状態で一時停止 → 解除で再開（`hook_coordinator.start` が 1 回）しボタンが `state="normal"`（`validate_hook_configuration` は `return_value=True` で差し替えてよい）
- `tests_ui/test_app_ui_flows.py`（実 App）に 1 本: `stop_key_capture.start()` の間は `full_view.hook_frame.hook_toggle_btn` と `compact_view.hook_frame.hook_toggle_btn` がどちらも無効（`instate(["disabled"])`）、`stop_key_capture.stop(cancel=True)` の後は有効に戻る。

期待値を変える既存のテスト: なし（確認済み。`test_hook_controller_teardown.py` の終了の流れのテストは `suspend_hook_for_dialog` を差し替えるため数が増えず影響しない）。

## 読むファイル

1. `keyseq/presentation/controllers/hook_controller.py`（全体・編集対象。主に 40-56・66-145・156-231 行）
2. `instructions/common/spec_detail/key_input.md:22-41`（§7.2）
3. `tests_ui/test_hook_controller_teardown.py:1-60`・`120-160`（土台と既存の一時停止のテスト）
4. `tests_ui/test_app_ui_flows.py:1-60`・`368-380`（実 App の土台と一時停止のテスト）
5. `tests_ui/test_header_button_widths.py:132-146`（`stop_key_capture.start()` / `stop(cancel=True)` の使い方の手本）

## 含まない

- 正本の改訂（task_01 で済み）
- 締め・decisions_archive・current.md の完了記載（task_03）
- 「取得の後に開始する」予約・一時停止の仕組みの変更・文言の追加

## 確認

- verifier で `.venv` の python により次を実行し pass:
  - `tests_ui/test_hook_controller_teardown.py`・`tests_ui/test_app_ui_flows.py`・`tests_ui/test_header_button_widths.py`・`tests_ui/test_compact_header_view.py`（tests_ui は 1 本ずつ順に）
  - `tests/test_hook_coordinator.py`
  - `python -m compileall -q keyseq` / ruff（設定があれば）
- 全体テスト（tests / tests_ui）は task_03 の前にまとめて verifier で流す

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 で残件として記録する（取得中に開始ボタンが灰色になり押せないこと・取得後に戻ること）。
