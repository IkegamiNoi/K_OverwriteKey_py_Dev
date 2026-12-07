# task_03_disk_reference_check

## 目的

書き込み前の照合に「保存後も読まれるディスク上の参照 D」との照合を加え、4 つの保存（構成セット・個別のキーマップ / トリガーセット / 出力シーケンス）と複製前のプレビューに適用する。今の 1 段の補い（`_save_as_sources_with_unsaved_parents`）を削除し、保存の成功後に V を掃除する。
根拠は [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.3〜§3.5・§3.8。task_01 の `disk_reference_chain` と task_02 の `vacated_paths` を使う。
**application 限定**（presentation は変えない）。文言キーを 1 つ追加（ja / en）。JSON スキーマは変えない。

## 対象範囲（application 限定）

### 新規 `keyseq/application/config_service/disk_reference_check.py`

- `WriteTarget`（`@dataclass(frozen=True)`）: `path: str`（実際に書く先の解決済みパス）/ `kind: str`（`CHILD_*`。子でない書く先は `""`）/ `source_path: str`（書く子の今の source_path の解決済みパス。子でない・無いなら `""`）。
- `validate_disk_references(service, *, writes: Sequence[WriteTarget], chain: DiskReferenceChain, vacated: Sequence[VacatedPath], config_root: str) -> None`（暫定 72 §3.3）:
  - 各 `w` と、`chain.references` の各 `r = (X, k, F)` について、**当たる** = `reads_written_payload(X, w.path)`（task_01）のとき、次の両方を満たさなければ `SavePlanError(tr("application.save_plan_execution.destination_overlaps_disk_reference", path=w.path, parent=F))` を送出する。X に当たる参照すべてについて満たす必要がある。
    - (a) `vacated` に `(X, k, F)` が無い（`canonical_path` で比べる）。
    - (b) `w.kind == k` で、`w.source_path` が空でなく X と `canonical_path` が一致する。
  - 書く先の順・参照の順は入力の順（同じ入力で同じ例外）。
- `planned_vacated(service, runtime, payloads, *, keymap_set_path, config_root) -> tuple[VacatedPath, ...]`: V* = runtime の V + **この保存で離れる子**の組。runtime を書き換えずに求める（V の list を写した浅い写しの dict に、task_02 の `save_plan_execution._record_saved_child_leaves` 相当を適用して読む。同じ規則を二重に書かない）。
- 関数は 30 行程度まで。

### `keyseq/application/config_service/save_plan_execution.py`

- **1 段の補いを削除**: `_save_as_sources_with_unsaved_parents`（`:567-581`）と、`validate_save_plan` でそれを K に足している箇所（`:552-555`）を消す（暫定 72 §3.4）。K の他の要素・W の中の重複の規則は変えない。
- `_validate_destination_overlaps` に任意の引数 `disk_check: Callable[[], None] | None = None` を足し、**2 つ目（書かない子のファイル）と 3 つ目（W の中の重複）の照合の間**で呼ぶ（理由の優先順位: `relocation_source_overwrite` → `destination_overlaps_unsaved_child` → `destination_overlaps_disk_reference` → `destination_duplicate`）。
- `validate_save_plan` に任意の引数 `disk_check: Callable[[], None] | None = None` を足し、`_validate_destination_overlaps` へ渡す。
- 構成セットの保存とプレビュー（`_build_and_validate_runtime_payloads` → `validate_save_plan`）:
  - 根 = 保存先の構成セット `resolved_keymap_set_path`・`root_payload = payloads["keymap_set"]`（ファイルがまだ無くても payload から辿る）。
  - `written` = payload の skip でない出力シーケンス・トリガーセット・キーマップ（種類つき）。
  - `writes` = 子の書く先（`item["source_path"]` つき）+ 子でない実際に書く先（構成セット本体・履歴・起動設定〔書く場合〕・複製する個別プリセット = 今の `destinations` / `additional_destination_paths`。種類 `""`）。
  - **V は入力の `data`（正規化前）から読む**（正規化した写しには V が無いことがある・task_02）。`_build_and_validate_runtime_payloads` に入力の V を渡す引数を足すか、`data` から V だけ写した `normalized` を使う。`keymap_set_path` は保存前に開いていた構成セット（`save_runtime_data` の `migration_source_keymap_set_path`。プレビューは呼び出し元から同じ値を受ける引数を足す）。
- 保存の成功後の掃除: `_apply_runtime_save_state`（`:210-`）で、task_02 の記録の**後**に `vacated_paths.prune(service, normalized, chain, config_root)` を呼ぶ（照合で使った `chain` を渡す。失敗した保存では呼ばない）。

### `keyseq/application/config_service/keymap_save_plan.py`（個別のキーマップ保存）

- `validate_save_plan` を呼ぶ箇所（`:109`）で `disk_check` を渡す: 根 = `parent_ref`（開いている構成セット）をディスクから・`root_payload=None`・`written` = payload の skip でない子・`writes` = 子の書く先だけ（`app_file_destinations` は実際に書かないので D とは照らさない・暫定 72 §3.1 W6）。V* = `planned_vacated(runtime, payloads, keymap_set_path=parent_ref)`（V は `reservation_runtime` があればそれ、無ければ `runtime_data` から）。
- 保存の成功後に `prune` を呼ぶ。個別のキーマップ保存の `runtime_data` が写しなら、presentation が `merge_vacated_paths` で戻すときに掃除した結果が残るよう、**掃除した後の V で app 側を置き換える**形にする（`ConfigService.merge_vacated_paths` に置き換えの引数を足すか、置き換え用の委譲メソッドを足し、`keymap_file_io.py:126` の呼び出しだけを変える。presentation の変更はこの 1 か所に限る）。

### `keyseq/application/config_service/child_file_io.py`（個別のトリガーセット / 出力シーケンス保存）

- トリガーセット（`_validate_trigger_set_destinations`・`:243-269`）: トリガーセット自身を `additional_destination_paths` ではなく、**種類 `CHILD_TRIGGER_SET`・元パス = 保存するトリガーセットの今の source_path を持つ書く先**として D と照らす（W の中の重複の照合には今どおり入れる）。根 = `keymap_set_path` をディスクから・`written` = トリガーセット自身 + 書く出力シーケンス・`writes` = それらだけ（アプリのファイルは照らさない）。V* = runtime の V + トリガーセット自身の元パスから離れる組 + 書く出力シーケンスのうち元パスから離れる組（task_02 の `record_saved_trigger_set` と同じ規則を、runtime を書き換えずに）。
- 出力シーケンス（`_validate_sequence_destination`・`:81-106`）: 根 = `keymap_set_path` をディスクから・`written` = その出力シーケンス・`writes` = 保存先だけ（種類 `CHILD_SEQUENCE`・元パス = その行の今の source_path）。V* = runtime の V + その行が元パスから離れる組。
- どちらも保存の成功後に `prune(service, runtime, chain, config_root)` を呼ぶ（`runtime` は呼び出し元が渡す app のデータ。`save_sequence_file` は `runtime_data`、`save_trigger_set_file` は `data`）。
- task_01 の持ち越し: 個別保存の `written` に根（構成セット本体）が入る経路が無いことを確かめ、確認結果を報告に書く。

### `keyseq/shared/i18n/locales/ja.json`・`en.json`

- `application.save_plan_execution.destination_overlaps_disk_reference` を足す。ja = 「保存した後も {parent} から読まれるファイルには保存できません: {path}」。en は `instructions/common/spec_detail/ui_terms.md` §2・§3 に従い既存の `destination_overlaps_unsaved_child` の英語と口調をそろえる。

### テスト

- 新規 `tests/test_disk_reference_check.py`（一時フォルダに構成セット・子の JSON を置き、`ConfigService` の保存 API を通す）。暫定 72 §5 の受け入れ条件:
  1（idea_84 の例・読み込み直した実体の上書き）/ 2（同じ保存の中の引き渡し。B の親を書かないと中止・書くと成功し、その後の A の個別の上書き保存も通る）/ 3（共有の行で以前に移した行の古いパスへの上書き。構成セットの保存と個別の出力シーケンス保存）/ 4（元のパスへ戻す保存は親を保存するまで中止・親を保存した後は通る）/ 5（R2・R5・R7）/ 6（R8）/ 7（出力シーケンスどうしの共有ファイル・自分の元ファイルへの上書き保存は成功）/
  9（行を移して削除し、残った行に古いパスを読み込んで上書き → 中止。キーマップを削除した後の古いパスへの書き込み → 中止）/ 10（旧形式の `trigger_set_path`）/ 11（親のトリガーセットを別名保存した後の行の別名保存）/ 12（別々のトリガーセットで共有する出力シーケンスの採番）/ 14（書かないアプリのファイルのパスが D にあっても止めない）/ 15（§5.8.10 の移す子とその親を書く保存を止めない）/ 17（理由の優先順位）/ 18（個別プリセットを複製する前のプレビューの検証で中止し、複製を残さない）/ 21（ja / en のキー）/ 22・23 の中止の確認（共有の解除・行の単一の削除の後の上書き）/ 20 の掃除（保存の成功で D に参照の無い組が消える・失敗した保存では変わらない）。
  削除・個別読込は task_02 の `ConfigService` の委譲メソッドで V を作ってから保存 API を呼んでよい。
- **期待値を変える既存テスト**（暫定 72 §5-26）:
  - `tests/test_final_review_application_fixes.py:100`（`test_save_as_sequence_source_is_protected_when_trigger_set_is_skipped`）・`:146`（`test_save_as_trigger_set_source_is_protected_when_parent_keymap_is_skipped`）: 中止の理由のキーが `destination_overlaps_disk_reference` に変わる。ディスク上の根が要るなら fixture に構成セットのファイルを足す。
  - `:166`（`test_missing_parent_in_filtered_payload_protects_save_as_source`）・`:194`（`test_shared_trigger_set_source_is_protected_when_any_parent_is_skipped`）: 根を持たない合成の payload で `validate_save_plan` を直接呼んでいる。**根（構成セットのファイル）を持つ形に書き直し、同じ守りが D で働くことを確かめる**（書き直せない場合は削除し、同じ内容を `tests/test_disk_reference_check.py` で確かめる）。
  - 上以外で期待値が変わるテストが出たら、変えずに止めて `ファイル:行` を報告する。
- 既存テストの途中に新しいテストを差し込まない。

### 設計メモ / 制約

- D との照合は「当たる」（`reads_written_payload`）で判定し、W・K・移す子の元ファイルの照合は今どおり `_paths_refer_to_same_file`。混ぜない（暫定 72 §3.3）。
- 予約・採番（`save_path_resolution`・`child_path_reservation`・`split_payloads`）は変えない（採番が D に当たれば中止・§3.8）。
- presentation は `keymap_file_io.py:126` の 1 か所以外変えない。

## 読むファイル

- [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.3〜§3.5・§3.8・§5
- `keyseq/application/config_service/disk_reference_chain.py`・`vacated_paths.py`（task_01・02）
- `keyseq/application/config_service/save_plan_execution.py:89-135`・`:151-176`・`:205-295`・`:505-650`・`:652-730`
- `keyseq/application/config_service/keymap_save_plan.py`（全体）
- `keyseq/application/config_service/child_file_io.py:40-110`・`:128-270`
- `keyseq/application/config_service/__init__.py` の task_02 の委譲メソッド（`grep -n vacated`）
- `keyseq/presentation/controllers/config_io/keymap_file_io.py:105-130`（1 か所の変更のみ）
- `tests/test_final_review_application_fixes.py:1-230`（期待値を変える 4 件と fixture）
- 手本のテスト: `tests/test_save_destination_overlap.py:17-133`・`tests/test_vacated_paths.py`
- `instructions/common/spec_detail/ui_terms.md` §2・§3・`ja.json` / `en.json` の `application.save_plan_execution.*`

## 含まない

- 予約で D を避けること（§3.8 の既知の制約のまま）
- presentation の変更（`keymap_file_io.py:126` を除く）
- 統合テスト・tests_ui のずれ確認・統合レビュー（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_disk_reference_check tests.test_final_review_application_fixes -v` が全 pass
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass（期待値を変えたのは上の 4 件だけ）
- tests_ui: `tests_ui.test_vacated_paths_deletion`・`tests_ui.test_config_io_characterization`・`tests_ui.test_individual_save_recheck`・`tests_ui.test_trigger_set_recheck_keymap_rows` をモジュール指定で全 pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う。
