# task_04a_integration_review_fixes

## 目的

task_04 の統合レビュー（deep-reviewer D1〜D3・codex-reviewer C1〜C3）と task_01 の reviewer の任意指摘を反映する（ユーザー判断 2026-12-06 = 推奨どおり）。
根拠は [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) v0.6 §3.4（書き込み側の計画に持ち主のキーマップの項目を補う・持ち主の判断をそろえる・文字列でない ID を飛ばす）と §5 条件 5・7。
**application 限定**（`child_file_io.py`・`child_path_reservation.py`）とテスト。presentation・domain・JSON スキーマ・文言キー・照合の本体（`save_plan_execution.py`）は変えない。

## 対象範囲（application 限定 + テスト）

### `keyseq/application/config_service/child_file_io.py`（トリガーセットの個別保存の書き込み側）

- **D1**: `_trigger_set_save_reservations` で作る計画に、持ち主のキーマップの項目を、表示側と同じ規則で補う。表示側の規則（`keyseq/presentation/controllers/config_io/child_save_plan.py:120-132` 付近の既定の項目）: キーマップの元ファイル（`INTERNAL_KEYMAP_SOURCE_PATH` を解決したパス）が存在すれば `ACTION_SKIP`、なければ `ACTION_SAVE`。presentation の関数は呼ばず、同じ規則を application 側で書く。計画にすでに持ち主のキーマップの項目があれば、それを優先する。キーマップのファイルは今どおり書かない。
- **C1・C2**: 予約（`prepare_split_keymaps` の `reservation_runtime`）と照合（`_validate_trigger_set_destinations`）で、保存する構成セットの持ち主の判断がそろうようにする。具体的には次の 2 つが成り立つこと（実現の方法は実装者が選んでよい。例: 書き込み側では予約・照合とも正規化後の runtime を使う / `_reservation_groups` の ID の比較を `normalize_identifier` でそろえる）:
  - キーマップの ID に大文字が混じる正規化前の data で `save_trigger_set_file` を呼んでも、ID が小文字の data で呼んだときと同じ保存先になる（自分の元ファイルを持つ出力シーケンスが `_2` へずれない）。
  - `active_keymap_id` の無い data で直接呼んでも、予約と照合で同じ構成セットを持ち主と見なす（phase 92 の前と同じく、新しいトリガーセットのパスへの保存が中止にならない）。
  - 正規化後の runtime を使う場合は、キーマップ・トリガーセット・出力シーケンスの元パスの内部キーが正規化後も残ることを確かめてから使う（残らないなら別の方法にする）。

### `keyseq/application/config_service/child_path_reservation.py`

- **C3**: `reserve_existing_children` でキーマップの ID を `normalize_identifier` に渡す前に、文字列でない ID の項目を飛ばす（予約の対象にも `active_ids` にも入れない）。

### テスト

- `tests/test_trigger_set_individual_save_cross_kind.py`（このフェーズで作った新規ファイル・末尾に追加）:
  1. D2・D1: presentation の `build_save_plan`（`keyseq/presentation/controllers/config_io/child_save_plan.py`）で作った**実際の表示側の計画**（持ち主のキーマップの項目を含む）で `resolve_child_save_targets` を計算し、その出力シーケンスの保存先と `save_trigger_set_file` の書き込み先が一致する。持ち主のキーマップの元パスを別のキーマップも持っている場合（D1 のずれが出る配置）を含める。
  2. C1: キーマップの ID に大文字が混じる data で呼んでも、出力シーケンスが自分の元ファイルへ上書き保存される（`_2` へずれない）。
  3. C2: `active_keymap_id` の無い data で直接呼んでも、新しいトリガーセットのパスへの保存が中止にならない。
  4. C3: 文字列でない ID のキーマップの項目があっても例外にならず保存できる。
- `tests/test_cross_kind_child_path_reservation.py`（このフェーズで作った新規ファイル）:
  5. D3: 条件 7 の足りない 2 ケースを末尾に追加: (a) 他の種類の子が「別名保存で親が書かれない子」として同じ source_path を持つとき、上書き保存の子はずれず、照合で中止する / (b) トリガーセットの個別保存で、出力シーケンスがキーマップの元パスと同じファイルを持つとき、何も書かずに中止する。
  6. task_01 の任意指摘: test_05 で、例外の型に加えて文言（`destination_overlaps_unsaved_child` などの該当の文言）を 1 つ確かめる。test_01 の `new_kind == CHILD_TRIGGER_SET` の分岐の古いコメント（「Remove the cloned old source metadata」）を実態に合わせて直すか、キーマップの分岐と統合する。

### 設計メモ / 制約

- phase 92 より前からある既存テストの期待値・中身は変えない。このフェーズで作った新規テストファイルは、上の 5・6 の範囲でだけ変えてよい。
- presentation を変えない（`child_save_plan.py` は読むだけ。application から import しない）。

## 読むファイル

- [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §3.4（v0.6 の追記）・§4・§5 条件 5・7
- `keyseq/application/config_service/child_file_io.py:118-240`（編集対象）
- `keyseq/application/config_service/child_path_reservation.py`（全体・編集対象）
- `keyseq/application/config_service/split_payloads.py:24-100`（`prepare_split_keymaps`）
- `keyseq/presentation/controllers/config_io/child_save_plan.py:60-135`（表示側の既定の項目の規則・読むだけ）
- `keyseq/domain/config.py:127-129`（`normalize_identifier`）・`:390-440`（ID の正規化）
- `tests/test_trigger_set_individual_save_cross_kind.py`・`tests/test_cross_kind_child_path_reservation.py`（編集対象のテスト）

## 含まない

- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）
- D4（除外）・D5（`/refactor_check` で扱う）
- idea_84（ディスク上の親の古い参照）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `-m unittest tests.test_trigger_set_individual_save_cross_kind tests.test_cross_kind_child_path_reservation -v` が全 pass
- `-m unittest discover -s tests` が全 pass（基準 2438 件 + 新規）
- tests_ui: `-m unittest tests_ui.test_trigger_set_recheck_keymap_rows tests_ui.test_individual_save_recheck tests_ui.test_individual_save_destination_kind` が pass
- `-m tests.smoke_app` が OK
- 差分が `child_file_io.py`・`child_path_reservation.py` と上の 2 つのテストファイルだけであること

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 の目視項目 1〜4 でまとめて行う。
