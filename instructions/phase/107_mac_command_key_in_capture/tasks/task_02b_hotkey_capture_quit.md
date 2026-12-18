# task_02b_hotkey_capture_quit

## 目的

ホットキーの記録中は、OS からの終了の要求（`::tk::mac::Quit`）を捨て、Cmd+Q を `command+q` として記録できるようにする（暫定 77 §3.3）。
**presentation の終了の入口だけ。ほかの層・Windows は変えない。**

## 対象範囲

### `keyseq/presentation/controllers/mac_quit_entry.py`

- `make_mac_quit_handler` の捨てる条件（`app.quit_flow.in_progress` ほかの並び）に、`key_capture_ime.capture_accepts_command()` が真のときを足す。並びの最後に置き、ほかの判定と処理は変えない。

### `tests_ui/test_mac_quit_entry.py`

- 真のときは entry を呼ばない / 偽に戻ると呼ぶ、を既存の `test_rejects_inactive_or_busy_app` と同じ書き方（差し替え）で足す。既存の期待値は変えない。

## 読むファイル

- 暫定 77 §3.3 / `mac_quit_entry.py`（全体）/ `key_capture_ime.py` の `capture_accepts_command` / `tests_ui/test_mac_quit_entry.py:1-110`

## 含まない

- 正本・codebase_map の更新（task_04）・実機目視（task_03 の M5 をやり直す）

## 確認

- `tests_ui.test_mac_quit_entry`・`tests.test_key_capture_ime`・`tests/` 全体が pass（verifier）

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_03。
