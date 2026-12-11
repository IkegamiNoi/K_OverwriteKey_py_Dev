# task_01_remove_register_key_hook

## 目的

本番の呼び出し元が無い `register_key_hook` を窓口・契約・両 OS の backend から削除し、macOS のキー別フック専用の分岐も外す。
**infrastructure とテスト限定・挙動不変・JSON スキーマ不変・正本の改訂なし。**

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/infrastructure/input_gateway.py`
- `InputGateway.register_key_hook` を削除

### `keyseq/infrastructure/os_backend/contracts.py`
- `KeyboardBackend.register_key_hook` を削除（クラスの docstring のフックの契約は `register_global_hook` の契約として残す）

### `keyseq/infrastructure/os_backend/windows/keyboard_backend.py`
- `register_key_hook` を内側の `_wrapped` ごと削除

### `keyseq/infrastructure/os_backend/macos/keyboard_backend.py`
- `register_key_hook` を削除
- `_Hook.vk` を削除し、`_register` を唯一の呼び出し元の `register_global_hook` へまとめる（ロックの取り方・tap の作成と開始・失敗時の取り消しはそのまま）
- `_dispatch` はグローバルフックの 2 段だけにする: ① `suppress` のフックを登録順に呼び、戻り値が偽なら `False` を返して終える ② `suppress` でないフックを登録順に呼ぶ（戻り値は見ない）③ `True` を返す。
  `EventTap` から呼ばれる形 `(vk, event)` は変えない（使わない引数は `_vk` とする）
- `vk_for_name` は送信で使うので import を残す

### `tests/test_macos_keyboard_backend.py`
- `test_lazy_single_tap_and_last_removal`（26 行）: 2 つ目の登録を `register_global_hook(lambda e: None)` に替える。期待値は変えない
- `test_observers_do_not_suppress_and_key_observer_only_sees_down`（92 行）: キー別のフックの部分を外し、観察だけのグローバルフックが `False` を返しても抑止されず 3 回呼ばれることを残す（名前も合わせる）
- `test_suppressing_global_skips_keys_and_observers`（101 行）: キー別のフックの部分を外し、観察だけのフックが呼ばれないことを残す（名前も合わせる）
- 削除: `test_globals_precede_key_hooks_and_key_return_is_ignored`（81 行）・`test_unknown_key_fails_without_starting_tap`（110 行）・`test_numpad_key_is_a_known_hook_name`（117 行）・`test_key_hook_uses_layout_at_registration`（122 行）

### 使わなくなった import
- 上の変更で使わなくなった import だけを消す

## 読むファイル

- `keyseq/infrastructure/input_gateway.py:1-80`
- `keyseq/infrastructure/os_backend/contracts.py:20-60`
- `keyseq/infrastructure/os_backend/windows/keyboard_backend.py:1-15`・`:150-190`
- `keyseq/infrastructure/os_backend/macos/keyboard_backend.py:1-185`
- `keyseq/infrastructure/os_backend/macos/event_tap.py:215-300`（`_dispatch` の呼ばれ方の確認だけ・編集しない）
- `tests/test_macos_keyboard_backend.py:1-135`

## 含まない

- `register_global_hook` の挙動・`EventTap`・`HookCoordinator` の変更、他のデッドコードの削除
- `key_capture_ime.py` の `on_hook_key`（名前が似ているだけの別物）
- 文書・記録の更新（メインが行う）

## 確認

- verifier が `.venv` の python で実行: `python -m compileall -q keyseq tests` / `python -m unittest tests.test_macos_keyboard_backend tests.test_os_backend_contracts tests.test_os_backend_boundary tests.test_hook_coordinator` / `python -m unittest discover -s tests`（変更前の HEAD と比べて新しい失敗が無い）
- `grep -rn "register_key_hook" keyseq tests tests_ui` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（本番で呼ばれない経路の削除のため）。
- 記録（メイン）: decisions_archive/99・decisions.md の索引・current.md・idea_31 を `INDEX_done.md` へ・`deferred_tasks.md` の idea_31 の行の削除・`/refactor_check` は挙動不変のデッドコード整理のためスキップ（その旨を記録）・`/save_state` → `/save_handoff`。
