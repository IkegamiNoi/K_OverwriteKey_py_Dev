# task_03b_refactor_grid_shapes

## 目的

提案書 [36_refactor_grid_shapes_reflection.md](../../../modified_proposal/36_refactor_grid_shapes_reflection.md) の項目 1 を行う（ユーザー承認 2026-12-18・このフェーズで行う）。
編集の窓の結果（形）を `grid` へ写す処理は、形の項目（`monitors`・`sub`・`label_position`・`ops`）を 1 つずつ並べて写している。この処理が 2 か所にある（M4）ので、domain の 1 関数にまとめる。

**挙動不変（保存される `grid` の中身・キーの並び・変更の有無の判定を変えない）。domain に純関数を 1 つ足し、presentation の 2 か所から呼ぶ。JSON スキーマ・正本は変えない。**

## 対象範囲

### `keyseq/domain/screen_grid/models.py`

- `new_enabled_grid` の隣に `apply_grid_shapes(grid: dict[str, Any], shapes: dict[str, Any]) -> bool` を足す。今の `keymap_panel_controller.py` の `apply_keymap_edit` の形の反映（`if isinstance(new_grid_shapes, dict):` の中の、`grid` を用意した後の部分）と同じ動きにする:
  - `monitors` / `sub` = `deepcopy(shapes.get("monitors", {}))` / `deepcopy(shapes.get("sub", {}))`。今の値と違えば両方を入れ、変わったことにする。
  - `"label_position"` が shapes にあれば `grid["label_position"] = "top_left"`（違っていたときだけ変わったことにする）。無ければ、grid にあるときだけ消して変わったことにする。
  - `"ops"` が shapes にあれば `deepcopy` して、違っていたときだけ入れて変わったことにする。無ければ、grid にあるときだけ消して変わったことにする。
  - 変わったら True を返す。
- `keyseq/domain/screen_grid/__init__.py` の import と `__all__` に足す。

### `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py`（`apply_keymap_edit`）

- `grid` が dict でないときに `{"enabled": False, "monitors": {}, "sub": {}}` を作って `changed = True` にする部分は今のまま残す。その後の写しと消しを `changed = apply_grid_shapes(grid, new_grid_shapes) or changed` に置き換える。

### `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py`

- `_grid_from_shapes` を消す。新規の行は `grid = {"enabled": bool(...)}` を作り、`apply_grid_shapes(grid, value["grid"])` を呼んでから `keymap["grid"] = grid` にする。キーの並びは今と同じ（`enabled`・`monitors`・`sub`・`label_position`・`ops`）。

### テスト `tests/test_screen_grid.py`

- `apply_grid_shapes` の単体テストを足す: 新規の grid に全項目を写す（並びを含む）/ 同じ形なら False / `label_position`・`ops` が shapes に無ければ消して True / `ops` が違えば置き換える / 渡した shapes を書き換えない（deepcopy）。

## 読むファイル

- `keyseq/domain/screen_grid/models.py:1-20`・`:60-90`
- `keyseq/domain/screen_grid/__init__.py`（全体・短い）
- `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:1-30`（import）・`:520-600`（`apply_keymap_edit`）
- `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py`（全体）
- `tests/test_screen_grid.py:1-60`（手本）

## 含まない

- 形の正規化（`normalize.py`）・編集の窓の結果の組み立て（`grid_editor_window.py`）の変更
- フェーズの締め（task_03 の残り）

## 確認

- `tests/test_screen_grid.py` の新しいテストが通る
- 既存の `tests.test_screen_grid`・`tests_ui.test_task06_keymap_management_ui`・`tests_ui.test_keymap_switch_batch_dialog` が期待値を変えずに通る
- `tests` 全体（`unittest discover -s tests`）が通る

## 完了条件

- 上記の確認が通り、**reviewer が採用**と判定する（観点: 挙動不変・キーの並び・依存方向）。
- 実機目視はなし（挙動不変・既存のテストが両方の経路を確かめている）。
