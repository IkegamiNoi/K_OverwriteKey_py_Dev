# task_03_menu_item_state_during_restriction

## 目的

macOS（Aqua）で、制限の間（モーダルの間・終了の流れの間）は「終了」「ガイド」「FAQ」以外のメニューの項目を無効の表示にする。
「ガイド」「FAQ」はモーダルの間に押すと、待ち行列を通さず `after(0)` で開く（暫定 66 §3.3）。
対象は presentation 層だけで、domain / application・スキーマ・Windows の挙動は変えない。
付ける仕組みは task_02 で実装済み（`presentation/window_menubar.py`）。

## 対象範囲（presentation 限定・新規 1 + 既存 3・テスト 3）

### `keyseq/presentation/views/menu_item_state.py`（新規）

- `help_allowed_during_modal(app) -> bool`: 次を**すべて**満たすとき真。
  - `modal.is_modal_active()` が真。
  - `modal.message_box_open()` が偽。
  - 終了の流れの間でない（`app.quit_flow.in_progress` が偽）。
  - いちばん内側のモーダルが `help_follow` 真の窓である（`inner = modal.innermost_modal()` が None でなく、`modal.front_modal() is inner`）。
- `apply_menu_item_state(app) -> None`: 項目の状態を当てる。
  - Aqua でない（`tk_platform.is_aqua(app)` が偽）か、`app.menubar` または `app.quit_flow` が無いときは何もしない。Windows は今のまま。
  - 制限の間 = `modal.is_modal_active() or app.quit_flow.in_progress`。
  - `app.menubar` の最上段の cascade（ファイル・設定・ヘルプ）の下位メニューを再帰でたどる。区切り線（`type == "separator"`）と tearoff は飛ばし、各項目に `entryconfigure(i, state=...)` を当てる。下位メニューへの cascade の項目、チェック、ラジオも対象。最上段の cascade（メニュー名）は変えない。
    - 制限の間でない: すべて `normal`。
    - 制限の間: 「終了」は `normal`。「ガイド」「FAQ」は `help_allowed_during_modal(app)` が真なら `normal`、偽なら `disabled`。それ以外はすべて `disabled`。
  - 例外の項目は `build_menu_bar` が記録したもので判定する。記録は `app.menu_exempt_items`: 「終了」と「ガイド・FAQ」のそれぞれについて (下位メニュー, ラベル) の組の並び。比べ方は各項目の `entrycget(i, "label")` を、その下位メニューの記録のラベルと比べる。同じ下位メニューの中ではラベルが重ならない。
  - `TclError` は吸収する（終了中・破棄済みの Menu）。
- `open_help_during_modal(app, tab: str) -> None`: `after(0)` で実行される本体。
  - 次のどれかに当たれば開かずに捨てる: `modal.message_box_open()` / `modal.app_minimized()` / `app.quit_flow.in_progress` / いちばん内側が `help_follow` 偽の窓（`inner` が None でなく、`modal.front_modal() is not inner`）。
  - どれにも当たらなければ `app.help.open(tab)` を呼ぶ。持ち主は `help.open` が実行時に決める（`front_modal() or app`）。

### `keyseq/presentation/views/menu_bar.py`

- 「ガイド」「FAQ」の `command` を `_help_command(app, tab)` に替える。
  - 押されたとき `is_aqua(app)` かつ `modal.is_modal_active()` なら、`app.after(0, lambda: menu_item_state.open_help_during_modal(app, tab))` を呼ぶ。
  - それ以外は、今までどおり `app.menu_commands.defer(lambda: app.help.open(tab))` が返した関数を呼ぶ。`defer` の呼び出しは**組み立て時に 1 回**で、今と同じ。既存の `test_menu_bar_deferral` の数の期待値を変えないため。
- `build_menu_bar` の中で `app.menu_exempt_items` を記録する。
  - 中身: `((file_menu, tr("common.exit")), (help_menu, tr("menu.help.guide")), (help_menu, tr("menu.help.faq")))`。どれが「終了」でどれが「ヘルプ」かが分かる形にする（例: `quit` と `help` の 2 つに分けた小さな値）。
- 末尾の `window_menubar.register(menubar)` の後で `menu_item_state.apply_menu_item_state(app)` を呼ぶ。作り直した Menu にも状態を当てるため（暫定 66 §3.2）。

### `keyseq/presentation/controllers/quit_flow_controller.py`

- `QuitFlowController.__init__(self, app, on_state_changed: Callable[[], None] | None = None)` とする。省略時は何もしない。既存のテストは省略で作る。
- 公開の読み取り `in_progress` を足す（property）。`self._pending or self._active` を返す。
- 通知は `_notify_state_changed()` で行う。例外はログを出して吸収する。
  - `request_quit` が流れを受け付けたとき: `self._pending = True` の直後。
  - `_abort` の最後: 既存の `finally` の連鎖の後。`present_innermost` の後でよい。
  - `_confirm` で終了が確定する経路には通知を足さない。App が残った場合は `_abort` を通るため。
- `controllers` から `views` を import しない。通知の中身は App が渡す。

### `keyseq/presentation/app.py`

- `QuitFlowController(self)` を `QuitFlowController(self, on_state_changed=lambda: apply_menu_item_state(self))` に替える（`:514`）。
- `modal.set_modal_front_listener(self.help.on_modal_front_changed)`（`:395`）を `self._on_modal_front_changed` に替える。新しいメソッドは `self.help.on_modal_front_changed()` を呼んでから `apply_menu_item_state(self)` を呼ぶ。
- `_on_modal_presence_changed`（`:795`）の**先頭**で `apply_menu_item_state(self)` を呼ぶ。後ろの既存の早期 return より前に置く。

### テスト

- `tests/test_menu_item_state.py`（新規）。Tk を作らない。偽の Menu（`index("end")`・`type`・`entrycget`・`entryconfigure` を持ち、下位メニューを入れ子にできるもの）と、`patch` で差し替えた `is_aqua` と `modal` の関数で確かめる。
  - Aqua でない → `entryconfigure` を呼ばない。
  - 制限なし → すべて `normal`。区切り線は触らない。
  - モーダルの間（いちばん内側が `help_follow` 真）→ 「終了」「ガイド」「FAQ」が `normal`、それ以外（チェック・ラジオ・下位の cascade と、その中の項目）は `disabled`。
  - いちばん内側が `help_follow` 偽（グリッド編集）→ 「ガイド」「FAQ」も `disabled`、「終了」は `normal`。
  - メッセージの窓が開いている → 「ガイド」「FAQ」が `disabled`。
  - 終了の流れの間（モーダルなし）→ 「終了」だけ `normal`。
  - 制限が解けた → すべて `normal` に戻る。
  - `open_help_during_modal`: 捨てる 4 条件（メッセージの窓・最小化・終了の流れ・いちばん内側が `help_follow` 偽）のそれぞれで `help.open` が呼ばれない。条件を満たせば `help.open(tab)` が 1 回呼ばれる。
- `tests/test_menu_bar_deferral.py`（末尾に追加。既存のテストの途中には差し込まない）:
  - Aqua かつモーダルの間に「ガイド」の command を呼ぶと、`app.after(0, ...)` が呼ばれ、待ち行列の関数は呼ばれない。
  - モーダルでないときは待ち行列の関数が呼ばれる。
  - `build_menu_bar` が `app.menu_exempt_items` を記録し、`apply_menu_item_state(app)` を呼ぶ。
- `tests_ui/test_quit_flow.py`（末尾に追加）:
  - `on_state_changed` を渡すと、受け付けたときと中止したときに呼ばれる。
  - 受け付けたとき `in_progress` が真で、中止後に偽になる。
  - 通知の例外で流れが止まらない。

### 設計メモ / 制約

- `entryconfigure` は元の Menu に当てれば全部の複製に伝わる（task_01 の実測）。複製をたどらない。
- 通知の時点は暫定 66 §3.3 の①〜③だけにする。メッセージの窓の出入りでは当て直さない。その間に押された「ガイド」「FAQ」は、`open_help_during_modal` の実行時の判定で捨てる。
- 待ち行列（`menu_command_queue.py`）の規則は変えない（暫定 66 §7）。
- 関数はおよそ 30 行以内。互換レイヤーや将来用の抽象化は足さない。

## 読むファイル

- `instructions/history/66_mac_dialog_menubar.md` §3.3
- `keyseq/presentation/views/menu_bar.py`（全体・約 100 行）
- `keyseq/presentation/controllers/quit_flow_controller.py`（全体）
- `keyseq/presentation/app.py:385-396`・`:510-516`・`:795-805`
- `keyseq/presentation/modal/modal.py:12-41`・`:80-88`・`:184-190`（`app_minimized`・`front_modal`・`innermost_modal`・`is_modal_active`・`message_box_open`）
- `keyseq/presentation/help/help_window_controller.py:34-55`（`_owner`・`open`）
- テストの手本: `tests/test_menu_bar_deferral.py`・`tests/test_window_menubar.py`・`tests_ui/test_quit_flow.py:1-100`

## 含まない

- 統合確認・Windows / macOS の目視（task_04）。
- 正本 `features.md` と `codebase_map.md` の更新（task_05）。
- ダイアログの窓でのキーボードのショートカット・待ち行列の規則の変更（暫定 66 §7）。
- messagebox の出入りでの当て直し。

## 確認

verifier で確かめる（Mac・`../../../.venv/bin/python`）。
- `-m compileall -q keyseq tests tests_ui` が clean。
- `-m unittest discover -s tests` が全 pass。新規の `test_menu_item_state` を含む。
- tests_ui はモジュールを指定して流す（通しでは走らせない）。次がすべて pass すること: `test_quit_flow`、`test_modal_grab`、`test_modal_front`、`test_help_follow`、`test_help_window`、`test_scroll_invert_menu`、`test_dialog_help_buttons`。

`git diff` に、対象範囲外のファイルが含まれないこと。

## 完了条件

- 上記の確認が pass し、**reviewer 採用**であること。
- 実機の目視は task_04 でまとめて行う。
