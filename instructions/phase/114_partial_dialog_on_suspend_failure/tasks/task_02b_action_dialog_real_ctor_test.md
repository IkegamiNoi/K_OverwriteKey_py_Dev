# task_02b_action_dialog_real_ctor_test

## 目的

フェーズ完了判定の deep-reviewer 指摘 L1（ユーザー判断 2026-12-19「L1 のテストも直す」）。`tests_ui/test_action_dialog_key_hold.py:503-513` の `test_partial_dialog_without_key_hold_fields_can_be_destroyed` は `ActionDialog.__new__` と `tk.Toplevel.__init__` で作りかけの窓を作るため、本物の `ActionDialog.__init__` が一時停止で失敗する経路を通らない。本物のコンストラクタを通す形へ変える。
**テストのみ（本体は変えない）。**

## 対象範囲（テスト 1 ファイル）

### `tests_ui/test_action_dialog_key_hold.py`

- 上のテストを次の形へ書き換える（名前は趣旨に合わせて変えてよい。例 `test_suspend_failure_in_constructor_destroys_partial_dialog`）:
  - この土台では `self.root.hook` が `SimpleNamespace(suspend_hook_for_dialog=Mock())`（47 行）。`suspend_hook_for_dialog` を、受け取った窓を `window.destroy()` してから `RuntimeError("stop failed")` を上げる関数（`side_effect`）に差し替える（本物の `HookController` が phase 114 で行うことの再現）。
  - `ActionDialog(self.root, "アクション", mode="add")` が `RuntimeError` を上げる（`assertRaisesRegex(RuntimeError, "stop failed")`）。
  - `self.root.report_callback_exception` を `patch.object` で見て呼ばれない・`self.root.winfo_children()` に `ActionDialog` のインスタンスが残らない（または残っても `winfo_exists()` が偽）。
  - 差し替えた関数の中で `window.destroy()` が例外を出さずに済んだこと（`AttributeError` が出れば `assertRaisesRegex` が別の例外で落ちる形になる）。

期待値を変える既存のテスト: 上の 1 本の書き換えだけ（phase 114 task_02 で足したもの）。

## 読むファイル

1. `tests_ui/test_action_dialog_key_hold.py:1-80`・`500-515`
2. `keyseq/presentation/dialogs/action_dialog.py:44-62`・`475-490`・`544-549`（読むだけ）

## 含まない

- 本体の変更・ほかのテスト・締め（task_03）

## 確認

- verifier で `tests_ui.test_action_dialog_key_hold` が pass。実装を戻した場合に落ちることは reviewer が静的に確かめる

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視なし。
