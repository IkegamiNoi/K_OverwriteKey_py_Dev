# task_02_application_import_export

## 目的

暫定仕様 73 §3・§4・§8 の application 部分: Export での `source_os` の書き込みと、Import の「読む → `source_os` を取り除く → 判定」「読み替え」の入口を作る（domain は task_01 の `keyseq.domain.os_adaptation`）。
**application 限定（`application/config_service`）。presentation の配線・確認・文言は task_03。既存の `load` / `load_legacy_runtime_data` の挙動は変えない。**

## 対象範囲（application 限定）

### 新規 `keyseq/application/config_service/import_adaptation.py`

- `ImportCandidate`（frozen dataclass）: `data: dict[str, Any]`（読込済み・`source_os` を取り除いた runtime）/ `decision: AdaptationDecision | None`。
- `load_import_candidate(service, path: str, current_os: str) -> ImportCandidate`: `service.load(path)` で読み（正規化と旧形式の移行は今と同じ）、`data.pop("source_os", None)` の値と `current_os` で `decide_adaptation` を呼ぶ。
- `adapt_import_data(data, decision, current_os) -> tuple[dict, AdaptationReport]`: `adapt_runtime` を呼ぶだけ（入力を書き換えない）。
- `apply_export_source_os(payload: dict, source_os: str) -> None`: `parse_source_os(source_os)` が有効なら `payload["source_os"]` に入れ、無効（空・Windows / macOS 以外）なら `payload.pop("source_os", None)`。

### `keyseq/application/config_service/__init__.py`（ConfigService は委譲だけ・新しいロジックを置かない）

- `export_runtime_data(self, path, data, *, source_os: str = "")`: `_sanitize_runtime_for_storage` の結果に `import_adaptation.apply_export_source_os(payload, source_os)` を当ててから保存する（**sanitize 自体には入れない**・旧形式の写しの書き込みでも使われるため）。戻り値は今と同じ（正規化した data）。既定の `source_os=""` では今と同じ書き込み（ただし runtime に `source_os` が残っていても書かない）。
- `load_import_candidate(self, path, current_os)` / `adapt_import_data(self, data, decision, current_os)`: 上の関数への委譲。

### `tests/test_config_service_contracts.py`

- `INTERNAL_MODULE_NAMES` に `"import_adaptation"` を足す（既存の期待の更新）。

### テスト（新規 `tests/test_import_os_adaptation_service.py`）

- Export: `source_os="windows"` / `"macos"` で書かれる・`""`・不正値では書かれない・runtime に別の `source_os` があっても引数の値で上書き / 無効なら消える・戻り値に `source_os` を足さない（runtime を書き換えない）。
- `load_import_candidate`: 返る `data` に `source_os` が無い・`decision` が §4 の表どおり（今と違う `source_os` → `all`・`source_os` 無しで他方の名前を含む → `foreign_only`・含まない → None）・正規化と旧形式の移行が今と同じ（`load` と同じ結果から `source_os` を除いたもの）。
- `adapt_import_data`: domain の結果をそのまま返し、入力を書き換えない。
- 分離保存（構成セットの保存）に `source_os` が出ないこと: runtime に `source_os` を入れて既存の保存の payload の組み立て（`split_payloads`）を通し、キーが無いことを確かめる（手本は `tests/test_config_service.py` の保存系のテスト）。

## 読むファイル

1. `instructions/history/73_import_os_adaptation.md` §3・§4・§8
2. `keyseq/application/config_service/__init__.py:140-200`（`load`・`export_runtime_data`）・`:600-640`（`_sanitize_runtime_for_storage`）
3. `keyseq/domain/os_adaptation/__init__.py`（公開面）
4. `tests/test_config_service_contracts.py:1-20`
5. 手本: `tests/test_config_service.py:690-720`（Export のテスト）・`tests/test_per_keymap_triggers_load.py:340-370`（Import の読込のテスト）

## 含まない

- `import_config` / `export_config` の配線・今の OS の取得・確認・結果の文言（task_03）。
- 正本・codebase_map（task_04）。

## 確認

- `..\..\..\.venv\Scripts\python.exe -m compileall -q keyseq tests` clean。
- 新規テスト・`tests.test_config_service_contracts`・`tests.test_config_service`・`tests.test_per_keymap_triggers_load`・`tests.test_export_default_destination`・`tests.test_os_adaptation_*` pass。
- `tests` 全体: 既知の 39 件以外の失敗が無い。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_04。
