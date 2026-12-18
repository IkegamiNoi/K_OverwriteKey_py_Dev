# 暫定仕様 79: ライセンスの窓を「このアプリ」と「サードパーティ」に分ける（split_license_window）

> 状態: **凍結（2026-12-19・正本反映済）**。正本が最新。本書は経緯記録として凍結（最終 v0.4・phase 110 の主入力。版の経緯: v0.1 → 起票時 deep-reviewer「修正して採用」= v0.2 → §8 の 4 点をユーザーが確定 = v0.3 → Codex 敵対的レビュー〔needs-attention・5 件〕を推奨どおり反映 = v0.4・ユーザー確定済 2026-12-18。完了判定のレビューで、一覧のコピーを止めること・列の境目のドラッグを止めること・`deiconify` は最小化と非表示のときだけを正本に加えた〔task_02b〕）。
> 起票元: ユーザー要望（2026-12-18）/ [idea_96](../backlog/idea_96_split_license_window.md)。
> 番号対応: phase [110](../phase/110_split_license_window/phase.md) / 暫定 79 / decisions 110。

---

## §1 目的 / 背景

本体のライセンスと第三者のライセンスを別の窓に分け、第三者の 1 件ずつのライセンスを一覧から選んで読めるようにする。

### 現状監査（2026-12-18）

- `keyseq/presentation/help/license_window.py` の `LicenseWindow._content()` が、本体の表記 + `LICENSE` 全文（GPL v3・約 670 行）→ 同梱物一覧 → 各全文を 1 つの `tk.Text` に連結する。第三者の項はスクロールの最後のほう
- メニュー = `keyseq/presentation/views/menu_bar.py:94` の 1 項目（`menu.help.license`）。ヘルプのメニューの位置 5（`tests_ui/test_help_window.py` の `menu.invoke(5)`）
- App は `app.license`（`LicenseWindowController`）を持ち、最前面の同期（`app.py:828`）と終了時の close（`app.py:1050`）で呼ぶ
- macOS のモーダルの間の項目の制限（`menu_item_state._apply_submenu`）はサブメニューも再帰して無効にする。「ライセンス」は例外に入っていない（無効になる）
- 正本 = `features.md`「ヘルプメニュー」（:1081）・「バージョン情報・ライセンス」（見出し :1146・ライセンスの条項 :1149〜）ほか「ライセンス窓」を名指す条項（:728・:1125・:1204・:1239・:1297・:1514・:1516・:1522）・`architecture.md:51`
- 件数の確かめ = `tests_ui/test_help_window.py` が全文中の ` — ` の数で数え、正本（:1155 の C ライブラリの行の条項の末尾）が全文に ` — ` を含めないことを求めている
- 配布物の README（`packaging/README_dist.txt:5,8,15,18`・`packaging/macos/README_dist.txt:5,15`）が「ヘルプの「ライセンス」画面」「Help > Licenses」「Python の項」と案内している（英語の README は複数形だが実際のメニューは "License"）
- モーダルの間の閉じる操作の可否（`modal._close_allowed`）とキーボードUI の見張りは、ライセンスの窓を名指ししない汎用の判定（自プロセスの窓でメインでもキーボードUI でもない）
- Treeview の前例は `keymap_set_history_dialog.py:45` だけで、大域の `"Treeview"` スタイルへ rowheight を書く。`theme.py` は Treeview のスタイルを設定しない

## §2 確定事項（ユーザー 2026-12-18）

- **ヘルプのメニューの「ライセンス」をサブメニューにし、「このアプリ」と「サードパーティ」の 2 項目を置く**
- **「サードパーティ」の窓は、左に一覧・右に選んだ 1 件の全文**
- **第三者の 1 件ずつをメニューに並べることはしない**（OS で件数が違い、棚卸しで増減するため）
- **窓は 2 つ**（1 つの窓のタブにしない）
- **一覧は名前・版の 2 列**。ライセンス名は右の 2 行目に出す
- **窓の題名** = 「K-KeyBridge のライセンス」「サードパーティのライセンス」（§4・§5）
- **英独の親メニューを複数形にする**: en「Licenses」・de「Lizenzen」（ja「ライセンス」は変えない）

## §3 メニュー

- ヘルプのメニューの最後の項目「ライセンス」を cascade にし、子に「このアプリ」「サードパーティ」をこの順で置く。窓を開くだけなので「…」は付けない。ショートカットは付けない
- 文言キー: cascade = `menu.help.license`（既存。en を「Licenses」・de を「Lizenzen」へ変える）・子 = `menu.help.license_app` / `menu.help.license_third_party`

  | キー | ja | en | de |
  |---|---|---|---|
  | `menu.help.license_app` | このアプリ | This App | Diese App |
  | `menu.help.license_third_party` | サードパーティ | Third-Party | Drittanbieter |

- 各子は今の「ライセンス」と同じく `app.menu_commands.defer(...)` を通して開く
- macOS のモーダルの間は、cascade も子も無効（今の「ライセンス」と同じ扱い。例外に足さない）

## §4 「このアプリ」の窓

- 内容 = 本体の表記（`help.license.header`）+ 空行 + `LICENSE` 全文。読めなければ `help.license.read_error`。第三者の一覧と全文は載せない
- 題名 = `help.license.app_title`（ja「K-KeyBridge のライセンス」/ en「K-KeyBridge License」/ de「K-KeyBridge-Lizenz」）
- 大きさ・最小の大きさ・読み取り専用・縦スクロール・選択と OS の標準のコピー（Windows = Ctrl+C・macOS = Command+C。Tk の既定のバインドのまま・明示のバインドは足さない）・Escape で閉じる・右クリックのメニュー無しは今の窓のまま

## §5 「サードパーティ」の窓

- 題名 = `help.license.third_party_title`（ja「サードパーティのライセンス」/ en「Third-Party Licenses」/ de「Drittanbieter-Lizenzen」）
- 横の `tk.PanedWindow` で左右に分ける（既存の `full_view.py:46` ほかと揃える。境目はドラッグで動かせる）。最小の幅 = 左 200・右 300（`paneconfigure(minsize=...)`）。左の初期の幅 = 320（`paneconfigure(width=...)`。余りの幅は右が受け取る）
  - **左 = 一覧**: `ttk.Treeview`（`show="headings"`・単一選択・縦スクロールバー付き・横スクロールは無し）。列 = 名前 / 版（見出しのキー `help.license.column_name` / `column_version`。ja「名前」「版」/ en「Name」「Version」/ de「Name」「Version」）。名前の列が伸び（`stretch=True`）、版の列は固定の幅（`TkDefaultFont` で見出しと最も長い版の文字列が入る幅。文字の大きさの変更で行の高さと一緒に合わせ直す）。長い名前が左で切れても、右の 1 行目で正式な名前が読める。ライセンス名は右の 2 行目に出す（§2）。行は `load_third_party()` の順（= `third_party.json` の順・実行中の OS の行だけ）。iid は行の番号。全文が読めない行も一覧の見た目は変えない（右に理由を出す）。一覧での Ctrl+C は何もしない
  - 行の高さ: この窓専用のスタイル `License.Treeview` の `rowheight` を `TkDefaultFont` の `linespace + 6` にする（大域の `"Treeview"` を書き換えない）。開いたときと、文字の大きさの変更（`set_ui_font_delta` → コントローラの `on_font_changed`）で合わせ直す
  - **右 = 全文**: 読み取り専用の `tk.Text`（縦スクロール・`wrap="word"`・選択と OS の標準のコピー〔§4 と同じ〕）。内容 = 1 行目「名前 版」・2 行目 ライセンス名・空行・全文。全文が読めなければ全文の位置に `help.license.third_party_text_error`
- 開いたときは先頭の行を選び（`selection_set` と `focus(iid)`）、一覧にフォーカスを置く（上下キーで選び直すと右が替わる）。行が 0 件（エラーなし）なら右は空
- 一覧が読めないとき（`load_third_party()` がエラーを返す）: 一覧は空・右に `help.license.third_party_list_error`
- 既定の大きさ = 幅 `min(960, 画面)` × 高さ `min(600, 画面)`・最小 = 600 × 360
- 再度開いたら既存の窓を前面化し、選択は保って一覧にフォーカスを戻す。Escape で閉じる
- **前面化と `deiconify`（両方の窓）**: 表示中の窓には `deiconify` しない（`lift` と `focus_set` だけ）。最小化・非表示のときだけ今のとおり `deiconify` する。ヘルプの窓は macOS（Tk 9.1）でこの `deiconify` から落ちた実測がある（正本 `features.md:1123`）。ライセンスの窓で落ちるかは Mac の実機で確かめ、落ちたら作り直しの方式を別の idea にする（このフェーズでは作り直さない）

## §6 窓の管理

- 2 つの窓はそれぞれモーダルでない単一の窓。`LicenseWindowController` を窓のクラスで使い分け、App は `app.license`（このアプリ）と `app.third_party_license`（サードパーティ）を持つ
- 最前面の同期・終了時の close・App の Menu を付ける（`window_menubar.attach`）・モーダルの間の閉じる操作・キーボードUI の見張りの扱いは、**正本で「ライセンスの窓」と書いた条項をすべて両方の窓に当てる**。モーダルの間の閉じる操作とキーボードUI の見張りは汎用の判定なので**コードの変更は不要**（tests_ui で確かめるだけ）
- 文字の大きさの変更は、サードパーティのコントローラだけが受ける（§5 の行の高さ。`app.py` のヘルプの `on_font_changed` を呼ぶ箇所に並べる）。「このアプリ」の窓は今のまま通知を受けない
- 置き場所は `keyseq/presentation/help/`（`license_window.py` のまま。300 行を超えるなら同じパッケージで分ける）

## §7 文言

- 足す: §3〜§5 のキー（3 言語）
- 配布物の README（両 OS・日英）の案内を「ヘルプの「ライセンス」>「サードパーティ」」/「Help > Licenses > Third-Party」へ。VC++ の条件の案内は「サードパーティの Python の項」
- 消す: 使われなくなる `help.license.title`・`help.license.third_party_list_title`（3 言語）
- `help_ja.json` などの「ヘルプとライセンスのウィンドウも合わせて手前に出ます」は 2 つの窓にも当てはまるので変えない

## §8 確認事項

なし（v0.2 の 4 点は §2 へ移した）。

## §9 受け入れ条件（ドラフト）

1. ヘルプのメニューの「ライセンス」が cascade で、子「このアプリ」「サードパーティ」がそれぞれの窓を開く（§3）
2. 「このアプリ」の窓に本体の表記と `LICENSE` 全文だけが出る（§4）
3. 「サードパーティ」の窓の一覧の行数 = `load_third_party()` の件数で、行を選ぶと右がその行の「名前 版」・ライセンス名・全文になる。開いた直後は先頭の行（§5）
4. 一覧・全文の読込に失敗したときに §5 の表示になる（tests_ui で再現）
5. 2 つの窓がそれぞれ単一で、最前面に追従し、App の終了で閉じる（§6）
6. 3 言語で新しいキーがそろい、消したキーがどこからも参照されない（`tests/test_i18n.py`）
7. 文字の大きさを変えるとサードパーティの一覧の行の高さが追従し、大域の `"Treeview"` スタイルは変わらない（§5）
8. 配布物の README の案内が新しいメニューの経路になっている（§7）
8b. 表示中の窓を開き直しても `deiconify` が呼ばれない（tests_ui）（§6）
9. 全体テストに退行がない（`pitfalls/test_baseline.md`）。Mac の実機目視（ja / en / de でメニュー・2 つの窓・左右の境目のドラッグ・文字の大きさの変更・最小の窓の幅と最大の文字で版の列が読めること・Command+C で選択がコピーされること・両方の窓を最小化してからメニューで開き直しても落ちないこと・**文字の大きさを変えた後に、ダイアログを開いている間は「ライセンス」とその子 2 つが無効で、閉じると有効に戻り、閉じた直後に押していない窓が開かないこと**）。Windows の全体テストと目視は main への取り込みの後（残件）

## §10 スコープ外

- `third_party.json` と全文の中身・棚卸しの手順
- バージョン情報のダイアログ
- 一覧の並べ替え・絞り込み・全文の検索

## §11 正本反映（フェーズ末昇格・予定）

- `features.md`: 「ヘルプメニュー」（cascade と子）・「バージョン情報・ライセンス」の「ライセンス」の条項を 2 つの窓に書き分ける・:1155 の「全文には ` — ` を含めない」の理由（件数の数え方）を外す・「ライセンス窓」を名指す条項（§1 の行）を 2 つの窓に読める書き方へ
- `architecture.md:51`（`LicenseWindowController` が 2 つの窓を管理）
- `codebase_map.md`（:191・:1064・:1067 の導線・:523 の `effective_always_on_top` の対象の窓・:59 の `window_menubar` の呼ぶ側）
- `features.md:1126`（「ライセンス窓は名前付きフォントだけを使い、変更の通知は受けない」）→ 両方の窓の本文は名前付きフォントで追従し、サードパーティの窓だけが一覧の行の高さと版の列の幅のために通知を受ける、と書き換える
- `features.md` の「Ctrl+C でコピーできる」（:1149）→ OS の標準のコピー
- `features.md` の README の条項（「ライセンスの窓の Python の項」）を新しい経路へ
- 配布物の README: `packaging/README_dist.txt`・`packaging/macos/README_dist.txt`
- 実装: `keyseq/presentation/help/license_window.py`・`keyseq/presentation/views/menu_bar.py`・`keyseq/presentation/app.py`・`keyseq/shared/i18n/locales/{ja,en,de}.json`
- テスト: `tests_ui/test_help_window.py`（メニューの位置と件数の数え方の作り直し）・`tests/test_menu_bar_deferral.py`・`tests/test_app_on_close.py`（`tests/test_menu_item_state.py` は入れ子の cascade を既に確かめているので、変えるかはタスク定義で決める）

## 関連

- [idea_96](../backlog/idea_96_split_license_window.md)
- phase 70（ヘルプの窓・ライセンスの窓の導入）・phase 75（OS ごとの行）・phase 79（C ライブラリの行）・phase 87（付属の窓のメニュー）
