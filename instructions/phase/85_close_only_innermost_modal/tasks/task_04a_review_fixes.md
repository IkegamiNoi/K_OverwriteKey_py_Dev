# task_04a_review_fixes

## 目的

task_04 の統合レビューで採用した指摘（`task04_review_findings.md` の C1・C2・M1・L1・L3 とテスト M2 (a)(b)・ユーザー 2026-11-29「推奨どおり採る」）を直す。暫定 65 §3.2 の 2〜4・§3.4 に実装を合わせる。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変・画面の文言を足さない**。

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/quit_flow_controller.py`

- **C1**: `_confirm` の冒頭（`_active` を下ろす前）で、`modal.message_box_open()` が真なら 100ms 後に `_confirm` を予約し直して戻る。`modal.innermost_modal()` が窓を返したら（台帳が空になった後でショートカット等から開いた）、`_schedule(self._close_next)` で閉じる段へ戻って戻る（`_active` は真のまま）。どちらでもなければ今どおり `on_close`。
- **C2**: `_observe` で元の閉じ方から戻った後（`attempt.calling` が偽）に対象が残っているとき、いちばん内側が対象と違い `_called` に無い窓なら、中止せずに `self._close_window(inner)` でそれを先に閉じる。そうでなければ今どおり中止。子を閉じた後の観測で対象がまだ残っていれば（上に新しい窓が無ければ）中止になる（今の流れのまま）。
- **L1**: `_abort` で `_called` を空にする前に、その中で生きている窓の印を `modal.clear_closed_unchosen(window)` で外す。

### `keyseq/presentation/modal.py`

- **L1**: `clear_closed_unchosen(window)` を足す（`_closed_unchosen.discard(window)`）。
- **L3**: `_protect_modal_close` の冒頭で、`window` が既に `_original_close_commands` にあれば何もしない（包み自身を元の閉じ方として覚え直さない）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- **M1**: `save_keymap_set_to` の `save_plan is None` の分岐（今 `:147-148`）の一時メッセージを、すぐ上の分岐（`:138-140`）と同じく `if modal.window_alive(self._app):` で包む。

### テスト

- `tests_ui/test_quit_flow.py` に追記:
  - C1: 台帳が空になった後・`on_close` の前（例: `app.deiconify` の偽物の中、または `_restore` の後に `_window` で開く）に新しい台帳の窓が開く → その窓も閉じられてから `on_close` が 1 回。
  - C2: 元の閉じ方が子の窓を開いて**待たずに戻る**（対象は残る）→ 子が閉じられ（印つき）、その後に対象が残るので中止（`release_for_quit`・`resume` が 1 回・`on_close` は呼ばれない）。同じく子を開いて待たずに戻り、子の閉じ方の中で対象も壊す作りなら中止せず `on_close` へ進む。
  - L1: 閉じるのを拒む窓で中止した後、`modal.closed_unchosen(window)` が偽。
- `tests_ui/test_modal_close_guard.py` に追記（L3）: 同じ窓へ `_protect_modal_close` を 2 回呼んでも `_original_close_commands[window]` が最初の元の閉じ方のまま、✕ で元の閉じ方が 1 回呼ばれる。
- `tests_ui/test_keymap_set_save_abort.py` に追記:
  - M1: 依存の確認が `DEPENDENCY_ABORTED` を返し（`_collect_child_save_plan` が `None` を返す）App が破棄済み（`winfo_exists` が偽・または `window_alive` を偽に patch）→ `_set_flash_message` が呼ばれず `False`。App が生きていれば 1 回呼ばれる。
  - M2 (b): 実物の `ask_choice`（`choose_split_base_dir_for_keymap_set` 経由）を実 Tk で開き、`QuitFlowController`（`test_quit_flow.py` の偽物の App と同じ作り）の `request_quit` で閉じさせる → `choose_split_base_dir_for_keymap_set` が `None` を返す（= 保存へ進まない）。開いた窓が流れに閉じられ、印つきだったことも確かめる。既存の同ファイルのテストの組み立てを手本にする。
- M2 (a): App の ✕ が `quit_flow.request_quit` に繋がっていること。`App` を組み立てる既存の tests_ui（例: `tests_ui/test_app_ui_flows.py`）の組み立てに合わせ、`app.protocol("WM_DELETE_WINDOW")` の Tcl コマンドを `app.tk.call` で呼ぶと、`app.quit_flow.request_quit` の patch が 1 回呼ばれることを確かめる（モーダルでない状態）。追記先はその組み立てがあるファイル。

既存テストの期待値を変える箇所は無い見込み。変わるなら止めて報告する。

## 設計メモ / 制約

- 段の順と条件（暫定 65 §3.2）は変えない。元の閉じ方は 1 つの窓につき 1 回（`_called`）のまま。
- C1 の戻り先は `_close_next`（閉じる段）。`_restore` からやり直す必要はない（`_close_next` が台帳が空になれば `_restore` へ進む）。
- 関数はおおむね 30 行以内。

## 読むファイル

1. `instructions/phase/85_close_only_innermost_modal/task04_review_findings.md`（全体）
2. `instructions/history/65_close_only_innermost_modal.md` §3.2・§3.4
3. `keyseq/presentation/controllers/quit_flow_controller.py`（全体・編集対象）
4. `keyseq/presentation/modal.py:73-150`（印・`_protect_modal_close`・`close_with_original`）
5. `keyseq/presentation/controllers/config_io/keymap_set_io.py:100-150`
6. `tests_ui/test_quit_flow.py`（全体・手本）・`tests_ui/test_keymap_set_save_abort.py`（全体）・`tests_ui/test_modal_close_guard.py:1-90`
7. `tests_ui/test_app_ui_flows.py` の App の組み立て部分（setUp 周り）

## 含まない

- 保留・除外にした指摘（L2・L4・L5・L6・L7・L8）
- M2 (c)(d)(e)（task_04 の目視へ回す）
- 正本反映（task_05）・実機目視（task_04）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- Mac はモジュール指定で 1 つずつ: `tests_ui.test_quit_flow`・`tests_ui.test_modal_close_guard`・`tests_ui.test_modal_wait_guard`・`tests_ui.test_keymap_set_save_abort`・`tests_ui.test_choice_dialog`・`tests_ui.test_child_save_dialog`・`tests_ui.test_config_io_characterization`・`tests_ui.test_config_io_characterization_keymap_set_startup`・M2 (a) を足したモジュール が pass。
- `python -m unittest discover -s tests` が pass。`python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う。
