# task_02_destroy_partial_window

## 目的

正本 `key_input.md` §7.2 の 36-37 行（phase 114）を実装する。窓を渡した一時停止で停止処理が例外なら、その窓を壊してから例外を上へ送る。作りかけで閉じると落ちる `ActionDialog`・`OrphanSweepDialog` の閉じる処理を直す。
**presentation 限定（下の 3 ファイル）。domain / application・保存の形・文言は変えない。**

## 対象範囲（本体 3 ファイル + テスト 3 ファイル）

### `keyseq/presentation/controllers/hook_controller.py`（`suspend_hook_for_dialog`・75-84 行付近の `except Exception:`）

- 今の巻き戻し（数を戻す・`hook_was_active_before_dialog` を戻す・ボタン同期〔例外はログ〕）の後、`raise` の前に: `window` が `None` でなければ `window.destroy()` を呼ぶ。`destroy` の例外は `logging.getLogger(__name__).exception("Could not destroy dialog after failed suspend")` で残して握る。元の例外を `raise`。
- 窓を渡さない呼び出し・成功時・2 つ目以降の一時停止は変えない。

### `keyseq/presentation/dialogs/action_dialog.py`（`_stop_recording`・479-480 行）

- `self.key_hold_fields.stop_recording()` を、`key_hold_fields` が無ければ飛ばす形へ（例: `fields = getattr(self, "key_hold_fields", None)` → `if fields is not None: fields.stop_recording()`）。以降の処理は今のまま（`_recording` は一時停止の前に初期化済み）。

### `keyseq/presentation/dialogs/orphan_sweep_dialog.py`（`destroy`・70-72 行）

- `self.listbox` が無ければ `scan_dirs` の更新を飛ばして `super().destroy()` だけ呼ぶ（`getattr(self, "listbox", None)`）。

### 設計メモ / 制約

- ほかのダイアログは変えない（phase.md「確定」で落ちないことを確認済み）。
- 例外を握りつぶすのはログを残す `destroy` の失敗だけ。元の例外は必ず上へ送る。

### テスト

- `tests_ui/test_hook_controller_teardown.py`（276 行の `test_failed_suspend_rolls_back_without_destroy_resume` は窓を渡している。この既存テストが窓の破棄を前提にしていないかを確認し、必要なら期待値を「窓は壊れる」へ合わせる。期待値を変えた場合は完了時に報告する）:
  - 追加 1: フックが動いている状態で `stop_hook` を `side_effect=RuntimeError`、`self.make_window()` の窓で `suspend_hook_for_dialog(window)` → `RuntimeError` が上がる・`window.winfo_exists()` が偽・数 0。
  - 追加 2: 同じ状態で、窓の `destroy` を `side_effect=RuntimeError("destroy failed")` に差し替え（`patch.object(window, "destroy", ...)`）→ 上がる例外は停止処理の `RuntimeError`（`destroy failed` ではない）・数 0（ログの確認は `self.assertLogs` でよい）。後片付けで本物の窓は壊す。
- `tests_ui/test_action_dialog_key_hold.py`（69 行の `ActionDialog(self.root, ...)` の作り方を手本に）: `self.root.hook.hook_active = True` 等でフックが動いている状態にし、`self.root.hook.stop_hook` を `side_effect=RuntimeError` に差し替えて `ActionDialog(...)` を作ると `RuntimeError` が上がる → `self.root` の子に `ActionDialog` が残らない（`winfo_children()` に `ActionDialog` のインスタンスが無い）・`self.root.report_callback_exception` 等に `AttributeError` が出ない。土台の `root.hook` が本物の `HookController` でなくこの形にできない場合は、`key_hold_fields` が無い作りかけの `ActionDialog` で `destroy()` が例外を出さないことを確かめる形でよい（その場合は完了時に報告する）。
- `tests_ui/test_orphan_sweep_flow.py`（474 行の `OrphanSweepDialogTest`・487 行の作り方を手本に）: 上と同じ考え方で、一時停止が失敗したら `OrphanSweepDialog` の窓が残らない・`AttributeError` が出ない。同じく、できなければ `listbox` が無い窓の `destroy()` が例外を出さない単体の形でよい（報告する）。

期待値を変える既存のテスト: 原則なし（上の 276 行の確認の結果しだい）。

## 読むファイル

1. `keyseq/presentation/controllers/hook_controller.py:66-100`（編集対象）
2. `keyseq/presentation/dialogs/action_dialog.py:44-62`・`155-165`・`475-490`・`540-548`（編集対象）
3. `keyseq/presentation/dialogs/orphan_sweep_dialog.py:15-40`・`68-73`（編集対象）
4. `instructions/common/spec_detail/key_input.md:33-37`
5. `tests_ui/test_hook_controller_teardown.py:1-60`・`260-320`
6. `tests_ui/test_action_dialog_key_hold.py:1-80`
7. `tests_ui/test_orphan_sweep_flow.py:1-60`・`474-500`

## 含まない

- ほかのダイアログ・窓を渡さない呼び出し元
- 締め（task_03）

## 確認

- verifier で `.venv` の python により順に pass: `tests_ui.test_hook_controller_teardown`・`tests_ui.test_action_dialog_key_hold`・`tests_ui.test_orphan_sweep_flow`・`tests_ui.test_action_dialog_control`（単独で・既知の順番依存あり）・`tests_ui.test_action_dialog_labels`・`compileall -q keyseq`

## 完了条件

- 上記確認 pass・**reviewer 採用**。`codex-delegating-implementer` のサブエージェント使用の有無を decisions に 1 行。実機目視なし。
