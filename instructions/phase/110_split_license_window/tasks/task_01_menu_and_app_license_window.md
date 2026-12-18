# task_01_menu_and_app_license_window

## 目的

ヘルプのメニューの「ライセンス」をサブメニュー「このアプリ」「サードパーティ」にし、それぞれが別の窓を開くようにする。
「このアプリ」の窓は本体の表記と `LICENSE` 全文だけを出す。窓の管理（2 つのコントローラ・最前面・終了時の close・`deiconify`）と文言・配布物の README もここで行う。
根拠 = 暫定 79 §3・§4・§6・§7。

**presentation 限定 + 文言 + 配布物の README。domain / application・`third_party.json` と全文・保存の形は不変。サードパーティの窓の 2 ペイン化は task_02。**

## 対象範囲（presentation・文言・README）

### `keyseq/presentation/help/license_window.py`

- 今の `LicenseWindow` を 2 つの窓のクラスに分ける（共通部分は基底クラスにまとめてよい）
  - `AppLicenseWindow`: 題名 `tr("help.license.app_title")`。内容 = `help.license.header` + 空行 + `load_license_text()`（読めなければ `help.license.read_error`）。第三者の一覧と全文は出さない。大きさ・最小・`Text` の設定・Escape・`window_menubar.attach`・`apply_topmost` は今のまま
  - `ThirdPartyLicenseWindow`: 題名 `tr("help.license.third_party_title")`。内容は**今の第三者の部分の連結のまま**（一覧の見出し・`名前 版 — ライセンス` の行・各全文。読めないときの文言も今のまま）。本体の表記と `LICENSE` は出さない。2 ペイン化は task_02
- `LicenseWindowController.__init__(self, app, window_class)` で開く窓のクラスを受け取る。`open` / `close` / `apply_topmost` / `window` / 破棄の扱いは今のまま
- **`open()` の既存の窓の前面化**（§6）: 窓が表示中（`state() == "normal"`）なら `deiconify` を呼ばず `lift` と `focus_set` だけ。最小化・非表示のときだけ今のとおり `deiconify` してから `lift` / `focus_set`

### `keyseq/presentation/app.py`

- `self.license = LicenseWindowController(self, AppLicenseWindow)`・`self.third_party_license = LicenseWindowController(self, ThirdPartyLicenseWindow)`（:354 付近）
- 最前面の同期（:828 付近）と終了時の close（:1050 付近）を `third_party_license` にも同じ形（それぞれ try / except とログ）で足す

### `keyseq/presentation/views/menu_bar.py`

- :94 の「ライセンス」の command を cascade（`tk.Menu(help_menu, tearoff=False)`・ラベル `menu.help.license`）に替え、子に `menu.help.license_app`（`app.license.open()`）・`menu.help.license_third_party`（`app.third_party_license.open()`）をこの順で置く。どちらも `app.menu_commands.defer(...)` を通す。`menu_exempt_items` は変えない

### 文言 `keyseq/shared/i18n/locales/{ja,en,de}.json`

| キー | ja | en | de |
|---|---|---|---|
| `menu.help.license`（既存・en / de を変更） | ライセンス | Licenses | Lizenzen |
| `menu.help.license_app`（新） | このアプリ | This App | Diese App |
| `menu.help.license_third_party`（新） | サードパーティ | Third-Party | Drittanbieter |
| `help.license.app_title`（新） | K-KeyBridge のライセンス | K-KeyBridge License | K-KeyBridge-Lizenz |
| `help.license.third_party_title`（新） | サードパーティのライセンス | Third-Party Licenses | Drittanbieter-Lizenzen |

- `help.license.title` を 3 言語から消す（使う箇所が無くなる）。`help.license.third_party_list_title` は task_02 まで残す

### 配布物の README（§7）

- `packaging/README_dist.txt`: :5「ヘルプの「ライセンス」画面」→「ヘルプの「ライセンス」>「サードパーティ」」・:8「ヘルプの「ライセンス」画面の Python の項」→「ヘルプの「ライセンス」>「サードパーティ」の Python の項」・:15 / :18「Help > Licenses」→「Help > Licenses > Third-Party」
- `packaging/macos/README_dist.txt`: :5 と :15 を同じ形に

### テスト

- `tests_ui/test_help_window.py`
  - :147 の期待値の最後の「ライセンス」は cascade のラベルのまま。cascade の子のラベルが「このアプリ」「サードパーティ」の順であることを足す
  - :169-172: 位置 5 の cascade の子 0 / 1 を `invoke` し、`app.license.open` / `app.third_party_license.open` がそれぞれ 1 回呼ばれることに直す
  - :247-267 を 2 つに分ける: 「このアプリ」の窓（題名・`K-KeyBridge\n` で始まる・`LICENSE` の 1 行目を含む・` — ` を含まない・再度開くと同じ窓・grab と transient なし）／サードパーティの窓（題名・` — ` の数 = `load_third_party()` の件数・各見出し・本体の著作権表記を含まない。第三者の GPL の全文にも `LICENSE` の 1 行目と同じ文字列があるため 1 行目では確かめない）
  - :269-296 の最前面と終了時の close を両方の窓で確かめる
  - 表示中の窓をもう一度 `open()` しても `deiconify` が呼ばれない（`patch.object(window, "deiconify")`）ことを足す（§9-8b）
- `tests/test_menu_bar_deferral.py:39`: `app` に `third_party_license=SimpleNamespace(open=Mock())` を足す（件数の式が通ることを確かめる）
- `tests/test_app_on_close.py:13`: Mock にする名前に `third_party_license` を足し、close されることを確かめる既存の形があればそれに並べる

### 設計メモ / 制約

- モーダルの間の閉じる操作（`modal._close_allowed`）とキーボードUI の見張りは汎用の判定なので**触らない**
- macOS のモーダルの間の無効化は `menu_item_state._apply_submenu` が cascade の子まで再帰するので**触らない**
- コピーのキーに明示のバインドを足さない（Tk の既定のまま）
- 文字の大きさの通知（`on_font_changed`）は task_02

## 読むファイル

1. 暫定仕様 `instructions/history/79_split_license_window.md` §3・§4・§6・§7
2. `keyseq/presentation/help/license_window.py`（全体）
3. `keyseq/presentation/views/menu_bar.py:80-105`
4. `keyseq/presentation/app.py:350-358`・`:820-835`・`:1044-1055`
5. `keyseq/shared/i18n/locales/{ja,en,de}.json` の `menu.help.license` 付近（:251）と `help.license.*`（:708-713）
6. `packaging/README_dist.txt`・`packaging/macos/README_dist.txt`
7. `tests_ui/test_help_window.py:90-110`・`:125-175`・`:245-300`・`tests/test_menu_bar_deferral.py:20-60`・`tests/test_app_on_close.py:1-40`

## 含まない

- サードパーティの窓の 2 ペイン・行の高さ・文字の大きさの通知・`help.license.third_party_list_title` の削除（task_02）
- 正本 `spec_detail/`・`codebase_map.md` の改訂（task_03）
- 最小化からの作り直しの方式（このフェーズでは作らない）

## 確認

- verifier（Mac・`../../../.venv/bin/python`）:
  - `-m compileall -q keyseq tests tests_ui`
  - `-m unittest tests.test_menu_bar_deferral tests.test_app_on_close tests.test_menu_item_state tests.test_i18n tests.test_help_content tests.test_third_party`
  - `-m unittest tests_ui.test_help_window`（単独で流す）
  - `-m unittest discover -s tests`（全体・`pitfalls/test_baseline.md` と比べて退行なし）
- `grep -rn "help.license.title\"" keyseq tests tests_ui` が 0 件

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて（Mac・ユーザー）。
