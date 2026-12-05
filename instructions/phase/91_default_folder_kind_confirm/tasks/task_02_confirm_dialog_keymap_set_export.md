# task_02_confirm_dialog_keymap_set_export

## 目的

暫定 70 §4 の確認ダイアログ（文言・表示名・起動設定の文言 R4）を 1 つの関数として作り、構成セットの入口 E1（名前を付けて保存）と E2（Export）に組み込む。
判定は task_01 の `ConfigPaths.classify_save_destination` / `needs_kind_confirmation` を使う（規則を入口に書かない・§3）。
**presentation 限定（`config_io` の新規モジュール 1 つ・`keymap_set_io.py`・i18n の ja / en）・application / domain 不変・スキーマ不変**。

## 対象範囲（presentation 限定）

### 新規 `keyseq/presentation/controllers/config_io/destination_kind_confirm.py`

- `FOLDER_KIND_LABEL_KEYS: dict[str, str]`（`config_paths.FOLDER_KIND_*` → 文言キー）と `folder_kind_label(kind: str) -> str`（`tr` で引く。`tr` はモジュール定数・import 時に評価しない）
- `confirm_save_destination(app, path: str, saving_kind: str, *, base_keymap_set_path: str = "", include_legacy_settings: bool = False) -> bool`
  - `result = app.paths.classify_save_destination(path, base_keymap_set_path=..., include_legacy_settings=...)`
  - `needs_kind_confirmation(result, saving_kind)` が False → True を返す（確認を出さない）
  - True → `choice_dialog.ask_choice(...)` を**モジュール経由**で呼ぶ（`from keyseq.presentation.controllers.config_io import choice_dialog`・テストで差し替えるため）:
    - title = `config_io.destination_kind.title`
    - message = 本文 + （`result.startup_file` なら）改行 2 つ + `config_io.destination_kind.startup_file`
      - `result.app_folder` → `config_io.destination_kind.app_folder`（`{folder}`・`{saving}`）
      - それ以外 → `config_io.destination_kind.kind_folder`（`{folder}`・`{kinds}`・`{saving}`。`{kinds}` は当たった種類の表示名を `config_io.destination_kind.kind_separator` でつなぐ）
      - `{folder}` = 選んだファイルの親フォルダ（`os.path.dirname(os.path.abspath(path))`）/ `{saving}` = `folder_kind_label(saving_kind)`
    - choices = `[("save", tr("config_io.destination_kind.save")), ("cancel", tr("common.cancel"))]`・`default="cancel"`・`cancel="cancel"`
  - 戻り値 = 押したのが `"save"` か
- 関数はおおむね 30 行以内（本文の組み立ては private 関数へ分けてよい）

### 文言キー（`keyseq/shared/i18n/locales/ja.json` と `en.json` の両方・既存キーの並び〔アルファベット順〕に合わせて挿入）

| キー | ja | en |
|---|---|---|
| `config_io.destination_kind.title` | 保存先のフォルダの確認 | Confirm Save Folder |
| `config_io.destination_kind.kind_folder` | 選んだフォルダ\n\n{folder}\n\nは {kinds} 用の保存先です。{saving} をここに保存しますか？ | The selected folder\n\n{folder}\n\nis the save location for {kinds}. Save the {saving} here? |
| `config_io.destination_kind.app_folder` | 選んだフォルダ\n\n{folder}\n\nはアプリの設定用のフォルダです。{saving} をここに保存しますか？ | The selected folder\n\n{folder}\n\nis used for the app's own settings. Save the {saving} here? |
| `config_io.destination_kind.startup_file` | このファイルは起動設定です。置き換えると次回の起動の設定が変わります。 | This file is the startup settings. Replacing it changes the settings used at the next launch. |
| `config_io.destination_kind.save` | 保存する | Save Here |
| `config_io.destination_kind.kind_separator` | ・ | ,␣（カンマと半角空白） |
| `config_io.destination_kind.kind.keymap_set` | 構成セット | Profile |
| `config_io.destination_kind.kind.keymap` | キーマップ | Keymap |
| `config_io.destination_kind.kind.trigger_set` | トリガーセット | Trigger Set |
| `config_io.destination_kind.kind.sequence` | 出力シーケンス | Output Sequence |
| `config_io.destination_kind.kind.profile_preset` | 構成セット専用プリセット | Profile Preset |
| `config_io.destination_kind.kind.shared_preset` | 共通プリセット | Shared Preset |
| `config_io.destination_kind.kind.keylayout` | キーレイアウト | Key Layout |
| `config_io.destination_kind.kind.export` | Export | Export |

（ui_terms A1・A8・A12・D10 に合わせた語。キーレイアウトの ui_terms への登録は task_06）

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- **E1** `save_as`（`:100-122` 付近）: `filedialog.asksaveasfilename` の直後・`if not path: return False` の後、`save_keymap_set_to` より前に
  `if not destination_kind_confirm.confirm_save_destination(self._app, path, FOLDER_KIND_KEYMAP_SET, base_keymap_set_path=self._app.keymap_set_path): return False`。
  基準の構成セット = 開いている（保存前の）構成セット `self._app.keymap_set_path`（空ならファイルの無い構成セット = 横のフォルダは判定しない）。
  キャンセル時の戻り値はファイル選択のキャンセルと同じ `False`（呼び出し元 `confirm_save_if_dirty`・未使用ファイルの整理の保存も元の操作を中止する）。
- **E2** `export_config`（`:361-377` 付近）: `if not path: return` の後・`export_runtime_data` より前に
  `if not destination_kind_confirm.confirm_save_destination(self._app, path, FOLDER_KIND_EXPORT, base_keymap_set_path=self._app.keymap_set_path, include_legacy_settings=True): return`。
- import は `from keyseq.presentation.controllers.config_io import destination_kind_confirm` と `from keyseq.presentation.config_paths import FOLDER_KIND_KEYMAP_SET, FOLDER_KIND_EXPORT`。

### 新規 `tests_ui/test_destination_kind_confirm.py`

既存の `tests_ui/test_config_io_characterization_keymap_set_startup.py`（`:300-420` 付近の save_as のテスト）の App の作り方・`filedialog.asksaveasfilename` の差し替えに倣う。
`choice_dialog.ask_choice` は `patch.object(choice_dialog, "ask_choice", ...)` で差し替える（実際のダイアログを出さない）。import 直後に `fix_language("ja")`（resume_hints の画面の文言の作法）。項目:

1. E1: 別の種類の既定のフォルダ（`user/keymaps/x.json`）を選ぶ → `ask_choice` が呼ばれる。`"cancel"` → `save_keymap_set_to` が呼ばれず `save_as` は False。`"save"` → `save_keymap_set_to` が呼ばれる（暫定 70 §7-1）
2. E1: 同じ種類（`user/keymap_sets/x.json`）・任意のフォルダ → `ask_choice` が呼ばれない（§7-3）
3. E1: 本確認は保存場所の問いかけより前（`ask_save_location` を差し替え、確認でキャンセルしたとき `ask_save_location` が呼ばれない）（§7-8）
4. E1 を呼ぶ `confirm_save_if_dirty`（未保存あり・`keymap_set_path` が空・`askyesnocancel` は True）で確認をキャンセル → False（元の操作が中止）（§7-2）
5. E2: `user/keymaps/x.json` → 確認が出て、`"cancel"` なら `export_runtime_data` が呼ばれない。任意のフォルダ → 出ない（§7-1・§7-3）
6. E2: `config_root/config.json`（起動設定が実在）を選ぶ → message に起動設定の文言が入る。旧位置 `settings/startup.json` だけがあるとき、それを選ぶと確認が出て起動設定の文言が入る（§7-14）
7. 文言: `folder_kind_label` が 8 種類すべてで ja / en のキーを引ける（キーの欠落が無い）（§7-9）

### 設計メモ / 制約

- 確認は「ファイル選択の直後」にだけ出す。上書き保存（`save_keymap_set`）・初回保存の提案先では呼ばない。
- 既存の tests_ui で E1 / E2 の `asksaveasfilename` を差し替えて、別の種類の既定のフォルダ・アプリの設定フォルダのパスを返しているものがあると、本物の確認ダイアログで止まる。
  §1 の 8 ファイルのうち E1 / E2 を通るテストの戻り値を確認し、当たるなら `choice_dialog.ask_choice` の差し替え（`"save"`）を足す（期待値は変えない）。
- 画面の文言をソースに直書きしない（静的テストがある）。

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§4・§7 の 1〜3・8・9・14）
2. `keyseq/presentation/config_paths.py:1-50`（定数・`SaveDestinationKind`・`needs_kind_confirmation`）と `classify_save_destination` のシグネチャ
3. `keyseq/presentation/controllers/config_io/choice_dialog.py:1-30`（`ask_choice` のシグネチャ）
4. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象。`:40-60`・`:100-125`・`:355-380`）
5. `keyseq/presentation/child_kind_labels.py`（表示名の関数の手本）
6. `keyseq/shared/i18n/locales/ja.json`・`en.json`（`config_io.io_dialogs.*` 付近・挿入位置）
7. `tests_ui/test_config_io_characterization_keymap_set_startup.py:300-420`（テストの手本）

## 含まない

- 個別保存の入口 E4〜E7（task_03）
- 子の別名保存 E3a〜E3d・`_ask_save_as_path` のインスタンスメソッド化・構成セット保存中の基準の構成セット（task_04）
- 確認を出さない保存の網羅テスト（task_04）
- 正本 `spec_detail/`・`ui_terms.md` へのキーレイアウトの登録・`codebase_map.md`（task_06）

## 確認

- verifier（Mac: `../../../.venv/bin/python`。tests_ui はモジュール指定・同時に 1 本）:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest tests_ui.test_destination_kind_confirm -v`（上の 7 項目が pass）
  - `python -m unittest tests_ui.test_config_io_characterization_keymap_set_startup tests_ui.test_config_io_characterization tests_ui.test_keymap_set_history_record tests_ui.test_app_ui_flows -v`（既存が pass のまま・確認ダイアログで止まらない）
  - `python -m unittest discover -s tests`（i18n の静的テスト・ja/en のキーの一致を含む）
- 差分の直読み: 変更が上の 4 ファイル + 新規 2 ファイル（+ 必要なら既存 tests_ui の差し替えの追加）だけであること

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
