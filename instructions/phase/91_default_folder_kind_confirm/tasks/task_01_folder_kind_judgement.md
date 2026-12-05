# task_01_folder_kind_judgement

## 目的

暫定 70 §3（R1〜R4 を含む）の「保存先のフォルダの種類の判定」を、`ConfigPaths` の 1 つの関数として作る。
確認ダイアログ・入口への組み込みはしない（判定と判定結果から確認の要否を出すところまで）。
**presentation 限定（`keyseq/presentation/config_paths.py`）・application は facade に `ConfigService.quarantine_root` の委譲 1 つだけ追加（2026-12-05 追補: presentation は `config_service` の内部モジュールを import できない契約〔`tests/test_config_service_contracts.py` R2〕のため）・domain 不変・スキーマ不変・文言キーなし**。

## 対象範囲（presentation 限定・`config_paths.py` への追加と新規テスト 1 ファイル）

### `keyseq/presentation/config_paths.py`

1. **種類の定数**（モジュール定数・文字列）: `FOLDER_KIND_KEYMAP_SET = "keymap_set"` / `FOLDER_KIND_KEYMAP = "keymap"` /
   `FOLDER_KIND_TRIGGER_SET = "trigger_set"` / `FOLDER_KIND_SEQUENCE = "sequence"` / `FOLDER_KIND_PROFILE_PRESET = "profile_preset"` /
   `FOLDER_KIND_SHARED_PRESET = "shared_preset"` / `FOLDER_KIND_KEYLAYOUT = "keylayout"` / `FOLDER_KIND_EXPORT = "export"`（保存する種類としてだけ使う。どのフォルダにも割り当てない）
2. **判定結果**（frozen dataclass・モジュールに置く）:
   ```python
   @dataclass(frozen=True)
   class SaveDestinationKind:
       app_folder: bool            # アプリの設定フォルダに当たった
       kinds: tuple[str, ...]      # 当たった種類別の既定のフォルダの種類（重複なし・下の「既定のフォルダ」の列挙順）
       startup_file: bool          # 選んだファイルが今読んでいる起動設定そのもの
   ```
3. **`ConfigPaths.classify_save_destination(self, path: str, *, base_keymap_set_path: str = "", include_legacy_settings: bool = False) -> SaveDestinationKind`**
   - `path` = ファイル選択が返した生のパス（正規化・差し替えをしない）。空なら全部 False / 空。
   - 判定するフォルダ = `os.path.dirname(os.path.abspath(path))`（直接の親だけ）。
   - **既定のフォルダ**（親フォルダと「同じフォルダ」なら、その種類を `kinds` に入れる。複数当たればすべて）:
     - `preferred_keymap_sets_dir()` → keymap_set / `preferred_keymaps_dir()` → keymap / `preferred_trigger_sets_dir()` → trigger_set /
       `preferred_sequences_dir()` → sequence / `<config_root>/user/hotkey_presets` → profile_preset / `<config_root>/user/hotkey_presets/global` → shared_preset /
       `resolve_keylayout_dir()` → keylayout（実際に使う方 1 つだけ）
     - `base_keymap_set_path` が空でなければ、その親フォルダの `keymaps` → keymap / `trigger_sets` → trigger_set / `sequences` → sequence（R2）。
       相対なら `resolve_keymap_set_path(base_keymap_set_path)` で解決する。
   - **アプリの設定フォルダ**（どれかに当たれば `app_folder = True`）:
     - 親フォルダが `config_root` と同じ / `user_root` と同じ
     - 親フォルダが `self._config_service.quarantine_root(config_root)`（facade の委譲。内部モジュールを直接 import しない）と同じ、**またはその下**（R1）。
       「下」の判定は親フォルダから祖先をたどり、どれかが quarantine のフォルダと「同じフォルダ」か（大小文字違い・リンクも当てるため。`is_path_within` だけに頼らない）
     - `include_legacy_settings=True` のときだけ、親フォルダが `legacy_settings_dir()` と同じ（R4・E2 用）
   - **`startup_file`**: `path` と `resolve_startup_path()` が「同じファイル」なら True（R4）。
   - **「同じフォルダ / 同じファイル」の判定**（private 関数 1 つ・ファイルにもフォルダにも使う）: 正本 §5.8.3 の同じファイルの判定と同じ手法 =
     `canonical_path` が等しい → `canonical_path(os.path.realpath(...))` が等しい → 両方あれば `os.path.samefile`（`OSError` は False）。
     比較は `self._config_service.canonical_path(..., self.config_root)` 経由。手本は `keyseq/application/config_service/save_plan_execution.py:634-644`（private のため import せず、同じ手順を `config_paths.py` に書く）。
4. **`needs_kind_confirmation(result: SaveDestinationKind, saving_kind: str) -> bool`**（モジュール関数・純関数）（R3）:
   - `result.app_folder` → True
   - `result.kinds` が空 → False
   - `saving_kind in result.kinds` → False、それ以外 → True（`saving_kind == FOLDER_KIND_EXPORT` は常にここで True）
   - `startup_file` はこの関数の判定に使わない（文言の追加だけに使う・task_02）

### 新規 `tests/test_config_paths_folder_kind.py`

`tests/test_config_paths.py:12-28` の setUp（tempfile・`ConfigService(JsonRepository())`）に倣う。**既存の `tests/test_config_paths.py` は変更しない**。
フォルダを実際に作ってから判定する（`samefile` を通すため）。項目:

1. `user/` の既定のフォルダ 7 つのそれぞれ → その種類 1 つ・`app_folder` False（暫定 70 §7-4）
2. 既定のフォルダのさらに下（例 `user/keymaps/sub/a.json`）→ 空・False（§7-6）
3. 既定でない任意のフォルダ（tempfile の別ディレクトリ）→ 空・False（§7-3）
4. 基準の構成セット `X/set.json` を渡すと `X/keymaps`・`X/trigger_sets`・`X/sequences` が当たる。渡さないと当たらない（§7-5・R2）
5. `config_root` 直下・`user/` 直下・`quarantine/` 直下・`quarantine/<id>/`・`quarantine/<id>/sub/` → `app_folder` True（§7-11・R1）
6. 旧 `settings/` は `include_legacy_settings=True` のときだけ `app_folder` True（R4）
7. `startup_file`: `config_root/config.json` を作ると True・別名のファイルは False。旧位置 `settings/startup.json` だけがあるときはそちらで True（R4・`resolve_startup_path` に従う）
8. キーレイアウト: `user/keylayout` が無く `<base_dir>/keylayout` があるときは旧位置が当たり、`user/keylayout` は当たらない
9. シンボリックリンクで 1 つの実体が 2 種類に当たる（`user/keymaps` を `user/sequences` へのリンクにする）→ `kinds` に両方。リンクが作れない環境は `skipTest`（§7-13・R3）
10. 大小文字だけ違うパス（`user/KEYMAPS/a.json`）: ファイルシステムが大小文字を区別しないときだけ keymap が当たる（区別する環境では `skipTest`。判定は tempfile で `os.path.exists` を大小文字を変えて確かめる）（§7-13）
11. `needs_kind_confirmation`: app_folder → True / 空 → False / 同じ種類が含まれる → False / 含まれない → True / export は種類のあるフォルダで常に True（R3）

### 設計メモ / 制約

- 判定は I/O として `os.path.exists` / `realpath` / `samefile` だけ使う（書き込みなし）。UI・tkinter に依存しない。
- 入口ごとの規則（どの入口が `include_legacy_settings` を立てるか・基準の構成セットに何を渡すか）は書かない（task_02〜04）。
- `config_paths.py` は現在 124 行。追加後もおおむね 300 行以内に収める。
- 既存のメソッド・挙動は変えない。

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§2・§3。§4 は needs_kind_confirmation の条件のみ）
2. `keyseq/presentation/config_paths.py`（全体・編集対象）
3. `keyseq/application/config_service/save_plan_execution.py:634-644`（同じファイルの判定の手本）
4. `keyseq/application/config_service/__init__.py:830-845`（`canonical_path`・`is_path_within`）
5. `keyseq/application/config_service/quarantine.py:14`・`:126-127`（`QUARANTINE_DIR_NAME`・`quarantine_root`）
6. `tests/test_config_paths.py:1-40`（テストの setUp の手本）

## 含まない

- 確認ダイアログ・文言（`ja.json` / `en.json`）・表示名（task_02）
- 入口への組み込み: E1・E2（task_02）/ E4〜E7（task_03）/ E3a〜E3d と基準の構成セットの受け渡し（task_04）
- 正本 `spec_detail/`・`codebase_map.md` の更新（task_06）
- idea_86（予約を種類をまたいで持つ）

## 確認

- verifier（Mac: `../../../.venv/bin/python`）:
  - `python -m compileall -q keyseq tests`
  - `python -m unittest tests.test_config_paths_folder_kind -v`（上の 11 項目が pass。skip は環境要因のものだけ・件数と理由を報告）
  - `python -m unittest tests.test_config_paths -v`（既存が pass のまま）
  - `python -m unittest discover -s tests`（全体が pass。既存の失敗があれば今回の変更との関係を切り分け）
- 差分の直読み: 変更が `config_paths.py` と新規テスト 1 ファイルだけであること

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視なし（UI 変更なし。目視は task_05 でまとめて実施）。
