# task_04d_phase_end_review_fixes

## 目的

フェーズ完了判定前のレビューで採用した指摘を直す（`phase_end_review_findings.md` の X2・X3・D1〜D3・D15 の一部・ユーザー 2026-11-29「他は推奨で良い」）。X1 は除外の方向（対象外）。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変・画面の文言を足さない**。

## 対象範囲（実装 = 実装エージェント / 文書 = メイン）

### `keyseq/presentation/views/menu_command_queue.py`（X2・実装エージェント）

- `defer_quit` の Aqua の枝で、押した時点で `modal.is_modal_active()` が真なら、`self.widget.after(0, command)` ではなく `command()` をその場で呼ぶ（`request_quit` が受け付けの判定を押した時点で行い、受け付けたら自分で `after(0)` で段を予約するため、メニューの処理の中で流れは進まない）。偽の枝（待ち行列に「終了」の印つきで並べる）は変えない。docstring をこの意味に合わせる。

### `keyseq/presentation/controllers/hook_controller.py`（X3・実装エージェント）

- `hold_for_quit`: `self.suspend_hook_for_dialog()` を `try` で呼び、`finally` で `self._hold_start_for_quit = True` にする（`suspend_hook_for_dialog` は最初に数を増やすので、途中で例外が出ても `release_for_quit` が 1 つだけ外せる）。例外は今どおり外へ出す（握りつぶさない）。

### 文書（メイン）

- `instructions/history/65_close_only_innermost_modal.md` を v0.9（文言のみ）: §6 の 11 に「最小化の間を除く（§3.2・v0.8）」/ §3.2 の「macOS のメニューの『終了』は待ち行列を通さない」をモーダルの間に限ると書き分け、モーダルでない間は待ち行列から取り出した後に最小化を判定する / 終了が確定したらフックの一時停止は外さない（App の破棄で終わる）/ macOS のモーダルの間のメニューの「終了」は押した時点で受け付けを判定する（X2）。
- `phase.md` の主入力の版を v0.9 に、確定の要約に v0.7〜v0.9 を足す。`instructions/history/README.md` の版。

## テスト（実装エージェント）

- **期待値が変わる既存テスト**: `tests/test_menu_command_queue.py:118` の `test_defer_quit_aqua_modal_schedules_directly` → `command` がその場で 1 回呼ばれ、`widget.after` は呼ばれない・待ち行列は空、に変える（テスト名も `..._calls_directly` 等に）。
- 追加（`tests/test_menu_command_queue.py`）: なし（上の書き換えで足りる）。
- 追加（`tests_ui/test_quit_flow.py`）: 押した時点で `app._closing` が真なら、Aqua のモーダルの間の `defer_quit(flow.request_quit)()` が何もしない（`hold` が呼ばれない）。その後 `_closing` を偽にして段を回しても `hold` は呼ばれない（後から通らない）。`is_aqua` は patch する。
- 追加（`tests_ui/test_hook_controller_teardown.py`）: `stop_hook`（または一時停止の中で呼ばれる処理）が例外を出すようにして `hold_for_quit` を呼ぶ → 例外が外へ出る → `release_for_quit` の後に一時停止の数が 0 に戻る。既存の `test_quit_hold_refuses_start_and_releases_one_suspension`（`:146`）の組み立てを手本にする。

## 読むファイル

1. `instructions/phase/85_close_only_innermost_modal/phase_end_review_findings.md`（X2・X3）
2. `keyseq/presentation/views/menu_command_queue.py`（全体・編集対象）
3. `keyseq/presentation/controllers/hook_controller.py:60-115`
4. `keyseq/presentation/controllers/quit_flow_controller.py:24-40`（`request_quit` の受け付け）
5. `tests/test_menu_command_queue.py:100-155`・`tests_ui/test_hook_controller_teardown.py:1-60`・`:140-190`・`tests_ui/test_quit_flow.py:1-70`

## 含まない

- X1（除外の方向）・保留 / 除外の指摘
- 正本反映・idea 起票（task_05）
- 実機目視（Mac の手順 4・8 の目視し直しは task_04 で）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- Mac はモジュール指定で 1 つずつ: `tests_ui.test_quit_flow`・`tests_ui.test_hook_controller_teardown`・`tests_ui.test_app_ui_flows` が pass。
- `python -m unittest discover -s tests`（`test_menu_command_queue`・`test_menu_bar_deferral` を含む）と `python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（Mac: 手順 4・8）は task_04 で行う。
