# task_02_mac_quit_command

## 目的

macOS の Cmd+Q・Dock の「終了」・ログアウトの終了の要求（Tk の `::tk::mac::Quit`）を、メニューの「終了」と同じ口へ通す（暫定 75 §3.1・§3.2）。
あわせて、OS のファイル選択の間はメニューの待ち行列が次のコマンドを始めないようにする（§3.4 の待ち行列）。task_01 のファイル選択の数を使う。
**presentation 限定・domain / application / infrastructure は不変・JSON スキーマ不変。Windows の挙動は不変**（登録しない・待ち行列は aqua のときだけ動く）。

## 対象範囲（presentation 限定・新規 1 ファイル + 既存 2 ファイル）

### `keyseq/presentation/controllers/mac_quit_entry.py`（新規）

- `install_mac_quit_entry(app) -> None`: `is_aqua(app)`（`keyseq/presentation/tk_platform.py`）が偽なら何もしない。真なら
  `entry = app.menu_commands.defer_quit(app.quit_flow.request_quit)` を 1 回だけ作り、`make_mac_quit_handler(app, entry)` が返す関数を
  **`app.tk.createcommand("::tk::mac::Quit", handler)`**（Tcl のインタプリタへ直接登録。`app.register` 等の tkinter の部品の管理下には置かない＝`destroy` で消さない）で登録する。
- `make_mac_quit_handler(app, entry) -> Callable[..., None]`: 返す関数は引数を受け流し（`*_args`）、次の順に判定する（暫定 75 §3.1）。
  1. `not modal.window_alive(app)` なら何もせず戻る（終了の確定後。待ち行列にも Tk にも触れない）。
  2. `app.quit_flow.in_progress`・`app._closing`・`modal.message_box_open()`・`modal.file_dialog_open()` のどれかが真なら捨てる（何もせず戻る）。
  3. それ以外は `entry()` を呼ぶ。
  - 全体を `try/except Exception` で包み、例外は `logging.getLogger(__name__).exception(...)` に記録して外へ出さない。
- 判定以外の振る舞い（再試行・遅延・独自の確認）は持たない。

### `keyseq/presentation/app.py`

- `self.protocol("WM_DELETE_WINDOW", self.quit_flow.request_quit)`（405 付近）の直後に `install_mac_quit_entry(self)` を 1 行足し、import を足す。ほかは変えない。

### `keyseq/presentation/views/menu_command_queue.py`

- `_run_one` の `if modal.is_modal_active():` を、`modal.is_modal_active() or modal.file_dialog_open()` に変える（同じく `self._schedule(100)` で後に見直す）。
  `is_modal_active()` の意味は変えない。`defer` / `defer_quit` の enqueue 側は変えない。

### 新規テスト `tests_ui/test_mac_quit_entry.py`

`tk.Tk()` は**クラスで 1 つ共有する**（`setUpClass` / `tearDownClass`。テストごとに作り直すと Mac で Python が SIGTRAP で落ちる・`pitfalls/tk_gui.md`）。各テストの後に `::tk::mac::Quit` の登録と待ち行列の予約を片付ける。app のスタブと aqua の偽装は `tests_ui/test_quit_flow.py` に倣う（Tk の作り方は倣わない）。各テストの前後で `modal.state._file_dialogs`・`_message_boxes` を 0 に戻す。

- 登録: aqua を偽装して `install_mac_quit_entry` を呼ぶと `root.tk.call("::tk::mac::Quit")` が handler に届く。aqua でないときは登録しない（`createcommand` が呼ばれない）。
  aqua の偽装は `mac_quit_entry` 側と `menu_command_queue` 側の両方の `is_aqua` に当てる（`defer_quit` は作るときに判定する）。
- 同じ口: 実物の `MenuCommandQueue` を使い、モーダルでないときは `::tk::mac::Quit` で待ち行列に `_is_quit_command` 付きで 1 つ並ぶ。モーダルの間（`modal.is_modal_active` を偽装）は `request_quit` がその場で呼ばれる。
- 捨てる（§3.1 の 1・2）: `window_alive` が偽・`quit_flow.in_progress` が真・`_closing` が真・メッセージボックスの数がある・ファイル選択の数がある、のそれぞれで、待ち行列が変わらず `request_quit` も呼ばれない。
- 処理中の遅着: 待ち行列のコマンドの実行中に `_closing=True` で `::tk::mac::Quit` を呼び、そのコマンドの中で `_closing=False` に戻して抜ける（キャンセルの再現）。その後 root を回しても `request_quit` が呼ばれない。
- 入れ子のファイル選択: `file_dialog` の入口を入れ子で呼び、内側が例外で抜けた後（数 = 1）の `::tk::mac::Quit` は捨て、外側が戻った後（数 = 0）は並ぶ（`tkinter.filedialog` を偽装）。
- 例外: `entry` が例外を出しても handler から例外が出ない。
- 待ち行列（§3.4）: aqua で「終了」の印つきのコマンドを並べ、ファイル選択の数を 1 にした間は root を回しても取り出されず、0 に戻すと取り出される。モーダルでもファイル選択でもないときは今のとおり取り出される。

### 設計メモ / 制約

- 入口で判定する理由: `defer_quit` はモーダルでないとき無条件に並べ、取り出すときに `request_quit` が判定する。`on_close` の中の OS の「名前を付けて保存」の間に届いた要求が並ぶと、キャンセルで `_closing` が戻った後に確認がもう一度出る（暫定 75 §3.1）。
- `app.tk.createcommand` を使う理由: tkinter の部品の管理下に登録すると `destroy` で消え、残った Quit のイベントが Tk の既定の終了（即時の exit）に戻る。
- 初期化の前（登録より前）の Cmd+Q は従来どおりで範囲外（§3.1）。`restart` の後は新しいプロセスの初期化で登録される（追加の処理は要らない）。

## 読むファイル

- `instructions/history/75_mac_quit_entry.md` §3.1・§3.2・§3.4（待ち行列の段落）・§4（設計の正）
- `keyseq/presentation/views/menu_command_queue.py`（全体・90 行ほど）
- `keyseq/presentation/controllers/quit_flow_controller.py:20-60`（`in_progress`・`request_quit`）
- `keyseq/presentation/app.py:400-410`（登録の場所）
- `keyseq/presentation/modal/modal.py:52-58`（`window_alive`）・`183-217`（`is_modal_active`・メッセージボックスとファイル選択の数）
- `keyseq/presentation/file_dialog.py`（入れ子のテストで使う）
- `tests_ui/test_quit_flow.py:1-80`（root と app のスタブの作り）・`430-450`（aqua の偽装の例）

## 含まない

- Mac の実機目視・`::tk::mac::Quit` が呼ばれる時点の実測（task_03）
- 正本 `features.md` §4.6・§4.8・`codebase_map.md` の更新（task_04）
- ログアウトの取り消しを OS へ返すこと・要求元の見分け・Apple メニューの他の項目・Windows のシャットダウン（暫定 75 §7）
- `quit_flow_controller.py`・`defer_quit` の enqueue 側・`is_modal_active` の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` が clean
- 新規 `tests_ui.test_mac_quit_entry` が pass
- 既存 `tests_ui.test_quit_flow`・`tests_ui.test_keymap_set_save_abort`・`tests.test_menu_bar_deferral`・`tests.test_file_dialog_entry` が pass（期待値は変えない）
- `tests/` 全体が pass（基準線 `instructions/common/rules_detail/pitfalls/test_baseline.md`）
- tests_ui は Mac ではモジュール指定で流す（`instructions/phase/75_mac_support/mac_test_baseline.md`。`test_config_io_characterization_keymap_set_startup` は既知の止まり）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて行う（本タスクでは行わない）。
