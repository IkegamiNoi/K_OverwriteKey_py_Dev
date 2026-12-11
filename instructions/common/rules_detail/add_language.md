# 画面の言語を 1 つ足す手順

> **読むとき**: 画面の言語（日本語・英語以外）を足すとき。自動読込の対象外。
> この文書と「読むもの」だけで作業できるように書いてある。ほかの文書を広く読まない。

## 1. 頼み方（そのまま貼る）

```
instructions/common/rules_detail/add_language.md に従って、画面の言語を 1 つ足してください。
- 言語: <ドイツ語>   コード: <de>   _meta.name: <Deutsch>
- キーボード配列: <足す（ドイツ語 QWERTZ・ISO・テンキーなし。de.json を全キーにする）／足さない（US TKL を使う）>
手順書の「変えてよいファイル」以外は変えず、最後に「報告」の項目を書いてください。
```

コードは英小文字・数字を `-` でつないだ形（`de`・`pt-br`・`zh-hans`）。大文字・`_` は使えない（一覧に出ない）。
**対象外**: 右から左に書く言語 / 結合文字を使う言語（タイ語・ヒンディー語等。ヘルプの絞り込みが結合文字を扱えない）。

## 2. 変えてよいファイル

| ファイル | いつ | 内容 |
|---|---|---|
| `keyseq/shared/i18n/locales/<code>.json` | 必ず（新規） | 画面の文言。`en.json` を元に全キー |
| `keyseq/presentation/help/content/help_<code>.json` | 必ず（新規） | ヘルプ本文。`help_en.json` を元に全項目 |
| `config/user/keylayout/<名前>.json` | 配列を足すときだけ | キーボード配列の見本 |
| `keyseq/presentation/welcome/welcome_result.py` | 同上 | `WELCOME_LAYOUTS` に 1 行・`LANGUAGE_LAYOUT_IDS` に 1 行だけ |
| `packaging/windows/keyseq.spec`・`packaging/macos/keyseq.spec` | 同上（`de.json` は記載済み） | `layout_names` にファイル名 |

言語の一覧・メニュー・Welcome の言語の選択肢・配布物への同梱は、上の 2 つの新規ファイルを置けば自動で付いてくる。
**ほかのコード・テスト・`ja.json`・`en.json`・正本（`spec_detail/`）は変えない。** 検査に通らないときは、テストではなく訳を直す。
正しい訳なのに通らないと判断したら、変えずに報告する。

## 3. 読むもの

- `en.json`・`help_en.json`（訳の元）と `ja.json`・`help_ja.json`（英語で意味に迷ったときだけ、同じキー・id の所）
- `instructions/common/spec_detail/ui_terms.md` §1「多言語の扱い」・§2（用語表と「アクションの種類の表示名」）・§3 の英語の規則 E1〜E7
- 配列を足すとき: ひな形の配列 JSON 1 つ・`spec_detail/features.md` の「左右の修飾キー」から「レイアウトの JSON の `key_symbols`」までの条項（`rg -n "左右の修飾キー|レイアウトの JSON の"` で探す）

## 4. 訳す

1. **先に用語表を作る**: `ui_terms.md` §2 の英語の語（Profile・Keymap・Key Remap・Trigger・Output Sequence・Hook 等）に、その言語の語を 1 つずつ決める。文言とヘルプの両方でこの語だけを使い、報告に載せる。
2. `<code>.json` を訳す（約 1,000 キー）。キーの接頭辞（`menu.`・`view.`・`config_io.` …）ごとに区切って進める。
3. `help_<code>.json` を訳す。画面の部品の名前（“Add…”・“Start (Hook On)” 等）は、手順 2 で付けた訳と**同じ表記**にする。
4. **差し込みのある文言は、入る値を呼び出し側のコードで確かめる**（`rg -n "<キー>" keyseq`）。種類名・キーの役割などの別の文言が入る所は、入れた後の文で格・性・数が崩れない形にする（例: 冠詞を差し込む側の文言に含める／「Typ: {parent}」のように独立させる）。
5. **英語が曖昧なら `ja.json` で意味を決める**（`Run all call targets` = 1 つの呼び出し先を最後まで実行、`pending` = 待機中 等。phase 103 の誤訳の多くはここ）。

用語表の語は、語形変化しても同じ語ならよい。**画面の部品を引用符で引用するときは変化させず、表示のまま書く。**

ボタン・見出し・メニューは短い語を選ぶ（窓の幅は英語と日本語で調整してある）。目安は文字数で英語の 1.3 倍まで。
**簡易表示の既定の幅は 270 px** で、次は折り返さないので特に短くする: `hook_button.start`・`stop`・`trigger_disable`・`trigger_enable`（横に 2 つ並ぶ。2 つの合計で 30 文字くらいまで）・`view.hook.individual_keys`・`view.hook.select_trigger_before_run`・`view.display.*`（33 文字くらいまで。どちらもラテン文字のとき）。
大文字の付け方・引用符・句読点はその言語の習慣に従い、全体で揃える。

ファイルは UTF-8（BOM なし）で、`en.json` と同じく 1 キー 1 行で書く。`\uXXXX` にせず文字をそのまま書く。

### 変えてはいけないもの

テストで見つかるもの:

- `<code>.json` のキーの集合と並び（`en.json` と同じ）・空の文言を作らない
- 差し込み `{name}` の名前と書式。文の中の位置は変えてよい。`{{` `}}` はそのまま残す
- 「…」（U+2026 の 1 文字）がある文言には残し、無い文言には足さない
- ヘルプの JSON の構造・`format`・`id`・`type`・配列の要素数と並び（訳すのは `title`・`text`・`items` の文字列だけ）
- ひらがな・カタカナを混ぜない（ヘルプで日本語のキー名に触れるときは `Kana` か漢字の表記にする）。**例外**: `help.license.header` と `help.version.content` の著作権の行（下）
- `menu.settings.language` は訳さず `Language` のまま（読めない言語にしても見つけられるように）
- ヘルプの本文・箇条書き・見出しを空にしない。文字は合成済みの形（NFC）で書く（検査はヘルプだけ。`<code>.json` でも守る）
- サンプル: `sample.guide.*` は改行せず、`F1`・`F12` 以外の数字（その言語の数字の文字も）を書かず、`view.display.title` と `view.display.keyboard_ui` の訳を**そのままの形で**含める（語形変化する言語では、引用符で囲んで元の形を保つ）。`sample.keymap.*`・`sample.sequence.*` は日本語と同じ文字列にしない

テストでは見つからないもの:

- 文言の中の `\n` の数と位置・先頭の `▸` `▾` `▶` 等の記号・行頭の番号・文中の `->`（`→` に変えない）
- OS の画面の名前（macOS の「システム設定」の項目等）は、その言語の OS の表記に合わせる（Apple の公式の案内のその言語のページで確かめる）
- `help.license.header` と `help.version.content` の著作権の行（`Copyright (C) 2026 池上ノイ (Ikegami Noi)`）は一字も変えない
- 空白で区切らない言語（中国語等）では、文の中に半角の空白を入れない（画面はその空白だけで折り返すので崩れる）
- キー名（`Enter`・`Ctrl`・`num 0`・`muhenkan` 等）・ファイル名とフォルダ名（`config.json`・`keymaps`）・行頭の印（`[hotkey]`・`[press]` 等）・JSON のキー名・アプリ名は訳さない
- 1 つの語に 1 つの訳（手順 1 の用語表）

## 5. キーボード配列を足す（要る言語だけ）

**要るかどうか**: その言語の利用者の多くが US 配列を使うなら足さない（中国語等）。足さなければ Welcome の初期値は US TKL になる。
次の配列は**足さずに報告する**: 修飾なしで `1` `2` `3` とラテン文字の `a`〜`z` が出ない配列（フランス語 AZERTY・キリル文字等）。サンプルの切替キーや割り当てが効かないため。

**Windows だけにする**: macOS は入力配列に依らず、キーの位置から US（か JIS）の名前を付ける（`key_input.md` §7.9）。US・JIS 以外の配列を Mac で選ぶと、`ö` 等の枠が反応せず `y` と `z` が入れ替わる。表の行に `platforms=("win32",)` を付け、Mac の Welcome には出さない（Mac の初期値は US TKL になる）。

- ひな形は全キーのある `us_tkl.json` か `jis.json`。`de.json` と `jis_test.json` は一部のキーだけなのでひな形にしない
- `layout_id` はほかと重ならない短い英小文字。`display_name` は `WELCOME_LAYOUTS` の表示名と同じにする
- 各キーの `id` は、Windows のフックがそのキーに付ける名前 = その入力配列で修飾なしで出る文字の小文字（ドイツ語の `ö`・`ß`・`#`・`<`）。**デッドキー**は単独形の文字（`^`・`´` U+00B4）。文字の出ないキーはひな形の `id` のまま
- `label` は、文字のキーは印字（大文字）、`Ctrl`・`Shift`・`Enter` 等の機能のキーはひな形の表記のまま（`Strg` 等にしない）
- 位置 `x` `y` `w` `h` は実物の並びに合わせ、枠を重ねない。ISO 配列は左 Shift の右隣にもう 1 つキーがあり（ドイツ語の `<`）、Enter が 2 段になる。`us_tkl.json` には無いので足す
- **全キーを書いたかを自分で数える**: 実物のキーを段ごとに並べた一覧を作り、JSON と突き合わせて報告に載せる（テストはサンプルが使うキーしか見ない）
- **`scan_code` は原則書かない**（書けるのは、文字でも標準のキー名でも表せない特殊キーだけ。修飾キー・Caps Lock・Windows キー・AltGr には書かない）
- 右 Alt が AltGr の配列は、右 Alt の `id` を `alt_gr` にする。`yen`・`ro` は JIS の判定に使われるので書かない
- サンプルが使うキーを必ず含める: `1 2 3 q w e r t a s d f g z x c v b h f1 f12`
- `WELCOME_LAYOUTS` に `WelcomeLayout("<layout_id>", "<display_name>", "user/keylayout/<名前>.json", ("win32",))` を**末尾に**足し、`LANGUAGE_LAYOUT_IDS` に `"<code>": "<layout_id>"` を足す
- `config/` は `.gitignore` に入っている。**新しい配列のファイルは `git add -f` しないとコミットに入らない**（`git status` にも出ない）。報告に必ず書く
- 見本が利用者のフォルダへコピーされるのは `config/user/keylayout/` が無いときだけ。**既にアプリを使っている人には新しい配列は自動で届かない**（配布物から `config/user/keylayout/` へ写し、外部レイアウトとして追加してもらう）
- **`de.json` を全キーにするとき**: `layout_id` は `de` のまま変えない（利用者の `config.json` に選択が保存されている）。既に `de.json` を登録している人は同じ id を追加できないので、登録先のファイルを差し替えて配列を選び直してもらう
- `de` 以外の新しい配列は、枠の重なりと修飾キーの `scan_code` がテストで見つからない（`tests/test_keyboard_layout_files.py` の `LAYOUT_PATHS` に無いため）。自分で確かめ、追加の案を報告する

## 6. 確かめる

JSON として読めること（python が無ければ PowerShell の `Get-Content -Raw -Encoding utf8 <ファイル> | ConvertFrom-Json`）と、`git status --short` に「変えてよいファイル」以外が無いこと（新規のファイルは `git diff` に出ない。新しい配列は `git status --short --ignored config`）を見てから、次を流す
（python は `.venv` のもの。worktree からは `../../../.venv/Scripts/python.exe`、リポジトリのルートからは `.venv/Scripts/python.exe`、Mac は `.venv/bin/python`。素の `python` は使わない）。

```
<python> -m unittest tests.test_i18n tests.test_help_content tests.test_sample_config tests.test_first_launch tests.test_keyboard_layout_files tests.test_macos_key_table tests.test_menu_bar_deferral
<python> -m unittest tests_ui.test_welcome_window tests_ui.test_ui_language tests_ui.test_prohibited_assign_keys_ui
```

**python を動かせない環境（Codex のサンドボックス等）では、流さずに「テスト未実行」と報告する**（通ったとは書かない）。頼んだ人か Claude（`verifier`）が流す。

## 7. 報告

1. 変えたファイル・テストの結果（または未実行）
2. 用語表（英語 → その言語）
3. 英語よりかなり長くなったボタン・見出し・メニューの文言と、訳に迷った文言（キーと訳）
4. 配列を足したなら: 段ごとのキーの一覧・`git add -f` が要るファイル・`id` に自信の無いキー
5. 正本の直す所の案（自分では書き換えない）: `ui_terms.md` §1「多言語の扱い」の対応言語・`features.md` §4.6「ヘルプの窓」の同梱ファイルの列挙 / 配列を足したなら `features.md` §4.6 の見本の説明と Welcome の窓の 2 の「今は〜」・`data_schema.md` §5.4 の Welcome の条項の「今は〜」
6. 配列を足したなら、ヘルプで見本のファイル名を列挙している所（`rg -n "us_tkl.json" keyseq/presentation/help/content`）に足す案

## 8. 人が確かめること

- メニュー「Language」で切り替え、Welcome・詳細表示・簡易表示・主なダイアログ・ヘルプを開く: はみ出し・切れ・文字化け（□）・不自然な折り返し。簡易表示は既定の幅で、フックの停止中・実行中・一時停止中の 3 つとも見る
- 配列を足したなら、Windows でその配列の実機（または OS の入力配列を切り替えて）: 記号・固有の文字・デッドキー・AltGr の枠、キー置換の元と先。AltGr の配列は実機で確かめたことがない
- 配列を足したなら、Mac の Welcome でその言語を選ぶ: 配列が一覧に出ず、US TKL になる
- 訳の質（その言語を読める人）
