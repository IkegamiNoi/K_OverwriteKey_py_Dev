# task_05a_integration_review_fixes

## 目的

task_05 の統合レビュー（deep-reviewer・codex-reviewer）の指摘を、暫定 70 v0.5 の §2 R6〜R8・§7 の 18〜20 に沿って反映する（ユーザー判断 2026-12-06 = 推奨どおり）。
**presentation 限定（`config_paths.py`・`destination_kind_confirm.py`・`child_save_dialog.py`・ja / en）・application / domain 不変・スキーマ不変**。

## 対象範囲（presentation 限定）

### `keyseq/presentation/config_paths.py`

- `needs_kind_confirmation(result, saving_kind)`: 先頭に `if result.startup_file: return True` を足す（R7・どの種類でも）。

### `keyseq/presentation/controllers/config_io/destination_kind_confirm.py`

- `ask_choice` に `abort="abort"` を渡す（選ばれずに消えたときは `"abort"` が返る・正本 features「選ばずに消えたダイアログの結果」）。
- 新しい関数 `ask_save_destination(app, path, saving_kind, *, base_keymap_set_path="", include_legacy_settings=False) -> str` を作り、
  `SAVE_DESTINATION_SAVE = "save"` / `SAVE_DESTINATION_CANCEL = "cancel"` / `SAVE_DESTINATION_ABORT = "abort"` のどれかを返す（確認が不要なら `"save"`）。
  既存の `confirm_save_destination(...) -> bool` は `ask_save_destination(...) == SAVE_DESTINATION_SAVE` を返す形に残す（E1・E2・E4〜E7・E3a/c/d はキャンセルと中止を同じに扱う・R8）。
- `_message`: R6・R7 の文言
  - `result.app_folder` → 既存の `app_folder` 本文（+ startup_file なら起動設定の文言）
  - `result.kinds` が空でない → 既存の `kind_folder` 本文（+ startup_file なら起動設定の文言）
  - どちらでもなく `startup_file` → 新しいキー `config_io.destination_kind.startup_only`（`{path}`・`{saving}`）だけ
- 文言キー（ja / en の両方・キーの並びはアルファベット順の位置へ）:
  - `config_io.destination_kind.startup_only`: ja「選んだファイル\n\n{path}\n\nは起動設定です。置き換えると次回の起動の設定が変わります。{saving} をここに保存しますか？」/ en「The selected file\n\n{path}\n\nis the startup settings. Replacing it changes the settings used at the next launch. Save the {saving} here?」

### `keyseq/presentation/controllers/config_io/child_save_dialog.py`

- `_ask_save_as_path(self, row)`: `confirm_save_destination` の代わりに `ask_save_destination` を使う。`"abort"` なら `self.save_as_aborted = True` にして `""` を返す。それ以外は `self.save_as_aborted = False`（`__init__` で `False` に初期化）。戻り値は従来どおり（`"save"` ならパス・それ以外は `""`）。
- E3b（`confirm_trigger_set_dependency` の中の `choose`・`:259-265` 付近）: 別名保存のパスが空のとき、`self.save_as_aborted` なら `cancel()` を呼ばずに `dialog.destroy()` だけする（`result["action"]` の初期値 `DEPENDENCY_ABORTED` のまま返る・R8）。そうでなければ従来どおり `cancel()`。

### テスト（新規 `tests_ui/test_destination_kind_review_fixes.py`・既存テストの途中に差し込まない）

手本は `tests_ui/test_child_save_as_destination_kind.py`（SimpleNamespace の app + 実際の `ConfigPaths`）と `tests_ui/test_destination_kind_confirm.py`。項目:

1. R7: `needs_kind_confirmation(SaveDestinationKind(False, (), True), <どの種類でも>)` が True。`config.json` を種類の決まらないフォルダの実ファイルへのシンボリックリンクにして、リンク先を Export で選ぶと確認が出て、message が `startup_only` の文言（リンクが作れない環境は skipTest）（§7-18）
2. R6: E4（キーマップの名前を付けて保存）で `config_root/config.json`（実在）を選ぶと、message に起動設定の文言が入る
3. R8: `ask_choice` が `"abort"` を返すと `ask_save_destination` が `"abort"`・`confirm_save_destination` が False
4. R8・E3b: `confirm_trigger_set_dependency` の中で別名保存を選び、確認が `"abort"` → 戻り値が `DEPENDENCY_ABORTED`。確認が `"cancel"` → 戻り値が `""`（依存の確認のキャンセル）。ダイアログは `_create_dependency_dialog` を差し替えるか、`choose` を直接呼べる形でよい（実際の Toplevel を待たない）（§7-19・§7-20）
5. E3c（`confirm_recalculated_overwrite` で「別名保存」→ 確認の `"cancel"`）→ `None`。E3d（`KeymapSetChildSaveCollector._recalculated_save_as_choices`）で確認の `"cancel"` → `None`（§7-20）
6. E3a: `_confirm_actions(dialog, rows, choice_vars, result)` で別名保存の行の確認が `"cancel"` → `dialog.destroy` が呼ばれず `result` が変わらない（行の選択ダイアログに戻る）。キーマップの個別保存（`KeymapFileIo` の `_collect_keymap_save_plan`）とトリガーセットの個別保存（`TriggerSetFileIo` の該当メソッド）で `ask_child_save_actions` が `None` を返すと保存本体へ進まないこと（書き込みなし）（§7-20）
7. 未使用ファイルの整理の前の保存（`orphan_sweep_io.py:89` 付近の `_save_before_sweep`）で `save_as` の確認が `"cancel"` → 整理へ進まない（§7-20）

### 設計メモ / 制約

- `save_as_aborted` は `_ask_save_as_path` の直前の呼び出しの結果だけを表す（呼ぶたびに上書き）。
- 既存の `confirm_save_destination` の呼び出し元（`keymap_set_io.py`・`keymap_file_io.py`・`trigger_set_file_io.py`・`sequence_file_io.py`・`io_dialogs.py`）は変えない。
- 既存テストの期待値は変えない。

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§2 R6〜R8・§4・§7 の 18〜20）
2. `keyseq/presentation/config_paths.py:1-50`・`keyseq/presentation/controllers/config_io/destination_kind_confirm.py`（全体・編集対象）
3. `keyseq/presentation/controllers/config_io/child_save_dialog.py`（`:25-45`・`:170-350`・編集対象）
4. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:290-310`（E3d）・`orphan_sweep_io.py:80-100`・`keymap_file_io.py:145-170`・`trigger_set_file_io.py:160-190`
5. `tests_ui/test_child_save_as_destination_kind.py`・`tests_ui/test_destination_kind_confirm.py`（手本）

## 含まない

- 同じパスかの判定の application との共用（`/refactor_check` の候補・保留）
- 正本反映（task_06）

## 確認

- verifier（Mac: `../../../.venv/bin/python`。tests_ui はモジュール指定・1 本ずつ・300 秒）:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest tests_ui.test_destination_kind_review_fixes -v`
  - `tests_ui.test_destination_kind_confirm`・`tests_ui.test_individual_save_destination_kind`・`tests_ui.test_child_save_as_destination_kind`・`tests_ui.test_child_save_dialog`・`tests_ui.test_save_nearby_relocation_rows`・`tests_ui.test_orphan_sweep_flow`・`tests_ui.test_config_io_characterization`・`tests_ui.test_config_io_characterization_keymap_set_startup`
  - `python -m unittest tests.test_config_paths_folder_kind`・`python -m unittest discover -s tests`

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 の目視項目にまとめて実施（ユーザー）。
