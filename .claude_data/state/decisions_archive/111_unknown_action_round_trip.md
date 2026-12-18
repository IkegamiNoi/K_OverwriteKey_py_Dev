# decisions_archive: phase 111 知らない種類のアクションの行を、変えていない欄は元のまま保存し直す

直接改訂モード・presentation のみ（`keyseq/presentation/dialogs/action_dialog.py` の `on_ok` の未知の種類の分岐）+ テスト・保存の形は不変・起票元 = [idea_95](../../../instructions/backlog/idea_95_unknown_action_type_round_trip.md)（phase 109 の Codex 敵対的レビュー・phase 72 からの既存の動き）。
正本 = `features.md` §4.6 カウンターの「既存の行を開いたとき」（922 行）。

要点: 未知の種類の行を OK したとき、値・ラベルの欄ごとに、開いたときの欄の文字（`set` 直後の `get()`）から変えていなければ元の値をそのまま残し（キーの有無・型・空白）、変えた欄だけ従来どおり写す。未知の種類では値の欄が出ないので、画面から変えられるのはラベルだけ。

## 判断と経緯

### 【起票】欄ごとに「変えていなければ元の値を残す」（2026-12-18・ユーザー判断「欄ごとの方針で起票」）
- 値・ラベルの欄ごとに、OK 時の欄の文字が開いたときと同じなら元の dict の値をそのまま残す（キーの有無・型・空白）。変えた欄だけ従来どおり写す（ラベルは strip）。
- 不採用: 両方とも変えていないときだけ元の dict を返す案（片方を変えるともう片方も変わるため）。
- 直接改訂モード（正本 `features.md` §4.6 の 1 文を task_01 で先に改訂）。

### 【task_01・task_02 完了】reviewer 採用（2026-12-18）
- task_01: 正本 `features.md:922` を欄ごとの扱いへ改訂。task_02: `codex-implementer`（Luna high）が `action_dialog.py` と往復テスト 4 件を実装。
- verifier: compileall OK / tests_ui.test_action_dialog_labels 12 OK / test_action_dialog_control 51 OK / test_internal_value_codes 6 OK。

### 【task_03 の完了判定】（2026-12-19・ユーザー「推奨どおり締める」）
- deep-reviewer = 完了可。Codex 敵対的 = needs-attention 1 件（medium）。どちらも「未知の種類では値の欄が出ない〔`action_dialog.py:569`・`features.md:941` で裏取り〕のに 922 行が値も画面から変えられるように読める」→ **922 行に補足（採用・コードとテストは不変）**。
- 「`0` / `null`」→「`0` / `null` など偽の値」（採用）。値の比較の単純化（除外: 将来値の欄が出ても正しく動く形のため）。キーのある行で数値のラベルを変えて戻すテスト（保留: 値とラベルで処理が対称）。
- 全体テスト（Mac）: tests 2665 OK（skip 36）/ tests_ui 110 モジュール中 2 失敗 = `test_config_io_characterization_keymap_set_startup` 1 件（既知）・`test_compact_keymap_height` 2 件（40b5ff3c でも同じ = 既存・`test_baseline.md` へ追記）。
- 【/refactor_check】**不要**（対象 `action_dialog.py` のみ +6/-2・M1〜M6 該当なし）。

## 残件

- Windows での全体テスト（tests_ui の `test_action_dialog_labels` を含む）。
- `test_compact_keymap_height` の Mac での 2 件の失敗（既存・原因未調査・`test_baseline.md`）。
