# 36_refactor_grid_shapes_reflection

phase 108 の `/refactor_check` 由来（2026-12-18）。**挙動不変**。状態 = 実施済（2026-12-18・phase 108 task_03b）。

## 判定の根拠

- **M4**（列挙型ボイラープレートの増加）: 編集の窓の結果（形）を `grid` へ写す処理で、形の項目（`monitors`・`sub`・`label_position`・`ops`）を 1 つずつ並べる箇所が、phase 108 で 1 か所増えた。
  - 既存: `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:556-583`（`apply_keymap_edit` の形の反映）
  - 新規: `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py:14-22`（`_grid_from_shapes`）
  - 形の項目が増えると、両方を同じように直す必要がある。
- M1・M2・M3・M5・M6 は該当なし。`"top_left"` の直値は、同じ値の既存の定数が無いため M6 に当たらない。

## 項目 0: 安全網の確認

- 既存のテストで、両方の経路の結果を確かめている。
  - `apply_keymap_edit`: `tests_ui/test_task06_keymap_management_ui.py`（形の反映・`ops` の写し / 消し）
  - 追加: 同ファイルの `test_batch_commits_grid_shapes_and_default_enabled_grid`
- 不足があれば、項目 1 の前に「新規の grid に形を写す」と「既存の grid の形を置き換える（`label_position`・`ops` を消す場合を含む）」の単体テストを `tests/test_screen_grid.py` に足す。

## 項目 1: 形を grid へ写す処理を domain の 1 関数にまとめる

- **対象**: `keymap_panel_controller.py:556-583`・`keymap_add_flow.py:14-22`
- **どう変えるか**: `keyseq/domain/screen_grid/models.py`（`new_enabled_grid` の隣）に純関数を置き、両方から呼ぶ。

```python
# 後（domain/screen_grid/models.py）
def apply_grid_shapes(grid: dict[str, Any], shapes: dict[str, Any]) -> bool:
    """編集の窓の結果を grid に写す。変わったら True。"""
    changed = False
    monitors, sub = deepcopy(shapes.get("monitors", {})), deepcopy(shapes.get("sub", {}))
    if grid.get("monitors") != monitors or grid.get("sub") != sub:
        grid["monitors"], grid["sub"] = monitors, sub
        changed = True
    # label_position・ops: 形にあれば写し、無ければ消す（今の apply_keymap_edit と同じ）
    ...
    return changed

# apply_keymap_edit: 今の 556-583 の本体を apply_grid_shapes(grid, new_grid_shapes) に置き換える
# keymap_add_flow: grid = {"enabled": enabled}; apply_grid_shapes(grid, shapes); return grid
```

- **完了条件**: `../../../.venv/bin/python -m unittest tests.test_screen_grid tests_ui.test_task06_keymap_management_ui tests_ui.test_keymap_switch_batch_dialog` がすべて OK。保存される `grid` の中身（キーの順序を含む）が変わらない。
- **リスクと戻し方**: 新規の grid でキーの並びが `enabled, monitors, sub, …` から変わると、保存ファイルのバイト列が変わりうる。並びを今と同じにすることを完了条件に含める。戻すときは 1 コミットを revert する。
- **依存**: なし。
