# task_02_keep_unchanged_fields

## 目的

未知の種類の行を OK したとき、値・ラベルの欄ごとに、開いたときから変えていなければ元の値を残す（正本 `features.md` §4.6 922 行・task_01 で改訂済み）。
**presentation 限定。保存の形・既知の種類の動き・文言は変えない。**

## 対象範囲（`action_dialog.py` とテスト 1 本のみ）

### `keyseq/presentation/dialogs/action_dialog.py`

- 既存の行の欄を入れた直後（206-207 行の `value_var.set` / `action_label_var.set` の後）に、欄へ入れた文字を属性に持つ。**保存するのは `set` 直後の `self.value_var.get()` / `self.action_label_var.get()`**（`initial.get("value")` ではない。int の 5 だと欄の "5" と比べて常に不一致になるため）（例: `self._initial_value_text` / `self._initial_label_text`。`__init__` の早い段階で `""` で初期化し、初期値が無い場合も比較できるようにする）。
- `on_ok` の未知の種類の分岐（258-266 行・`t == self._initial_action.get("type")`）:
  - 値: `self.value_var.get()` が開いたときの文字と同じなら `result` の `value` に触れない（元のまま）。違えば従来どおり（`"value" in result or v` なら `result["value"] = v`）。
  - ラベル: `self.action_label_var.get()`（strip 前）が開いたときの文字と同じなら `label` に触れない。違えば従来どおり strip した値を写す。
- ほかの分岐・既知の種類の `label` の strip は変えない。

### `tests_ui/test_action_dialog_labels.py`

- 既存の `test_unknown_type_is_displayed_and_saved_unchanged`（121-130 行）は変えない（期待値はそのまま通るはず）。
- 新しいテストを足す（ja / en の subTest は既存に倣う）:
  1. 変えずに OK → 開いた dict と同じ: `{"type": "future_type", "value": 5, "label": "  memo  ", "extra": [1]}`・`{"type": "future_type", "value": None, "label": ""}`・`{"type": "future_type", "value": 0}`・`{"type": "future_type", "label": " x "}`
  2. ラベルだけ変える（`"  new  "` を入れる）→ `label == "new"`・`value` は元の 5 のまま（int）
  3. 値だけ変える（`"abc"`）→ `value == "abc"`・`label` は元の `"  memo  "` のまま
  4. キーの無い行で欄を空のまま値だけ変えて戻す（`"a"` を入れて `""` に戻す）→ `value` キーが足されない

## 読むファイル

1. `keyseq/presentation/dialogs/action_dialog.py:40-50`・`195-210`・`243-266`
2. `tests_ui/test_action_dialog_labels.py:1-40`（`make_dialog`・`language` の使い方）・`121-131`
3. `instructions/common/spec_detail/features.md:922`

## 含まない

- 既知の種類のラベル・値の扱い、未知の op（暫定 78 §10）
- 正本の改訂（task_01）・締め（task_03）
- テストの実行（verifier が行う）

## 確認

- verifier: `tests_ui/test_action_dialog_labels.py` 全件 pass（新規 4 ケース含む）
- verifier: `tests_ui/test_action_dialog_control.py`・`tests_ui/test_internal_value_codes.py` pass（隣接の退行なし）
- tests_ui は 1 本ずつ流す・`taskkill` で python を一括終了しない

## 完了条件

- 上記確認 pass・**reviewer 採用**（task_01 の正本の文との整合も見る）。
- 実機目視なし（画面の見た目は変わらない）。Windows の全体テストは task_03 で残件に書く。
