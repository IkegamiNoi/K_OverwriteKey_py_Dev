# decisions_archive: phase 110 ライセンスの窓を「このアプリ」と「サードパーティ」に分ける

暫定仕様先行モード（暫定 [79](../../../instructions/history/79_split_license_window.md)・凍結）・presentation のみ（`keyseq/presentation/help/license_window.py`・メニュー・App の配線・文言）+ 配布物の README・`third_party.json` と全文は不変・起票元 = [idea_96](../../../instructions/backlog/idea_96_split_license_window.md)（ユーザー要望 2026-12-18）。
正本 = `features.md`「ヘルプメニュー」「バージョン情報・ライセンス」（とライセンスの窓を名指す条項）・`architecture.md:51`・`codebase_map.md`。

要点: ヘルプの「ライセンス」をサブメニュー「このアプリ」「サードパーティ」にし（英独は Licenses / Lizenzen）、窓を 2 つに分けた。「このアプリ」= 本体の表記と LICENSE。「サードパーティ」= `tk.PanedWindow` の左に一覧（名前・版・`License.Treeview`）・右に選んだ 1 件の全文。表示中の窓には `deiconify` しない。

## 判断と経緯

- 【暫定 79】v0.1 → deep-reviewer「修正して採用」（README の反映先・Treeview の行の高さ・tk.PanedWindow へ・codebase_map の反映先ほか）→ v0.2 → ユーザー確定 4 点（窓 2 つ・一覧は名前と版の 2 列・題名・英独の親を複数形）→ v0.3 → Codex 敵対的 needs-attention 5 件（表示中は deiconify しない・コピーは OS の標準のキー・左の初期の幅を 320 に一本化・Aqua のメニューの無効化は実機目視・features.md:1126 を反映先へ）を推奨どおり反映 → v0.4 確定。起票の整合確認（reviewer）= 修正して採用 → task への割り当てを明記。
- 【task_01】codex-delegating-implementer（Sol medium・サブエージェント不使用）。reviewer = 採用。tests_ui の 1 件はタスク定義の判定の誤り（第三者の GPL の全文にも `LICENSE` の 1 行目がある）→ 本体の著作権表記で確かめる形にメインで直した。
- 【task_02】codex-delegating-implementer（Sol medium・サブエージェント不使用）。reviewer = 採用（参考 4 点は対応不要と判断: 「このアプリ」の窓が通知を受けないテスト無し・PanedWindow の設定は実機目視・2 件以上の前提・文言の並び）。tests 2665 OK・tests_ui.test_help_window 33 OK。
- 【task_03 の完了判定】deep-reviewer = 修正して採用（中-1 = 最大化中も deiconify・中-2 = 正本の「ライセンス窓」の一括条項の掛かり方 → 一括条項を広げサードパーティ限定の条項を明記・低 = 大きさの書き方）。Codex 敵対的 = needs-attention 3 件（最大化中の deiconify・Tk 9.1 の Treeview の既定の `<<Copy>>`〔実測〕・列の境目のドラッグで版がはみ出す）→ ユーザー「推奨どおり task_02b で直して」。採らない = モーダル中の閉じる操作とキーボードUI の重なりの UI テスト（汎用の判定・Mac の目視）・正本の細部の追記・` — ` の規約の削除。
- 【task_02b】codex-implementer。`wm_state() in ("iconic", "withdrawn")`・一覧の `<<Copy>>` を break・`identify_region == "separator"` の Button-1 を break。reviewer = 採用。tests_ui.test_help_window 35 OK・tests 2665 OK。
- 【/refactor_check】**不要**（M1〜M6 該当なし。対象 6 ファイル。M3 = Treeview のスタイルの書き方は `keymap_set_history_dialog.py` に次いで 2 個目・M6 = 720 / 560 / 420 / 300 は旧 `license_window.py` と `help_window.py` に既にある直値で定数ではない）。
- 【task_03】正本反映（features.md・architecture.md・codebase_map.md）・暫定 79 凍結・idea_96 完了。

- 【実機目視の後（2026-12-19）】Mac で、メニュー・2 つの窓・コピー・最小化からの開き直しなどは OK。左右の境目がドラッグできない → `sashwidth` が Tk の既定（2.25p・flat・背景と同色）で掴めなかった。メイン画面と同じ `SASH_WIDTH`（12）にそろえた（メインで直接修正・定数 1 か所）。reviewer = 採用。tests_ui.test_help_window 36 OK。

## 残件

- Mac の実機目視の残り: 左右の境目のドラッグ（`SASH_WIDTH` へ修正後の再確認）・文字の大きさを変えた後にダイアログの間は「ライセンス」と子 2 つが無効で閉じると戻り、押していない窓が開かないこと。ほかの項目は 2026-12-19 にユーザーが確認済み。
- Windows での目視と全体テスト（tests_ui は `test_help_window` のみ実行）。phase 104〜109 の Windows の残件と一緒に行う。
