# task_02_vacated_paths

## 目的

離れたパスの記録 V（runtime データの直下の内部キー）を持ち、子が source_path から離れる・親との結び付きが切れる箇所すべてで V に足す。保存の成功後に V を掃除する関数も用意する。
根拠は [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.2・§3.7 後半。
**application が主・presentation は V に足す関数の呼び出しを足すだけ**。照合（V* の判定・D との照合）と、保存の成功後に掃除を呼ぶ配線は task_03。JSON スキーマ・文言キーは変えない。

## 対象範囲（application の新規モジュール + 呼び出しの追加）

### 新規 `keyseq/application/config_service/vacated_paths.py`

- 内部キーの名前は `ConfigService.INTERNAL_VACATED_PATHS = "_vacated_paths"`（`keyseq/application/config_service/__init__.py:62` の `INTERNAL_LEGACY_TRIGGER_SET` の隣に定義）。値は runtime データの直下の `list[dict]`。各要素は `{"path": str, "kind": str, "parent_path": str}`（`path`・`parent_path` は `service.resolve_config_path` で解決したパス・`kind` は `save_plan.CHILD_*`）。
- データ型 `VacatedPath(path, kind, parent_path)`（`@dataclass(frozen=True)`）と、次の関数を置く（名前は目安。関数は 30 行程度まで）:
  - `vacated_entries(service, runtime) -> tuple[VacatedPath, ...]`: V を読む（無い・壊れた要素は飛ばす）。
  - `record_leave(service, runtime, *, path, kind, parent_paths, config_root)`: `path` が空なら何もしない。`parent_paths` の空でない各要素について `(path, kind, parent)` を足す。同じ組（`service.canonical_path` で比べる）は重ねない。
  - 親のファイルの候補（暫定 72 §3.2。**離れる直前の値**で求める）:
    - `keymap_parents(keymap_set_path) -> tuple[str, ...]`: 開いている構成セットのファイル（空なら空）。
    - `trigger_set_parents(service, runtime, *, holder_keymaps, keymap_set_path, config_root)`: `holder_keymaps` の各キーマップの `INTERNAL_KEYMAP_SOURCE_PATH`・V の種類がキーマップの `path` すべて・`keymap_set_path`。
    - `sequence_parents(service, runtime, *, trigger_set_source)`: `trigger_set_source`・V の種類がトリガーセットの `path` すべて。
  - `rows_leaving(service, before, after, config_root) -> list[dict]`: `before` の行のうち、`INTERNAL_SEQUENCE_SOURCE_PATH` が空でなく、`after` のどの行の同じキーの値とも `canonical_path` が一致しないもの（同じ source_path の行が残るなら離れたとみなさない＝編集で行の dict が替わる場合・共有ファイルの片方を消す場合に足さない）。
  - `prune(service, runtime, chain, config_root)`: `chain` は task_01 の `DiskReferenceChain`。`chain.root_read` が偽なら何もしない。各要素 `(X, k, F)` について、次のどちらかなら消す（暫定 72 §3.2「消す時」）:
    - F（比較用表記）が `chain.read_files` にあり、`chain.references` に `parent_path` が F で `path` が X の参照が無い。
    - F が `chain.reached_files`（下の追加フィールド）に無い。
    それ以外（F の手前が読めず辿れなかった・F が読めなかった）は残す。

### `keyseq/application/config_service/disk_reference_chain.py`（追加のみ）

- `DiskReferenceChain` に `reached_files: frozenset[str]` を足す: 鎖で参照されたファイル（根・書くファイル・読めなかったファイルを含む、辿った参照の `path` すべてと根）の `service.canonical_path`。既存のフィールドと挙動は変えない。`tests/test_disk_reference_chain.py` に `reached_files` のテストを末尾に足す（読めなかったファイルが含まれ、参照されていないファイルが含まれない）。

### `keyseq/application/config_service/__init__.py`

- `INTERNAL_VACATED_PATHS` を定義する。Export などで内部キーを除く `_sanitize_runtime_for_storage`（`:557-575`。`INTERNAL_LEGACY_TRIGGER_SET` を `pop` している箇所）で V も除く。

### V に足す呼び出し（離れる・結び付きが切れる箇所すべて。暫定 72 §3.2「足す時」）

いずれも **source_path を書き換える・要素を消す・結び付きを替える直前の値**で、上の関数を呼ぶ。保存は**成功した後**だけ足す（失敗した保存では V を変えない）。

1. 構成セットの保存（§5.8.10 の移す子を含む）: `save_plan_execution.apply_saved_child_paths`（`:647-685`）。書いた子のうち source_path が変わるものについて、変わる前の値で足す（キーマップ = `keymap_parents`、トリガーセット = その実体のメンバー全員を `holder_keymaps`、出力シーケンス = その実体の変わる前の source_path）。
   この関数は開いている構成セットのパス（保存前の値）を知らないので、引数 `keymap_set_path: str = ""` を足し、呼び出し元から渡す（呼び出し元 = `save_plan_execution.py:217`〔`_apply_runtime_save_state`〕・`keymap_save_plan.py:137`）。
   **注意**: `:217` は入力の `data` ではなく正規化した写し `normalized`（`_restore_input_parent_refs` → `ensure_config_compatibility`）に対して呼ばれ、保存はこの写しを runtime として返す。
   写しが直下の未知のキーを落とす場合でも、**入力の V を写しへ引き継いでから**足すこと（保存の後に presentation が受け取る runtime に、前からの V と新しく足した組の両方が残る）。個別のキーマップ保存（`keymap_save_plan.py:137`）の `runtime_data` が写しか本体かも確かめ、同じく V が残るようにする。
2. 個別のトリガーセット保存: `keyseq/presentation/controllers/config_io/trigger_set_file_io.py` の `_save_trigger_set`・`_apply_saved_trigger_set`（`:117-160`）。`previous_path` から変わったときに足す（`holder_keymaps` = 共有の全メンバー）。
3. 個別の出力シーケンス保存: `sequence_file_io.save_sequence_to_path`（`:69-104`）。`previous_source_path` から変わったときに足す（`trigger_set_source` = アクティブなトリガーセットの source_path）。
4. 個別のキーマップ保存: `keymap_file_io.py:110-142`。変わる前の source_path から変わったときに足す（`keymap_parents`）。その保存で配下のトリガーセット・出力シーケンスの source_path も変わるなら（`apply_saved_child_paths` を通るならそちらで足す）、二重に足しても組が同じなので害はないが、漏れが無いこと。
5. キーマップの削除: `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py:340-359`（範囲の削除 `keymap_list_edit.py:93-118` もこの経路を通ることを確かめる）。`keymap_service.delete_keymap` を呼ぶ**前**に:
   - そのキーマップ: `(キーマップの source_path, CHILD_KEYMAP, keymap_parents)`。
   - そのキーマップ → トリガーセットの結び付き: `(トリガーセットの source_path, CHILD_TRIGGER_SET, trigger_set_parents(holder_keymaps=[このキーマップ]))`（他のメンバーが残っていても足す・X1）。
   - 他のメンバーが残らないなら、行すべて: `(行の source_path, CHILD_SEQUENCE, sequence_parents(trigger_set_source=トリガーセットの source_path))`。
6. トリガー行の削除（単一・範囲）: `keyseq/presentation/controllers/trigger_panel/effective_row_transition.py` の `apply_effective_row_transition`（`:22-35`）で、`apply()` が成功した後に `rows_leaving(before, after)` の各行について足す（`trigger_set_source` = アクティブなトリガーセットの source_path）。単一の削除（`trigger_row_edit.py:164-184`）・範囲の削除（`trigger_list_edit.py:47-62`）・貼り付けはすべてこの関数を通る（貼り付けは行を足すだけなので何も足さない）。
7. トリガーセットの個別読込: `trigger_set_file_io._apply_loaded_trigger_set`（`:249-293`）。アクティブなキーマップの結び付きが前の実体（`previous_path` が空でなく、新しいパスと違う）から替わるとき、`set_active_triggers` の**前**に:
   - `(previous_path, CHILD_TRIGGER_SET, trigger_set_parents(holder_keymaps=[アクティブなキーマップ]))`（前の実体を他のメンバーが持っていても足す・X1）。
   - 前の実体を持つキーマップがアクティブだけなら、前の実体の行すべても足す（5 と同じ）。
8. 出力シーケンスの個別読込: `sequence_file_io.load_sequence_file`（`:110-129`）。`trigger.update(sequence)` の**前**の行の source_path が空でなく、新しい値と違うとき足す。
9. presentation の呼び出しは `self._app.config_service`・`self._app.data`・`self._app.keymap_set_path`・`self._app.config_root` を使い、application の関数を呼ぶだけにする（presentation に判定を書かない）。

### テスト

- 新規 `tests/test_vacated_paths.py`: `record_leave`（重ねない・空は足さない）/ 3 種の親の候補（V の古いパスが候補に入る）/ `rows_leaving`（削除・同じ source_path の行が残る・dict が替わっても同じ source_path）/ `prune`（F を読めて X の参照が無い → 消す / F が辿られない → 消す / F の手前が読めない → 残す / 根を読めない → 何もしない）/ `apply_saved_child_paths` が変わった子だけ足し、変わらない子は足さない / `save_runtime_data`（構成セットの保存）が返す runtime に、入力の V と新しく足した組の両方が残る / `_sanitize_runtime_for_storage` で V が消える / 構成セットを開き直す（新しい runtime）と V が無い。
- presentation の配線のテスト（`tests_ui/` の既存の該当モジュールの末尾、または新規モジュール）: キーマップの削除・トリガー行の単一の削除と範囲の削除・トリガーセットの個別読込（共有の解除）・出力シーケンスの個別読込・個別のトリガーセット / 出力シーケンス / キーマップ保存で、V に期待どおりの組が足される（受け入れ条件 20・22・23 の V の部分）。失敗した保存では V が変わらない。
- 既存テストの途中に新しいテストを差し込まない（末尾に足すか新規ファイル）。

### 設計メモ / 制約

- V を読む・書くのは `vacated_paths.py` の関数だけ（presentation から直接 `data["_vacated_paths"]` を触らない）。
- 照合（`save_plan_execution._validate_destination_overlaps`・`child_file_io` の検証）は変えない。V を照合に使うのは task_03。
- `prune` は呼ぶ配線を作らない（task_03 が保存の成功後に、照合で使った鎖で呼ぶ）。
- `apply_saved_child_paths` に足す引数以外の公開関数のシグネチャは変えない。
- 既存テストの期待値は変えない。変えないと通らないなら止めて報告する。

## 読むファイル

- [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.2・§3.7・§3.8
- `keyseq/application/config_service/disk_reference_chain.py`（task_01。`DiskReferenceChain` に追加する）
- `keyseq/application/config_service/vacated_paths.py`（新規）
- `keyseq/application/config_service/__init__.py:55-70`・`:550-580`
- `keyseq/application/config_service/save_plan_execution.py:640-690`（`apply_saved_child_paths`）と、その呼び出し元（`grep apply_saved_child_paths`）
- `keyseq/domain/keymap_triggers.py`（`trigger_set_members`・`iter_trigger_sets`・`sequence_rows` など）
- presentation: `controllers/config_io/trigger_set_file_io.py:110-160`・`:245-320`、`sequence_file_io.py:60-135`、`keymap_file_io.py:100-145`、`controllers/keymap_panel/keymap_panel_controller.py:330-365`、`controllers/trigger_panel/effective_row_transition.py`
- 手本のテスト: `tests/test_disk_reference_chain.py`（一時フォルダの組み立て）・tests_ui の個別保存 / 個別読込の既存テスト 1 つ（`grep -l load_trigger_set_file tests_ui` などで選ぶ）

## 含まない

- V* の判定・D との照合・4 つの保存への適用・`prune` の呼び出し・1 段の補いの削除・理由キー（task_03）
- 統合テスト・統合レビュー（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_vacated_paths tests.test_disk_reference_chain -v` が全 pass
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass（新規以外の件数は変わらない）
- 配線のテストを置いた tests_ui のモジュールを**モジュール指定で**全 pass（Mac で tests_ui を通しで流さない）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う。
