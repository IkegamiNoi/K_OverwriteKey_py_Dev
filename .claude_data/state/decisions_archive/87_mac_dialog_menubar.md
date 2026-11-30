# decisions_archive: phase 87 macOS でダイアログが前にあるときも App のメニューを出す

暫定仕様先行モード（暫定 66 v0.7・凍結）・JSON スキーマ不変・起票元 [idea_77](../../../instructions/backlog/idea_77_mac_menubar_while_dialog_front.md)。

要点: macOS（Tk 9.1 Aqua）で、`grab_modal` のダイアログ・グリッド編集の操作パネル・ヘルプ・ライセンス・キーボードUI の窓にも App の Menu を付ける（`presentation/window_menubar.py`。Tk は窓ごとに複製を作り、項目の状態は元の Menu に当てれば全部の複製に伝わる・`overrideredirect` の窓は除く・作り直しは `after(0)` で付け直す）。制限の間（モーダル・終了の流れ〔`on_close` の処理中を含む〕）は「終了」「ガイド」「FAQ」以外を無効にし（`views/menu_item_state.py`）、ガイド / FAQ はモーダルの間に `after(0)` で開く（実行時の判定で捨てる・開く前にいちばん内側のダイアログの「?」と同じキー記録の停止）。Windows は不変。正本 = `features.md` §4.8「付属の窓のメニュー」「メニューの処理」の「制限の間の項目」・§4.6「モーダルダイアログの作法」「ヘルプの窓」/ `codebase_map.md`。

## タスクと実装エージェント

- task_01 Mac 実機の実測 ba5ccad9（一時の probe はメインが書いて消した）。
- task_02 付ける仕組み 24b39e84（codex-delegating-implementer・サブエージェント起動なし・reviewer 採用）。
- task_03 制限の間の項目の状態 5680d91d（codex-delegating-implementer・サブエージェント起動なし・reviewer 採用）。
- task_04 統合確認・目視 179728dc / task_04a 統合レビューの採用分 de24957e（codex-delegating-implementer・サブエージェント起動なし）/ task_04b メニューのガイド・FAQ でキー記録を止める f7dd549d（codex-implementer・テスト 1 行をメインが修正）。いずれも reviewer 採用。
- task_05 正本反映と記録 = 本コミット。
- 統合レビュー = deep-reviewer（採用）＋ codex-reviewer（P2×2）。フェーズ完了判定前 = deep-reviewer（修正して採用）＋ Codex 敵対的（4 件）。採否は下の節。
- refactor_check: **不要**（下の「【task_05】/refactor_check」）。

## 保留・除外にした指摘の中身（フェーズ完了判定前の deep-reviewer 必須 2）

- 統合 deep 2（保留）: App の `_on_modal_front_changed` で `help.on_modal_front_changed()` が例外を出すと `apply_menu_item_state` が飛ぶ。中身は `after_idle` だけで起きにくく、害はガイド / FAQ が有効に見えるだけ（押しても実行時に捨てる）。
- 統合 deep 3（除外）: 例外の項目をラベルで照合している。同じ下位メニューの中でラベルは重ならず、言語の切り替えは再起動で作り直すので成り立つ（codebase_map に前提を書いた）。
- 統合 deep 4（保留）: `_abort` の通知が `finally` の連鎖の外にあり、`release_for_quit` が例外を出すと次にモーダルの有無が変わるまで「終了」以外が無効のまま。
- 統合 deep 5（採用 → task_04a）: `on_close` の間に `in_progress` が偽になる（= Codex P2-1）。
- 統合 deep 6（正本の文言）: メッセージの窓の出入りでは当て直さない。その間ガイド / FAQ は有効に見えるが、押しても実行時に捨てる（= 完了前 Codex 4）。
- 統合 deep 7（保留）: `apply_menu_item_state` が `TclError` しか吸収しない（`nametowidget` の `KeyError`・`menu_exempt_items` の欠落）。本番では起きず、終了中のログが増えるだけ。
- 統合 deep 8（正本の文言）: 初回起動の Welcome は Menu を作る前に開くので付かない（対象外として正本に書いた）。
- 統合 deep 9（除外）: Windows でも作り直しで `after(0)` を予約するが、覚えた窓は空で何もしない。
- 完了前 deep 6（正本の文言）: `after(0)` までにモーダルが閉じても開く（持ち主は開く時点で決める）。
- 完了前 deep 7・10（保留）: 上の deep 7 と同じ / 窓ごとの `attach` の呼び出しのテストは `grab_modal` の分だけ（ヘルプ・ライセンス・キーボードUI・パネルは目視 1 で確認）。
- 完了前 deep 8（訂正）: task_04a の設計メモ「`_confirming` の間に `request_quit` で `_pending` が立ちうる」は誤り。`on_close` が先に `_closing` を立てるので `request_quit` が捨てる（codebase_map に正しい理由を書いた）。
- 完了前 Codex 2（保留）: モーダルの無いふつうの終了（`on_close` を直接通す）で開く子の保存のダイアログの間はガイド / FAQ が押せる。暫定 66 の制限はモーダルの間の終了の流れだけが対象で、害はない（正本に書いた）。
- 完了前 Codex 3（保留）: 作り直しから `after(0)` の付け直しまでの間に同じイベントの処理でモーダルが開くと、古い複製に制限が当たらない（狭い間）。
- 保留分は `instructions/backlog/deferred_tasks.md`「付属の窓のメニュー（phase 87 由来）」にも置いた。

## 残る挙動・別件

- 入力欄の取り消し（Cmd+Z / Ctrl+Z）は元から未実装 → [idea_78](../../../instructions/backlog/idea_78_entry_undo_shortcut.md)。
- Tk Aqua の複製の振る舞い（状態を当てた後に作った複製が状態を引き継ぐ・付け直しで押した項目が壊れない）とグローバル grab の間のメニューは、Mac の目視 1〜10 で確認した（自動のテストでは確かめきれない）。

---

## phase 87（macOS でダイアログが前にあるときも App のメニューを出す・暫定 66）

### 【起票】案 A・Q1〜Q5・確定前の Codex 敵対的レビューの指摘 1〜5 を推奨どおり反映（2026-11-30・ユーザー確定）
- 経緯と条項は暫定 66 v0.5 の §2・ヘッダの版の変遷。

### 【task_01 自動の実測】Tk 9.1.0 Aqua で設計の前提は成り立つ（2026-11-30・probe `--auto`）
- 同じ Menu を Toplevel の `menu` に付けると窓ごとに複製（`.!toplevel.#!menu` 以下・下位のメニューも）ができる。`overrideredirect` の窓にも例外なく付く（→ §3.2 の除外は自前で判定する必要がある）。
- 元の Menu の下位メニューへの `entryconfigure(state=disabled)` / 戻しは、すべての複製に伝わる（M7 の前提）。
- 作り直し + `after(0)` の付け直しで、付け直した窓は新しい複製に替わり状態も当たる。**付け直さなかった窓は古い複製のまま**（古い Menu は残る）→ §3.2 の「付け直し必須」が正しい（M5 の前提）。
- `grab_set_global()` は取れる（`global`）。
### 【task_01 目視】M1・M2・M4・M7 は問題なし → §3.2・§3.3 をそのまま進める（2026-11-30・ユーザー・probe の目視）
- M1（ダイアログ 2 種・非モーダルが前でも App のメニュー）/ M2（grab の間に Quit・Guide が呼ばれる）/ M4（Cmd+N が誤って動かない・入力欄の Cmd+C/V は効く）/ M7（無効の表示と押せないこと・戻せる）= 問題なし。止める条件（M1・M2・M5・M7）には当たらない（M5 は自動の実測で前提を確認済）。
- M5 は probe では前提（作り直し + 付け直しで新しい複製に状態が当たる）だけを確認した。**M5 本体**（フォントの変更で落ちない・作り直し前から開いていた窓でも無効化と復帰）と **M2 のグリッド編集の条件**（パネルから上端へ動かして「終了」）と **M3**（チェック・ラジオの印の一致）は App でしか確かめられないため task_04 の目視で行う。**M2・M5 は §4 の止める条件のまま**（task_04 で不成立なら止めて相談・設計を足す）。M6 は個別の報告なし（参考扱い）。
- reviewer: 修正して採用（M5 本体・M2 のグリッド編集の条件・M3 が task_04 に残ることの明記 → 本項と phase.md の task_04 の行に反映）。

### 【task_02】付ける仕組み（`presentation/window_menubar.py`）を採用（2026-11-30）
- codex-delegating-implementer（本体 7 ファイルで目安に該当）・**サブエージェントは起動されず**（自己申告）。verifier: tests 2302 OK・tests_ui 7 モジュール 162 件 pass。reviewer 採用（参考: 別 Menu の連続登録で付け直しが複数予約されるが冪等で無害）。

### 【task_03】制限の間の項目の状態（`views/menu_item_state.py`）を採用（2026-11-30）
- codex-delegating-implementer（テスト 3 ファイルで目安に該当）・**サブエージェントは起動されず**（自己申告）。例外の項目は `app.menu_exempt_items`（quit / help の (下位メニュー, ラベル)）で判定。終了の流れは `on_state_changed` を App から渡す（controllers → views の import なし）。verifier: tests 2318 OK・tests_ui 7 モジュール pass。reviewer 採用。
- 参考指摘（対応せず）: `_abort` の `release_for_quit` が例外で抜けると通知されずメニューが無効のまま残りうる（タスク定義どおり `finally` の連鎖の後）/ `_apply_submenu` は 1 件の TclError でその下位メニューの残りを飛ばす（終了中のみ）。

### 【task_04 統合確認・レビュー】採否（2026-11-30・ユーザー「推奨どおり直す」）
- verifier: tests 2318 OK・smoke OK・tests_ui 87 本中 81 pass。task_02 由来の退行 2 本（`test_child_save_dialog` 31・`test_config_io_characterization` 5。偽の窓に `tk` が無い）。揺れ 4 本は再実行で pass。
- 採用 → task_04a: ①退行（Codex P2-2）②on_close の間も `in_progress` を真に（Codex P2-1 = deep 参考 5。暫定 66 §3.3 の文言に実装を合わせる）③App の配線のテスト（deep 推奨 1）。
- 正本の文言で扱う（task_05）: deep 6（メッセージの窓の出入りでは当て直さず、その間のガイド / FAQ は実行時に捨てる）・deep 8（初回のようこそはメニュー登録前のため対象外）。保留: deep 2・4・7。除外: deep 3・9。目視に deep の (a)〜(f) を足す（task_04 の 7〜10・(e) は 4 に含む）。

### 【task_04a】採用（2026-11-30）
- codex-delegating-implementer（テスト 4 ファイル）・**サブエージェントは起動されず**（自己申告）。`_confirming` を足し `in_progress` に含める（`request_quit` の受け付けの条件は不変）。verifier: tests 2321 OK・tests_ui 5 モジュール pass（退行 2 本を含む）。reviewer 採用。

### 【task_04 目視】Mac の 1〜10 は問題なし（2026-11-30・ユーザー）
- M2 のグリッド編集の条件・M5 本体・M3 を含め成立 → §4 の止める条件に当たらない。Windows の退行の目視は未報告（task_05 の前に確認する）。
- ユーザー指摘: Cmd+Z は元から未実装（入力欄に取り消しが無い・Tk の Entry は持たない）で退行ではない → 暫定 66 v0.6 で §4 M4・§6 の 5 から Z を外す（ユーザー判断）。対応の要否は [idea_78](../../instructions/backlog/idea_78_entry_undo_shortcut.md) へ。

### 【フェーズ完了判定前のレビュー】採否（2026-11-30・ユーザー）
- deep-reviewer: 修正して採用（コードに必須の欠陥なし）。必須 1 = Windows の目視と tests の実行（ユーザーが Windows で確認する）/ 必須 2 = 保留・除外した指摘の中身を decisions_archive/87 に書く（task_05）。推奨 3（04a の後の tests_ui を広く）は task_04b の検証で実施。推奨 4（current.md の次の idea）は修正済み、推奨 5・参考 6・8・9 は task_05。参考 7・10 は保留。参考 8: task_04a の設計メモ「`_confirming` の間に `request_quit` で `_pending` が立ちうる」は誤り（`on_close` が先に `_closing` を立てるため `request_quit` が捨てる）。
- Codex 敵対的: ①メニューのガイド / FAQ がダイアログのキー記録を止めない → **採用・task_04b**（暫定 66 v0.7）。②モーダルの無いふつうの終了で、子の保存のダイアログの間にガイドが押せる → **保留**（暫定 66 の制限はモーダルの間の終了の流れだけが対象・害なし）。③作り直しの直後から after(0) までの間、古い Menu の複製が制限を受けない → **保留**（同じイベントの処理の中でモーダルが開くときだけの狭い間）。④メッセージの窓の間もガイド / FAQ が有効の表示 → 決定済み（deep 6・正本の文言で書き分ける）。

### 【task_04b】採用（2026-11-30）
- codex-implementer（本体 2 ファイル）。`add_help_button` が `before_open` をダイアログに記録し、`open_help_during_modal` が捨てる判定の後・`help.open` の前に `run_before_open(innermost)` を呼ぶ。Codex のテスト 1 件の最後の行の誤り（捨てる条件なのに `help.open` が呼ばれたことを確かめていた）はメインが 1 行で修正。verifier: tests 2324 OK・tests_ui 16 モジュール pass。reviewer 採用。

### 【task_05】/refactor_check: 不要（2026-11-30）
- 測定（verifier・`fc966e0f..HEAD -- keyseq/`・11 ファイル +205 / -7）: M1 = 600 行超は app.py（+8）・keyboard_window.py（+2）で増分が閾値未満 / M2 = 80 行超の新規なし（最長は `_apply_submenu` の約 24 行）/ M3 = 3 個目のコピーなし（ガイド / FAQ を許す条件が `help_allowed_during_modal` と `open_help_during_modal` に 2 か所 → deferred_tasks に記録）/ M4 = `menu_item_state` の項目の種類（separator / tearoff / cascade）の分岐が 1 か所増えたが Tk の API の固定の値で「追加のたびに全箇所を直す」形ではない → 非該当 / M5 = 0 / M6 = `"guide"` / `"faq"` は元のコードの直値で、対応する定数は無い → 非該当。
- Windows の目視と tests / tests_ui: 問題なし（ユーザー・2026-11-30）。
