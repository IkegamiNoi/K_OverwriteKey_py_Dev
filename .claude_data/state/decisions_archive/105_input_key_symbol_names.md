# decisions_archive: phase 105 記録した記号キーの名前をフックと揃える（入力側）

直接改訂モード・presentation のみ・JSON スキーマ不変・起票元 = [idea_45](../../../instructions/backlog/idea_45_tk_key_capture_symbol_names.md)（入力側だけ。idea は開けておく）。正本 = `key_input.md` §7.4「カーソルグリッドの編集の窓のキーの記録」の下の phase 105 の項。

要点: トリガー・停止 / トグル・切替キーを「記録」すると、記号キーが Tk の名前（`period` 等）で保存され、フックの名前（`.`）と一致せず反応しなかった。グリッドだけが持っていた名前の決め方（テンキー → 配列 → 修飾なしの文字 → Tk の名前）を `tk_keys.resolve_input_key_name` にして 4 つの記録でも使う。

## 判断の経緯（ユーザー 2026-12-13）

- 範囲は入力側だけ。出力側（置換先・hotkey・key_hold）は両 OS の実測と設計が要るため idea_45 に残す。
- **保存済みの `period` 等は読み替えない**（ユーザー「直さない」）。記録し直すと直る。一覧では `.` と表示され区別できないことも受容。
- 暫定仕様は作らず直接改訂（正本は 1 か所・手本の動きが既にあるため）。改訂の文言は承認済み。
- `??` は文字で決めない（IME が処理中のキーや Mac の fn を誤って記録しないため）。グリッドの記録も同じになった。
- `keycode` が無い・0 のイベントは Tk の名前だけで決める（Mac で 0 を引くと vk 0 = `a` になる）。
- 停止 / トグルキーへの `+`（Windows のドイツ語配列など）を記録できるようにする → 今直す。提案書 35 → 今実施（どちらも task_01b）。

## 実装と検証

- task_01 = codex-delegating-implementer（Sol medium。**サブエージェントの起動なし**・自己申告）。reviewer = 採用。起票の整合チェックが、影響を受ける既存テスト 2 ファイルと Mac の keycode の形を見つけた。
- task_01b = codex-implementer（Luna high）。reviewer = 採用。
- 実機目視（Mac・開発実行・`manual_check.md`）: M1〜M4 期待どおり。
- 完了判定前のレビュー: deep-reviewer = 修正要（文書のみ）→ 反映 / codex-adversarial-reviewer = needs-attention → `+` は修正、Windows の名前の違い（AltGr・英字の VK に別の文字を割り当てる配列）と Mac の Option のデッドキーは前からの制約として正本 §7.4 と idea_45 に残した。
- 検証（Mac）: compileall clean / tests 2621 OK（skip 35）/ 関係する tests_ui OK / smoke OK。**Windows では未実行**。
- `/refactor_check` = 推奨（M3・記録の 4 か所の同じ式）→ 提案書 35 を task_01b で実施。
- **`tests_ui.test_grid_editor_window` の異常終了の切り分け**: 初めは変更前が 2 回とも通り、今回の変更を疑った。同じフォルダで条件を 1 つずつ変えて流すと変更なしでも 3 回中 3 回落ち、無関係と分かった。見つかった 2 つの落ち方は idea_92 に起票。

## 残件

- Windows での全体テストと、記号キーの記録の目視（US / JIS / ドイツ語の記号・デッドキー・AltGr・Scroll Lock / Num Lock・停止キーの `+`）。
- 名前が揃わないまま残るキー = 正本 §7.4「確認の範囲と、名前が揃わないまま残るもの」。出力側とあわせて idea_45。
- macOS でアプリごと落ちうる経路 2 つ = [idea_92](../../../instructions/backlog/idea_92_mac_native_crashes_on_capture_and_grid_editor.md)（優先度高め）。
