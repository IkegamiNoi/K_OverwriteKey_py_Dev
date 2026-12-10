# task_01_application_environment_settings

## 目的

5 つの設定値（`keyboard_layout`・`external_keyboard_layouts`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events`・構成セット全体の `select_before_run`）を、
config.json（`_startup_settings`）から読んで runtime に当てる application の API を作り、構成セット・Import した JSON からは読まない・構成セットの保存 / Export / 旧形式の写しには書かないようにする
（暫定 74 §3・§4 の読む側・§6）。
**application（+ domain の os_adaptation の 2 行）限定。runtime の正規化（`domain/config.py` の `normalize_*`）は変えない。presentation は `install_sample` の呼び出しの引数を外す 1 か所だけ（適用の配線は task_02）。**

## 対象範囲（application 限定・新規 1 モジュール）

### 新規 `keyseq/application/config_service/environment_settings.py`

- 定数 `ENVIRONMENT_SETTING_KEYS = ("keyboard_layout", "external_keyboard_layouts", "keyboard_show_physical_key_labels", "debug_jis_special_key_events", "select_before_run")`。
- `normalize_environment_settings(service, startup_settings: Any, *, config_root: str) -> dict[str, Any]`: 暫定 74 §3 の表どおり、値ごとに判定して 5 つの値の dict を返す。
  - `keyboard_layout`: 文字列で trim 後に空でなければその値・それ以外は `DEFAULT_KEYBOARD_LAYOUT_ID`（登録の有無はここでは見ない。落とすのは presentation の今の処理）。
  - `external_keyboard_layouts`: `split_loading.normalize_external_keyboard_layouts(service, value, config_root=config_root)` を使う（今の §5.5 の規則のまま）。
  - bool の 3 つ: 値が `bool` 型のときだけその値・それ以外（`1`・`"true"`・欠け）は `False`（厳密）。
  - `startup_settings` が dict でなければ全部既定。
- `apply_environment_settings(service, runtime: dict[str, Any], startup_settings: Any, *, config_root: str) -> dict[str, Any]`: 上の値で runtime の 5 キーを上書きして runtime を返す（他のキーは触らない）。

### `keyseq/application/config_service/__init__.py`（`ConfigService`）

- 委譲メソッド `normalize_environment_settings(startup_settings, *, config_root)`・`apply_environment_settings(runtime, startup_settings, *, config_root)`（型注釈つき・既存の委譲と同じ形）。
- `_sanitize_runtime_for_storage`: 写し（`sanitized`）から 5 キーを `pop` する（Export と旧形式の写し〔`save_plan_execution.py:260`〕の両方に効く。戻り値の runtime には影響しない＝写しのため）。

### `keyseq/application/config_service/split_loading.py`

- 構成セットの読込（112-121 行のループ）から `select_before_run`・`keyboard_layout`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events` を外し、123-126 行の `select_before_run` の補正も不要なら外す。
- `_load_runtime_keyboard_layouts_and_hotkey_presets`（150-154 行）で `keymap_set.get("external_keyboard_layouts")` を読まない（runtime の値は `new_base_data()` の既定のまま）。`normalize_external_keyboard_layouts` 関数自体は残す（上の新規モジュールが使う）。

### `keyseq/application/config_service/split_payloads.py`

- `build_keymap_set_payload`（500-540 行）から 5 キーを外す（トリガーごとの `select_before_run`〔603 行〕・出力シーケンスの `select_before_run` は残す）。

### `keyseq/application/config_service/import_adaptation.py`

- `load_import_candidate`: `load_legacy_runtime_data` の結果から 5 キーを `pop` してから `decide_adaptation` に渡す（判定・読み替え・件数・一覧に外部配列が出ない）。

### `keyseq/domain/os_adaptation/adapt.py`

- `_collect` の 141-142 行（`external_keyboard_layouts` の path の収集）を削除する（Import の読込で落とすため使われない）。
  合わせて `keyseq/shared/i18n/locales/ja.json`・`en.json` の `config_io.import_os.location.external_layout`（472 行）を削除する（使う箇所が無くなる。`ItemLocation("external_layout")` の表示の対応表が presentation `controllers/config_io/import_os_adaptation.py` にあればその行も消す）。

### `keyseq/application/config_service/sample_install.py`・`ConfigService.install_sample`

- `install_sample` の引数 `keyboard_layout_id`・`external_layout_path` と 68-70 行を削除（サンプルに配列を入れない）。
- 呼び出し元 `keyseq/presentation/app.py` の `_prepare_first_launch`（436-442 行付近）から 2 つの引数を外すだけ（Welcome で選んだ配列を config.json へ回すのは task_02。それまで初回の配列は入らない＝中間状態として受容）。

### `tests/test_config_service_contracts.py`

- `INTERNAL_MODULE_NAMES` に `"environment_settings"` を足す。

### テスト（追加・修正）

- 新規 `tests/test_environment_settings.py`: 正規化の表（各キーの正常値・不正値〔`1`・`"true"`・空文字・配列でない・要素の不正〕・欠け・dict でない）/ `apply_environment_settings` が 5 キーだけ上書きする。
- 構成セットの保存の payload・Export（`export_runtime_data`）・旧形式の写し（`keep_legacy_copy=True`）に 5 キーが出ない・トリガーごとの `select_before_run` は残る（受け入れ条件 5）。
- 5 キーを持つ構成セットを読んでも runtime の 5 キーは既定のまま（受け入れ条件 5）。
- `load_import_candidate` が 5 キーを落とし、外部配列のパスが判定・読み替え・一覧に出ない（受け入れ条件 7）。
- **保存の戻り値の runtime が 5 キーの値を保つ**（`save_runtime_data` に 5 キーを持つ runtime を渡すと、戻り値の runtime に同じ値が残る・受け入れ条件 8 の application 側）。
- **期待値を変える既存のテスト**（列挙。ほかにも見つけたら同じ趣旨で直し、報告に書く）:
  - `tests/test_config_service.py:50-53`（payload の期待の辞書）・`:103`・`:596-617`（構成セット全体の `select_before_run` の保存 / 読込 → 書かない / 読まないことの確認へ）・`:699-705`（`select_before_run: True` の往復）・`:1040-1050`（payload のキー一覧）・`:1991`（構成セットの `external_keyboard_layouts` の読込）
  - `tests/test_save_plan.py:48-51`・`:102-112`・`:171-181`・`:219`（payload の期待）
  - `tests/test_sample_install.py:59`・`:70-71`・`:102-103`・`:251`（サンプルの配列）
  - `tests/test_os_adaptation_adapt.py:205-224`・`tests/test_os_adaptation_edges.py:90-97`・`:173`（外部配列の読み替え → 対象外になったことの確認へ）
  - `tests/test_disk_reference_chain.py:37`（構成セットの `external_keyboard_layouts`。整理の参照は今のまま〔§6〕なので、読込の runtime ではなく参照の収集を見ているなら変えない）

## 設計メモ / 制約

- `reference_scan.py`（未使用ファイルの整理の参照集合）は**変えない**（暫定 74 §2 Q3・§6）。構成セットのファイルを直接読んでいるので、split 読込の変更の影響を受けない。
- `domain/config.py` の runtime の既定（43-49 行）と正規化（304-322・465 行）は変えない（保存の正規化を通った runtime が値を保つため・暫定 74 §4）。
- `apply_global_defaults` は変えない（5 つの値の適用は task_02 で `App.data` に入れるときに行う）。
- 既存のテストの途中に新しいテストを差し込まない（ファイル末尾かクラスの末尾へ）。編集は apply_patch で行い、Python で編集しない。

## 読むファイル

- `instructions/history/74_settings_out_of_keymap_set.md` §3・§4・§6
- `keyseq/application/config_service/__init__.py`（74-90・195-205・612-660・701-715 行）
- `keyseq/application/config_service/split_loading.py:95-160・549-580`
- `keyseq/application/config_service/split_payloads.py:460-545`
- `keyseq/application/config_service/import_adaptation.py`・`sample_install.py:55-80`
- `keyseq/domain/os_adaptation/adapt.py:125-150`・`keyseq/presentation/controllers/config_io/import_os_adaptation.py`（location の表示）
- `keyseq/domain/config.py:40-70・300-330`

## 含まない

- `App.data` に入れるときの適用・起動・保存の戻り値・起動時に読む構成セットの指定・サンプル設定に戻すの特別扱いの削除・Welcome の配列を `_startup_settings` へ（task_02）。
- 操作の書き込み先を config.json へ替える・失敗の戻し・未保存にしない（task_03）。
- 正本の改訂・codebase_map（task_04）。
- 未使用ファイルの整理の参照集合の変更（スコープ外）。

## 確認

- `..\..\..\.venv\Scripts\python.exe -m compileall -q keyseq tests` が clean。
- 新規 `tests/test_environment_settings.py` と、上に列挙した既存のテストのモジュールが pass。
- `tests` 全体の失敗が既知の 39 件だけ（パス区切りの 9 モジュール）。
- `tests_ui` のうち Welcome / サンプル / Import の流れ（`tests_ui/test_import_os_adaptation_flow.py` ほか、`install_sample` / `external_keyboard_layouts` / `keyboard_layout` を grep して当たるモジュール）が pass、または失敗が task_02 で直す中間状態のものだけ（報告で切り分ける）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて実施。
