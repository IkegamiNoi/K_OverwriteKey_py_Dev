# task_05c_individual_sequence_save_check

## 目的

個別の「出力シーケンスを保存」に、書き込み前の照合を入れる（暫定 69 v0.8 §5.1「出力シーケンスを保存」・受け入れ条件 8g・idea_87 の取り込み）。
macOS の目視で、出力シーケンスの別名保存が構成セット本体・キーマップ・トリガーセットのファイルを上書きできると分かった。
**application（`child_file_io.py`・`config_service/__init__.py`）+ presentation の配線（`sequence_file_io.py`）。JSON スキーマは変えない。文言は足さない（既存の `destination_duplicate`・`destination_overlaps_unsaved_child`）。**

## 対象範囲

### `keyseq/application/config_service/child_file_io.py`

- `save_sequence_file`（`:42-`）に 2 つの引数を足す。既定値のときは照合をせず、今と同じ動きにする。
  - `runtime_data: dict | None = None`（絞り込み前の runtime 全体）
  - `keymap_set_path: str = ""`（開いている構成セット本体）
- `runtime_data` が渡されたら、`save_json` の前に次の照合を通す。`save_plan_execution._validate_destination_overlaps` を、トリガーセットを保存の `_validate_trigger_set_destinations`（同ファイル）と同じ使い方で呼ぶ。
  - W = 保存先（`resolved_path`）+ 構成セット本体（空でなければ `config_root` で解決）+ startup（`service._startup_entry_path(config_root)`）。payload の側に子は入れず、`additional_destination_paths` で渡す。
    - 保存先が構成セット本体・startup と同じなら、W の中の重複（`destination_duplicate`）として中止する。
    - 確かめること: `_validate_destination_overlaps` が `additional_destination_paths` の要素どうしの重複を見るか。見ないなら、保存先を payload の側（`sequences` に `resolved_path` を持つ 1 要素・`skip` False）に置く。どちらで実装したかを報告する。
  - K = `runtime_data` 全体の子（キーマップ・トリガーセット・出力シーケンス）の source_path（`save_plan_execution.outside_child_source_paths(service, runtime_data, keymap_ids=set(), trigger_set_ids=set())` で集める）。
    - 保存する出力シーケンス自身の source_path（`trigger` の `INTERNAL_SEQUENCE_SOURCE_PATH`）と同じファイル（`_paths_refer_to_same_file` 相当）は K から除く。
    - 保存先が K と重なれば `destination_overlaps_unsaved_child` で中止する。
  - 中止は `SavePlanError` で、何も書かない。
- 関数が 30 行を超えるなら、照合を `_validate_sequence_destination` のような補助関数に分ける。

### 公開面 `keyseq/application/config_service/__init__.py`

- `save_sequence_file` に同じ 2 つの引数を足して運ぶ。

### `keyseq/presentation/controllers/config_io/sequence_file_io.py`

- `save_sequence_to_path`（`:56-`）の `save_sequence_file` の呼び出しに、次の 2 つを足す。
  - `runtime_data=self._app.data`
  - `keymap_set_path=self._app.keymap_set_path or ""`
- 例外は既存の `except Exception` がエラー表示にするので、変えない。

### テスト（新規 `tests/test_individual_sequence_save_check.py`）

`tests/test_individual_save_protects_keymap_set.py` の setUp（構成セットを `save_runtime_data` で作り、`load_runtime_data_from_keymap_set_path` で読み直す・startup を作る）を手本にしてよい。キーマップは 2 つ（それぞれにトリガー 1 つ）にする。
1. 別名保存先に構成セット本体 → `destination_duplicate` で中止。構成セット本体のバイト列が変わらない。
2. 別名保存先に startup → 同じく中止。
3. 別名保存先に他のキーマップのファイル・トリガーセットのファイル・他の出力シーケンスのファイル → `destination_overlaps_unsaved_child` で中止。そのファイルのバイト列が変わらない（subTest でまとめてよい）。
4. 自分の元ファイルへの上書き保存は中止しない。同じ元ファイルを共有する他の行がいても中止しない。
5. 新しいパスへの別名保存は中止しない。`runtime_data` を渡さない呼び出しは今までどおり照合しない。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` と理由を報告する。
- スタブ `tests_ui/test_config_io_characterization.py:338` の `fake_save(path, trigger, *, parent_ref="", config_root="")` に新しい引数（`runtime_data=None, keymap_set_path=""`）を足してよい。期待値は変えない。
- 関数はおおむね 30 行以内。互換の工夫や未使用の旧関数を残さない。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。
- テストで `save_sequence_file` を呼ぶときは、`trigger` に runtime の中のトリガーの dict（読み直した `data` の行）を渡す。出力シーケンスの source_path は `INTERNAL_SEQUENCE_SOURCE_PATH` を `resolve_config_path` で解決する。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §5.1「出力シーケンスを保存（v0.8）」
2. `keyseq/application/config_service/child_file_io.py`（全体・編集対象）
3. `keyseq/application/config_service/save_plan_execution.py:540-615`（`_validate_destination_overlaps`・`outside_child_source_paths`・`_paths_refer_to_same_file`）
4. `keyseq/application/config_service/__init__.py` の `save_sequence_file`
5. `keyseq/presentation/controllers/config_io/sequence_file_io.py:56-75`（編集対象）
6. `tests/test_individual_save_protects_keymap_set.py`（テストの手本）

## 含まない

- 種類をまたぐ予約（idea_86）
- 実機目視・完了判定前のレビュー（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_individual_sequence_save_check -v` が全件 pass
- `../../../.venv/bin/python -m unittest tests.test_config_service tests.test_individual_save_protects_keymap_set` が全件 pass
- `tests_ui.test_config_io_characterization`（54 件）を 1 本で流して全件 pass。`grep -l "sequence_file_io\|save_sequence_file\|save_selected_sequence" tests_ui/*.py` で選んだモジュールも 1 本ずつ流して全件 pass
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_05b 後 = 2392 件 + 新規）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視: macOS で出力シーケンスの別名保存の場面（構成セット本体・キーマップ・トリガーセットのファイルを選ぶ → 中止）を確かめる（ユーザー・task_05）。
