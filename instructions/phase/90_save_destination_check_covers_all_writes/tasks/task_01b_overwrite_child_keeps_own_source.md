# task_01b_overwrite_child_keeps_own_source

## 目的

task_01 の追補（暫定 69 v0.5 §5・ユーザー 2026-12-05）。**上書き保存する既存の子は、他の子の別名保存の明示先の印より優先して自分の source_path を取る**。
現状は、子 A の別名保存先に既存の子 B の source_path を選ぶと、上書き保存の B が明示先の印に押されて黙って別のパスへずれる
（トリガーセットは行の順序に関わらず・キーマップは A が先のとき）。v0.5 では B は自分の source_path を取り、task_02 の W の中の重複（`destination_duplicate`）で中止する（§5 の帰結・§8-8）。
**application 限定（`save_path_resolution.py` / `split_payloads.py`）。照合・presentation・個別保存は不変。JSON スキーマ不変。文言の追加なし。**

## 対象範囲（application 限定）

### `keyseq/application/config_service/save_path_resolution.py` / `split_payloads.py`

- 「使用済みの印」を 2 種類に分けて扱えるようにする:
  - **明示先の印**: 別名保存の明示先（`_used_save_as_paths` の事前の印・`resolve_trigger_set_save_path` の `explicit`・`_resolve_keymap_payload_path` の `ACTION_SAVE_AS`・出力シーケンスの別名保存）で入れた印
  - **それ以外の印**: 採番・上書き保存・書かない子の source で入れた印
- **上書き保存する既存の子（action = 保存・移す子でない）が自分の source_path を取る判定**だけ、明示先の印しか無いパスを「使える」とみなす。
  それ以外の印（先に処理した上書き保存の共有相手など）があるとき・競合する予約の持ち主（書かない子・移す子・別名保存の子）がいるときは、従来どおり取れない（採番へ回る）。
- 採番で自動に決まる保存先（新しい子・移す子・§3.5 の共有相手のずれ先）は、従来どおり両方の印を避ける。
- 印の持ち方は実装者が決めてよい（例: `PathReservations` に明示先の印だけの集合を持たせ、明示先以外で同じパスを使ったら外す）。呼び出し側の公開の引数は増やさない。
- 3 種（キーマップ・トリガーセット・出力シーケンス）で揃える。

### テスト（`tests/test_child_path_reservation.py` に追加）

1. 子 A の別名保存先に、上書き保存の既存の子 B の source_path を選ぶ: `resolve_child_save_targets` で B の保存先が自分の source_path のまま（キーマップ・トリガーセット・出力シーケンスの 3 種 × **行の順序 2 通り**）。
2. 既存の上書き保存どうしの共有（task_01 のテスト 6）・書かない子との共有（テスト 5）の結果が変わらない（既存テストの通過で確認）。

## 含まない

- 中止の照合・文言（task_02。B が自分の source を取った結果の `destination_duplicate` は task_02 のテスト 6 で確かめる）
- task_03〜06 の内容

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §5（`:114-131`）
2. `keyseq/application/config_service/save_path_resolution.py`（全体）
3. `keyseq/application/config_service/split_payloads.py`（全体）
4. `tests/test_child_path_reservation.py`（ヘルパーと既存テストの書き方）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_child_path_reservation -v` が全件 pass（既存 9 + 追加）
- `../../../.venv/bin/python -m unittest tests.test_save_nearby_relocation tests.test_per_keymap_bulk_save tests.test_sample_install -v` が全件 pass（22 / 42 / 17 件）
- `../../../.venv/bin/python -m unittest tests_ui.test_save_nearby_relocation_rows -v` が全件 pass（26 件）

## 完了条件

- 上記確認 pass・**reviewer 採用**。task_02 とまとめてコミットしてよい（task_02 のテスト 6 が本タスクに依存するため）。
- 実機目視は task_05 でまとめて実施。
