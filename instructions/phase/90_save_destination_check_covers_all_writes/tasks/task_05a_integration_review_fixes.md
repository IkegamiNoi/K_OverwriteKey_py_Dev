# task_05a_integration_review_fixes

## 目的

task_05 の統合レビューで採用した指摘 A〜E を直す（暫定 69 v0.6 §3.6・§4・§5.1・受け入れ条件 8c〜8e）。
**application（`save_plan_execution.py`・`config_service/__init__.py`・`child_file_io.py`）と presentation（`keymap_file_io.py`・`trigger_set_file_io.py`・`individual_save_recheck.py`・`keymap_set_child_save_collection.py`）。JSON スキーマは変えない。文言は足さない。**

## 対象範囲

### A: キーマップを保存の依存の親を、同じ予約で判定する（§5.1）

- `keyseq/application/config_service/save_plan_execution.py:429` の `find_dependency_blocked_parents` と、公開面 `config_service/__init__.py:423` に、`reservation_runtime`（既定値 None = 今と同じ動き）を足す。`build_split_save_payloads` へ渡す（`resolve_child_save_targets:353-` と同じ渡し方）。
- `keyseq/presentation/controllers/config_io/keymap_file_io.py` の `_save_required_trigger_sets`（`:189-`）が `reservation_runtime=self._app.data` を渡す。
- 結果: 編集した出力シーケンスが予約で `_2` 等へずれたら、親のトリガーセットが保存に変わる（行に出ていれば既存の `trigger_set_save_required` で中止する。この挙動は変えない）。

### B・E: トリガーセットを保存の書き込み（`keyseq/application/config_service/child_file_io.py`）

- B: `save_trigger_set_file`（`:88-`）が `build_trigger_set_payloads` へ `used_paths` を渡す。中身は、出力シーケンスの別名保存の明示先を先に使用済みにした集合。`split_payloads._used_save_as_paths(service, plan, config_root, CHILD_SEQUENCE)` と同じ作り方にする。こうすると、表示の保存先（`resolve_child_save_targets`）と書き込みの採番が一致する。
- E: `_individual_sequence_reservations`（`:162-`）では、保存するトリガーセットの行の識別子が `sequence_row_token` で、他のトリガーセットの行の識別子が `compose_sequence_key` になっている。この 2 つが同じ文字列になりうる（例: トークン `X::2`〔キー X の 2 行目〕と、合成キー `X::2`〔トリガーセット X のキー 2〕）。
  - 他のトリガーセットの行には、トークンと衝突しない識別子を使う。予約を外せるのは `release` の呼び出し側が渡すトークンだけなので、外の行は予約の持ち主として残ればよい。
  - 方法は実装者が決めてよい（例: 外の行の識別子をタプルにする / トークンに現れない接頭辞を付ける）。`PathReservations` の型注釈を変えるなら最小限にする。

### C: 個別保存の一覧外の行も元パスの実在で判定する（§3.6）

- `keymap_file_io.py` の `_collect_keymap_save_plan`（`:141-`・`rebuild` 内の `build_save_plan`）と `trigger_set_file_io.py` の `_collect_sequence_save_plan`（`:156-`）の `build_save_plan` に、`original_paths` を渡す。中身は、行の対象 runtime（絞り込み済みの `runtime_data` / `scoped_data`）の子のうち source_path を持つものについて、子の識別子 → config_root で解決したパス。
- 個別保存には移す子が無いので、除外は要らない。識別子の形は `build_save_plan` の targets と同じにする（出力シーケンスは `compose_sequence_key`）。
- 作り方は `keymap_set_child_save_collection._original_source_paths`（`:137-`）を手本にする。2 経路で共有するなら、`individual_save_recheck.py` に関数を 1 つ足す。収集クラスの関数は移さない。

### D: 通知を消すのは §4 の照合だけで再計算に入ったときに限る（§4）

- `keymap_set_child_save_collection.py` の `_recalculate_for_trigger_target`（`:184-`）の通知（`:209` で `relocation is not None` のときだけ出している）を、次の条件のどちらかで出すように直す。
  - 付け替えの保存
  - トリガーセットの保存先の変化（`_trigger_target_changed`）で再計算に入ったとき
- 呼び出しは 2 か所（`:47-66`・`:96-113`）。どちらで再計算に入ったかを引数で渡す。
- 付け替えの無い保存で、`_relocation_targets_changed` だけで再計算に入ったときは通知を空にする（task_03 のテスト `test_default_recalculation_returns_no_notice` はこのまま通る）。

### テスト（新規 `tests/test_integration_review_fixes.py` と `tests_ui/test_integration_review_fixes_ui.py`。分け方は実装者が決めてよい）

1. A（§8-8c）: 同じ名前の出力シーケンスを持つ他のキーマップがある状態で、キーマップを保存する。編集した出力シーケンスが予約で `_2` へずれるとき、`find_dependency_blocked_parents(..., reservation_runtime=全体)` が親のトリガーセットを返す。`reservation_runtime` なしでは返さない場面であることも確かめる。presentation の `_save_required_trigger_sets` 経由でトリガーセットが `ACTION_SAVE` になることも確かめる。
2. B: トリガーセットを保存で、出力シーケンスを別名保存（明示先）にし、別の新しい出力シーケンスの採番がその明示先と同じ名前になる場面を作る。`resolve_child_save_targets` の保存先と、`save_trigger_set_file` が実際に書いた保存先が一致する（中止しない）。
3. E: トークンと合成キーが同じ文字列になる場面（保存するトリガーセットの行がキー X の 2 行目、他のトリガーセット X にキー 2 の行）で、他のトリガーセットの行の予約が外れない（その source_path を新しい行が採番で取らない）。
4. C（§8-8d）: キーマップを保存・トリガーセットを保存の両方で、変更の無い一覧外の出力シーケンスと書く出力シーケンスが同じファイルを共有する。共有相手を先頭に置いても末尾に置いても、共有相手は `ACTION_SKIP` になり、元ファイルの中身は変わらない。
5. D（§8-8e）: 付け替えの無い構成セットの保存で、トリガーセットの保存先が変わって再計算に入ると、戻り値の通知に `recalculated_sequences_notice` が入る。§4 の照合だけのときは空（既存テスト）。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` と理由を報告する。スタブが新しい引数に対応していないだけなら、期待値を変えない範囲で足してよい（足したものを報告する）。
- 関数はおおむね 30 行以内にする。互換の工夫や未使用の旧関数を残さない。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。
- G（非公開関数の呼び出し・再確認の判定の重複ほか）は扱わない（task_06 の `/refactor_check`）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §3.6・§4・§5.1（v0.6 の追記部分）
2. `keyseq/application/config_service/save_plan_execution.py:353-450`
3. `keyseq/application/config_service/__init__.py:380-440`
4. `keyseq/application/config_service/child_file_io.py:88-200`（編集対象）
5. `keyseq/application/config_service/split_payloads.py:55-175`（`_reserve_sources`・`_used_save_as_paths`）・`:440-500`（`build_trigger_set_payloads`）
6. `keyseq/presentation/controllers/config_io/keymap_file_io.py`・`trigger_set_file_io.py`・`individual_save_recheck.py`（編集対象）
7. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:30-215`（D の編集対象と `_original_source_paths` の手本）
8. テストの手本: `tests/test_individual_save_reservation.py`・`tests_ui/test_individual_save_recheck.py`・`tests_ui/test_save_unlisted_rows_and_recheck.py`

## 含まない

- F（種類をまたぐ予約 → idea_86）・G（task_06 の `/refactor_check`）
- 実機目視・フェーズ完了判定前のレビュー（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- 新規テストが全件 pass
- 次をモジュールごとに 1 本ずつ流して全件 pass:
  - `tests_ui.test_individual_save_recheck`
  - `tests_ui.test_save_unlisted_rows_and_recheck`
  - `tests_ui.test_save_nearby_relocation_rows`
  - `tests_ui.test_config_io_characterization`
  - `tests_ui.test_config_io_characterization_keymap_set_startup`
  - `tests_ui.test_keymap_set_save_abort`
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_05 時点 = 2385 件 + 新規）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施（本タスクの後）。
