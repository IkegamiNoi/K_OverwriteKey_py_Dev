# task_03b_refactor_counter_action_group

## 目的

提案書 [37](../../../modified_proposal/37_refactor_counter_action_group.md)（phase 109 の `/refactor_check` = 推奨・ユーザー承認 2026-12-18「このフェーズで行う」）の項目 1〜3 を行う。
**挙動不変**（保存する dict・画面の並び・Tab の順・文言・テストの期待値を変えない）。presentation の `dialogs/` 限定。

## 対象範囲（presentation/dialogs 限定・挙動不変）

### 項目 1: `action_counter_fields.py` の `ActionCounterFields.__init__`（50-131 行・約 82 行）を分ける

- `__init__` は状態の初期化と組み立ての呼び出しだけにし、欄の組み立てを `_build_operation_row()`・`_build_counter_rows()`（名前・増やす量・開始値）・`_build_file_rows()` などに分ける。
- ウィジェットを作る順・`grid` の行と列・trace を付ける順は今と同じにする（Tab の順が変わらないように）。どの関数も 80 行以下（目安 30 行前後）。

### 項目 2: `_show` を 1 か所にまとめる

- `keyseq/presentation/dialogs/grid_visibility.py`（新規）に `show_in_grid(widget, visible: bool) -> None`（`visible` なら `widget.grid()`、でなければ `widget.grid_remove()`）を置く。
- `action_control_fields.py:153`・`action_counter_fields.py:238`・`action_dialog.py:597` の静的メソッド `_show` を消し、呼び出しを `show_in_grid` に置き換える。`dialogs/__init__.py` からは再輸出しない。
- テストが `_show` を直接呼んでいれば、その呼び出しも置き換える。

### 項目 3: 保存値の種類の判定を 1 か所の定数と関数にする

- `action_dialog.py` に、保存値の種類（`hotkey` / `text` / `mouse_click` / `mouse_scroll` / `key_hold` / `system`）のモジュール定数（タプル）を置き、`:68` の表示名の辞書・`:203` の未知の種類の判定をそれから作る（`:68` の並びは今と同じ。`counter_group` は足す）。
- カウンターの行かどうかの判定（`:198-200`・`file_line` / `counter_text` / `system` の `counter_inc` / `counter_reset`）を、`action_counter_fields.py` のモジュール関数（例: `is_counter_action(action: Mapping[str, Any]) -> bool`）にし、`action_dialog.py` から呼ぶ。判定の中身（`op` の `strip().lower()` を含む）は今と同じ。
- `:71`（候補の並び）・`:258`・`:271` 等のほかの列挙は、同じ定数で書けるものだけ置き換える（無理に変えない）。

### 設計メモ / 制約

- `codebase_map.md` の `dialogs/` の節へ `grid_visibility.py` の 1 行を足す（文書の更新はメインが行うので不要）。
- 新しいファイルの名前に `utils` / `helper` を使わない（`file_organization_rules.md`）。

## 読むファイル

1. `instructions/modified_proposal/37_refactor_counter_action_group.md`
2. `keyseq/presentation/dialogs/action_counter_fields.py`（全体）
3. `keyseq/presentation/dialogs/action_control_fields.py:140-160`・`keyseq/presentation/dialogs/action_dialog.py:60-75`・`:190-210`・`:590-620`

## 含まない

- 挙動・文言・保存の形の変更
- `action_dialog.py` のほかの整理（692 行のまま。M1 の判定は純増 +8 で非該当）

## 確認

verifier が worktree で実行する（python は `../../../.venv/bin/python`・tests_ui は 1 本ずつ）:

1. `python -m compileall -q keyseq`
2. `python -m unittest tests_ui.test_action_dialog_control tests_ui.test_action_dialog_labels tests_ui.test_internal_value_codes tests_ui.test_fixed_hint tests_ui.test_dialog_initial_focus` が pass
3. `python -m unittest discover -s tests` が pass
4. `grep -rn "def _show" keyseq/presentation/dialogs/action_*.py` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
