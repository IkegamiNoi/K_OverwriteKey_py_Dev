# task_02b_sync_after_failed_resume

## 目的

フェーズ完了判定のレビュー（deep-reviewer 指摘 1・Codex 敵対的 指摘 2・ユーザー判断 2026-12-19「直す」）への対応。最後の解除で、止める前に動いていたフックの再開（`start_hook`）が例外で止まっても、開始ボタンを有効に戻す（正本 `key_input.md` §7.2「停止要求がすべて解除されたらボタンを有効に戻し」）。
**presentation 限定（`keyseq/presentation/controllers/hook_controller.py` のみ）。正本・文言は変えない。**

## 対象範囲（hook_controller.py 1 か所 + テスト 1 ファイル）

### `keyseq/presentation/controllers/hook_controller.py`

- `resume_hook_after_dialog` の `was_on` が真の経路: `self.start_hook()` を `try:` で包み、`finally:` で `self.sync_hook_toggle_buttons()` を呼ぶ（例外は握りつぶさず、そのまま上へ送る）。`was_on` が偽の経路・数の数え方・`refresh_triggers` の条件は変えない。
- これで終了の確定後（`_shutting_down` で `start_hook` がすぐ戻る）もボタンが有効に戻る（deep-reviewer 指摘 2 も同時に解消）。

### `tests_ui/test_hook_controller_teardown.py`

- 既存の `test_resume_restarts_previously_active_hook_and_enables_button`（241 行〜）: `suspend_hook_for_dialog()` の直後に、ボタンの最後の `configure` の `state` が `"disabled"` であることの assert を 1 行足す（フックが動いていた状態で一時停止した直後に無効になること）。
- 新しいテスト 1 本: フックが動いている状態で一時停止 → `validate_hook_configuration` を `side_effect=RuntimeError` で差し替えて `resume_hook_after_dialog()` を呼ぶと `RuntimeError` が上がる（`assertRaises`）→ 数が 0・`hook_active` が偽・ボタンの最後の `state` が `"normal"` → その後 `validate_hook_configuration` を `return_value=True` にして `start_hook()` を呼ぶと `hook_coordinator.start` が呼ばれる（手で再試行できる）。

期待値を変える既存のテスト: なし（上の 1 行の assert の追加だけ）。

## 読むファイル

1. `keyseq/presentation/controllers/hook_controller.py:86-102`（編集対象）・`160-175`
2. `tests_ui/test_hook_controller_teardown.py:1-35`・`190-260`（土台と phase 112 で足したテスト）

## 含まない

- 一時停止を始めるときの `stop_hook` の例外で数が残る経路（Codex 指摘 1・残件として idea に分ける・task_03）
- 締め（task_03）

## 確認

- verifier で `.venv` の python により `tests_ui.test_hook_controller_teardown`・`tests_ui.test_app_ui_flows`・`tests.test_hook_coordinator` を順に実行し pass・`compileall -q keyseq` clean

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視なし。
