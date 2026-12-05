# task_04_individual_save_reservation_and_check

## 目的

個別保存の 2 経路（キーマップを保存・トリガーセットを保存）で、予約と書き込み前の照合に**絞り込み前の runtime 全体**を使う（暫定 69 v0.5 §5.1・受け入れ条件 §8-6）。
他のキーマップの子のファイルを、新しい子が採番で取らない。別名保存先として選んだら中止する。
**application 限定（`keymap_save_plan.py` / `child_file_io.py` / `split_payloads.py` / `save_plan_execution.py` / 公開面の `config_service/__init__.py`）。presentation（全体 runtime を渡す配線・再確認）は task_04b。JSON スキーマ不変。文言の追加なし（task_02 のキーを使う）。**

## 対象範囲（application 限定）

### 予約の元にする runtime（`split_payloads.py`）

- `build_split_save_payloads` に、予約の元にする runtime を受け取る引数を足す（既定値 = None で、渡された runtime を使う〔現状どおり〕）。
  `_reserve_existing_children` とキーマップの予約は、この runtime のすべての子の source_path を予約する。payload を作る対象（行）は従来どおり渡された（絞り込み済みの）runtime。
- 絞り込みの外にいる子は予約を外さない（どの子の action も処理されないため、予約の持ち主として残る = 採番で避ける）。
- `build_trigger_set_payloads` は呼び出し側から予約（`reserved_sources`）を受け取れる既存の引数を使う。

### 照合の K（`save_plan_execution.py`）

- `validate_save_plan`（`_validate_destination_overlaps`）に、payload の外で「書かない子」として K に足すパスを受け取る引数を足す（既定値 = 空。構成セットの保存は渡さない = 現状どおり）。足したパスは task_02 の「書かない子のファイル」（`destination_overlaps_unsaved_child`）と同じ優先順位で照合する。

### キーマップを保存（`keymap_save_plan.py`）

- `save_keymap_with_plan` に、絞り込み前の runtime を受け取る引数を足す（既定値 = None で現状どおり）。渡されたとき:
  - payload の組み立て（`_build_keymap_save_payloads`）に、予約の元としてその runtime を渡す。
  - 照合（`_validate_keymap_save_plan` → `validate_save_plan`）に、絞り込みの外にいる子（キーマップ・トリガーセット・出力シーケンス）の source_path を K として渡す。
- `ConfigService.save_keymap_file`（公開面）にも同じ引数を足して運ぶ。

### トリガーセットを保存（`child_file_io.py`）

- `save_trigger_set_file` は `data`（呼び出し側の全体 runtime）を受け取っている。書く前に次を通す:
  - 予約: `data` の全体から予約を作って `build_trigger_set_payloads` へ渡す（保存するトリガーセットの出力シーケンスで上書き保存のものは自分の予約を外す = task_01 の規則）。
  - 照合: W = トリガーセット本体（`resolved_path`）+ 書く出力シーケンスの保存先、K = 書かない出力シーケンスの source_path + 保存するトリガーセット以外の子（キーマップ・他のトリガーセット・その出力シーケンス）の source_path。`_validate_destination_overlaps` と同じ判定（同じ関数を使えるなら使う）で、重なれば `SavePlanError` で何も書かずに中止する。
  - 保存するトリガーセット自身の元ファイルへの上書き保存（`resolved_path` = 自分の source）は衝突にしない（§3.3）。共有するキーマップどうしは 1 エントリ。

### 予約つきの保存先の解決（task_04b が使う）

- `resolve_child_save_targets`（`save_plan_execution.py`・公開面）に、予約の元にする runtime を渡せる引数を足す（既定値 = None で現状どおり）。task_04b がこれで最終の保存先を計算する。

### テスト（新規 `tests/test_individual_save_reservation.py`）

1. §8-6: キーマップ X を保存。X の子（出力シーケンス）の別名保存先に、**他のキーマップ Y の**出力シーケンスの source_path を選ぶ → `destination_overlaps_unsaved_child` で中止し、何も書かない。
2. §8-6: キーマップ X を保存。X の新しい出力シーケンスが、Y の既存の出力シーケンスと同じ名前でも、Y のファイル名を採番で取らない（`_2` 等へずれる）。Y のファイルの中身が変わらない。
3. トリガーセットを保存: 別名保存先（トリガーセット本体）に他のキーマップのトリガーセットの source_path を選ぶ → 中止・何も書かない。新しい出力シーケンスは他のキーマップの出力シーケンスのファイル名を取らない。
4. 上書き保存（キーマップ・トリガーセットとも自分の元ファイル）・共有トリガーセットの保存は中止しない。
5. 引数を渡さない呼び出し（既存）は従来どおり（既存テストで確認）。

## 設計メモ / 制約

- 既存テストの期待値を変える必要が出たら変えずに `ファイル:行` と理由を報告する（候補: `tests/test_per_keymap_bulk_save.py:1149-1162` の個別保存の `_2` 採番）。
- 関数はおおむね 30 行以内。互換の工夫・未使用の旧関数を残さない。既存の日本語のコメントを書き換えない。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §5・§5.1（`:114-137`）
2. `keyseq/application/config_service/keymap_save_plan.py`（全体・編集対象）
3. `keyseq/application/config_service/child_file_io.py:88-140`（編集対象）
4. `keyseq/application/config_service/split_payloads.py`（予約の部分 `:50-130`・`build_trigger_set_payloads` `:410-470`）
5. `keyseq/application/config_service/save_plan_execution.py`（`validate_save_plan` 〜 `_validate_destination_overlaps`・`resolve_child_save_targets`）
6. `keyseq/application/config_service/__init__.py`（`save_keymap_file`・`save_trigger_set_file`・`resolve_child_save_targets` の公開面）
7. `tests/test_save_destination_overlap.py:1-130`（setUp・`reject` の手本）

## 含まない

- presentation の配線（全体 runtime を渡す）と確認後のずれの再確認（task_04b）
- 個別の別名保存の後の旧パスの保護（idea_84）
- 統合確認・目視（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_individual_save_reservation -v` が全件 pass
- `../../../.venv/bin/python -m unittest tests.test_per_keymap_bulk_save tests.test_save_destination_overlap tests.test_child_path_reservation -v` が全件 pass
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_03 後 = 2379 件）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
