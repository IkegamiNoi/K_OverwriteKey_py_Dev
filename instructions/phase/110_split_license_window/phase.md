# phase.md

## フェーズ名

ライセンスの窓を「このアプリ」と「サードパーティ」に分ける（split_license_window）

## フェーズの目的

ヘルプのメニューの「ライセンス」をサブメニューにし、本体のライセンスの窓と、第三者のライセンスを一覧から 1 件ずつ選んで読む窓に分ける。

**対象レイヤ = presentation のみ（`keyseq/presentation/help/`・メニュー・App の配線・文言）+ 配布物の README。`third_party.json` と全文の中身・domain / application・保存の形は変えない。OS 差 = Mac のコピーのキーと `deiconify` の扱い（コードの分岐は足さない）。**

- 起票元: [idea_96](../../backlog/idea_96_split_license_window.md)（ユーザー要望・2026-12-18）。
- 主入力（暫定仕様）: [79_split_license_window.md](../../history/79_split_license_window.md)（v0.4・ユーザー確定済 2026-12-18）。
- モード: **暫定仕様先行モード**（複数ファイル・探索的に詰めたため）。番号対応: phase 110 / 暫定 79 / decisions 110。

## 確定（ユーザー 2026-12-18）

暫定 79 §2 が正。要点:

- 「ライセンス」→ サブメニュー「このアプリ」「サードパーティ」。第三者を 1 件ずつメニューに並べない。
- 窓は 2 つ。題名 =「K-KeyBridge のライセンス」「サードパーティのライセンス」。
- サードパーティの窓 = 左に一覧（名前・版の 2 列）・右に「名前 版」/ ライセンス名 / 全文。
- 英独の親メニューを複数形（Licenses / Lizenzen）。
- 表示中の窓には `deiconify` しない。コピーは OS の標準のキー。

## スコープ

### 含む

- メニュー（`views/menu_bar.py`）・ライセンスの窓とコントローラ（`help/license_window.py`）・App の配線（`app.py` の最前面の同期・終了時の close・文字の大きさの通知）
- 文言 `keyseq/shared/i18n/locales/{ja,en,de}.json`
- 配布物の README（`packaging/README_dist.txt`・`packaging/macos/README_dist.txt`）
- テスト（`tests_ui/test_help_window.py` ほか暫定 79 §11）
- 正本 `features.md`・`architecture.md`・`codebase_map.md` の改訂（フェーズ末）

### 含まない（後送り）

- `third_party.json` と全文の中身・棚卸し・バージョン情報のダイアログ
- 一覧の並べ替え・絞り込み・全文の検索
- 最小化からの作り直しの方式（Mac の実機で `deiconify` から落ちたら別の idea にする）

## このフェーズで読むファイル

1. 暫定仕様 [79_split_license_window.md](../../history/79_split_license_window.md)（全体）
2. `instructions/common/spec_detail/features.md`「ヘルプメニュー」（:1081）・「バージョン情報・ライセンス」（:1146〜）・:1123〜1126
3. `keyseq/presentation/help/license_window.py`・`third_party.py`・`keyseq/presentation/views/menu_bar.py`・`keyseq/presentation/app.py`（`license` の参照 :354 / :828 / :1050・文字の大きさの通知 :630 付近）
4. `keyseq/shared/i18n/locales/{ja,en,de}.json`（`menu.help.license`・`help.license.*`）
5. テスト: `tests_ui/test_help_window.py`・`tests/test_menu_bar_deferral.py`・`tests/test_app_on_close.py`・`tests/test_menu_item_state.py`・`tests/test_i18n.py`
6. Tk の注意: `instructions/common/rules_detail/pitfalls/tk_gui.md`

## タスク

- task_01: メニューのサブメニュー・2 つのコントローラ・「このアプリ」の窓（暫定 79 §3・§4・§6 の窓の管理〔コントローラを窓のクラスで使い分け・`app.third_party_license`・最前面の同期と終了時の close を両方へ・`window_menubar.attach`・`deiconify`〕・§7 の文言〔`help.license.title` を消す〕と README。サードパーティの窓は今の連結の表示のまま題名だけ変えてよい。受け入れ条件 §9-1・2・5・6・8・8b。テスト = `test_help_window.py`・`test_menu_bar_deferral.py`・`test_app_on_close.py`）
- task_02: サードパーティの窓の 2 ペイン（暫定 79 §5・§6 の文字の大きさの通知・§7 の `help.license.third_party_list_title` を消す。受け入れ条件 §9-3・4・7）
- task_02b_license_window_review_fixes: 完了判定レビューの指摘 3 件（表示中は最大化でも `deiconify` しない・一覧の Tk 9.1 の既定のコピーを止める・一覧の列の境目のドラッグを止める）。ユーザー判断 2026-12-19。task_03 の締めの前に行う
- task_03: 正本反映・フェーズの締め（暫定 79 §11 を正本へ昇格・暫定 79 の凍結・`decisions_archive/110_split_license_window.md`・`current.md`・idea_96 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Mac の実機目視〔§9-9〕はユーザー・idea_96 の概要の列の記述を確定〔2 列〕に整える・Windows の目視と全体テストは残件）

## レビュー方針

- 消した文言キーがどこからも参照されていない（動的参照を含む）・3 言語でキーがそろう
- 大域の `"Treeview"` スタイルを書き換えていない
- 2 つの窓がどちらも最前面の同期・終了時の close の対象になっている
- モーダルの間の閉じる操作・キーボードUI の見張りに余計な分岐を足していない（汎用の判定のまま）
