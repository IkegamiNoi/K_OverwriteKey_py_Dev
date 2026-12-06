# task_05b_export_default_destination

## 目的

task_05 の実機目視で出た要望（[idea_88](../../../backlog/idea_88_export_dedicated_folder_and_filename.md)）を、暫定 70 v0.6 §10（R9〜R12）・§7 の 21〜26 に沿って入れる。
Export の既定の保存先を `config/user/exports/`・初期のファイル名を `<stem>_export_<YYYYMMDD_HHMM>.json` にし、`user/exports/` を種類 Export の既定のフォルダとして判定に加える。
**application は `ensure_split_config_dirs` だけ・スキーマ不変**。

## 対象範囲

### `keyseq/application/config_service/__init__.py`

- `ensure_split_config_dirs`: 既存の `os.makedirs` の後に `user/exports` を作る。**この 1 つだけ** `OSError` を捕まえ、`logging.getLogger(__name__)` の warning で理由（パスと例外）を残して続ける（R9。同じ名前の通常ファイルは消さない・動かさない）。他のフォルダの扱いは変えない。
- 相対パスの定数 `EXPORTS_RELATIVE_DIR = os.path.join("user", "exports")` を既存の `KEYMAPS_RELATIVE_DIR` 等の並びへ。

### `keyseq/presentation/config_paths.py`

- `FOLDER_KIND_EXPORT` は既存のまま使う。
- `preferred_exports_dir()` = `os.path.join(self.config_root, "user", "exports")`（`preferred_sequences_dir` の隣）。
- `classify_save_destination` の `folders` に `(self.preferred_exports_dir(), FOLDER_KIND_EXPORT)` を足す。`needs_kind_confirmation` は**変えない**（R10。E2 だけの分岐を作らない）。
- `suggest_export_dialog_dir()`: `preferred_exports_dir()` がフォルダならそれ、なければ `user_root` がフォルダなら `user_root`、なければ `base_dir`（今の `export_config` の規則）。
- `suggest_export_filename(current_keymap_set_path: str, now: datetime) -> str`: `stem` = `filename_stem(current)`（空なら `"keymap_set"`）の先頭 100 文字（R12）→ `f"{stem}_export_{now.strftime('%Y%m%d_%H%M')}.json"`。

### `keyseq/presentation/app.py`

- `suggest_keymap_set_dialog_dir` の並び（`:821-826`）に、`self.paths` へ委ねる `suggest_export_dialog_dir()` と `suggest_export_filename(now)` を足す（`keymap_set_path` は既存と同じ取り方）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `export_config`（`:367`）: `initialdir=self._app.suggest_export_dialog_dir()`・`initialfile=self._app.suggest_export_filename(_now())`。`_now()` はモジュールの関数（`datetime.now()` を返す。テストで差し替える）。他は変えない。

### テスト

- 既存の期待値の変更: `tests/test_config_service.py:2970-2990`（`EnsureSplitConfigDirsTest` の一覧に `user/exports` を足す）。
- 新規 `tests/test_export_default_destination.py`（`tests/test_config_paths_folder_kind.py` を手本に実際の `ConfigPaths` と一時フォルダ）:
  1. `user/exports/` の判定が `kinds == (FOLDER_KIND_EXPORT,)`・`app_folder` False。Export で置くと `needs_kind_confirmation` False、キーマップ等で置くと True（§7-24）
  2. 起動設定のリンク先が `user/exports/` にある（シンボリックリンク・作れなければ skipTest）→ Export でも True（R10）。`user/exports/` が `quarantine/` の下を指すリンク → `app_folder` True（R10）。`user/exports/` が `user/keymaps/` へのリンク → kinds に両方・キーマップで False・出力シーケンスで True（§3 のまま）
  3. `suggest_export_filename`: 保存済み（`.../default.json` → `default_export_20261206_1530.json`）・ファイルなし（`""` → `keymap_set_export_...`）・stem が 150 文字 → 先頭 100 文字（§7-22・26）
  4. `suggest_export_dialog_dir`: exports あり → exports / exports が通常ファイル → `user_root` / `user_root` も無い → `base_dir`（§7-23）
  5. `ensure_split_config_dirs` を実際に呼ぶ: `user/exports` と同じ名前の通常ファイルがあっても例外にならず、他のフォルダはでき、ファイルはそのまま（§7-25）
- 新規 `tests_ui/test_export_default_destination.py`（`tests_ui/test_destination_kind_confirm.py:147` 付近を手本）:
  6. `export_config` が `asksaveasfilename` へ渡す `initialdir` / `initialfile`（`_now` を固定）。保存済み・ファイルなしの両方（§7-22）
  7. Export で `user/exports/x.json` を返すと確認（`ask_choice`）が呼ばれず書き出される。キーマップの名前を付けて保存（E4）で `user/exports/x.json` を返すと確認が出て、message に Export の表示名が入る（§7-24）

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§3・§4・§7 の 21〜26・§10）
2. `keyseq/application/config_service/__init__.py:37-50`・`:607-619`
3. `keyseq/presentation/config_paths.py`（`:1-50`・`:56-92`・`:124-135`・`:175-220`）・`keyseq/presentation/app.py:820-830`
4. `keyseq/presentation/controllers/config_io/keymap_set_io.py:1-40`・`:360-390`
5. 手本: `tests/test_config_paths_folder_kind.py`・`tests/test_config_service.py:2965-2995`・`tests_ui/test_destination_kind_confirm.py`

## 含まない

- Import の初期フォルダ・`user/exports/` の整理・既存の Export 済みファイルの移動・未使用ファイルの整理の走査先への追加（§8）
- 確認の文言の変更（R11）・正本反映（task_06）
