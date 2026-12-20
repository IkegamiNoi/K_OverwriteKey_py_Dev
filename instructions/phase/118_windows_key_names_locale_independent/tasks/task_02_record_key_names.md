# task_02_record_key_names

## 目的

Windows の入力側の記録で、Scroll Lock・Num Lock・アプリケーションキーをフックと同じ名前にする（暫定 83 §4）。

## 対象範囲

### `keyseq/infrastructure/os_backend/contracts.py`

- `TkKeyTranslator`（`contracts.py:114-118`）に入口を 1 つ足す: `input_key_name(keysym: str) -> str | None`（記録の名前をフックに揃える keysym なら名前、それ以外は `None`）。

### `keyseq/infrastructure/os_backend/windows/tk_key_translator.py`・`windows/backend.py`

- Windows: `Scroll_Lock` → `scroll lock`・`Num_Lock` → `num lock`・`App` → `menu`（keysym は大文字小文字を区別しない）。他は `None`。`backend.py:105-120` の translator に委譲を足す。

### `keyseq/infrastructure/os_backend/macos/tk_key_translator.py`

- 常に `None`（macOS の名前は変えない）。

### `keyseq/presentation/tk_keys.py`

- `resolve_input_key_name`（`tk_keys.py:26-45`）で、Tk の keysym の正規化に落ちる経路（`fallback` を作るところ）の前に `get_backend().tk_keys.input_key_name(event.keysym)` を見て、名前があればそれを返す。テンキー・レイアウトの `scan_code` の解決の優先は変えない（それらで決まったキーには効かない）。
- **`normalize_tk_keysym`・`normalize_tk_key_event`・`TK_KEYSYM_TO_KEYBOARD_NAME` は変えない**（出力側の記録も使うため）。

## 対象外

- 置換先・hotkey・key_hold・キーボードUI の編集の記録・フック側（task_01）・既存の保存値の読み替え。`Caps_Lock`・`Print`・左右の Windows キー。

## テスト

- 追加: Windows の translator が 3 つの keysym で名前を返し他は `None` / macOS の translator は `None` / `resolve_input_key_name` が Windows で `Scroll_Lock` 等を `scroll lock` 等にし、テンキー・レイアウトの `scan_code` で決まるキーは変わらない / `normalize_tk_keysym("Scroll_Lock")` は今のまま。
- 契約: `tests/test_os_backend_contracts.py` の translator の契約（両 OS の translator が新しい入口を持つ）。
- 既存: `tests/test_tk_keys.py`・`tests/test_macos_tk_key_translator.py`・`tests/test_os_backend_contracts.py` で、translator を差し替える偽物（fake）が新しい入口を持たずに落ちるものがあれば直す。

## 完了条件

- Windows の tests が既知の失敗以外通る（verifier）。
- `reviewer` のレビュー。
