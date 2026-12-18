# task_02c_panel_escape_repeat

## 目的

ポインタが操作パネルの上にあるとき、Cmd+Esc を押したまま Command を先に離すと、残ったリピートが Esc として選択を外し窓を閉じる（フェーズ完了前のレビューの指摘・ユーザー判断 2026-12-18「ここで直す」）。暫定 77 §3.1（Command+Esc は両方の窓で無視・残ったリピートは記録しない）と §5 の 2 に合わせる。
**presentation の編集の窓だけ。ほかは変えない。**

## 対象範囲

### `keyseq/presentation/dialogs/grid_editor_window.py`

- `on_escape(self, _event=None)` の先頭で、`self._command_keys` があり、`event` が None でなく、`self._command_keys.is_leftover_repeat(event)` が真なら `"break"` を返す（パネルの `<Escape>` の bind〔`grid_editor_panel.py:136`〕は `on_escape` を直接呼ぶため）。引数名を `event` にしてよい。ほかの処理は変えない。
- `on_key` の判定はそのまま（`on_key` で偽になったイベントがここで再び判定されても、`is_leftover_repeat` は覚えを消して偽を返すので結果は変わらない）。

### `tests_ui/test_grid_editor_window.py`

- `GridEditorCommandKeys` を差し替える既存のテストの書き方に合わせ、`is_leftover_repeat` が真のとき `on_escape(event)` が選択も窓も変えない / 偽のとき今までどおり、を足す。本物の `::tk::mac::Quit` を呼ばない。既存の期待値は変えない。

## 読むファイル

- 暫定 77 §3.1 / `grid_editor_window.py:260-295` / `grid_editor_command_keys.py` / `tests_ui/test_grid_editor_window.py` の `GridEditorCommandKeys` を差し替えているテスト

## 含まない

- 正本の更新（task_04）・目視（task_04 の前にユーザーへ依頼）

## 確認

- `tests_ui.test_grid_editor_window`・`tests.test_grid_editor_command_keys`・`tests/` 全体が pass（verifier）

## 完了条件

- 上記確認 pass・**reviewer 採用**・Mac の目視（パネルの上で Cmd+Esc を押したまま Command を先に離しても、選択も窓も変わらない）。
