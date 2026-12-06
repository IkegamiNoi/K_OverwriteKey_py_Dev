# task_02_trigger_set_individual_save

## 目的

トリガーセットの個別保存（`ConfigService.save_trigger_set_file`）の書き込み側でも、task_01 の 3 種共有の予約と印を使う。新しい出力シーケンスが、キーマップ・トリガーセットの既存の子のパスや 3 種の明示先を採番で取らないようにし、確定した計画から計算し直した保存先と実際の書き込み先を一致させる。
あわせて、表示側の再確認にキーマップの行が入ると例外になる問題（R6）を直す。
根拠は [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §3.4・§5 条件 4・5・10。
**application（`child_file_io.py` ほか予約の組み立て）が主。presentation は `trigger_set_file_io.py` の再確認の行の絞り込みだけ**。domain・JSON スキーマ・文言キー・照合（`save_plan_execution.py`）は変えない。

## 対象範囲（application の書き込み側 + presentation は R6 の絞り込みのみ）

### `keyseq/application/config_service/child_file_io.py`（`save_trigger_set_file` の採番）

- 書き込み側の予約・印を、表示側（`individual_save_recheck.resolve_targets` → `resolve_child_save_targets` → `build_split_save_payloads`）と**同じ条件**で作る。表示側は次の条件で計算している（`trigger_set_file_io.py:169-176`・`individual_save_recheck.py:16-20`）:
  - 計算する runtime = 保存するトリガーセットの持ち主のキーマップだけに絞った data（`{**data, "keymaps": [owner], "active_keymap_id": owner_id}`・`owner = trigger_set_owner(data)`）
  - 予約に使う runtime = 絞り込み前の data 全体（`reservation_runtime`）
  - 計画 = トリガーセット自身の別名保存 `ChildSaveEntry(CHILD_TRIGGER_SET, owner_id, ACTION_SAVE_AS, path)` + 出力シーケンスの項目（合成キー）
  - `split_base_dir = ""`・`relocate_existing = False`・`keymap_set_path` は開いている構成セット
- 書き込み側には、presentation から「出力シーケンスの項目だけ・行のキー」の計画と `path` が渡る（`trigger_set_file_io.py:193-196`・`:117-121`）。書き込み側でこれを上の計画へ戻す（行のキー → 合成キーは `compose_sequence_key(owner_id, *split_sequence_row_token(token))`・トリガーセット自身の別名保存を `path` から補う）。
- そのうえで、**3 種すべての既存の子の予約**（task_01 の `child_path_reservation.reserve_existing_children` と同じ内容）と **3 種すべての明示先の印**を作り、持ち主のキーマップの保存先の印も表示側と同じく付けてから、トリガーセット・出力シーケンスの採番を行う。
- 実現の方法は実装者が選んでよい。例:
  - (a) 書き込み側も `split_payloads.build_split_save_payloads` を上の条件で呼び、そこで決まった出力シーケンスの保存先を使って書く
  - (b) 予約の組み立てと持ち主のキーマップの印付けを共通の関数にまとめ、`build_split_save_payloads` と `save_trigger_set_file` の両方から使う
  - どちらでも、**同じ計画なら表示側の保存先と書き込み先が必ず一致する**こと（受け入れ条件 5）。表示側の計算（`resolve_child_save_targets`）の結果は変えない。
- 今の `_individual_sequence_reservations`（出力シーケンスだけの予約・独自の行キーの付け方）は、上の形に置き換わるなら消してよい（恒久的な互換関数として残さない）。
- 書き込む内容（トリガーセットの payload・出力シーケンスの payload・parent_refs・戻り値の `triggers`）と、書き込み前の照合（`_validate_trigger_set_destinations`）の呼び方は今と同じにする。

### `keyseq/presentation/controllers/config_io/trigger_set_file_io.py`（R6 の絞り込みのみ）

- `_confirm_sequence_overwrites`（`:217-221`）で、再確認に渡す行を**出力シーケンスの行だけ**に絞る（`row.kind == CHILD_SEQUENCE`）。絞った結果が空なら確認を出さず、置き換えなしとして扱う（`{}` を返す）。
- キーマップの個別保存（`keymap_file_io.py`）と共通部（`individual_save_recheck.py`）は変えない。

### テスト

- 新規 `tests/test_trigger_set_individual_save_cross_kind.py`（application）:
  1. 条件 4: トリガーセットの個別保存で、新しい出力シーケンスが、キーマップの既存のファイル・別のトリガーセットの既存のファイル・キーマップ／トリガーセットの別名保存の明示先のどれとも同じパスを採番で取らない（`_2` へずれる）。
  2. 条件 5: 同じ確定計画について、`resolve_child_save_targets`（表示側と同じ引数）が返す各出力シーケンスの保存先と、`save_trigger_set_file` が実際に書いたパスが一致する。トリガーセット自身を別名保存する場合と、上書き保存する場合の両方。種類をまたぐ予約で別名へずれる場合も含む。
  3. 既存の個別保存の挙動が変わらない（出力シーケンスどうしの共有・他のキーマップの出力シーケンスの名前の予約は今どおり。既存テストが通ることで確かめる）。
- 新規 `tests_ui/test_trigger_set_recheck_keymap_rows.py`（presentation・最小限）:
  4. 条件 10: 再確認の対象にキーマップの行が混ざっても例外にならず、確認ダイアログ（`child_save_dialog.confirm_recalculated_overwrite`）に渡る行が出力シーケンスの行だけであること。キーマップの行だけなら確認ダイアログを呼ばないこと。既存の `tests_ui/test_individual_save_recheck.py` の組み立て方に合わせる。
  5. 未表示の出力シーケンスが既存のファイルへずれた場合は、今どおり確認ダイアログに渡ること。

### 設計メモ / 制約

- 期待値を変える既存テストはない。既存テストの期待値・中身は変えない。変えないと成り立たないなら、変えずに理由を報告する。
- `save_trigger_set_file` は `tests/test_config_service.py:2349-2530`・`tests/test_final_review_application_fixes.py:270` からも呼ばれる（引数の `save_plan` が `None` のときもある）。シグネチャは変えず、`save_plan=None` でも今どおり動くこと。
- 同じ種類の中の採番の結果は変えない（task_01 の判定の分け方をそのまま使う）。

## 読むファイル

- [暫定 71](../../../history/71_cross_kind_child_path_reservation.md) §1（個別保存の 2 経路）・§3.4・§5 条件 4・5・10
- `keyseq/application/config_service/child_file_io.py:118-235`（編集対象）
- `keyseq/application/config_service/split_payloads.py:24-80`（`build_split_save_payloads`）・`:330-420`（`build_trigger_set_payloads`）
- `keyseq/application/config_service/child_path_reservation.py`（全体・task_01 後）
- `keyseq/application/config_service/save_plan_execution.py:365-410`（`resolve_child_save_targets`・変えない）
- `keyseq/application/save_plan.py:15-65`（行のキー・合成キーの変換）
- `keyseq/presentation/controllers/config_io/trigger_set_file_io.py:113-225`（編集は `_confirm_sequence_overwrites` のみ）
- `keyseq/presentation/controllers/config_io/individual_save_recheck.py:108-175`（読むだけ）
- 手本のテスト: `tests/test_individual_save_reservation.py`・`tests_ui/test_individual_save_recheck.py`（組み立て方）

## 含まない

- 出力シーケンスの個別保存の照合 R1（task_03）
- 統合テスト・tests_ui のずれ確認の期待値の確認（task_04）
- 正本 `spec_detail`・`codebase_map.md` の更新（task_05）
- ディスク上の親の古い参照の保護（idea_84）
- キーマップの個別保存・共通部 `individual_save_recheck.py` の変更

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `-m unittest tests.test_trigger_set_individual_save_cross_kind -v` が全 pass
- `-m unittest discover -s tests` が全 pass（基準 2430 件 + 新規）
- tests_ui はモジュール指定で流す（Mac で通しは不可）: `-m unittest tests_ui.test_trigger_set_recheck_keymap_rows tests_ui.test_individual_save_recheck tests_ui.test_individual_save_destination_kind -v` が全 pass
- `-m tests.smoke_app` が OK
- presentation の差分が `trigger_set_file_io.py` の `_confirm_sequence_overwrites` まわりだけであること（`git diff --stat`・`git diff keyseq/presentation`）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う（トリガーセットの個別保存の確認ダイアログの出方）。
