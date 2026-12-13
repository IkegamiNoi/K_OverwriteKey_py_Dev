# 35_refactor_input_key_name_owner

phase 105 の `/refactor_check` で起票した（2026-12-13）。**挙動は変えない**。状態: **承認済み（ユーザー 2026-12-13「今実施する」）・phase 105 task_01b で実施**。

## 判定の根拠

- **M3**: 記録の入口 4 か所が、配列から名前を引く関数を渡す同じ式 `getattr(getattr(<親>, "layout", None), "resolve_key_name_from_scan_code", None)` を持つ（`key_capture.py:148`・`trigger_dialog.py:129`・`keymap_edit_dialog.py:188`・`keymap_switch_batch_dialog.py:265`）。引き方を変えるときに 4 か所を直すことになる。
- M1・M2・M4・M5・M6 は該当なし（変更 6 ファイル・+45 / -24）。
- 項目にしなかったもの: `tk_keys.py` の `resolve_input_key_name` と `resolve_tk_event_key_name`（キーボードUI 用）の重なりは 2 か所（基準未満）。順番が違い、出力側（idea_45）の整理で扱う。`action_dialog.py:483`・`action_key_hold_fields.py:261` も出力側でこのフェーズでは触っていない。

## 項目 0: 安全網の確認

- `tests/test_tk_keys.py`（`ResolveInputKeyNameTest`）・`tests_ui/test_capture_input_key_names.py`（4 つの記録）・`tests_ui/test_task06_keymap_management_ui.py`（グリッド）・`tests_ui/test_capture_hook_entries.py` が phase 105 task_01 で全件 pass。追加の特性テストは不要。

## 項目 1: 配列を引く関数の取り出しを `resolve_input_key_name` の中へ

- **対象**: `keyseq/presentation/tk_keys.py:27-45` と、上の 4 か所・`keymap_panel_controller.py:517-520`
- **何が問題か**: M3（上記）
- **どう変えるか**: 2 番目の引数を関数から「`layout` を持つ親」に変え、取り出しを関数の中の 1 か所にする。

  ```python
  # 変更前（4 か所）
  key = resolve_input_key_name(
      event,
      getattr(getattr(self.parent, "layout", None), "resolve_key_name_from_scan_code", None),
  )
  # 変更後
  key = resolve_input_key_name(event, self.parent)

  # tk_keys.py
  def resolve_input_key_name(event: object, owner: object) -> str:
      ...
      resolve_name = getattr(getattr(owner, "layout", None), "resolve_key_name_from_scan_code", None)
  ```
- **完了条件**: `tests.test_tk_keys` と、安全網の tests_ui 3 本が pass（verifier）
- **リスクと戻し方**: 関数を渡している `tests/test_tk_keys.py` の呼び出しを、`layout` を持つ偽の親へ書き換える（期待値は変えない）。戻すのは 6 ファイル
- **依存**: なし
