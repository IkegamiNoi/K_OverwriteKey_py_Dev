# task_02_async_input_source_switch

## 目的

macOS の記録中の入力ソースの切替を、Python のコールバックの中から直接呼ばず、メインの実行待ちへ渡す形に変えて、アプリごと落ちる経路を無くす（暫定 76 §3.1〜§3.4・§4）。
**infrastructure（os_backend）と `main.py` 限定。presentation（`key_capture_ime.py` を含む）・domain・application は変えない。Windows の挙動は不変。**

## 対象範囲（既存 5 ファイル + テスト 3 ファイル）

### `keyseq/infrastructure/os_backend/macos/input_source.py`

- `_bind_functions` に足す: `CFRetain`（引数 `c_void_p`・戻り値 `c_void_p`）と、libSystem の `dispatch_group_create` / `dispatch_group_async_f(group, queue, context, work)` / `dispatch_group_wait(group, timeout)`。
  メインキューは `_dispatch_main_q` の**番地**（`ctypes.addressof(ctypes.c_char.in_dll(lib, "_dispatch_main_q"))`）。group は 1 つ作って持ち続ける（放さない）。
- `retain(source) -> source`。
- `select_later(source) -> None`: `CFRetain(source)` の後、同じ group でメインキューへ `TISSelectInputSource`、続けて `CFRelease` を渡す。**関数のネイティブの番地（`ctypes.cast(func, c_void_p)`）を渡し、Python の関数（`CFUNCTYPE`）を作らない。**
- `has_pending() -> bool`: `dispatch_group_wait(group, 0) != 0`。
- 今の `select`（同期）は残す。使うのは終了時の口だけ（docstring に「Python のコールバックの中から呼ばない」理由を 1〜2 行）。

### `keyseq/infrastructure/os_backend/macos/ime_backend.py`

状態は 2 つ。どちらも自分の参照で持つ。
- `_capture`: 終わっていない記録の（元の入力ソース・元の状態〔真 = 英字でない〕・切替先）。
- `_requested`: 最後に要求した（入力ソース・その状態）。

動き:
- `get_own_open_status`: `_requested` があり `has_pending()` なら、その状態を返す。待ちが無ければ `_requested` を放して消し、今までどおり今の入力ソースを読む。
  このとき `_capture` があり、今の入力ソースが切替先と違えば（利用者が変えた・切替に失敗した）、`_capture` を放して消す（後の終了時の口が、古い控えで戻さないため）。
- `set_own_open_status(window, False)`: 元 = 待ちの間は `_requested` の入力ソースと状態（`retain` する）、待ちが無ければ今の入力ソースと、その状態。切替先 = `ascii_source()`。どちらかを取れなければ取れた分を放して偽。
  古い `_capture` を放し、`select_later(切替先)`、`_requested` と `_capture` を更新して真。**切替の後の読み直しはしない。**
- `set_own_open_status(window, True)`: `_capture` が無ければ偽。待ちが無く、今の入力ソースが切替先と違えば `_capture` を放して偽。それ以外は `select_later(元)`、`_requested` を更新、`_capture` を放して真。
- `finish_own_open_switch()`（新しい口）: 戻す先を決めて**同期の `select`** を呼ぶ。`_capture` があり、待ちの間か今の入力ソースが切替先と同じなら元。`_capture` が無く待ちがあれば `_requested` の入力ソース。どちらでもなければ何もしない。終わったら両方を放して消す（2 回呼んでも害が無い）。
- 途中で例外が出ても外へ出さず、今までどおりログに残して None / 偽を返す。例外の経路でも参照を二重に放さない。

### `keyseq/infrastructure/os_backend/contracts.py`・`windows/backend.py`

- `ImeBackend` に `def finish_own_open_switch(self) -> None: ...` を足す。`WindowsImeBackend` は何もしない。

### `main.py`

- `app.mainloop()` の次の行で `get_backend().ime.finish_own_open_switch()`（`restart_requested` の判定より前）。`try / finally` にしない（例外で抜けたときは呼ばない。窓が残っていると落ちうるため）。コメント 1 行。

### テスト

- `tests/test_macos_ime_backend.py`: `FakeInputSourceAPI` を「`select_later` は溜め、`run_pending()` で順に実行する」形に広げ、`retain` / `release` の数を入力ソースごとに数える。
  - 開始 → 実行 → 終了 → 実行で元へ戻る / 開始の直後（実行の前）に終了: 要求の順が [切替先, 元]・最後は元 / 終了の直後（実行の前）に開始: 次の終了で戻る先が**最初の元** / 開始・終了を 3 回続けても最後は元。
  - 待ちの間の `get_own_open_status` = 最後に要求した状態。待ちが無くなれば今の入力ソース。
  - 記録中に利用者が変えたら戻さない。切替に失敗していたら（`run_pending` で変わらない）戻さない。利用者が変えた後に `get_own_open_status` を読めば控えが消え、その後に今の入力ソースが切替先と同じになっても `finish_own_open_switch` は何もしない。
  - `finish_own_open_switch`: 記録中 = 元を同期で選ぶ / 終了の後の待ち = 最後の要求 / 何も無い = 何もしない / 2 回目は何もしない。
  - 同期の `select` が呼ばれるのは `finish_own_open_switch` だけ。全部済んだ後、入力ソースごとの保持と解放の数が合う（Copy で得た分を含む）。
  - 期待値を変える既存テスト: `test_switch_verifies_readback_id_and_restores`（42-49。読み直しが無いので、名前と `selected` / `released` の期待を今の仕様へ）・`test_switch_fails_without_record_when_id_unchanged_or_select_fails`（開始は真・終了で戻さない）・`test_restore_only_if_current_id_is_capture_target`（実行を挟む）。
  - `input_source.py` の `select_later`: 偽の libdispatch / CF で、保持 → `TISSelectInputSource` → `CFRelease` の順に同じ group・メインキューへ渡すこと。
- `tests/test_main_restart.py`: 口が `mainloop` の後・`relaunch` の前に 1 回呼ばれる。`mainloop` が例外を出したら呼ばれず、例外がそのまま出る。
- `tests/test_os_backend_contracts.py`: Windows の口は何もしない（既存の IME の検査の形に合わせる）。

## 読むファイル

- `instructions/history/76_mac_input_source_switch.md` §3.1〜§3.4・§4（設計の正）
- 対象の 5 ファイル（`windows/backend.py` は `WindowsImeBackend` だけ）
- `keyseq/presentation/key_capture_ime.py:27-100`（呼び方。変えない）
- `tests/test_macos_ime_backend.py`・`tests/test_main_restart.py`・`tests/test_os_backend_contracts.py:95-155`・`280-295`

## 含まない

- `key_capture_ime.py`・tests_ui の変更・入力ソースの切替以外の macOS の呼び出し
- 実物の入力ソースを切り替える確認・実機目視（task_03）・正本と `codebase_map.md`（task_04）

## 確認

- `-m compileall -q keyseq main.py tests tests_ui`・`tests/` 全体が pass
- tests_ui: `test_capture_ime_entries`・`test_capture_hook_entries`・`test_grid_editor_window`・`test_app_ui_flows` と `-m tests.smoke_app` が pass
- `grep -rn "\.select(" keyseq/infrastructure/os_backend/macos` の当たりが `finish_own_open_switch` の 1 か所だけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。実物での確認は task_03。
