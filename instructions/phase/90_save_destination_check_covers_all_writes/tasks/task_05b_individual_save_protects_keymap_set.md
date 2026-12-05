# task_05b_individual_save_protects_keymap_set

## 目的

task_05 の実機目視（macOS）で見つかった穴を直す。「キーマップを名前を付けて保存」で開いている構成セット本体の JSON を保存先に選ぶと、構成セット本体が上書きされた（暫定 69 v0.7 §2・§5.1・受け入れ条件 8f）。
2 つの個別保存（キーマップを保存・トリガーセットを保存）の照合で、開いている構成セット本体のパスと startup（`config.json`）を W に加え、`destination_duplicate` で中止する。
**application（`keymap_save_plan.py`・`child_file_io.py`・`config_service/__init__.py`）+ presentation の配線（`trigger_set_file_io.py`）。JSON スキーマは変えない。文言は足さない（既存の `destination_duplicate`）。**

## 対象範囲

### キーマップを保存（`keyseq/application/config_service/keymap_save_plan.py`）

- `_validate_keymap_save_plan`（`:95-` 付近）の `validate_save_plan` に `additional_destination_paths` を渡す。中身は次の 2 つ。
  - 構成セット本体: `parent_ref`（presentation が `self._app.keymap_set_path` を渡している）を `config_root` で解決したパス。空なら加えない。
  - startup: `service._startup_entry_path(config_root)`。
- `validate_save_plan` の `additional_destination_paths`（`save_plan_execution.py` の構成セットの保存で使っているもの）と同じ判定で、`destination_duplicate` になること。
- 同じ関数の `find_dependency_blocked_parents` の呼び出し（`:101`）には、`reservation_runtime` を渡すかどうかを含め手を入れない（task_05a で presentation 側に渡し済み）。

### トリガーセットを保存（`keyseq/application/config_service/child_file_io.py`・公開面・presentation）

- `save_trigger_set_file` に、開いている構成セット本体のパスを受け取る引数（例: `keymap_set_path: str = ""`・既定値は空で、今と同じく加えない）を足す。公開面の `ConfigService.save_trigger_set_file`（`__init__.py:320-`）にも同じ引数を足して運ぶ。
- `_validate_trigger_set_destinations`（`:183-` 付近）の `additional_destination_paths` に、次の 2 つを加える。
  - 構成セット本体（空でなければ・`config_root` で解決）
  - startup
- `keyseq/presentation/controllers/config_io/trigger_set_file_io.py` の `_save_trigger_set`（`:105-`）が、`keymap_set_path=self._app.keymap_set_path or ""` を渡す。

### テスト（新規 `tests/test_individual_save_protects_keymap_set.py`）

`tests/test_individual_save_reservation.py` の setUp を手本にしてよい。
1. キーマップを保存: 別名保存先に構成セット本体のパスを選ぶ（`parent_ref` = そのパス）。`SavePlanError`（`destination_duplicate` の文言）で中止し、構成セット本体の中身が変わらず、何も書かれない。
2. キーマップを保存: 別名保存先に startup（`config.json`）を選ぶと、同じく中止する。
3. トリガーセットを保存: 別名保存先（トリガーセット本体）に構成セット本体を選ぶと中止する。書く出力シーケンスの別名保存先に構成セット本体を選んでも中止する。どちらも何も書かれない。
4. 構成セットを開いていない（`parent_ref` / `keymap_set_path` が空）ときも、startup との重なりは中止する。通常の上書き保存・別名保存は中止しない（既存テストで足りるなら追加不要）。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` と理由を報告する。スタブ（例: `tests_ui/test_config_io_characterization.py` の `save_trigger_set_file` の呼び出しの記録）に新しい引数を足すだけなら、期待値を変えない範囲で足してよい（足したものを報告する）。
- 関数はおおむね 30 行以内。互換の工夫や未使用の旧関数を残さない。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。
- 個別の「出力シーケンスを保存」（`save_sequence_file`）は扱わない（idea_87）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §5.1（v0.7 の「構成セット本体と startup」）
2. `keyseq/application/config_service/keymap_save_plan.py`（全体・編集対象）
3. `keyseq/application/config_service/child_file_io.py:88-200`（編集対象）
4. `keyseq/application/config_service/__init__.py:218-240`・`:320-331`（公開面）・`:800-801`（`_startup_entry_path`）
5. `keyseq/application/config_service/save_plan_execution.py:100-116`（構成セットの保存の `destinations` の手本）
6. `keyseq/presentation/controllers/config_io/trigger_set_file_io.py:105-120`（編集対象）
7. `tests/test_individual_save_reservation.py:1-60`（テストの手本）

## 含まない

- 個別の出力シーケンスの保存（idea_87）・種類をまたぐ予約（idea_86）
- 実機目視・完了判定前のレビュー（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_individual_save_protects_keymap_set -v` が全件 pass
- `../../../.venv/bin/python -m unittest tests.test_individual_save_reservation tests.test_integration_review_fixes tests.test_per_keymap_bulk_save -v` が全件 pass
- 次をモジュールごとに 1 本ずつ流して全件 pass:
  - `tests_ui.test_individual_save_recheck`
  - `tests_ui.test_integration_review_fixes_ui`
  - `tests_ui.test_config_io_characterization`
  - `tests_ui.test_config_io_characterization_keymap_set_startup`
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_05a 後 = 2388 件 + 新規）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 の手順 2 を個別保存の経路で見直す（ユーザー）。
