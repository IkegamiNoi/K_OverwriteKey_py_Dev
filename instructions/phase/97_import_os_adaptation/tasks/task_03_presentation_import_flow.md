# task_03_presentation_import_flow

## 目的

暫定仕様 73 §3・§4・§7・§8 の presentation 部分: Import の流れの組み替え（ローカルに読み、判定・確認・読み替えの後で runtime へ入れる）・確認・結果の知らせ・Export での今の OS の書き込み。
**presentation 中心（application は 1 行だけ）。domain 不変・スキーマは task_01 / task_02 のまま。** 通常の読込・起動時の読込は変えない。

## 対象範囲

### 新規 `keyseq/presentation/controllers/config_io/import_os_adaptation.py`（手本: 同フォルダの `destination_kind_confirm.py`）

- `current_os_name() -> str`: `get_backend().platform_key` を `{"win32": OS_WINDOWS, "darwin": OS_MACOS}` で引く（それ以外は `""`）。**`sys.platform` は使わない**（`tests/test_os_backend_boundary.py` で禁止。前例 `keyseq/presentation/help/third_party.py:61`）。
- `confirm_adaptation(decision, current_os) -> bool | None`: `messagebox.askyesnocancel` を出し、はい = True / いいえ = False / キャンセル・× / Esc = None を返す。本文は §4（`decision.inferred` が False =「<OS 名> で作られています」・True =「<OS 名> のキー名を含んでいます」。OS 名は読み替え元 = `decision.source_os`）。
- `format_adaptation_report(report) -> str`: §7 の追記文（件数〔キー名・パス〕と、読み替えなかったものの一覧〔場所・値・理由〕・最大 10 行・超えた分は「ほか N 件」・0 件なら件数だけ）。場所は §7 の書き方（`ItemLocation.kind` ごと: `mapping` / `trigger` / `action`〔行番号〕/ `switch_key` / `stop_key` / `toggle_key` / `external_layout`。キーマップ名は `keymap_label`、空なら `keymap_id`）。理由は reason 定数ごとの文言。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `import_config`: `confirm_save_if_dirty` → ファイル選択 → `config_service.load_import_candidate(path, current_os)` → `decision` が None でなければ `confirm_adaptation`（None = 何もせず戻る〔runtime・未保存の状態・フラッシュを変えない〕/ True = `config_service.adapt_import_data` の結果を使い、結果の文を覚える / False = そのまま）→ **ここで初めて `self._app.data` へ入れる** → 以下今と同じ。成功の `showinfo` の本文は既存の `imported_info` に、読み替えたときだけ `format_adaptation_report` の文を改行して足す。例外は今の Import 失敗の経路のまま（読込・読み替えの例外も同じ try の中）。
- `export_config`: `export_runtime_data(path, self._app.data, source_os=current_os_name())`。

### `keyseq/application/config_service/import_adaptation.py`（1 行）

- `load_import_candidate` の読込を `service.load(path)` から `service.load_legacy_runtime_data(path)` へ（同じ結果。Import の読込の入口を今のまま保ち、既存の tests_ui の差し替えがそのまま効くようにする）。

### 文言 `keyseq/shared/i18n/locales/ja.json` / `en.json`（両方に同じキー・`instructions/common/spec_detail/ui_terms.md` に従う）

- 確認のタイトル・本文 2 種・OS 名 2 種・件数の行・場所 7 種・理由 4 種・「ほか N 件」。キーは `config_io.import_os.*`。ソースに日本語の文字列リテラルを書かない。

### テスト

- 新規 `tests/test_import_os_adaptation_report.py`: `format_adaptation_report` の件数だけ / 一覧あり / 10 行を超えたときの「ほか N 件」/ 場所 7 種・理由 4 種の文 / キーマップ名が空なら id（`tr` の結果で比べる。手本 `tests/test_i18n_test_language_fixed.py` の言語固定の方法）。`current_os_name` の対応（`get_backend` を差し替え）。
- 新規 `tests_ui/test_import_os_adaptation_flow.py`（手本: `tests_ui/test_config_io_characterization_keymap_set_startup.py:790-860` の Import のテスト）: 実ファイル（tempfile に Windows のキー名と `source_os: "windows"` を書いたもの）を `current_os_name` を `"macos"` に差し替えて Import し、
  - はい → runtime が読み替わり・`source_os` が残らず・`showinfo` の本文に件数がある。
  - いいえ → runtime が読み替わらない（元のキー名のまま）・`showinfo` は今の本文だけ。
  - キャンセル（None）→ runtime・`dirty` が変わらず・`clear_individual_hotkey_presets` が呼ばれず・`showinfo` も出ない。
  - 判定が None（他方の名前を含まない・`source_os` 無し）→ 確認が出ない。
  - Export → 書いたファイルに `source_os` が今の OS（差し替えた値）で入る。
- 既存の tests_ui の Import の特性テストは原則変えない（上の application の 1 行で今の差し替えが効く）。失敗するものがあれば、その `ファイル:行` と理由を報告する（勝手に期待値を変えない）。

## 読むファイル

1. `instructions/history/73_import_os_adaptation.md` §3・§4・§7・§8
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py:340-395`（`import_config` / `export_config`）
3. `keyseq/presentation/controllers/config_io/destination_kind_confirm.py`（新規モジュールの形の手本）
4. `keyseq/application/config_service/import_adaptation.py`・`keyseq/domain/os_adaptation/__init__.py`・`adapt.py:19-55`（公開面・`ItemLocation`・reason 定数）
5. `keyseq/presentation/help/third_party.py:55-65`（`get_backend().platform_key`）
6. `instructions/common/spec_detail/ui_terms.md` §2・§3（用語と表記）
7. `keyseq/shared/i18n/locales/ja.json:465-475`（`config_io.keymap_set.*` の並び）
8. 手本テスト: `tests_ui/test_config_io_characterization_keymap_set_startup.py:790-860`・`tests/test_i18n_test_language_fixed.py`

## 含まない

- 正本・codebase_map・凍結・実機目視（task_04）。
- domain の規則の変更（task_01 で完成）。

## 確認

- `..\..\..\.venv\Scripts\python.exe -m compileall -q keyseq tests tests_ui` clean。
- `tests.test_import_os_adaptation_report`・`tests.test_import_os_adaptation_service`・`tests.test_os_backend_boundary`・`tests.test_i18n_test_language_fixed`・`tests.test_no_japanese_ui_literals`・i18n のキーの一致を見るテスト pass。
- `tests_ui.test_import_os_adaptation_flow`・`tests_ui.test_config_io_characterization_keymap_set_startup`・`tests_ui.test_keymap_set_history_record`・`tests_ui.test_destination_kind_confirm`・`tests_ui.test_export_default_destination` pass。
- `tests` 全体: 既知の 39 件以外の失敗が無い。`tests_ui` 全体: 前からの失敗以外が無い（1 回だけ流す）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_04 でまとめて行う。
