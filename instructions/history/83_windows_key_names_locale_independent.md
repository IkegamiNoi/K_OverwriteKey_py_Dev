# 暫定仕様 83: Windows のキー名を入力配列の言語に依らず揃える（windows_key_names_locale_independent）

> 状態: **未凍結・v0.4・ユーザー確定済（2026-12-21）・実装着手可・主入力**（v0.1 → deep-reviewer「修正要」→ v0.2 → Codex 敵対的レビュー needs-attention〔high 2・medium 1〕→ v0.3 → ユーザー確定 v0.4）。本書がこのフェーズの確定設計（フェーズ中は正本を直接改訂しない）。
> フェーズ末タスクで正本 `instructions/common/spec_detail/` へ昇格し本書を凍結する。
> 起票元: idea_45 の Windows 側（ユーザー 2026-12-21「両方を直す」）。番号対応: phase 118 / 暫定 83 / decisions 118。

---

## §1 目的 / 背景

Windows で、記録したキーの名前（トリガー・停止 / トグル・切替キー等）とフックが実行時に付ける名前が一致せず、記録したキーが反応しないものがある。2 種類を直す。

1. **Lock キー等の記録の名前**（どの入力配列でも）: 記録は Tk の keysym を小文字にした `scroll_lock` / `num_lock`、フックは `scroll lock` / `num lock`。
2. **入力配列の言語で変わるフックの名前**: keyboard ライブラリは文字を出さないキーの名前を `GetKeyNameText`（入力配列の言語のキー名）から取るため、ドイツ語の入力配列では Insert = `einfg`・← = `nach-links` 等、フランス語では `gauche` 等になる。記録は `insert` / `left` なので一致しない。修飾キー（Shift = `umschalt` / `maj`・Ctrl = `strg`）も変わる。

### 現状監査（2026-12-21）

- 実測（合成のキー入力・`idea_45` の 2026-12-21 の追記）: JIS の入力配列で、記号・英数字・F キー・矢印・テンキーは記録とフックが一致。Scroll Lock / Num Lock だけ不一致（US・ドイツ語でも同じ）。
- keyboard の名前の実測（`keyboard._winkeyboard.get_event_names` を入力配列ごとに呼び、先頭を `normalize_name`。2026-12-21）:

| キー | JIS | US | ドイツ語 | フランス語 |
|---|---|---|---|---|
| Shift / 左 Shift | shift | shift | umschalt | maj |
| 右 Shift | right shift | right shift | umschalt rechts | maj droite |
| Ctrl / 左 Ctrl | ctrl | ctrl | strg | ctrl |
| 右 Ctrl | right ctrl | right ctrl | strg-rechts | ctrl droite |
| 右 Alt | right alt | right alt | alt gr | alt droite |
| Caps Lock | caps lock | caps lock | feststell | verr.maj |
| Page Up / Down | page up / page down | 同 | bild-nach-oben / -unten | pg.prec / pg.suiv |
| End / Home | end / home | 同 | ende / pos1 | fin / origine |
| ←↑→↓ | left 等 | 同 | nach-links 等 | gauche 等 |
| Insert / Delete | insert / delete | 同 | einfg / entf | insert / suppr |
| 左 / 右 Windows | left windows / right windows | 同 | linke windows / rechte windows | windows gauche / droite |
| アプリケーション | menu | menu | anwendung | menu |
| Scroll Lock | scroll lock | scroll lock | rollen-feststell | defil |
| 変わらない | Backspace・Tab・Enter・Alt・Pause・Esc・Space・Num Lock・F1〜F24 | | | |

  変換 / 無変換は JIS だけ `変換` / `無変換`（他は `ime convert` 等）。Print Screen はこの測り方では取れなかった（JIS = `print screen`）。
- keyboard は最初のフックの登録時に、全走査コード × 全 VK × 拡張ビット × 修飾の組の名前を総当たりで表 `to_name` に入れる（`keyboard/_winkeyboard.py:383-412`）。イベントの名前はこの表の先頭（`:516-519`）。`KeyboardEvent` は VK も拡張ビットも持たず（`:529`。走査コード 0 のときは `scan_code = -vk`）、同じ走査コードで拡張ビットだけ違う項（例 `(29, 0xA2, 0)` と `(29, 0xA2, 1)`）が別の名前を持つ。
  総当たりの項は `MapVirtualKeyExW` の結果のまま入るため、右 Ctrl・右 Alt・左右の Windows 等の実際のイベントの項（例 `(0x1D, 0xA3, 1)`）は**表に無く、最初に押されたときに作られる**（実測 2026-12-21・Codex 敵対的レビュー high）。
- フックの名前の決め方: `keyseq/application/input_router.py:186-200` `_extract_key_name`（テンキー → レイアウトの `scan_code` → `event.name`）。押下状態 `key_state_manager.py:67,98-117`・記録用のフック `make_only_keys.py:186,205-221` も同じ名前を使う。
- フックの登録: `keyseq/infrastructure/os_backend/windows/keyboard_backend.py:160-166` が `keyboard.hook(callback)` をそのまま呼び、名前を整える層は無い。keyboard は同じイベントを押下の表 `_pressed_events` とほかのハンドラーにも使う（`keyboard/__init__.py:236-250`）。
- 記録の名前: `keyseq/presentation/tk_keys.py:26-45` `resolve_input_key_name`。文字を出さないキーは Tk の keysym の正規化（`normalize_tk_keysym`・`tk_keys.py:128-132`）で、表に無い `Scroll_Lock` 等は小文字のまま（`scroll_lock`）。`normalize_tk_keysym` は hotkey・key_hold の記録（`dialogs/action_dialog.py:503,527`）・キーボードUI・カーソルグリッドの編集の窓からも使われる。
- 送信: 矢印・Insert 等は `keyboard_backend.py:16-` `_EXTENDED_KEYS` が英語の名前から VK を直接引くので、入力配列の言語に依らない。
- macOS は名前を自前の表で決めており（正本 `key_input.md` §7.9）、入力配列の言語に依らない。本書は macOS を変えない。
- 正本: `key_input.md` §7.1「フックの実行時のキー名の出どころ」（「コードに直書きした特殊キーの表は持たない」・phase 62）・「左右の修飾キーの名前」（phase 59）/ §7.4「確認の範囲と、名前が揃わないまま残るもの」。

## §2 確定事項（ユーザー 2026-12-21）

- **1・2 の両方を直す**（idea_45 の Windows 側）。
- **§6 の確認事項 1〜4 は推奨どおり**（2026-12-21）: 1 = 起動の後の入力配列の切替は扱わず実機目視で確かめて残件にする / 2 = 記録の変更は入力側（`resolve_input_key_name`）だけ / 3 = 手で書いた言語の名前は読み替えない / 4 = 左右の Windows キーの記録は変えない。

## §3 フックの名前（Windows）

### §3.1 規則

Windows のフックが受け取ったイベントのうち、**下の表のキー**は、`event.name` の代わりに表の名前を使う。表の名前は**今の JIS / US の入力配列で keyboard が付ける名前**（§1 の実測）と同じにする（JIS / US の利用者の既存のデータと照合の結果を変えない）。

| キー（VK） | 名前 | キー（VK） | 名前 |
|---|---|---|---|
| 左 Shift（0xA0） | `shift` | 右 Shift（0xA1） | `right shift` |
| 左 Ctrl（0xA2） | `ctrl` | 右 Ctrl（0xA3） | `right ctrl` |
| 右 Alt（0xA5） | `right alt` | Caps Lock（0x14） | `caps lock` |
| Page Up（0x21） | `page up` | Page Down（0x22） | `page down` |
| End（0x23） | `end` | Home（0x24） | `home` |
| ←↑→↓（0x25〜0x28） | `left` / `up` / `right` / `down` | Print Screen（0x2C） | `print screen` |
| Insert（0x2D） | `insert` | Delete（0x2E） | `delete` |
| 左 Windows（0x5B） | `left windows` | 右 Windows（0x5C） | `right windows` |
| アプリケーション（0x5D） | `menu` | Scroll Lock（0x91） | `scroll lock` |

- 表に無いキー（文字キー・テンキー・F キー・Enter 等の入力配列で変わらないキー・Num Lock・Pause・変換 / 無変換などの IME のキー）は今のまま（`event.name`）。
- **`alt gr`**（AltGr 配列の偽の左 Ctrl・走査コード 541・§7.1）は置き換えない（走査コード 541 のイベントは表を引かない）。
- 順序: テンキー（§7.8）→ レイアウトの `scan_code`（§7.1）→ **本節の置き換えを済ませた `event.name`**。本節はレイアウトの解決を代わりにしない（レイアウトの行に `scan_code` があればそちらが先）。
- 置き換えはフックの名前を使うすべて（トリガー・直接置換の元・切替 / 停止 / トグルキー・押下状態・記録用のフック）に効く（同じイベントを使うため）。
- 挙動の変化（改善・記録）: ドイツ語・フランス語等で、修飾キーの名前が `shift` / `ctrl` になり、名前で修飾を見る照合（左右の修飾キー〔§7.1・phase 59〕・押下状態）が JIS / US と同じに働く。

### §3.2 置き場所と名前の引き方

- 置き換えは **Windows の backend**（`keyseq/infrastructure/os_backend/windows/`）で、`register_global_hook` がアプリの callback へ渡す前に行う。表は Windows の backend に置く（macOS の §7.9 の表と対になる。domain・application に OS の表を置かない）。
- **逆引きの表をフックの登録の前に 1 回作る**: 本書の表は各キーの **VK・走査コード（下位 8 ビット）・拡張ビット**を持つ（拡張ビットは実際のイベントのもの: 右 Ctrl・右 Alt・Page Up / Down・End・Home・矢印・Insert・Delete・左右の Windows・アプリケーション・Print Screen = 1、他 = 0）。各キーについて keyboard がそのイベントに付ける名前を keyboard 自身の名前の付け方（`get_event_names(走査コード, vk, 拡張ビット, 修飾なし)` の先頭を `normalize_name`）で求め、**(走査コード, その名前) → 表の名前** の逆引きの表にする。keyboard の `to_name`（総当たりの表）は引かない（実際のイベントの項が無いため）。
  * 表を作り終えてから `keyboard.hook` を呼ぶ（登録の途中で届いたイベントの押下と解放で名前が変わらないように・Codex medium）。
  * 2 つのキーが同じ (走査コード, 名前) になったときは、その組を表に入れない（取り違えより置き換えない方を選ぶ）。
- 各イベント: (イベントの走査コード, `event.name`) が逆引きの表にあれば表の名前にする。無ければ置き換えない（今のまま）。走査コード 541 は引かない。走査コードが負（`-vk`・走査コード 0 のイベント）のときは VK = `-scan_code` として表の VK なら表の名前にする。
- 逆引きの表を作るのに失敗したとき（keyboard の内部が違う・例外）は、表を空にして置き換えない（今の挙動）。失敗はログに 1 回残す。
- **イベントは書き換えない**: 名前を置き換えるときは、`name` だけ違う複製（`event_type`・`scan_code`・`is_keypad`・`time`・`device` 等は元のまま）をアプリの callback に渡す。元のイベント（keyboard の押下の表・ほかのハンドラーが使う）は変えない。
- フックのスレッドでの処理は表の 1 回の参照だけにする（イベントごとに `to_name` を走査しない）。

## §4 記録の名前（Windows）

Windows の `resolve_input_key_name` で、文字を出さないキーが Tk の keysym の正規化に落ちたとき、下の keysym はフックと同じ名前にする。

| Tk の keysym | 今の記録 | 変更後 |
|---|---|---|
| `Scroll_Lock` | `scroll_lock` | `scroll lock` |
| `Num_Lock` | `num_lock` | `num lock` |
| `App`（見込み・未確認） | `app` | `menu` |

- 置き場所: Windows の backend の Tk の名前の変換（`tk_key_translator`・`TkKeyTranslator` の契約に入口を 1 つ足す。macOS の translator は何もしない〔名前を変えない〕実装）。`resolve_input_key_name` がそれを使う。**`normalize_tk_keysym`（出力側の記録も使う）は変えない**。
- 効く入口 = `resolve_input_key_name` を通る記録（トリガー・停止 / トグル・切替キー・カーソルグリッドの編集の窓のうちこれを使うもの。phase 105 の範囲）。置換先・hotkey・key_hold・キーボードUI の編集の記録は変えない（§6-2）。
- `Caps_Lock`（割り当て禁止）・`Print`（Tk に KeyPress が届かない見込み）は対象にしない。
- 以前の記録で保存された `scroll_lock` 等は読み替えない（phase 105 と同じ・記録し直すと直る）。

## §5 送信

- 送らない。送信（置換先・hotkey・key_hold）の矢印・Insert 等は `_EXTENDED_KEYS` が英語の名前から VK を直接引くので、入力配列の言語に依らない（§1）。本書は送信を変えない。

## §6 確認事項（2026-12-21 確定済・すべて推奨どおり・§2）

1. **入力配列を起動の後に切り替えたとき**: keyboard の名前（総当たりの表・最初の押下で作る項）と逆引きの表は、作った時点の入力配列の名前になる。名前を付けるスレッド（keyboard はフックのスレッド・逆引きの表は登録するスレッド）の入力配列が違うときも同じくずれ得る。起動の後に別の言語の入力配列へ切り替えると、keyboard 側の名前がどうなるかは未確認。推奨 = 本書では扱わず、実機目視で確かめて残件にする（keyboard 自体が切替に追従しない作りのため）。
2. **記録の入口の範囲**: 推奨 = §4 のとおり入力側（`resolve_input_key_name`）だけ。出力側（置換先・hotkey・key_hold・キーボードUI）は idea_45 の出力側の整理で扱う（正本 §7.4「出力側の記録は変えない」と同じ線）。
3. **手で書いた言語の名前**（Codex high）: ドイツ語の入力配列の利用者が JSON に `einfg` 等を手で書いていた場合、本書の後は `insert` になり反応しなくなる。記録ではこの名前にならない（記録は `insert`。記録用のフックは JIS の特殊キーだけ）ため、手で書いた場合だけに起きる。推奨 = 読み替えない（phase 105 の「以前の記録は読み替えない」と同じ・互換を取らないユーザー方針〔idea_45 の 2026-11-22 の追記〕）。
4. **左右の Windows キーの記録**: 記録は `windows`（左右をまとめる・修飾の名前）、フックは `left windows` / `right windows` で今も一致しない。推奨 = 本書では変えない（修飾の名前の左右の扱い〔§7.1・phase 59〕の領域）。

## §7 受け入れ条件（ドラフト）

1. Windows のフックの名前が §3.1 の表のとおりになる（テスト: 名前の付け方を差し替えてドイツ語・フランス語の名前を返し、左右の Ctrl・左右の Shift・右 Alt・矢印を含めて確かめる。逆引きの表がフックの登録より前にできていること・同じ組になる 2 キーを入れないこと）（§3）
2. `alt gr`（走査コード 541）・表に無いキー・テンキー・レイアウトの `scan_code` で決まるキーの名前が変わらない（テスト必須）（§3.1）
3. 逆引きの表を作れないとき・表に無いときは `event.name` のまま / 元のイベントを書き換えない（§3.2）
4. Windows の記録で `Scroll_Lock` / `Num_Lock` が §4 の名前になり、`normalize_tk_keysym` の結果と macOS の記録は変わらない（§4）
5. Windows の全体テスト・macOS の関係するテスト（`TkKeyTranslator` の契約）が既知の失敗以外通る
6. 実機目視（Windows）: Scroll Lock をトリガー・停止キーに記録して反応する / ドイツ語の入力配列で起動して（一時的に足し、終わったら外す）、起動の直後の最初の押下から ←・Insert・右 Ctrl のトリガーが反応する

## §8 スコープ外

- AltGr で出す文字・デッドキーの記録（合成の入力で測れなかった・idea_45 に残す）
- 出力側の名前の整理（置換先・hotkey・key_hold の名前・idea_45）
- 起動の後の入力配列の切替（§6-1）・手で書いた言語の名前の読み替え（§6-3）・左右の Windows キーの記録の名前（§6-4）
- Shift を押したままトリガーのキーを押したときの不一致（記録は Shift なしの名前・§7.4 の設計どおり）
- macOS の名前

## §9 正本反映（フェーズ末昇格・予定）

- `key_input.md` §7.1「フックの実行時のキー名の出どころ」（Windows の置き換えの段と表。「コードに直書きした特殊キーの表は持たない」は「レイアウトの代わりになる表は持たない。入力配列の言語を揃える Windows の backend の表だけを持つ」と書き直す）/「左右の修飾キーの名前」（入力配列の言語に依らない旨）/ §7.4（Scroll Lock・Num Lock・言語の項を解消へ）
- 実装: `keyseq/infrastructure/os_backend/windows/keyboard_backend.py`（または隣の新規ファイル）・`windows/tk_key_translator.py`・`windows/backend.py`（translator の入口）・`os_backend/contracts.py`（`TkKeyTranslator`）・macOS の translator・`presentation/tk_keys.py`（`resolve_input_key_name`）
- テスト: Windows の backend のフックの名前・逆引きの表・Tk の名前の変換・`resolve_input_key_name`・契約テスト
- `codebase_map.md` の Windows の backend の節

## 関連

- [idea_45](../backlog/idea_45_tk_key_capture_symbol_names.md)（2026-12-21 の追記に実測）
- phase 105（入力側の記号キー・[decisions_archive/105](../../.claude_data/state/decisions_archive/105_input_key_symbol_names.md)）/ phase 62（特殊キーの名前をレイアウトだけが決める・[decisions_archive/62](../../.claude_data/state/decisions_archive/62_special_keys_from_layout_only.md)）/ phase 59（左右の修飾キーの名前）
- 正本 `key_input.md` §7.1・§7.4・§7.7・§7.8・§7.9
