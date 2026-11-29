# task_02b_pointer_focus_guards

## 目的

フェーズ完了判定前のレビュー（Codex 敵対的〔高〕・deep-reviewer 指摘 1・2・ユーザー採用 2026-11-29）の修正。
task_02 のポインタの見張り（`install_pointer_focus`）が、**App が背面の間・最小化の間・窓が非表示の間**も `focus_force` するため、他のアプリからフォーカスを奪い返す・非表示の窓を前へ出すおそれがある。条件を足して止める。
presentation 限定・macOS だけの経路（Windows は見張り自体が入らない）・挙動の追加なし。

## 対象範囲（presentation 限定・1 ファイル + テスト）

### `keyseq/presentation/screen_grid/grid_editor_pointer_focus.py`

- 見張りが入力先を動かす条件（今の `modal.innermost_modal() is editor and not modal.message_box_open()`）に、次をすべて足す:
  - `modal.is_own_process_foreground()` が真（このアプリの窓が前面にあると言えるとき。`help/help_window_controller.py:214` と同じ判定の口）
  - `not modal.app_minimized()`
  - `editor.winfo_viewable()` と `panel.winfo_viewable()` が真
- 条件を満たさない間は、入った / 出たの印（`was_inside`）を**更新しない**（今の挙動と同じ。戻ったときに改めて判定する）。見張りの予約は続ける。
- `modal.is_own_process_foreground()` が例外を出す可能性は `TclError` 以外にもあるか確認し（`modal/minimize_custody.py:22-29` の実装を読む）、出うるなら「偽」と扱って見張りを止めない。
- 型注釈を足す（`editor: tk.Toplevel`, `panel: tk.Toplevel`。deep 指摘 10）。

### テスト `tests_ui/test_grid_editor_pointer_focus.py`（末尾に追加）

- 前面でない（`is_own_process_foreground` を偽に差し替え）ならパネルの上でも `focus_force` しない・前面に戻ると、そのときの位置で判定して動く
- 最小化の間（`app_minimized` を真）・パネルが非表示（`winfo_viewable` を偽）なら動かさない
- 既存のテストの途中に差し込まない。準備の呼び出しまで数えない。

## 読むファイル

- `keyseq/presentation/screen_grid/grid_editor_pointer_focus.py`（全体）
- `keyseq/presentation/modal/minimize_custody.py:11-30`（`is_app_foreground` / `is_own_process_foreground`）・`keyseq/presentation/modal/__init__.py`
- `tests_ui/test_grid_editor_pointer_focus.py`（全体・既存の差し替え方に合わせる）

## 含まない

- 50ms の見張りより先の押下の扱い（保留・残存リスク）
- 正本・codebase_map の文書（task_03）
- 他のファイル

## 確認

- verifier: `compileall keyseq` clean / `tests_ui.test_grid_editor_pointer_focus`・`tests_ui.test_grid_editor_window`・`tests_ui.test_modal_global_grab` を指定して pass（Mac）。
- ユーザーの Mac 目視: 編集中に Cmd+Tab で他のアプリへ移り、ポインタをパネルの位置に乗せても本アプリが前に出ない / 戻ってからパネルが今どおり押せる。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実装は `codex-implementer`（1 ファイル + テスト 1 で目安に当たらない）。
