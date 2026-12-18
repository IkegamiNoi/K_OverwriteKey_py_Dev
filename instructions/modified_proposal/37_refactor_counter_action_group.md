# 37_refactor_counter_action_group

phase 109 の `/refactor_check` 由来（2026-12-18）。**挙動不変**。状態 = 実施済（2026-12-18・phase 109 task_03b）。

## 判定の根拠

- **M2**（80 行超の関数の新規発生）: `keyseq/presentation/dialogs/action_counter_fields.py:50-131` の `ActionCounterFields.__init__`（約 82 行）。
  変更前の `_build_system_fields`（83 行）と `_build_file_fields` を 1 つの `__init__` へ移したため。
- **M3**（同型ブロックが 3 か所）: 中身が同じ静的メソッド `_show(widget, visible)`（`grid()` / `grid_remove()` の切替）が
  `action_control_fields.py:153`・`action_counter_fields.py:238`（新規）・`action_dialog.py:597` の 3 か所になった。
- **M4**（列挙の増加）: `action_dialog.py` の種類の全列挙（`("hotkey", "text", "mouse_click", "mouse_scroll", "key_hold", ...)`）が 7 → 8 行に増えた（`:203` の保存値の種類の判定）。
  `:198-200` はカウンターの 4 種（`file_line` / `counter_text` / `counter_inc` / `counter_reset`）の判定を、`action_counter_fields.py` の操作の対応とは別に持つ。
- M1・M5 は該当なし。M6 は該当なし（`"UTF-8"` は `ENCODINGS` の辞書ごとの移設）。

## 項目 0: 安全網の確認

- `tests_ui/test_action_dialog_control.py`（phase 109 で足した 10 本を含む・4 つの操作の dict・復元・未知の種類・往復・フォーカス）と `tests_ui/test_action_dialog_labels.py`・`test_internal_value_codes.py`・`test_fixed_hint.py`・`test_dialog_initial_focus.py` が対象の範囲を覆う。足すテストはない見込み。

## 項目 1: `ActionCounterFields.__init__` を欄ごとの組み立てに分ける（M2）

- **対象**: `action_counter_fields.py:50-131`
- **どう変えるか**: `__init__` は状態の初期化と呼び出しだけにし、欄の組み立てを `_build_operation_row()`・`_build_counter_rows()`（名前・増やす量・開始値）・`_build_file_rows()` に分ける（各 30 行前後）。ウィジェットの作る順・`grid` の行番号・trace の付け方は変えない。
- **完了条件**: 項目 0 のテストがすべて OK。`__init__` と新しい関数がいずれも 80 行以下。
- **リスクと戻し方**: 作る順が変わると Tab の順が変わる。作る順を変えないことを完了条件に含める。戻すときは revert。
- **依存**: なし。

## 項目 2: `_show` を 1 か所にまとめる（M3）

- **対象**: `action_control_fields.py:153`・`action_counter_fields.py:238`・`action_dialog.py:597`
- **どう変えるか**: `keyseq/presentation/dialogs/` に ActionDialog とその補助だけが使う小さなモジュール（例: `grid_visibility.py` の `show_in_grid(widget, visible)`）を置き、3 か所から呼ぶ（Feature Shared = dialogs 直下・`file_organization_rules.md`）。`dialogs/__init__.py` からは再輸出しない。
- **完了条件**: 項目 0 のテストがすべて OK。`_show` の定義が 0 か所。
- **リスクと戻し方**: なし（同じ本体の置き換え）。戻すときは revert。
- **依存**: なし。

## 項目 3: 保存値の種類の判定を 1 か所の定数と関数にする（M4）

- **対象**: `action_dialog.py:196-205`（`:203` の列挙と `:198-200` のカウンターの判定）
- **どう変えるか**: 保存値の種類の集合（`hotkey` / `text` / `mouse_click` / `mouse_scroll` / `key_hold` / `system`）をモジュールの定数にし、`:203` と `:68` の列挙をそれから作る。カウンターの行かどうかの判定は `action_counter_fields.py` に関数（例: `is_counter_action(action) -> bool`・操作の対応表から作る）を置き、`:198-200` はそれを呼ぶ。
- **完了条件**: 項目 0 のテストがすべて OK。種類の全列挙の行数が 8 → 6 以下。
- **リスクと戻し方**: 種類の候補の並び（`:68` / `:71`）は変えない。戻すときは revert。
- **依存**: なし（項目 1・2 と独立）。
