# task_03_sequence_save_cross_kind_check

## 目的

出力シーケンスの個別保存（`ConfigService.save_sequence_file`）の書き込み前の照合で、自分の source_path と同じファイルを指す参照を外すのを**出力シーケンスの参照だけ**に限る。キーマップやトリガーセットのファイルを出力シーケンスとして読み込んで個別に上書き保存したとき、そのファイルを上書きせずに中止する。
根拠は [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §3.6（R1）・§4・§5 条件 9。
**application 限定**（`child_file_io.py` の照合の K）。presentation・domain・JSON スキーマ・文言キーは変えない。照合の本体（`save_plan_execution._validate_destination_overlaps`）と、ほかの呼び出し元（`child_file_io.py:231`・`keymap_save_plan.py:114`）の K は変えない。

## 対象範囲（application 限定・出力シーケンスの個別保存の K のみ）

### `keyseq/application/config_service/child_file_io.py` の `_validate_sequence_destination`（今 78〜96 行）

- 今は `save_plan_execution.outside_child_source_paths(service, runtime_data, keymap_ids=set(), trigger_set_ids=set())` で runtime 全体の子の元パスを種類の区別なく集め、自分の source_path と同じファイルを指すものを**種類を問わず**外している。
- これを次のように変える:
  - キーマップとトリガーセットの元パスは、自分の source_path と同じファイルでも**外さずに K に残す**。
  - 出力シーケンスの元パスだけ、今どおり自分の source_path と同じファイル（`_paths_refer_to_same_file`）なら外す。
- 種類ごとの元パスの集め方は実装者が選んでよい（例: `child_file_io.py` 内で runtime からキーマップ・トリガーセットの元パスと出力シーケンスの元パスを別々に集める / `outside_child_source_paths` に種類で絞る省略可能な引数を足す）。`outside_child_source_paths` を変える場合は、**ほかの呼び出し元 2 か所の結果が変わらない**こと（既定の動作は今のまま）。
- W（保存先 + アプリのファイル）と、中止の判定・文言は今のまま（`_validate_destination_overlaps` に渡す）。

### テスト（新規 `tests/test_individual_sequence_save_cross_kind.py`）

`tests/test_individual_sequence_save_check.py:11-55` の組み立て（構成セットを保存して読み込み、`save_sequence_file` を `runtime_data` 付きで呼ぶ）に合わせる。

1. 条件 9（キーマップ）: あるトリガーの出力シーケンスとして、キーマップのファイルを `load_sequence_file` で読み込んで割り当て、そのパスへ `save_sequence_file`（`runtime_data` = runtime 全体）で上書き保存すると `SavePlanError` になり、キーマップのファイルの中身が変わらない。
2. 条件 9（トリガーセット）: 同じことをトリガーセットのファイルで行うと `SavePlanError` になり、中身が変わらない。
3. 条件 9（出力シーケンスどうし）: 2 つのトリガーが同じ出力シーケンスのファイルを共有しているとき、その一方を同じファイルへ個別に上書き保存すると今どおり成功する（既存の `test_allows_own_source_even_when_shared` と同じ形を、新しいファイルでも 1 件確かめる）。
4. 例外が照合による中止であること（文言キー `application.save_plan_execution.destination_overlaps_unsaved_child` の文言を含むなど、型だけでなく中身も 1 つ確かめる）。

### 設計メモ / 制約

- 期待値を変える既存テストはない。既存テストの期待値・中身は変えない（特に `tests/test_individual_sequence_save_check.py`）。
- `runtime_data` を渡さない古い呼び方（照合しない）は今のまま。

## 読むファイル

- [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §1（R1）・§3.6・§5 条件 9
- `keyseq/application/config_service/child_file_io.py:18-100`（編集対象）
- `keyseq/application/config_service/save_plan_execution.py:617-645`（`outside_child_source_paths`・`_paths_refer_to_same_file`）
- `keyseq/domain/keymap_triggers.py`（`iter_trigger_sets`）・`keyseq/application/save_plan.py`（`sequence_rows`）
- 手本のテスト: `tests/test_individual_sequence_save_check.py`（全体・80 行程度）

## 含まない

- 統合テスト・tests_ui・実機目視（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）
- ディスク上の親の古い参照の保護（idea_84）
- presentation の変更・ほかの個別保存（キーマップ・トリガーセット）の照合の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `-m unittest tests.test_individual_sequence_save_cross_kind -v` が全 pass
- `-m unittest discover -s tests` が全 pass（基準 2435 件 + 新規）
- `-m tests.smoke_app` が OK
- 差分が `child_file_io.py`（と、変える場合の `save_plan_execution.py` の `outside_child_source_paths`）と新規テストだけであること

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う（キーマップのファイルを出力シーケンスとして読み込んで保存すると中止になること）。
