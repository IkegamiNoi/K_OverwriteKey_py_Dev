# task_02_command_keys

## 目的

編集の窓・操作パネルの Command 付きのキー（暫定 77 §3.1）と、記録用のフックが Command 付きのキーを通すこと（§3.2）を実装する。
**presentation と macOS のイベントタップだけ。domain / application・`contracts.py`・`os_backend/windows/`・JSON スキーマは変えない。Windows の挙動は不変。**

## 対象範囲

### `keyseq/presentation/screen_grid/grid_editor_command_keys.py`（新規）

- `GridEditorCommandKeys` クラス: 編集の窓 1 つにつき 1 つ。`__init__(editor, panel, *, repeat_delay_ms, clock=time.monotonic)`。生成時に次を bind する（どれも `"break"` を返す）。
  - `editor` と `panel` の両方に `<Command-KeyPress>` と `<Command-Escape>`
- Command 付きの KeyPress の処理: keycode と時刻を覚える（修飾キー単独〔keysym が `Meta_L` 等〕では覚えない）。keysym を小文字にして `q` で、`event.state` に Shift（0x1）・Control（0x4）・Option（0x10）が無ければ、`editor.tk.call("::tk::mac::Quit")` を呼ぶ。Caps Lock（0x2）は無視する。
- `is_leftover_repeat(event) -> bool`: §3.1「押したまま Command を先に離したとき」の規則。時間は `repeat_delay_ms() + 200`。keycode が無いイベントは偽。

### `keyseq/presentation/dialogs/grid_editor_window.py`

- `is_aqua(self)` のときだけ `GridEditorCommandKeys` を作る（`self.panel` を作った後）。`repeat_delay_ms` は `keyboard_repeat_timing()[0]`（`app.py` と同じ関数）。
- `on_key` の先頭で、上の部品があり `is_leftover_repeat(event)` が真なら `"break"` を返す。ほかの処理は変えない。

### `keyseq/infrastructure/os_backend/macos/event_tap.py`

- `KeyEvent` に `command: bool = False` を足し、`_dispatch` でイベント自身のフラグ（既に読んでいる `flags`）の `COMMON_FLAGS["command"]` から決める（`rewrite_flags` で書き換える前の値）。

### `keyseq/presentation/key_capture_ime.py`

- `begin_key_capture` / `KeyCaptureImeTracker.begin` に `accepts_command: bool = False`（キーワードのみ）を足す。値は `_CaptureBinding` に持ち、記録中の再度の `begin` でも更新する。
- 最後に記録を始めた入口の値を、`begin` / `end` のたびに真偽値 1 つへ書く（入口が無ければ偽）。フックのスレッドはこの値だけを読む（`_owners` を見ない）。モジュールの口 = `capture_accepts_command() -> bool`。

### `keyseq/presentation/dialogs/action_dialog.py`

- ホットキーの記録の `begin_key_capture` だけ `accepts_command=True` を渡す。ほかの入口は変えない。

### `keyseq/presentation/key_capture_hook.py`・`keyseq/presentation/app.py`

- `KeyCaptureHook` に `accepts_command: Callable[[], bool] = lambda: True` を足し、`app.py` で `capture_accepts_command` を渡す。
- 抑止した押下の後、離しがまだ届いていない走査コードの集合を、`_pressed` とは別に持つ（down を抑止したら足す〔余韻の分岐を含む。`_queue_delivery` が失敗して通したときは足さない〕・離しで消す・フックの解除と `shutdown` で空にする）。
- `_handle_event`: 対象のキーの判定と `_owners == 0` の分岐の後、`_pressed` を更新する前に、**down で `getattr(event, "command", False)` が真・`accepts_command()` が偽・上の集合に無い**なら、走査コードを `_passing_through` に足して `True` を返す（`_pressed` は触らない・渡さない）。離しは既存の `_passing_through` の処理で通る。
- `_pressed`・余韻・世代の今の規則は変えない。

### テスト

- `tests/test_key_capture_hook.py`: Command 付きは通し離しも通す / 通した後の Command なしのリピートも離しまで通し、渡さない / 受け取る入口なら今どおり抑止して渡す / q を記録して離した直後（時間内）の Command 付きも通す / 抑止したまま押し続けている途中の Command 付きは離しまで抑止（時間を過ぎた後のリピートでも）/ `command` を持たないイベントは今どおり
- `tests/test_key_capture_ime.py`: `accepts_command` の既定・最後に始めた入口に従う・再度の `begin` で更新・`end` で前の入口の値へ戻る・入口なしで偽
- `tests/test_macos_keyboard_backend.py`: `KeyEvent.command` がフラグどおり
- `tests/test_grid_editor_command_keys.py`（新規・偽の窓で、Tk を起動しない）: bind の対象 / Cmd+Q で Quit を 1 回 / Caps Lock 付きの `Q` も Quit / Shift・Control・Option 付きは Quit しない / q 以外は何もせず `"break"` / 残ったリピートの判定（時間内・捨てるたびに延びる・時間の後・別のキーで忘れる・Command 単独では忘れない）
- `tests_ui/test_grid_editor_window.py`: 残ったリピートは記録しない / Aqua でないときは部品を作らない。**本物の `::tk::mac::Quit` を呼ばない**（プロセスが終わる）
- ホットキーだけが `accepts_command=True` を渡すことの検査（既存の入口のテストに合う形で）

既存のテストの期待値は変えない（変える必要が出たら止めて報告する）。

### 設計メモ / 制約

- フックの処理は別スレッドで動く。Tk に触らない。既存の `_lock` の中で集合を扱う。
- 汎用の仕組みにしない（ほかの入口の Tk 側は変えない・暫定 77 §2 の Q1）。

## 読むファイル

- 暫定 77（`instructions/history/77_mac_command_key_in_capture.md`）§3・§5
- 上の対象ファイル（`app.py` は 60-85・322-345 行、`action_dialog.py` は 440-515 行、`grid_editor_panel.py` は 125-140 行だけ）
- `keyseq/presentation/tk_platform.py`・`keyseq/infrastructure/input_gateway.py:1-17`・`keyseq/infrastructure/os_backend/macos/key_table.py` の `COMMON_FLAGS`
- `.claude/rules/implementation.md`・`.claude/rules/python_rules.md`

## 含まない

- ホットキーの記録中の Cmd+Q の直し（実測の結果を見てユーザーが決める）・ほかの単キーの入口の Tk 側
- 正本・`codebase_map.md` の更新（task_04）・実機目視（task_03）

## 確認

- `-m compileall -q keyseq tests tests_ui`・`tests/` 全体が pass・`tests_ui.test_grid_editor_window`・`tests_ui.test_capture_hook_entries`・`tests_ui.test_capture_ime_entries`・`tests_ui.test_mac_quit_entry` が pass・smoke が pass（実行は verifier）

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_03。
