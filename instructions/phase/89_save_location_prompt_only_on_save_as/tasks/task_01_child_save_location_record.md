# task_01_child_save_location_record

## 目的

構成セット JSON の最上位キー `child_save_location`（`"nearby"` / `"default"`）について、application 層で**読み取り**と**書き出し**ができるようにする（暫定 68 §3）。
読み取りは上書き保存のときに保存先のファイルから行い（task_02 が呼ぶ）、書き出しは構成セット本体の保存で引数として受け取った値だけを書く。
**application 限定・presentation 不変**。runtime（画面内のデータ）には載せない（`split_loading.py` は変えない）。スキーマは任意キーの追加のみ（後方互換）。

## 対象範囲（application 限定・既存の保存の挙動は既定値で不変）

### 新規 `keyseq/application/config_service/child_save_location.py`

- 定数: `CHILD_SAVE_LOCATION_KEY = "child_save_location"`・`CHILD_SAVE_LOCATION_NEARBY = "nearby"`・`CHILD_SAVE_LOCATION_DEFAULT = "default"`。
- `normalize_child_save_location(value: Any) -> str`: 文字列なら前後の空白を除き、`"nearby"` / `"default"` と**完全一致**（大文字小文字を区別）すればその値、それ以外（文字列でない・他の値・空）は `""`（未記録）。
- `read_child_save_location(service, keymap_set_path: str) -> str`: `service.repository.load_json(keymap_set_path)` で読み、dict ならその `child_save_location` を `normalize_child_save_location` で返す。
  パスが空・ファイルが無い・読めない・壊れた JSON（`OSError` / `ValueError`〔`json.JSONDecodeError` を含む〕）・dict でない は `""`。**この 2 種の例外以外は握りつぶさない**。

### `keyseq/application/config_service/__init__.py`（ConfigService）

- メソッド `read_child_save_location(self, keymap_set_path: str) -> str` を足し、上の関数へ委ねる（presentation〔task_02〕の呼び口）。
- `save_runtime_data` にキーワード引数 `child_save_location: str = ""` を足し、`save_plan_execution.save_runtime_data` へ渡す。

### `keyseq/application/config_service/save_plan_execution.py`

- `save_runtime_data` に `child_save_location: str = ""` を足し、`_build_and_validate_runtime_payloads` へ渡す。
- `_build_and_validate_runtime_payloads` に `child_save_location: str = ""` を足し、`split_payloads.build_split_save_payloads` へ渡す。
- 他の `build_split_save_payloads` の呼び出し（`:327`・`:367`・`:410`・`:428` 付近の preview / 検証の経路）は変えない（既定値 = 書かない）。

### `keyseq/application/config_service/split_payloads.py`

- `build_split_save_payloads` に `child_save_location: str = ""` を足し、`build_keymap_set_payload` へ渡す。
- `build_keymap_set_payload` に `child_save_location: str = ""` を足す。`normalize_child_save_location` した値が空でなければ、返す dict に `"child_save_location": 値` を加える。空なら**キーを出力しない**（既存の出力キーと順序は変えない。新キーは末尾に足す）。

### テスト（新規 `tests/test_child_save_location.py`）

- `normalize_child_save_location`: `"nearby"` / `"default"` / `" nearby "`（trim）→ 値・`"Nearby"` / `"other"` / `""` / `None` / `1` / `True` / `["nearby"]` → `""`。
- `read_child_save_location`（一時フォルダに実ファイルを書いて読む）: 値あり・キー無し・不正値・壊れた JSON・存在しないパス・空のパス・最上位が list の JSON → それぞれ期待値。
- `build_keymap_set_payload`: 引数なし → `child_save_location` キーが無い / `"nearby"`・`"default"` → その値 / 不正値 → キーが無い。
- `ConfigService.save_runtime_data`（一時フォルダの構成フォルダへ実際に保存）: `child_save_location="nearby"` で保存した構成セット JSON にキーがあり値が `"nearby"`・引数なしの保存ではキーが無い・保存後の戻り値の runtime（1 つ目）に `child_save_location` が無い・`ConfigService.read_child_save_location` で書いた値を読める。
  保存の準備は既存テストの手本（`tests/test_save_nearby_relocation.py` の保存の準備）に合わせる。

### 設計メモ / 制約

- **runtime に載せない**: `split_loading.py` の列挙に足さない。`export_runtime_data`・`_sanitize_runtime_for_storage`・`new_base_data` は変えない（runtime にキーが入らないので Export にも出ない）。
- 既存の呼び出し元（presentation・`sample_install.py`）はこの引数を渡さないので挙動は不変（キーを書かない）。
- 書き込み順（子 → 本体 → 起動設定）は変えない。記録は本体の書き込みと同時にだけディスクへ出る（暫定 68 §3）。

## 読むファイル

1. `instructions/history/68_save_location_prompt_only_on_save_as.md` §3（仕様）
2. `keyseq/application/config_service/split_payloads.py:23-80`（`build_split_save_payloads`）・`:489-560`（`build_keymap_set_payload`）
3. `keyseq/application/config_service/save_plan_execution.py:81-110`・`:212-245`（`_build_and_validate_runtime_payloads` と `save_runtime_data` の受け渡し）
4. `keyseq/application/config_service/__init__.py:330-356`（`save_runtime_data`）
5. `keyseq/infrastructure/json_repository.py`（`load_json`）
6. 手本: `tests/test_save_nearby_relocation.py` の冒頭〜最初のテスト（一時フォルダでの保存の準備）

## 含まない

- 上書き保存 / 名前を付けて保存の区別・問いかけの条件・× / Esc の区別・付け替えの値の受け渡し・書く値の決定（task_02）。
- presentation（`keymap_set_io.py`・`keymap_set_child_save_collection.py`）の変更（task_02）。
- 正本 `data_schema.md` / `features.md` の改訂（task_04）。
- 統合確認・目視（task_03）。

## 確認

- verifier（`.venv` の python）で:
  - `-m compileall -q keyseq tests` clean
  - `-m unittest tests.test_child_save_location -v` 全 pass
  - `-m unittest discover -s tests` 全 pass（既存の skip 数は維持）
- 既存の保存の挙動が不変: 引数なしの `save_runtime_data` の構成セット JSON に `child_save_location` が出ないこと（上のテストで確認）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（画面の挙動は変わらない。task_03 でまとめて実施）。
