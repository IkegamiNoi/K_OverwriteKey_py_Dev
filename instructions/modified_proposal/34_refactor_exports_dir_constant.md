# 34_refactor_exports_dir_constant

phase 91 の `/refactor_check` で起票した（2026-12-06）。**挙動は変えない**。状態: **未実施（ユーザー判断待ち）**。

## 判定の根拠

- **M6**: `keyseq/presentation/config_paths.py:136` の `preferred_exports_dir` が `os.path.join(self.config_root, "user", "exports")` と直値で組む。同じ値が同じフェーズで `keyseq/application/config_service/__init__.py:49` に `ConfigService.EXPORTS_RELATIVE_DIR` として定数化されており、フォルダを作る側（`ensure_split_config_dirs`）と判定・初期フォルダの側（`ConfigPaths`）が別の直値になる。片方だけ変えると、作るフォルダと既定のフォルダの判定が黙ってずれる。
- M1・M2・M3・M5 は該当なし。M4 は境界（種類の表示名の辞書・`folders` のタプルは各 1 か所の表）として非該当にし、`deferred_tasks.md` に 1 行残した。
- 抑止の確認: 既存の提案書・`deferred_tasks.md` に `exports` の定数の件は無い。`config_paths.py` の他の既定のフォルダ（`keymaps`・`trigger_sets`・`sequences` 等）も直値だが、phase 91 で触っていない関数のため項目に含めず `deferred_tasks.md` に残した。

## 項目 0: 安全網の確認

- `tests/test_export_default_destination.py`（`preferred_exports_dir`・判定・初期フォルダ・フォルダ作成）・`tests/test_config_service.py` の `EnsureSplitConfigDirsTest`・`tests_ui/test_export_default_destination.py` が phase 91 の末に全件 pass している。追加の特性テストは不要。

## 項目 1: `preferred_exports_dir` を定数から組む

- **対象**: `keyseq/presentation/config_paths.py:135-136`
- **何が問題か**: M6（上記）
- **どう変えるか**: `ConfigPaths` が既に持つ `self._config_service` の定数を使う（新しい import は要らない・依存方向は presentation → application のまま）。

  ```python
  # 変更前
  def preferred_exports_dir(self) -> str:
      return os.path.join(self.config_root, "user", "exports")
  # 変更後
  def preferred_exports_dir(self) -> str:
      return os.path.join(self.config_root, self._config_service.EXPORTS_RELATIVE_DIR)
  ```
- **完了条件**: `../../../.venv/bin/python -m unittest tests.test_export_default_destination tests.test_config_service tests.test_config_paths_folder_kind` が全件 pass・`-m unittest tests_ui.test_export_default_destination` が pass（verifier）
- **リスクと戻し方**: テストの `ConfigPaths` に渡す `config_service` がスタブで定数を持たないと `AttributeError`。既存テストのスタブを `grep "ConfigPaths("` で数えて確かめる。戻すのは 1 行
- **依存**: なし
