# task_01_remove_legacy_copy

## 目的

構成セットの保存で旧形式の写しを書き出す経路を削除する（phase.md）。本番では通らない経路なので、**保存する内容・順序は変わらない**。

## 対象範囲（既存ファイルの変更のみ）

### `keyseq/application/config_service/__init__.py`
- `save_runtime_data`（413・414・426 行）の引数 `keep_legacy_copy` / `legacy_path` と受け渡しを削除
- `LEGACY_CONFIG_RELATIVE_PATH`（51 行）・`_default_legacy_config_path`（892 行）・`resolve_startup_relative_path`（196 行）を削除（この経路だけが使う）

### `keyseq/application/config_service/save_plan_execution.py`
- `_build_and_validate_runtime_payloads`（93・113 行）・`preview_child_payloads`（171〜172 行）・`_write_runtime_payloads`（191 行と 216〜218 行の書き込み）・`save_runtime_data`（248〜249・260・268〜269・284〜286 行）から `keep_legacy_copy` / `legacy_path` / `sanitized_legacy` を削除
- `build_split_save_payloads` へ渡す `legacy_path=""`（368・411・455・472 行）を削除

### `keyseq/application/config_service/keymap_save_plan.py:88`
- `build_split_save_payloads` へ渡す `legacy_path=""` を削除

### `keyseq/application/config_service/split_payloads.py`
- `build_split_save_payloads`（31・53 行）と `build_startup_payload`（535・550〜551 行）の `legacy_path` と、`config_path` を書く分岐を削除。`payload.pop("config_path", None)`（542 行付近）は**残す**

### `keyseq/presentation/controllers/config_io/keymap_set_io.py:201`
- `keep_legacy_copy=False,` を削除

### テスト
- `tests/test_environment_settings.py:163-213`: 写しの部分（`legacy_path`・`keep_legacy_copy`・`legacy_payload`・2 つの一覧の `("legacy copy", …)`）を外し、構成セットと Export の確認は残す。名前は `test_save_and_export_omit_environment_keys_and_preserve_sequence_flag`
- `tests/test_i18n_startup_preservation.py:33,41`: `resolve_startup_relative_path` の Mock と `legacy_path=""` を外す
- `tests/test_save_nearby_relocation.py:210,385`: `legacy_path=""` を外す

### 設計メモ / 制約

- **名前が似た別物を消さない**: `INTERNAL_LEGACY_TRIGGER_SET`・`split_loading.py` と `keymap_set_io.py:342` の `legacy_path`（旧形式のトリガーセットの移行）・`tests/test_config_service.py` などの同名の変数・`_sanitize_runtime_for_storage`（Export が使う）
- 使わなくなった import があれば消す

## 読むファイル

- 上に書いた各ファイルの該当行の前後だけ

## 含まない

- 文書・記録の更新（メインが行う）

## 確認

- verifier: `python -m compileall -q keyseq tests tests_ui` / `python -m unittest discover -s tests`（2658 件・失敗は既知の 39 件だけ）/ `python -m unittest discover -s tests_ui`（1665 件・失敗は既知の 2 件だけ）/ `python -m tests.smoke_app`
- `grep -rnE "keep_legacy_copy|sanitized_legacy|LEGACY_CONFIG_RELATIVE_PATH|_default_legacy_config_path|resolve_startup_relative_path" keyseq tests tests_ui --include=*.py` が 0 件 / `grep -rn "legacy_path" keyseq/application/config_service/{__init__,save_plan_execution,keymap_save_plan,split_payloads}.py` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**・codex-adversarial-reviewer の指摘を整理済み。
- 実機目視は不要（挙動不変）。
- 記録（メイン）: `codebase_map.md:1105`・`deferred_tasks.md:154,199`・decisions_archive/101・decisions.md の索引・current.md・test_baseline.md・session / handoff。`/refactor_check` は挙動不変のデッドコード整理のためスキップ。
