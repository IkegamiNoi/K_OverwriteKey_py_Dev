# decisions_archive: phase 108 カーソルグリッド編集の追加の画面からの入口と Mac での選択の表示

直接改訂モード（暫定仕様なし）・presentation と domain の純関数 1 つ・JSON スキーマ不変・Windows の見た目は不変（コードの読み取りによる）・起票元 = ユーザー要望（2026-12-18）。正本 = `features.md` §4.3 のカーソルグリッドの行・§4.7「ダイアログ」「編集の窓」「OK の検査」「他機能との関係」。

要点: キーマップの追加の画面（切替キーのまとめて設定のダイアログ）の新規の行に「カーソルグリッドを編集…」を置き、編集した形を OK で残す（チェックが偽なら `enabled` = false のまま）。macOS の Tk のボタンは背景色と凹みを描かないため、編集の窓の操作パネルの細分化のキー・操作キーのボタンを aqua だけ Label にして選択を見えるようにした。形を `grid` へ写す処理は domain の `apply_grid_shapes` に集めた。

## 判断と経緯

- 【起票時】タスク 3 つで規則上は暫定仕様先行に当たるが、仕様の変更が `features.md` の数行で文言も決まるため **直接改訂モード**（ユーザー判断）。ボタンはチェックが偽でも押せる・OK で形を残す・予約キー = 停止 / 切替・既存の切替キー・画面の全行の切替キー（ユーザー確定）。起票時の整合確認（reviewer）の指摘 2 件（§4.3・§4.7「編集の窓」・ヘルプ 3 言語）を phase.md へ **採用**。
- 【task_01】aqua だけ `tk.Label` の `_AquaKeyButton`（`invoke`・押した Label の上で離したときだけ押す・文字は黒）。実装 = codex-implementer。範囲判定とテストの直し（表示しない窓にはクリックが届かない）はメイン。reviewer = **採用**。Mac の目視 OK（ライト / ダーク）。
- 【正本の前倒し】直接改訂モードの順序（正本を先に確定）に合わせ、§4.3・§4.7「ダイアログ」「OK の検査」「他機能との関係」の改訂を task_02 の前に行った（ユーザー確定）。
- 【task_02】実装 = codex-implementer（2 回目は続きの依頼）。チェックとボタンの重なりはメインが指摘して直させた。Mac の目視でボタンの位置が編集ダイアログと揃っていないとの指摘（ユーザー）→ 同じ行の右端（記録ボタンの右端）に揃えた（メイン）。reviewer = **採用**。テストの bound method の `assertIs` → `assertEqual` はメイン。
- 【task_03】`features.md` §4.7「編集の窓」へ Mac のキーのボタン・ヘルプ 3 言語に 1 文・codebase_map。reviewer = **採用**。
- 【/refactor_check】**推奨**（M4: 形を grid へ写す項目の列挙が `apply_keymap_edit` と `_grid_from_shapes` の 2 か所に。`"top_left"` は既存の定数が無いので M6 に当たらない）→ 提案書 [36](../../../instructions/modified_proposal/36_refactor_grid_shapes_reflection.md)。ユーザー判断「このフェーズで行う」。
- 【task_03b】`domain/screen_grid/models.py` の `apply_grid_shapes` に集約（挙動不変・キーの並び不変）。実装 = codex-implementer。reviewer = **採用**。verifier（Mac）= compileall OK・tests 2665（skip 36）・tests_ui 2 本 OK。

## 残件

- Windows での目視（操作パネルのキーのボタンの見た目が変わらないこと・追加の画面のボタンの位置）と全体テスト。phase 104〜107 の Windows の残件と一緒に行う。
- 受容: 追加の画面で形を編集した後に切替キーを変えても、マスのキーとの重なりは検査し直さない（編集ダイアログと同じ）。
