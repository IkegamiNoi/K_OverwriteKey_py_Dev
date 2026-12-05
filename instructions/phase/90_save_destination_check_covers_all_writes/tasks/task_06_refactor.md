# task_06_refactor

## 目的

phase 90 の `/refactor_check` で起票した [提案書 33](../../../modified_proposal/33_refactor_child_path_reservation.md) の項目 1・2 を実施する（ユーザー判断 2026-12-05「phase 90 内で実施」）。
**挙動は変えない（名前の付け替えと同じ形の組み立ての共通化だけ）。application 限定。JSON スキーマ・文言・テストの期待値は変えない。**

## 対象範囲（application 限定）

### 項目 1: 子の保存先の予約を `split_payloads.py` から分ける

- 新規 `keyseq/application/config_service/child_path_reservation.py` を作り、`split_payloads.py:89-173` の予約の 5 関数を移す。
  - 公開名に付け替えるのは次の 4 つ（先頭の `_` を外す）。
    - `reserve_sources`（旧 `_reserve_sources`）
    - `reserve_existing_children`（旧 `_reserve_existing_children`）
    - `release_reserved_source`（旧 `_release_reserved_source`）
    - `used_save_as_paths`（旧 `_used_save_as_paths`）
  - `_reservation_groups` は新しいモジュールの中だけで使うなら私的なまま移す。
  - 本体の中身は変えない。
- 呼び出し側を新しい名前に直す。
  - `split_payloads.py` は、移した関数の呼び出しを `child_path_reservation.<公開名>` にする。
  - `child_file_io.py:142`・`:217` は `split_payloads._used_save_as_paths` / `split_payloads._reserve_sources` を新しいモジュールの公開名にする。
- 旧名の横流し（`split_payloads` に旧名を残す再輸出）は作らない。
- import の向き: 新しいモジュールは `save_path_resolution` と `application.save_plan`・`domain` だけを import する。`split_payloads` は import しない（循環させない）。

### 項目 2: 個別保存の「アプリのファイル」を 1 つの関数で組む

- `save_plan_execution.py` に関数を 1 つ置く。

  ```python
  def app_file_destinations(service, config_root: str, keymap_set_path: str) -> tuple[str, ...]:
      return tuple(path for path in (
          service._resolve_config_relative_path(keymap_set_path, config_root) if keymap_set_path else "",
          service._startup_entry_path(config_root),
          keymap_set_history.history_absolute_path(service, config_root=config_root),
      ) if path)
  ```

- 次の 3 か所の同じ形の組み立てを、この関数の呼び出しに置き換える。
  - `child_file_io.py:90-94`（`_validate_sequence_destination`）
  - `child_file_io.py:233-236`（`_validate_trigger_set_destinations`。先頭の `resolved_path` はそのまま残し、後ろを関数の戻り値で展開する）
  - `keymap_save_plan.py:111-116`（`parent_ref` を `keymap_set_path` として渡す）
- 構成セットの保存（`save_plan_execution.py:108-115`）は起動設定を条件付きで足すので、今の形のまま変えない。
- 照合に渡すパスの集合と順序が変わらないこと。順序は理由の優先順位に影響しないが、念のため同じにする。

## 設計メモ / 制約

- テストは私的な名前を参照していない（`grep` で確認済み）。期待値も `patch` 先も変えないこと。テストが落ちる場合は直さずに `ファイル:行` と理由を報告する。
- 関数はおおむね 30 行以内にする。既存の日本語のコメントは書き換えない。ソースに日本語の文言を書かない。互換の工夫を残さない。

## 読むファイル

1. `instructions/modified_proposal/33_refactor_child_path_reservation.md`（全体）
2. `keyseq/application/config_service/split_payloads.py:1-175`（移す元と import）・同ファイル内の呼び出し箇所（`grep -n "_reserve_\|_release_reserved\|_used_save_as\|_reservation_groups"`）
3. `keyseq/application/config_service/child_file_io.py`（全体）
4. `keyseq/application/config_service/keymap_save_plan.py:95-125`
5. `keyseq/application/config_service/save_plan_execution.py:1-30`・`:100-120`

## 含まない

- `deferred_tasks.md`「保存先の照合・予約（phase 90 由来）」の項目（再確認のループの共通化ほか）
- presentation の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean。
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass し、件数が変わらない（2405）。
- 提案書 33 の項目 0 の 7 本と `tests.test_config_service` が pass する。
- tests_ui の保存系（`test_config_io_characterization`・`test_individual_save_recheck`・`test_final_review_presentation_fixes`・`test_child_save_dialog`）を 1 本ずつ流して pass する。
- `wc -l keyseq/application/config_service/split_payloads.py` が 650 未満。
- `grep -rn "split_payloads\._\(reserve\|release\|used_save\|reservation\)" keyseq` が 0 件。

## 完了条件

- 上記の確認が pass し、**reviewer 採用**。
- codebase_map の更新と提案書 33 の状態の更新はメインセッションが行う。
