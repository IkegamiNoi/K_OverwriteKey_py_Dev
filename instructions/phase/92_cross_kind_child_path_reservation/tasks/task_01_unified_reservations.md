# task_01_unified_reservations

## 目的

構成セットの保存（とそれを通るキーマップの個別保存）で、子の保存先の予約と使用済みの印を 3 種（キーマップ・トリガーセット・出力シーケンス）で 1 つにまとめる。新しい子・移す子の採番が、他の種類の既存の子のパスや別名保存の明示先を取らないようにする。
根拠は [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §3.1〜§3.3 と §4 案 A。
**application 限定**（`keyseq/application/config_service/` の予約・採番）。presentation・domain・JSON スキーマ・文言キーは変えない。照合（`save_plan_execution._validate_destination_overlaps`）も変えない。

## 対象範囲（application 限定・予約と採番のみ）

### `keyseq/application/config_service/save_path_resolution.py`

- 子の識別子を `(種類, キー)` の組（例: `ChildRef = tuple[str, str]`・種類は `save_plan` の `CHILD_KEYMAP` / `CHILD_TRIGGER_SET` / `CHILD_SEQUENCE`）にする。`child_id: str` の引数はこの組に置き換える。
- `PathReservations` を、1 回の保存で 3 種が共有する入れ物にする。持つもの:
  - パス → 予約している子（`ChildRef`）の集合
  - パス → 上書き保存してよい子（`ChildRef`）の集合（今の `overwrite_owners`）
  - **使用済みの印を、印を付けた種類が分かる形**で（パス → 種類の集合、または種類ごとの集合など。形は実装者が決めてよい）
  - 別名保存の明示先だけが付けた印（今の `explicit_only_paths`）も**種類ごとに区別**する
- 判定を次のように分ける（暫定 71 §3.2 の表）:
  - `can_use_source_path`（上書き保存する子が自分の source_path を使えるか）: **同じ種類**の予約と、**同じ種類**が付けた印だけを見る。今の「同じ元パスの上書き保存どうしは先に処理する子が使える」「明示先の印より自分の source_path を優先する」はそのまま。
  - `can_use_path`（採番・移す先。`allocate_unique_*`・`relocated_save_path` から呼ばれる）: **全種類**の予約と印を見る。競合から除くのは自分と、自分が上書き保存の子のときの同じ種類の上書き保存の子だけ（今の規則を種類つきで）。
- `mark_used_path` は印に種類を付ける（引数で種類を受けるか、`ChildRef` から取る）。
- パスの同一性は今どおり `service.canonical_path` の表記で比べる（暫定 71 §3.1 R11・リンク越しは扱わない）。

### `keyseq/application/config_service/child_path_reservation.py`

- 3 種すべての既存の子の source_path を 1 つの `PathReservations` に予約する関数を用意する（`reserve_existing_children` を広げるか置き換える）。キーマップの予約は今 `split_payloads.build_keymap_payloads` 内の `reserve_sources(... CHILD_KEYMAP ...)` で作っているものと同じ内容（絞り込み前の runtime = `reservation_runtime` 全体・`active_ids` は絞り込み後の keymaps）にする。
- 3 種すべての別名保存の明示先を、採番の前に使用済みの印（明示先だけの印）として入れる（今の `used_save_as_paths(kind)` を 3 種分）。
- `release_reserved_source` は `ChildRef` で自分の予約だけを外す。

### `keyseq/application/config_service/split_payloads.py`

- `build_split_save_payloads` の先頭（`build_keymap_payloads` を呼ぶ前）で、上の 1 つの `PathReservations` と印を作り、キーマップ・トリガーセット・出力シーケンスの採番すべてへ渡す（暫定 71 §3.3）。`build_keymap_payloads` は自前で予約を作らず、受け取ったものを使う。
- 各採番の呼び出しで渡す識別子を `(種類, キー)` にする（キーマップ = キーマップの ID / トリガーセット = 構成セットのキー `owner["id"]` / 出力シーケンス = 今の `plan_key`）。

### `keyseq/application/config_service/child_file_io.py`（型の追従だけ）

- トリガーセットの個別保存（`save_trigger_set_file`・`_individual_sequence_reservations`）は、新しい型で**今と同じ挙動**（出力シーケンスだけの予約・出力シーケンスの明示先だけの印）になるよう呼び出しを追従させるだけ。予約の範囲を広げるのは task_02。

### テスト（新規 `tests/test_cross_kind_child_path_reservation.py`）

暫定 71 §5 の受け入れ条件を、`build_split_save_payloads` を通る経路（構成セットの保存・プレビュー・保存先の計算のいずれか。既存テストの組み立て方に合わせる）で確かめる。条件 1〜4 は比較用の表記が一致するパスで作る。

1. 条件 1: 種類 X の既存の子のファイルと同じ名前になる種類 Y の新しい子が `_2` で採番され、保存が成功する。キーマップ ↔ 出力シーケンス / トリガーセット ↔ 出力シーケンス / キーマップ ↔ トリガーセット の 3 組を両方向（計 6 ケース）。既存の子のファイルは、新しい子の採番先のフォルダ（別の種類の既定のフォルダ、または共通のフォルダ）に置く。
2. 条件 2: ある種類の別名保存の明示先と同じパスを、別の種類の新しい子が採番で取らない。
3. 条件 3: キーマップの採番が、後に採番するトリガーセット・出力シーケンスの既存の子のパスを避ける。
4. 条件 6: 種類の違う子のキーが同じ文字列でも、互いの予約を外さない（例: キーマップ ID と構成セットのキーが同じ文字列のとき、一方の上書き保存が他方の予約を外さない）。
5. 条件 7: 種類の違う子が同じ source_path を持つとき、上書き保存する子は他の種類の予約・印で別名へずれない。もう一方が書かない子・移す子・絞り込みの外の子のとき、今の照合どおり何も書かずに中止する（例外の種類と、ファイルが書き換わっていないこと）。
6. 条件 8: 同じ状態でも、同じ種類の規定で書く子が別名へずれて誰もそのファイルへ書かない場合、または同じ保存で親も書き換わって古い参照が消える場合は成功する（暫定 71 §5-8 の例）。

### 設計メモ / 制約

- **同じ種類の中の結果は 1 つも変えない**（条件 11）。既存テストの期待値は変えない。変えないと通らないなら、実装を止めて報告する（期待値を直さない）。
- 照合（`save_plan_execution.py` の `_validate_destination_overlaps` ほか）は変えない。中止するかは今の照合が決める（暫定 71 §4）。
- 使用済みの印の集合（`used_trigger_paths` / `used_sequence_paths` / `used_relative_paths`）を種類ごとに引数で回している今の形は、印を `PathReservations` に持たせて引数を減らしてもよい。ただし `build_trigger_set_payloads` の呼び出し元 2 か所（`split_payloads.py:205`・`child_file_io.py:131`）は動き続けること。
- 恒久的な互換レイヤー（古い `child_id: str` を受ける別関数など）は作らない。

## 読むファイル

- [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §1（現状監査）・§3.1〜§3.3・§4・§5
- `keyseq/application/config_service/save_path_resolution.py`（全体・編集対象）
- `keyseq/application/config_service/child_path_reservation.py`（全体・編集対象）
- `keyseq/application/config_service/split_payloads.py`（全体・編集対象）
- `keyseq/application/config_service/child_file_io.py:118-216`（型の追従のみ）
- `keyseq/application/save_plan.py`（`CHILD_*`・`compose_sequence_key`・`SavePlan.entry_for`）
- 手本のテスト: `tests/test_save_destination_overlap.py:17-133`（runtime の組み立て・保存・中止の確かめ方）・`tests/test_individual_save_reservation.py:15-52`
- 正本 `instructions/common/spec_detail/data_schema/5_08_03_save_plan.md:17-39`（今の予約の規定。本タスクでは編集しない）

## 含まない

- トリガーセットの個別保存の予約を 3 種へ広げる・保存先の一致・R6 のキーマップの行の扱い（task_02）
- 出力シーケンスの個別保存の照合 R1（task_03）
- 統合テスト・tests_ui のずれ確認の期待値の確認（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）
- ディスク上の親の古い参照の保護（idea_84）・大文字小文字やリンク越しの同一性（idea_83 ほか）
- presentation の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq`（Windows は `..\..\..\.venv\Scripts\python.exe`）が clean
- 新規 `tests/test_cross_kind_child_path_reservation.py` が全 pass（上の 6 項目・条件 1 は 6 ケース）
- `-m unittest discover -s tests` が全 pass（既存の期待値を変えていない = 条件 11。特に `test_save_nearby_relocation`・`test_save_destination_overlap`・`test_individual_save_reservation`・`test_individual_sequence_save_check`・`test_final_review_application_fixes`）
- `-m tests.smoke_app` が OK
- 差分に presentation・`save_plan_execution.py` の変更がないこと（`git diff --stat`）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（application の内部挙動のみ。task_04 の統合確認でまとめて確かめる）。
