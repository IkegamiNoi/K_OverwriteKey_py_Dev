# task_01_unused_members

## 目的

使われていない関数・引数・定数・初期値を片付ける（phase.md の表）。
**domain 1 ファイルと presentation・挙動不変・JSON スキーマ不変・正本の改訂なし。**

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/domain/sequence_editing.py`
- `can_move`（126 行）と、そこだけが使う `_is_loop_marker`（136 行）を削除。使わなくなった import があれば消す（`OP_LOOP_START` / `OP_LOOP_END` / `Mapping` は他で使う）

### `keyseq/presentation/dialogs/keymap_edit_dialog.py`
- `KeymapEditDialog.__init__` の `validate` 引数・`self._validate`・`_ok` の中の判定（111〜113 行）を削除。引数の並びの他は変えない

### `keyseq/presentation/controllers/layout_controller.py`・`keyseq/presentation/controllers/hook_controller.py`
- `should_debug_special_key_event(self, event, resolved_key)` → `should_debug_special_key_event(self, event)`。呼び出し（`hook_controller.py:340`）も合わせる。`debug_special_key_event` は変えない

### `keyseq/presentation/views/full_view/keymap_box.py:26`・`views/full_view/trigger_box.py:27`・`views/compact_view/trigger_box.py:23`
- `width=26` を `width=DEFAULT_LIST_CHARS`（`keyseq.presentation.pane_width_rules` から import）にする

### `keyseq/presentation/app.py:156`
- `self.keymap_set_path = self.paths.resolve_keymap_set_path()` を `self.keymap_set_path = ""` にする（起動の読み込み `startup_io.load_startup_and_config` が必ず設定する）。`ConfigPaths.resolve_keymap_set_path` は変えない

### テスト
- `tests/test_sequence_editing.py`: `CanMoveTest`（186〜209 行）と import の `can_move`（7 行）を削除
- `tests/test_layout_controller_scan_code.py:311-363`: `should_debug_special_key_event` の呼び出しから 2 つ目の引数を外す（期待値は変えない）
- `tests_ui/test_task06_keymap_management_ui.py:373-393` `test_keymap_edit_dialog_validation_controls_close_and_preserves_default`: `validate` が偽のときの部分（374〜378 行）と `accepted_values` を外し、OK で結果を持って閉じること・初期値を保つことの確認を残す（名前も合わせる）
- `should_debug_special_key_event` を Mock にしているテスト（`tests/test_hook_coordinator.py:576`・`tests_ui/test_hook_controller_reserved_actions.py:25,68`・`tests_ui/test_screen_grid_overlay.py:410`）は、呼び出しの引数を確かめていなければ変えない

## 読むファイル

- `keyseq/domain/sequence_editing.py:1-30`・`:115-165`
- `keyseq/presentation/dialogs/keymap_edit_dialog.py:1-125`
- `keyseq/presentation/controllers/layout_controller.py:445-500`・`keyseq/presentation/controllers/hook_controller.py:332-345`
- `keyseq/presentation/views/` の上の 3 ファイルの先頭から一覧の生成まで・`keyseq/presentation/pane_width_rules.py:1-15`
- `keyseq/presentation/app.py:145-160`
- テストは上に書いた範囲だけ

## 含まない

- トリガーセットの「読み込んだもの」の印（task_02）
- `ConfigPaths` の変更・`full_view.action_list` の別名・`keep_legacy_copy`
- 文書・記録の更新（メインが行う）

## 確認

- verifier: `python -m compileall -q keyseq tests tests_ui` / `python -m unittest tests.test_sequence_editing tests.test_layout_controller_scan_code tests.test_pane_width_rules tests.test_hook_coordinator`（全 pass）。全体は task_02 の後にまとめて流す
- `grep -rnw "can_move\|_is_loop_marker" keyseq tests` が 0 件 / `grep -rn "_validate\b" keyseq/presentation/dialogs/keymap_edit_dialog.py` が 0 件 / `grep -rn "width=26" keyseq` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（挙動不変）。
