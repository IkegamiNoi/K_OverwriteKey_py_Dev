# task_01_child_path_reservation

## 目的

構成セットの保存で、**既存の子の source_path を、保存先の領域・`split_base_dir` の有無・付け替えの有無に関わらず子ごとに先に予約**し、
新しい子・移す子が採番で既存の子のファイル名を取らないようにする（暫定 69 §5・受け入れ条件 §8 の 9・10）。
予約は**子ごと**に持ち、外せるのは上書き保存する子の自分の予約だけにする（書かない子・移す子・別名保存の子は外さない）。
**application 限定（`config_service` の payload の組み立て）。presentation・照合（`validate_save_plan`）・個別保存は不変。JSON スキーマ不変。文言の追加なし。**

## 対象範囲（application 限定・`split_payloads.py` / `save_path_resolution.py`）

### `keyseq/application/config_service/split_payloads.py`

- `_reserve_existing_children`（`:98-112`）: `split_base_dir` が空でも予約する。トリガーセット・出力シーケンスの**すべての** source_path を予約する（`is_relocated_source` で絞らない）。
- `_reserve_sources`（`:88-95`）: 置き場所のフォルダで絞らない。戻り値を「比較用表記のパス → そのパスを source_path に持つ子の識別子の集合」に変える（識別子 = キーマップ id / トリガーセットの owner の id / 出力シーケンスの plan key〔`compose_sequence_key`〕）。
- `build_keymap_payloads`（`:270-`）: `keymaps_dir` が空でもキーマップの source_path を予約する（`:285`）。
- `_release_reserved_source`（`:115-124`）を次の規則に置き換える（名前は内容を表すものなら変えてよい）:
  - 予約を外すのは、**その子の action が保存（上書き）で、移す子でない**ときだけ。外すのは**その子の識別子だけ**（同じパスを予約する他の子の識別子は残る）。
  - **使用済みの印（`used_paths`）を消さない**（別名保存先として先に入れた印を残す。現状の `used_paths.discard` をやめる）。
  - 書かない子（action = 保存しない）・移す子・別名保存の子は外さない（3 種で揃える。現状はトリガーセットだけ別名保存で外さない `:225-227`）。
- 採番の「使用済み」判定: パス P を子 C が取れるのは、P が `used_paths` に無く、かつ P の予約の持ち主が C 以外にいない（C だけ、または予約なし）ときだけ。
  - これにより、**書かない子と同じ source_path を共有する上書き保存の子は、順序に関わらず採番で別名（`_2` …）へずれる**（暫定 69 §3.5 案 A）。上書き保存どうしの共有は従来どおり先の子が取り、後の子がずれる。
  - **書かない子の保存先は自分の source_path のまま**（予約を外さなくても自分の予約は自分を妨げない。行・プレビューに出る保存先が変わらない）。
- 明示した別名保存先は予約と衝突しても採用する（現状どおり・`save_path_resolution.py:52-56`）。予約は採番で自動に決まる保存先だけに効く。
- 行の組み立て・依存の親・プレビュー・書き込みは同じ `build_split_save_payloads` を通るので、予約の変更はこの関数の中だけで完結させる（呼び出し側の引数を増やさない）。

### `keyseq/application/config_service/save_path_resolution.py`

- `resolve_trigger_set_save_path`（`:40-`）・`resolve_sequence_save_path`（`:67-`）・`relocated_save_path`・採番（`allocate_unique_relative_path` ほか）: 上の「取れる」判定で予約を参照できるようにする（予約の持ち主の集合と子の識別子を受け取る引数を足す。既定値つきで、渡さない呼び出し〔個別保存〕は現状どおり）。
  キーマップの採番も同じ判定にする。

### テスト（新規 `tests/test_child_path_reservation.py`）

- 次を `save_runtime_data` / `preview_child_payloads` / `resolve_child_save_targets` で確かめる（既存の `tests/test_save_nearby_relocation.py` の `setUp`・ヘルパーを手本にしてよいが、既存ファイルには追加しない）:
  1. 既定の保存先への保存（`split_base_dir` なし）で、既定の領域の既存の出力シーケンス `X.json` と同じ名前の新しい行を先頭に置いても、既存の子は `X.json` のまま・新しい行は `X_2.json`。内容と既存の子の source_path が保たれる（§8-9）。
  2. 1 と同じことをキーマップ・トリガーセットでも確かめる（3 種）。
  3. 構成フォルダの中への保存・記録 nearby の上書き保存（`split_base_dir` あり・付け替え無し）でも 1 と同じ（§8-9）。
  4. 付け替えの保存で、移す子を処理した後の新しい子が、移す子の元ファイルのパスを採番で取らない（§8-10。移す子の元のフォルダで採番される新しい子を作る: トリガーセットを既定の領域へ別名保存し、その新しい出力シーケンスを既定の領域で採番させる）。
  5. 書かない出力シーケンスと上書き保存の出力シーケンスが同じ source_path を共有するとき、**行の順序を入れ替えた 2 通り**で、上書き保存の行が `_2` へずれ、書かない行の保存先は元のパスのまま（§3.5）。
  6. 上書き保存どうしの共有は従来どおり（先の行が元のパス・後の行が `_2`）。
  7. 別名保存で明示したパスが他の子の予約と同じでも、その子の保存先は明示したパスになる（中止の判定は task_02）。
  8. 別名保存の子が自分の元のパスの予約を外さない: 別名保存する既存の子 B の元のパスを、同じ名前の新しい子が採番で取らない。

### 設計メモ / 制約

- 中止（W・K の照合・文言）は task_02。本タスクでは `validate_save_plan` / `_validate_relocation_sources` を変えない。
- 予約の持ち主の判定に使う「action」は `save_plan.entry_for(...)` の値（無ければ保存）。一覧外の行の保存しないの判定（presentation）は task_03 で変わるが、本タスクは渡された計画に従うだけ。
- 既存のテストの期待値は変わらない見込み（main 側の確認: `tests/test_save_nearby_relocation.py:556-640` の予約のテスト・`tests/test_per_keymap_bulk_save.py:221`・`:1162`・`:910-1080` は source の無い新しい子の採番か、既存の子が元の名前を保つ形）。変わる場合は理由を報告する（期待値を推測で直さない）。
- 恒久的な互換レイヤー・未使用の旧関数を残さない。関数はおおむね 30 行以内。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §3.5・§5（全体は不要）
2. `keyseq/application/config_service/split_payloads.py`（編集対象・全体）
3. `keyseq/application/config_service/save_path_resolution.py`（編集対象・全体）
4. `keyseq/application/config_service/save_plan_execution.py:353-385`（`resolve_child_save_targets`・呼び出しの確認のみ）
5. `tests/test_save_nearby_relocation.py:1-130`（setUp・ヘルパー）・`:556-640`（予約のテストの手本）

## 含まない

- W・K の照合・中止・新しい文言キー（task_02）
- 一覧外の行の保存しないの判定・付け替えの無い保存の再確認（task_03）
- 個別のキーマップ / トリガーセットを保存の予約と照合（task_04。`build_trigger_set_payloads` を予約なしで呼ぶ経路は現状のまま）
- 正本 `data_schema` の改訂（task_06）
- 暫定 69 §9 のスコープ外（idea_81・83・84・85 ほか）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_child_path_reservation -v` が全件 pass（上の 1〜8）
- `../../../.venv/bin/python -m unittest tests.test_save_nearby_relocation tests.test_per_keymap_bulk_save tests.test_sample_install -v` が全件 pass（基準線 = 22 / 42 / 17 件 OK）
- `../../../.venv/bin/python -m unittest tests_ui.test_save_nearby_relocation_rows -v` が全件 pass（基準線 = 26 件 OK・Mac はモジュール指定）
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（基準線 = 2356 件 OK・skipped 35）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施（本タスクでは行わない）。
