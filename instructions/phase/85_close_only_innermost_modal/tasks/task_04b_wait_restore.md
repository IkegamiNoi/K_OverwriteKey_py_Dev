# task_04b_wait_restore

## 目的

終了の流れの「復元」の段で、App の復元の完了を待ってから「確認」へ進める（暫定 65 v0.7 §3.2 の 3・ユーザー判断 2026-11-29）。Mac の目視で、最小化から終了すると子ファイルの保存の確認のダイアログが最小化の扱いに巻き込まれたため。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変・画面の文言を足さない**。

## 対象範囲（presentation 限定）

### `keyseq/presentation/modal.py`

- `app_minimized() -> bool` を足す（`_app_minimized` を返すだけ）。

### `keyseq/presentation/controllers/quit_flow_controller.py`

- `_restore`: `wm_state() == "iconic"` なら `deiconify()`（今どおり）。その後、打ち切りの時刻（`time.monotonic()` + 2.0 秒）を覚えて、新しい段 `_wait_restored` を予約する（すぐ `_confirm` を予約しない）。
- `_wait_restored`: `wm_state() != "iconic"` かつ `not modal.app_minimized()` なら、または打ち切りの時刻を過ぎたら `_confirm` を予約する。どちらでもなければ 50ms 後に `_wait_restored` を予約し直す。
- 最小化していなかった場合も同じ段を通る（条件がすぐ真なので待たない）。
- 定数（2.0 秒・50ms）はモジュールの先頭に名前を付けて置く。

## 設計メモ / 制約

- 段の予約は今の `_schedule` を使う（世代の判定・App の破棄の判定・例外の中止がそのまま効く）。
- C1 の見直し（`_confirm` の冒頭で台帳とメッセージボックスを見る）は変えない。
- 関数はおおむね 30 行以内。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md` §3.2 の 3（v0.7）
2. `keyseq/presentation/controllers/quit_flow_controller.py`（全体・編集対象）
3. `keyseq/presentation/modal.py:1-20`・`:373-400`（最小化の印）
4. `tests_ui/test_quit_flow.py`（全体・編集対象）

## テスト（`tests_ui/test_quit_flow.py`）

- **期待値が変わる既存テスト**（偽物の `deiconify` が窓の状態を戻さないと 2 秒の打ち切りまで待ち、`_pump_until` の 2 秒に間に合わない）:
  - `tests_ui/test_quit_flow.py:191` の `test_iconic_restore_occurs_after_ledger_empty_before_confirmation`: `restore` の中で `self.app.wm_state.return_value = "normal"` にする。
  - `tests_ui/test_quit_flow.py:310` の `test_confirmation_waits_for_message_box_to_close`: `restore_and_open_message_box` の中で `wm_state` を `"normal"` にする。
  - `:289` の `test_modal_opened_during_restore_closes_before_confirmation` は既に `"normal"` にしているので変えない見込み。
- 追加:
  - 復元の後も最小化の印が残る間（`modal._app_minimized` を真に patch し、`wm_state` は `"normal"`）は `on_close` が呼ばれず、印を偽にすると呼ばれる。
  - `wm_state` が `"iconic"` のまま戻らないときは、打ち切り（テストでは打ち切りの定数を短く patch する）の後に `on_close` が呼ばれる。
  - 最小化していないとき（`"normal"`・印が偽）は待たずに `on_close` へ進む（既存のテストで足りていれば追加しない）。

## 含まない

- 最小化の仕組み（`modal.py` の預かり・戻し）の変更
- グリッド編集のフォーカスの件・Cmd+Q / Dock の終了（task_05 で idea 起票）
- 正本反映（task_05）・実機目視（task_04）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- Mac はモジュール指定で 1 つずつ: `tests_ui.test_quit_flow`・`tests_ui.test_app_ui_flows`・`tests_ui.test_minimize_grab_custody`・`tests_ui.test_keymap_set_save_abort` が pass。
- `python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（Mac: 最小化 → Cmd+Tab → メニューバーの終了 → 子ファイルの保存の確認まで表示される）は task_04 で行う。
