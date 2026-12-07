# task_04a_integration_review_fixes

## 目的

task_04 の統合レビュー（deep-reviewer・codex-reviewer）の指摘のうち、ユーザーが採用した 6 点を直す（判断は `.claude_data/state/decisions.md` の「【task_04】統合確認の結果と採否」）。
根拠は [暫定 72](../../../history/72_disk_reference_chain_protection.md)（v0.8）§3.2「消す時」・§3.5・§3.6・§5。
**application が主**。presentation は個別保存の記録の呼び出しを外すだけ。JSON スキーマ・文言キーは変えない。

## 対象範囲

### 1. H1・Codex P3: 掃除（`vacated_paths.prune`）の「読めない祖先」の判定

- 今は `leaf_paths` を `chain.references` から作るが、書く payload から辿った参照は references に入らないため、書くトリガーセットの行の出力シーケンスが「読めない祖先」と数えられ、「F が鎖のどこからも辿られない → 消す」が働かない（実測で正当な保存が `destination_overlaps_disk_reference` で止まる）。同じパスがキーマップとしても出力シーケンスとしても参照されると、読めないキーマップが祖先から漏れる（Codex P3）。
- **`DiskReferenceChain` に `unread_files: frozenset[str]` を足す**: 鎖で「読もうとして読めなかった（無い・壊れた・辞書でない・通常のファイルでない）、出力シーケンス以外の種類のファイル」の `canonical_path`。`collect_disk_references` で記録する（出力シーケンスはもともと読まないので入れない）。
- `prune` の「読めない祖先がある」は `bool(chain.unread_files)` で判定する（`leaf_paths` の計算をやめる）。
- `tests/test_vacated_paths.py:305-310`（`test_vacated_paths_are_runtime_only_and_reopen_starts_empty`）の期待値を直す: 新しい根から辿られない `sets/old` を親に持つ `(maps/old, キーマップ, sets/old)` は消えるのが正しい。
- テスト（`tests/test_vacated_paths.py` の末尾）: deep-reviewer の再現手順（a-set → a-new の個別保存 → 行 a-seq → a-new-seq の個別保存 → 構成セットの保存〔すべて書く〕の後、V に `(a-seq, 出力シーケンス, a-set)` が残らず、続けて a-set を読み込み直してトリガーセットを書かない構成セットの保存が通る）。読めないキーマップの先の記録は残る（同じパスが出力シーケンスとしても参照される場合を含む）。

### 2. Codex P2: 通常のファイルでないものを開かない（暫定 72 v0.8 §3.6）

- `disk_reference_chain.collect_disk_references` で、ディスクから読む前に `os.path.isfile(resolved)` を確かめ、通常のファイルでなければ読まずに「読めない」扱い（参照は D に残し・`unread_files` に入れ・先は辿らない）。根も同じ。
- テスト（`tests/test_disk_reference_chain.py` の末尾）: 参照先が名前付きパイプ（`os.mkfifo`。作れない環境では skip）・フォルダのとき、例外にならず固まらず、参照は D に残り `unread_files` に入る。

### 3. M1: 個別保存の記録の二重化をやめる

- 個別のトリガーセット保存（`keyseq/presentation/controllers/config_io/trigger_set_file_io.py:122-129` の `record_saved_trigger_set_vacated`）と個別の出力シーケンス保存（`sequence_file_io.py:83-90` の保存の後の記録）は、task_03 で application（`child_file_io.save_trigger_set_file`・`save_sequence_file`）が記録してから掃除するので、**presentation 側の保存の後の記録を外す**。個別のキーマップ保存（`keymap_file_io.py:118` の `record_vacated_path_change`）も、直後の置き換えで効いていないので外す。
- **読込・削除の記録の呼び出しは残す**（`trigger_set_file_io._apply_loaded_trigger_set`・`sequence_file_io.load_sequence_file`・`keymap_panel_controller`・`effective_row_transition`）。
- 使われなくなった `ConfigService` の委譲メソッドがあれば消す（読込・削除が使うものは残す）。tests_ui の配線テスト（`tests_ui/test_config_io_characterization.py` の個別保存の記録の確かめ）が presentation の記録を前提にしていれば、application が記録した結果を確かめる形に直す（期待する V の中身は変えない）。
- テスト: 個別のトリガーセット保存で、application が掃除した組が保存の後に戻らない（deep-reviewer の実測: a-set → a-new の個別保存で `(a-set, トリガーセット, main.json)` が戻っていた）。

### 4. M2: 受け入れ条件 11 のテスト

- `tests/test_disk_reference_check.py:221-226`: `load_old_row` の既定の `key="b"` のため K の照合で止まっている。`load_old_row("a-seq", "a")` にして、理由のキーが `destination_overlaps_disk_reference`（parent = a-set）であることを確かめる。

### 5. M3: 未確認の受け入れ条件のテスト（照合を通す。`tests/test_disk_reference_check.py` の末尾）

- 条件 1: idea_84 本文の例そのもの（別の元パスを持つトリガーセットを個別に a-set へ保存 → 中止）。
- 条件 5（R7）: キーマップ M への他の子の書き込みも中止する。
- 条件 8: まだ無い構成セットへの別名保存を `save_runtime_data` で通し、保存しない子の古いパスを守る。前に開いていた構成セットの参照は守らない。
- 条件 10 後半: 離れていなければ、旧形式の `trigger_set_path` が指すファイルを元パスに持つトリガーセットの上書き保存は通る。
- 条件 13・24: リンクを照合ごと（書く先がリンク L で親が L を指す → payload で辿る / リンク L へ書き親がリンク先 T を指す → T を守る / ハードリンクの別名への上書きは D で止めない）。作れない環境では skip。
- 条件 15 後半: 採番で自動に決まる保存先が D の古いパスに当たると中止する。
- 条件 16: 根なしの個別保存（構成セットのパスが空）で D を作らず、今の照合だけで決まる。
- 実装で通らない条件が見つかったら、テストを弱めずに止めて報告する。

### 6. L2: 保存で離れる子の記録処理の置き場

- `save_plan_execution._record_saved_child_leaves`・`_record_saved_sequence_leaves` を `vacated_paths.py` へ移し（公開の関数名にする）、`save_plan_execution.apply_saved_child_paths`・`disk_reference_check.planned_vacated` はそれを呼ぶ。`disk_reference_check` の遅延 import をなくす。
- `child_file_io` が呼んでいる `disk_reference_check._copy_vacated_runtime` を公開の関数にする（または `vacated_paths` 側へ移す）。
- 挙動は変えない（移動と呼び出しの付け替えだけ）。恒久的な互換レイヤー（旧名の横流し）は作らない。

### 設計メモ / 制約

- 照合の規則（§3.3）・V に足す規則（§3.2 と v0.7 の例外）は変えない。
- 既存テストの期待値で変えてよいのは `tests/test_vacated_paths.py:305-310` と、3 の tests_ui の配線テストの確かめ方だけ。ほかは変えない（変えないと通らないなら止めて報告）。
- 既存テストの途中に新しいテストを差し込まない。

## 読むファイル

- [暫定 72](../../../history/72_disk_reference_chain_protection.md) §3.2・§3.3・§3.5・§3.6・§5
- `keyseq/application/config_service/disk_reference_chain.py`・`vacated_paths.py`・`disk_reference_check.py`（全体）
- `keyseq/application/config_service/save_plan_execution.py:650-740`・`child_file_io.py:40-120`・`:128-320`
- presentation: `controllers/config_io/trigger_set_file_io.py:110-135`・`sequence_file_io.py:65-95`・`keymap_file_io.py:110-130`
- `keyseq/application/config_service/__init__.py`（`grep -n vacated` の委譲メソッド）
- テスト: `tests/test_vacated_paths.py`・`tests/test_disk_reference_check.py`・`tests/test_disk_reference_chain.py`・`tests_ui/test_config_io_characterization.py`（個別保存の記録の確かめ）
- deep-reviewer の再現スクリプト（参考・読むだけ）: `/private/tmp/claude-501/s/566379145190/scratchpad/tp2.py`・`t11b.py`

## 含まない

- 大文字小文字だけが違う別名（idea_83）・`..` を含むリンクの既読キー・M5・L1 の肥大の分割・L3〜L6（保留）
- 正本 `spec_detail`・`codebase_map.md`・暫定 72 §3.8 の書き方（task_05）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` が clean
- `../../../.venv/bin/python -m unittest tests.test_vacated_paths tests.test_disk_reference_check tests.test_disk_reference_chain -v` が全 pass（skip は件数と理由）
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass
- tests_ui をモジュールごとに: `test_config_io_characterization`・`test_vacated_paths_deletion`・`test_sequence_control_review_fixes`・`test_individual_save_recheck`・`test_trigger_set_recheck_keymap_rows`・`test_child_save_dialog` が全 pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 の目視項目で行う（task_04a の後）。
