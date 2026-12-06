# task_06_refactor

## 目的

phase 91 の `/refactor_check` で起票した [提案書 34](../../../modified_proposal/34_refactor_exports_dir_constant.md) を実施する（ユーザー判断 2026-12-06「phase 91 で実施」）。**挙動は変えない。**

## 対象範囲

- `keyseq/presentation/config_paths.py`: `preferred_exports_dir`（`:135-136`）を `os.path.join(self.config_root, ConfigService.EXPORTS_RELATIVE_DIR)` にする。先頭に `from keyseq.application.config_service import ConfigService` を足す（他の import の並びに合わせる）。他の関数・直値は変えない。

## 含まない

- 他の既定のフォルダの直値（`deferred_tasks.md`「保存先のフォルダの種類の確認」）・テストの変更（不要）

## 確認

- verifier: `-m unittest tests.test_export_default_destination tests.test_config_service tests.test_config_paths_folder_kind tests.test_config_paths tests.test_first_launch tests.test_layout_controller_registration`・`-m unittest discover -s tests`・`-m unittest tests_ui.test_export_default_destination`・`-m tests.smoke_app`
- reviewer 採用
