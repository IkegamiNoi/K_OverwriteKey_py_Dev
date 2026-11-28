# task_03_quit_flow

## 目的

App の終了の要求（✕・メニューの「終了」）を、モーダルの間は「ダイアログを内側から全部閉じる → 最小化の間なら復元 → 未保存の確認・終了」の流れで進める（暫定 65 §3.2）。macOS のメニューの「終了」はダイアログを閉じるまで待たせない。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変**。閉じる操作の包み（task_01）・「選ばずに閉じる」印の口と中止の結果（task_02）は済んでいるものを使う。

## 対象範囲（presentation 限定）

### 新規 `keyseq/presentation/controllers/quit_flow_controller.py`

App が持つ 1 つのコントローラ（例 `QuitFlowController(app)`・`App.__init__` で作り `self.quit_flow` に置く）。終了の進行状態を持ち、次の公開メソッドを持つ。

- `request_quit()`（App の ✕ と、メニューの「終了」から呼ばれる入口）:
  1. **受け付け**: 次のどれかなら何もしない — 流れの途中である / `app._closing` が真（`on_close` の処理中・`restart()` の確認や保存の最中を含む）/ メッセージボックスを開いている（`modal` の件数が正）。
  2. **モーダルでない**（`modal.is_modal_active()` が偽）なら、`app.on_close()` をそのまま呼ぶ（今と同じ）。
  3. **モーダルの間**は流れを始める: `after(0, …)` で次の「準備」を予約して戻る（✕・メニューの処理の中では進めない）。
- 流れの段（各段は `after` で予約する）:
  1. **準備**: 流れの途中の印を立てる / `app.menu_commands.hold()`（下記）/ 並んでいる「終了」を `app.menu_commands.discard_quit()` で取り除く / `app.hook.hold_for_quit()`（下記）。
  2. **閉じる**: 暫定 65 §3.2 の 2 のとおり。
     - いちばん内側のダイアログ（`modal.innermost_modal()`）が無ければ 3 へ。
     - メッセージボックスを開いている間は進めず、100ms 後に同じ段を予約し直す（答えを処理し終えた後の予約で改めて判定する）。
     - 対象に `modal.mark_closed_unchosen(対象)` を付ける → **次の観測の予約（`after`）を先に入れてから** → `modal.close_with_original(対象)`（下記）を **1 回だけ** 呼ぶ。呼び出しの最中である印を持ち、戻ったら外す。
     - 観測: 呼び出しの最中なら、対象の上に新しいダイアログが開いていれば（いちばん内側が対象と違えば）それに印を付けて元の閉じ方を 1 回呼ぶ。観測は予約し直す。呼び出しから戻った後は、対象が消えていれば（`modal.window_alive` が偽）次の対象へ、残っていれば**流れを中止**する（元の閉じ方を呼び直さない）。
  3. **復元**: 台帳が空になったら、App が最小化の間（`app.state() == "iconic"`）なら `app.deiconify()`。完了は待たない。
  4. **確認**: 流れの途中の印を下ろし、`app.on_close()` を呼ぶ。戻った後、App が生きていて `app._closing` が偽（キャンセル・保存の失敗）なら**流れを中止**する。App が破棄されていれば何もしない（`begin_shutdown` 済み・`cancel_all` 済み）。
- **中止**（2 で閉じるのを拒まれた・4 でキャンセル・各段の例外）: 印を下ろす → `app.hook.release_for_quit()` → `app.menu_commands.resume()` → `modal.present_innermost()`。例外は `logging` に残してから中止し、握りつぶさない（再送出はしない。`after` の中なので）。2 で閉じたダイアログは戻さない。
- 段の予約は App の `after` を使い、流れの途中で App が破棄されたら（`window_alive` が偽）以降の段は何もしない。

### `keyseq/presentation/modal.py`

- 公開にする / 足す: `innermost_modal()`（task_01 の `_innermost_modal` を公開名に。内部の呼び出しも揃える）・`present_innermost()`（同じく `_present_innermost`）・`message_box_open() -> bool`（`_message_boxes > 0`）。
- `close_with_original(window)`: task_01 で覚えた元の閉じ方（`_original_close_commands`）を、§3.1 の判定を通さずに呼ぶ（文字列なら `tk.call`・呼べるものなら呼ぶ・無ければ `destroy`）。`TclError` は吸収する。task_01 の包みのハンドラは、判定が真のときにこれを呼ぶ形にまとめてよい（重複させない）。

### `keyseq/presentation/controllers/hook_controller.py`

- `hold_for_quit()`: `suspend_hook_for_dialog()`（窓なし）で一時停止を 1 つ持ち、開始を断る印を立てる。
- `release_for_quit()`: 印を下ろしてから `resume_hook_after_dialog()` を 1 回呼ぶ（印が無ければ何もしない）。
- `start_hook()`: 印が立っている間は、`_shutting_down` と同じ位置で何もせずに戻る（ボタンからの開始を含む）。

### `keyseq/presentation/views/menu_command_queue.py`

- `defer_quit(command)`: メニューの「終了」用。Aqua でなければ `command` をそのまま返す。Aqua なら、押された時点で `modal.is_modal_active()` が真なら `after(0, command)` で予約し（待ち行列を通さない）、偽なら「終了」の印つきで待ち行列へ入れる。
- `hold()` / `resume()`: `hold` の間は取り出しを止める（実行中のコマンドはそのまま。新しく入るコマンドは並べる）。`resume` で止めていた順に再開する（`_schedule(0)`）。
- `discard_quit()`: 並んでいる「終了」の印つきのコマンドだけを取り除く。
- 既存の `cancel_all` は今のまま（`on_close` の終了の確定で呼ばれる）。

### `keyseq/presentation/views/menu_bar.py`

- `:24` の「終了」を `command=app.menu_commands.defer_quit(app.quit_flow.request_quit)` に替える。他の項目は変えない。

### `keyseq/presentation/app.py`

- `__init__` で `self.quit_flow = QuitFlowController(self)` を作る（`menu_commands` の後・メニューを作る前）。
- `:391` の `self.protocol("WM_DELETE_WINDOW", self.on_close)` を `self.quit_flow.request_quit` に替える。
- `on_close`・`restart` は変えない。

### テスト

- **新規** `tests_ui/test_quit_flow.py`（実 Tk・`App` を作らず、`after` / `on_close` / `menu_commands` / `hook` を持つ軽い偽物の App で）:
  - モーダルでない間: `request_quit` で `on_close` がすぐ 1 回。
  - 入れ子 2 段で `request_quit` → 段を進める（`update` / `after` を回す）と内 → 外の順に元の閉じ方が 1 回ずつ呼ばれ、台帳が空になってから `on_close` が 1 回。閉じた窓に印が付いていた。
  - 未保存の確認でキャンセル（`on_close` が `_closing` を偽のまま戻る）→ 中止: `release_for_quit`・`resume` が 1 回ずつ。閉じた窓は戻らない。
  - 元の閉じ方が閉じるのを拒む窓（何もしないハンドラ）→ 中止し、同じハンドラを 2 回呼ばない。
  - 元の閉じ方が子のダイアログを開いて `wait_window` で待つ窓 → 子が先に閉じられ、その後に元の窓が消えて流れが進む。子を閉じた後も元の窓が残る作りなら中止。
  - メッセージボックスを開いている間（`enter_message_box`）: 受け付けない / 流れの途中なら進まず、`leave_message_box` の後に進む。
  - 流れの途中・`app._closing` が真のときの 2 回目の `request_quit` は何もしない。
  - 最小化の間（`state` が `iconic`）: 台帳が空になってから `deiconify` が呼ばれ、その後に `on_close`。
- `tests/test_menu_command_queue.py` の末尾に追記: `defer_quit`（Aqua でない = そのまま / Aqua でモーダル中 = 待ち行列を通らず `after(0)` / Aqua でモーダルでない = 印つきで並ぶ）・`hold` / `resume`（実行中のコマンドが続き、並んだものは止まり、`resume` で順に走る。`hold` の間に入ったものも止まる）・`discard_quit`（「終了」だけ消え、他は残る）。
- `tests/` か `tests_ui/` の hook のテストに追記: `hold_for_quit` の間は `start_hook` が何もしない / `release_for_quit` で一時停止が 1 つだけ外れる / 印が無いときの `release_for_quit` は何もしない。
- **期待値が変わる既存テスト**:
  - `tests/test_menu_bar_deferral.py:25`（偽物の `menu_commands` に `defer_quit` を足す）と `:55`・`:57`（`defer` を通る項目が「終了」の分 1 つ減る。`defer_quit` に「終了」が 1 回渡ることを足す）。
  - App の `WM_DELETE_WINDOW` を直接呼んで `on_close` を期待するテストがあれば（grep `protocol("WM_DELETE_WINDOW")` を App に対して）、モーダルでない状態なら結果は同じ。変わるなら止めて報告する。
  - `tests/test_app_on_close.py` は `on_close` を直接呼ぶので変わらない見込み。変わるなら止めて報告する。

## 設計メモ / 制約

- 暫定 65 §3.2 の段の順と条件を変えない。特に: 受け付けの判定は `_closing` を含む / 待ち行列は捨てずに止める（捨てるのは `on_close` の終了の確定の `cancel_all`）/ 観測の予約は元の閉じ方を呼ぶ前 / 閉じたかは対象の窓そのもので判定 / 元の閉じ方は 1 つの窓につき 1 回。
- 「選ばずに閉じる」の判定は窓ごとの印（task_02）だけ。流れの途中の印は §3.4 の判定に使わない。
- ヘルプ・ライセンス・キーボードの窓は `on_close` が今どおり閉じる（流れでは閉じない。台帳の窓ではないため）。
- `quit_flow_controller.py` は 300 行以内を目安にする。段ごとに 30 行以内の関数に分ける。
- 画面の文言を足さない。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md` §3.2・§3.3・§6 の 4〜10d
2. `keyseq/presentation/modal.py`（task_01・02 で足した部分と `is_modal_active`・`enter_message_box` の周り）
3. `keyseq/presentation/app.py:385-395`・`:505-520`（`menu_commands` を作る所）・`:647-660`（`restart`）・`:949-1015`（`on_close`）
4. `keyseq/presentation/controllers/hook_controller.py:60-100`・`:129-150`
5. `keyseq/presentation/views/menu_command_queue.py`（全体・編集対象）・`views/menu_bar.py:1-30`
6. `tests/test_menu_command_queue.py`（手本・全体）・`tests/test_menu_bar_deferral.py:1-60`
7. `tests_ui/test_modal_close_guard.py`（task_01 の実 Tk の入れ子の作り方の手本）

## 含まない

- 正本の改訂（task_05）・実機目視（task_04）
- macOS の Cmd+Q（スコープ外・task_05 で idea 起票）
- `on_close`・`restart` の中身の変更
- task_01・task_02 の範囲の変更（公開名にする・`close_with_original` にまとめる以外）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- `tests_ui.test_quit_flow`・`tests_ui.test_modal_close_guard`・`tests_ui.test_modal_wait_guard`・`tests_ui.test_choice_dialog`・`tests_ui.test_child_save_dialog`・`tests_ui.test_app_ui_flows`・`tests_ui.test_app_ime_shutdown`・`tests_ui.test_help_window`・`tests_ui.test_modal_grab`・`tests_ui.test_nested_modal_grab`・`tests_ui.test_minimize_grab_custody` が pass（Mac はモジュール指定）。
- `python -m unittest discover -s tests` が pass（`test_menu_command_queue`・`test_menu_bar_deferral`・`test_app_on_close` を含む）。`python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う（暫定 65 §6 の 1〜10d）。
