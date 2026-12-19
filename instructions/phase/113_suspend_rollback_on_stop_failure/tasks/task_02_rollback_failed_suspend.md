# task_02_rollback_failed_suspend

## 目的

正本 `key_input.md` §7.2「停止要求を始めるときの停止処理（`stop_hook`）が例外なら、その要求は無かったことにする」（33-35 行）と終了の流れの項（44 行）を実装する。
**presentation 限定（下の 3 ファイル）。domain / application・保存の形・文言は変えない。**

## 対象範囲（本体 3 ファイル + テスト 3 ファイル）

### `keyseq/presentation/controllers/hook_controller.py`

- `suspend_hook_for_dialog`: 数を 0 → 1 にしてフックが動いていたときの `self.stop_hook(reset_custom_input_mode=False)` を `try` で包み、例外なら次を行ってから `raise` で上へ送る:
  - `self.hook_suspend_count` を 1 減らす（この呼び出しが増やした分）
  - `self.hook_was_active_before_dialog` を呼ぶ前の値へ戻す（呼ぶ前の値を変数に控えておく）
  - `self.sync_hook_toggle_buttons()`（同期自体の例外で元の例外を隠さないよう、同期は `try`/`except Exception: pass` で包んでよい）
  - `window` の `<Destroy>` での解除は登録しない（`raise` で関数を抜けるので登録の処理に届かない形でよい）
- `hold_for_quit`: 今の `try: self.suspend_hook_for_dialog() / finally: self._hold_start_for_quit = True` を、`self.suspend_hook_for_dialog()` が成功したときだけ `self._hold_start_for_quit = True` にする形へ（失敗したら印を立てず、例外は上へ送る）。docstring の趣旨は変えない。
- `release_for_quit`・`resume_hook_after_dialog`・`start_hook` は変えない。

### `keyseq/presentation/controllers/key_capture.py`（`start`・69-92 行付近）

- `self._app.hook.suspend_hook_for_dialog()` が例外なら、その前に行った次を戻してから `raise`: `end_key_capture(self)`・`self.capturing = False`・取得ボタンの文字を `capture_idle_text()` へ・クリアボタンを `state="normal"` へ（ボタンが `None` なら触らない）。一時停止より後の処理（クリップボードの遮断・フォーカス・`<KeyPress>` の bind）は例外時には走らない。
- `stop` は変えない（失敗時は `capturing` が偽なので `stop` は何もしない）。

### `keyseq/presentation/keyboard_window.py`（`_begin_edit`・600-609 行付近）

- `if not self._editing_source_key:` の中の `self.master.hook.suspend_hook_for_dialog()` が例外なら、`end_key_capture(self)` を呼んでから `raise`（`_editing_source_key` は設定前なので触らない）。編集中に別のキーへ移るとき（一時停止を呼ばない経路）は変えない。

### 設計メモ / 制約

- 2 つ目以降の一時停止（数が 1 → 2 など）は `stop_hook` を呼ばないので巻き戻しの対象外（今のまま）。
- フックが止まっていた状態の一時停止（`stop_hook` を呼ばない経路）も今のまま。
- ほかの 21 か所の呼び出し元（ダイアログ・try/finally・ヘルプの絞り込み欄）は変えない。
- 例外を握りつぶさない。

### テスト

- `tests_ui/test_hook_controller_teardown.py`:
  - **期待値の変更**: `test_quit_hold_releases_suspension_after_stop_exception`（188-200 行）。失敗後は `get_hook_pause_count() == 0`・`_hold_start_for_quit` が偽、`release_for_quit()` は `start_hook` を呼ばず数も 0 のまま、に変える（テスト名も趣旨に合わせて変えてよい。例 `test_quit_hold_failure_holds_nothing`）。
  - 追加 1: フックが動いている状態で `stop_hook` を `side_effect=RuntimeError` に差し替え、`suspend_hook_for_dialog(window)`（`self.make_window()` の窓）が `RuntimeError` を上げる → 数 0・`hook_was_active_before_dialog` が偽・登録したボタンの最後の `state` が `"normal"` → その窓を破棄して `self.app.update()` しても数は 0 のまま（解除が予約されない。`self.app.after` を `patch.object(..., wraps=...)` で見て `resume_hook_after_dialog` が予約されないことでもよい）。
  - 追加 2: 1 つ目の一時停止を持った状態（フックは止まっている）で 2 つ目を呼んでも `stop_hook` は呼ばれず数 2（巻き戻しが 2 つ目以降に及ばない）。
- `tests_ui/test_app_ui_flows.py`（実 App）: `self.app.hook.suspend_hook_for_dialog` を `side_effect=RuntimeError` に差し替えて `self.app.stop_key_capture.start()` が `RuntimeError` を上げる → `stop_key_capture.capturing` が偽・`full_view.hook_frame.stop_key_capture_btn` の文字が `capture_idle_text()`・`stop_key_clear_btn` が無効でない・`key_capture_ime` の記録の追跡が `stop_key_capture` を記録中にしていない（`tests_ui/test_capture_hook_entries.py` の `self.tracker.is_capturing(...)` と同じ見方）。
- `tests_ui/test_capture_hook_entries.py`: `KeyboardWindow` で `self.app.hook.suspend_hook_for_dialog` を `side_effect=RuntimeError` に差し替えて `window._begin_edit("a")` が `RuntimeError` を上げる → `window._editing_source_key` が `None`・`self.tracker.is_capturing(window)` が偽（258-280 行の既存テストを手本に。窓は最後に破棄）。

期待値を変える既存のテスト: `tests_ui/test_hook_controller_teardown.py:188-200` の 1 本だけ（`tests_ui/test_pane_window_width_persistence.py:238`・`tests_ui/test_key_hold_presentation.py:207` の `stop_hook` の例外は終了処理の直呼びで一時停止を通らないので変えない）。

## 読むファイル

1. `keyseq/presentation/controllers/hook_controller.py:66-121`（編集対象）
2. `keyseq/presentation/controllers/key_capture.py`（全体・編集対象。主に 60-110 行）
3. `keyseq/presentation/keyboard_window.py:598-625`（編集対象）
4. `instructions/common/spec_detail/key_input.md:22-44`（§7.2）
5. `tests_ui/test_hook_controller_teardown.py:1-60`・`140-200`
6. `tests_ui/test_capture_hook_entries.py:1-68`・`258-282`
7. `tests_ui/test_app_ui_flows.py:1-60` と phase 112 で足した `test_capture_disables_both_hook_start_buttons_until_stopped`

## 含まない

- 正本の改訂（task_01 で済み）
- 締め（task_03）
- `stop_hook` の途中の例外で `hook_active` が真のまま残る経路・解除側の例外（phase 112 で済み）・ほかの 21 か所

## 確認

- verifier で `.venv` の python により順に実行し pass: `tests_ui.test_hook_controller_teardown`・`tests_ui.test_app_ui_flows`・`tests_ui.test_capture_hook_entries`・`tests_ui.test_header_button_widths`・`tests_ui.test_key_hold_presentation`・`tests_ui.test_pane_window_width_persistence`・`tests.test_hook_coordinator`・`compileall -q keyseq`
- 全体テストは task_03 でまとめて

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- `codex-delegating-implementer` のサブエージェント使用の有無を decisions に 1 行残す（`agent_selection.md` の試行）。
- 実機目視なし（例外の注入でしか起きない経路のため）。
