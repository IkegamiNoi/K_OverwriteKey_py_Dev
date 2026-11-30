# task_04a_review_fixes

## 目的

task_04 の統合確認とレビューで見つかった点のうち、ユーザーが採用した 3 点を直す（2026-11-30）。

1. tests_ui の退行（Codex レビュー P2-2・verifier で実測）: `test_child_save_dialog` で 31 件、`test_config_io_characterization` で 5 件がエラーになっている。原因は、テストが使う偽のダイアログに `tk` が無く、`window_menubar.attach` の `is_aqua` で落ちること。
2. 終了の確定の間の状態（Codex レビュー P2-1・deep-reviewer 参考 5）: `_confirm` は `on_close()` を呼ぶ前に `_active` を偽にしている。そのため `on_close()` の中（子の保存のダイアログなど）では `in_progress` が偽になり、「ガイド」「FAQ」が押せてしまう。暫定 66 §3.3 は「`on_close` で終了が確定するまで」を制限の間としているので、それに合わせる。
3. App の配線のテスト（deep-reviewer 推奨 1）: App の 3 か所の通知から `apply_menu_item_state` が呼ばれることを確かめるテストが無い。

範囲は presentation と tests に限る。domain / application とスキーマは変えない。Windows の挙動も変えない。

## 対象範囲

### `keyseq/presentation/controllers/quit_flow_controller.py`

- 終了の確定を表す印 `_confirming` を足し、`__init__` で偽にする。
- `in_progress` は `self._pending or self._active or self._confirming` にする。
- `_confirm` では、`self._active = False` の後に `self._confirming = True` とし、`self.app.on_close()` を `try / finally` で囲んで `finally` で `self._confirming = False` に戻す。後ろの `if modal.window_alive(self.app) and not self.app._closing: self._abort()` は今のまま。
  - App が残った場合は、`_abort` が通知するので状態が戻る。
  - `on_close` が例外を出した場合は、`finally` で印を戻してから例外が上へ抜け、今のとおり `_schedule` の `run` がログを出して `_abort` する。
- `_abort` でも `self._confirming = False` にする（`_pending` と `_active` を戻している所に並べる）。
- `request_quit` の受け付けの条件（`self._pending or self._active ...`）は**変えない**。終了の流れの間に押したときの挙動を、今のまま保つため（暫定 66 §3.3）。

### テスト

- `tests_ui/test_child_save_dialog.py`・`tests_ui/test_config_io_characterization.py`: 偽のダイアログを本物の `grab_modal` に通すテストのクラスの `setUp` で、`patch("keyseq.presentation.window_menubar.attach")` を start し、`addCleanup` で stop する。対象のクラスは `ChildSaveDialogFlowTest`・`ChildSaveDialogAbortResultTest`・`ConfigIoCharacterizationTest` のうち、エラーになるテストを含むもの。
  - 既存のテストの本体と期待値は変えない。偽のクラスに `tk` を足すやり方は取らない。
- `tests_ui/test_quit_flow.py`（末尾に追加）:
  - `on_close` の中で `flow.in_progress` が真であること（`on_close` の `side_effect` で記録する）。
  - `on_close` の後に App が残ると、`in_progress` が偽に戻り、`on_state_changed` が呼ばれること。
  - `on_close` が例外を出しても、`in_progress` が偽に戻ること。
- `tests/test_app_menu_item_state_wiring.py`（新規）: App を作らず、`App._on_modal_front_changed` と `App._on_modal_presence_changed` を偽の `self`（`SimpleNamespace`）で呼ぶ。`patch("keyseq.presentation.app.apply_menu_item_state")` で、次を確かめる。
  - `_on_modal_front_changed` は `help.on_modal_front_changed()` を呼び、続けて apply を呼ぶこと。
  - `_on_modal_presence_changed` は先頭で apply を呼ぶこと。最前面の方針を読む処理（`get_backend`）が例外を出しても、apply は呼ばれていること。
- `tests_ui/test_app_ui_flows.py`（`AppUiFlowsTest` の末尾に 1 件）: `cls.app.quit_flow` の通知（`_on_state_changed`）を呼ぶと、`patch` した `keyseq.presentation.app.apply_menu_item_state` が `cls.app` で呼ばれること。

### 設計メモ / 制約

- `_confirming` の間に `request_quit` が呼ばれても、`_pending` が立って流れがもう一度始まりうる。これは今と同じ挙動で、変えない。
- 互換レイヤーや将来用の抽象化は足さない。

## 読むファイル

- `keyseq/presentation/controllers/quit_flow_controller.py`（全体）
- `keyseq/presentation/app.py:796-815`（`_on_modal_front_changed`・`_on_modal_presence_changed`）
- `tests_ui/test_child_save_dialog.py:281-320`・`:2158-2190`（クラスと setUp）
- `tests_ui/test_config_io_characterization.py:152-200`
- `tests_ui/test_quit_flow.py`（末尾の phase 87 で足したテスト）
- `tests_ui/test_app_ui_flows.py:52-100`

## 含まない

- 正本の文言（deep-reviewer の参考 5・6・8 を task_05 で書く）
- 保留にした指摘（deep 2・4・7）と除外した指摘（deep 3・9）
- 目視（task_04）

## 確認

- verifier（Mac・`../../../.venv/bin/python`）:
  - `-m compileall -q keyseq tests tests_ui` が clean
  - `-m unittest discover -s tests` が全 pass
  - tests_ui をモジュールを指定して流し、次がすべて pass: `test_child_save_dialog`・`test_config_io_characterization`・`test_quit_flow`・`test_app_ui_flows`・`test_modal_grab`
- `git diff` が対象範囲のファイルだけであること。

## 完了条件

- 上記の確認が pass し、**reviewer 採用**であること。
- 実機の目視は task_04 で行う。
