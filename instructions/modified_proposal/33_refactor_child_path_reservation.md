# 33_refactor_child_path_reservation

phase 90 の `/refactor_check` で起票した（2026-12-05）。**挙動は変えない**。状態: **実施済（phase 90 task_06_refactor・2026-12-05）**（ユーザー判断 2026-12-05「phase 90 内で実施」）。

## 判定の根拠

- **M1**: `keyseq/application/config_service/split_payloads.py` は 713 行で、phase 90 で +153 / -90 行変わった（600 行超・+100 以上）。予約の部分（`_reserve_sources`・`_reserve_existing_children`・`_reservation_groups`・`_release_reserved_source`・`_used_save_as_paths`）は約 85 行。
- **M3**: 「開いている構成セット本体・起動設定・構成セットの履歴」を W に足すタプルの組み立てが 4 か所ある。次の 3 か所は形がほぼ同じで、書き方だけが揃っていない。
  - `child_file_io.py:90-94` の `_validate_sequence_destination`
  - `child_file_io.py:233-236` の `_validate_trigger_set_destinations`
  - `keymap_save_plan.py:111-116`
  - 4 か所目は構成セットの保存の `save_plan_execution.py:108-115` で、起動設定は条件付きで足す。
- M2・M4・M5・M6 は該当なし。
- 抑止の確認: 既存の提案書と `deferred_tasks.md` には、予約の分離もタプルの共通化も載っていない（`deferred_tasks.md:98-99` の `split_payloads.py` の 80 行超の関数・多引数の補助は別件）。

## 項目 0: 安全網の確認

- 予約のテスト（phase 89・90）は次の 5 本で、phase 90 の末に全件 pass している。
  - `tests/test_child_path_reservation.py`
  - `tests/test_save_destination_overlap.py`
  - `tests/test_individual_save_reservation.py`
  - `tests/test_integration_review_fixes.py`
  - `tests/test_final_review_application_fixes.py`
- 照合のテストは次の 2 本で、こちらも全件 pass している。
  - `tests/test_individual_save_protects_keymap_set.py`
  - `tests/test_individual_sequence_save_check.py`
- 移す前に、`split_payloads._reserve_sources` などの私的な名前を直接呼ぶ箇所を `grep` で数える。現状の本体は `child_file_io.py:142`・`:217` の 2 か所で、テストからの参照も数える。

## 項目 1: 子の保存先の予約を `split_payloads.py` から分ける

- **対象**: `split_payloads.py:89-173` の予約の 5 関数。
- **何が問題か**: M1。payload を組む責務と、予約・使用済みの印の責務が 1 ファイルにある。`child_file_io.py` が私的な名前を越境して呼んでいる（phase 90 の統合レビュー G）。
- **どう変えるか**: `config_service/` 直下に兄弟モジュール `child_path_reservation.py` を作り、5 関数を移す。置き場は Feature Shared で、`split_payloads.py` と `child_file_io.py` の 2 つから使う。
  - 公開名は `reserve_sources` / `reserve_existing_children` / `release_reserved_source` / `used_save_as_paths` で、先頭の `_` を外す。
  - `split_payloads.py` と `child_file_io.py` はこのモジュールを import する。
  - 旧名の横流しは残さない（`file_organization_rules.md` の恒久互換レイヤー禁止）。

  ```
  # 変更前
  split_payloads._reserve_sources(...)          # child_file_io.py:217
  # 変更後
  child_path_reservation.reserve_sources(...)
  ```
- **完了条件**:
  - `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass する（件数は不変）。
  - 項目 0 の 7 本が pass する。
  - `split_payloads.py` が 650 行を下回る。
  - `codebase_map.md` の `split_payloads.py` と新しいモジュールの行を更新する。
- **リスクと戻し方**: 名前の付け替えだけで、ロジックは変えない。テストの `patch` 先が変わる場合は差し替え先を直す（期待値は変えない）。戻すときはコミットを revert する。
- **依存**: なし。

## 項目 2: 個別保存の「アプリのファイル」を 1 つの関数で組む

- **対象**: `child_file_io.py:90-94`・`:233-236`・`keymap_save_plan.py:111-116`。
- **何が問題か**: M3。「構成セット本体（空なら除く）・起動設定・履歴」の組み立てが 3 か所あり、書き方が揃っていない。片方に要素を足したら他も直す必要がある。
- **どう変えるか**: `save_plan_execution.py` に `app_file_destinations(service, config_root, keymap_set_path) -> tuple[str, ...]` を 1 つ置き、3 か所から呼ぶ。構成セットの保存（`:108-115`）は起動設定を条件付きで足すので、今の形のまま残す。

  ```python
  def app_file_destinations(service, config_root: str, keymap_set_path: str) -> tuple[str, ...]:
      return tuple(path for path in (
          service._resolve_config_relative_path(keymap_set_path, config_root) if keymap_set_path else "",
          service._startup_entry_path(config_root),
          keymap_set_history.history_absolute_path(service, config_root=config_root),
      ) if path)
  ```
- **完了条件**: tests 全件 pass。`tests/test_individual_save_protects_keymap_set.py`・`tests/test_individual_sequence_save_check.py`・`tests/test_final_review_application_fixes.py` が pass する。
- **リスクと戻し方**: 低い。照合に渡すパスの集合は同じ。戻すときは revert する。
- **依存**: なし（項目 1 と独立）。

## 項目にしなかったもの（`deferred_tasks.md` へ）

- 再確認のループ（`individual_save_recheck.confirm_recalculated_overwrites` と `keymap_set_child_save_collection._confirm_recalculated_overwrites`）と、元パスの収集（`original_source_paths` と `_original_source_paths`）。どちらも 2 か所なので M3 には当たらない。一緒に扱いたい個別保存側の閉包の暗黙の依存（`rebuild` が呼び出し元の `rows` のその場の書き換えに依存している）もここに含める。
- `child_save_plan.build_child_rows` が `child_save_rows` の私的な関数を呼んでいる。
- キーマップの識別子の書き方の揺れ（`str(item["id"])` と `normalize_identifier`）。
- `_save_as_sources_with_unsaved_parents` は、別名保存の保存先が自分の旧パスで、かつ親を書かないときに中止する（安全側の誤検知の余地・挙動の変更になるので本提案の範囲外）。
