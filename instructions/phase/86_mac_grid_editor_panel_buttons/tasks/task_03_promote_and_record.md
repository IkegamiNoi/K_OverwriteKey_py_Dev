# task_03_promote_and_record

## 目的

phase 86 の最終タスク。task_02 で入れた macOS の操作パネルの入力（ユーザー確定済みの文言）を正本へ反映し、判断の履歴と台帳を閉じる（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書のみ・挙動不変**（メインが行う = `agent_selection.md` の「フェーズ末の正本反映タスク」。`contracts.py` は docstring のみ）。

## 対象範囲（文書のみ）

- 正本 `instructions/common/spec_detail/features.md` §4.6「カーソルグリッド」の「編集の窓」: 「重なり順」の項の次に「macOS の操作パネルの入力」の項（task_02 の「正本の文言」＋追補の「最小化から戻した後も重なり順を付け直す」）。「ヘルプの窓」の「macOS の grab の受け渡し」の項は変えない（グリッド編集はヘルプの受け渡しを使わない旨は新しい項の側に書く）。
- `instructions/common/codebase_map.md`: `modal` の節に `grab_modal(..., global_grab=)`・`_regrab`・`state._global_grab_windows`、`screen_grid/grid_editor_pointer_focus.py` の行、`dialogs/grid_editor_window.py` の phase 86 の追記、`hands_grab_to_active_child_window` の説明（使う所にグリッド編集を足す）。
- `keyseq/infrastructure/os_backend/contracts.py` の `hands_grab_to_active_child_window` に docstring がなければ足さない（コメント・docstring の有無を確かめ、あれば使う所を追随）。
- `.claude_data/state/decisions_archive/86_mac_grid_editor_panel_buttons.md` を作り、`decisions.md` の phase 86 の節を移して索引に 1 行。フェーズ完了判定前のレビュー（deep-reviewer・Codex 敵対的）の採否も記録する。
- `instructions/phase/current.md` の完了記載（直近の領域の差し替え・完了フェーズのリンクは直近 3 件・次採番は phase 87 のまま）。
- idea_76 を完了にして `instructions/backlog/INDEX_done.md` へ移す。
- `/refactor_check`（メトリクスは verifier・判定はメイン）。

## 読むファイル

1. `instructions/phase/86_mac_grid_editor_panel_buttons/tasks/task_02_global_grab_and_pointer_focus.md`（「正本の文言」と「追補」）
2. `features.md:1385-1390`・`:1078`・`codebase_map.md` の `modal` 節・`grid_editor_window.py` / `grid_editor_panel.py` の行
3. `.claude_data/state/decisions.md` の phase 86 の節

## 含まない

- コードの変更（レビューで修正が要るものが出たら、ユーザー確認のうえ別タスク〔task_02 の枝番〕にする）
- idea_74・75・77

## 確認

- 正本の追記が task_02 の「正本の文言」・追補と一致する（言い回しを変えた所は意味が変わらないこと）。
- `git diff` が文書（と `contracts.py` の docstring のみ）であること。`compileall keyseq` clean（docstring を触った場合）。
- リンク切れなし（新規・移動した行のリンク先が実在）。

## 完了条件

- 上記確認・**reviewer 採用**・`/refactor_check` の判定を完了報告に含める。実機目視なし（task_02 で実施済）。
