# 暫定仕様 73: Import 時の OS への読み替え（import_os_adaptation）

> 状態: **未凍結・v0.6・主入力・ユーザー確定済（2026-12-10）・実装着手可**（v0.6 = task_03 の後に確認の本文からはい / いいえの割り当ての行を削除〔ユーザー 2026-12-10〕。v0.5 = task_01 で §5.5 にキー置換の 1 対の扱いを明記。v0.1 → 起票時 deep-reviewer「修正して採用」= v0.2 → Q1〜Q4 ユーザー確定 = v0.3 → 敵対的レビュー〔Codex が利用上限のため deep-reviewer へ縮退〕「修正して採用」+ H1・M1・M8 ユーザー確定 = v0.4）。本書がこのフェーズの確定設計（フェーズ中は正本を直接改訂しない）。
> フェーズ末タスクで正本 `instructions/common/spec_detail/` へ昇格し本書を凍結する。
> 起票元: [idea_90](../backlog/idea_90_import_os_adaptation.md)（ユーザー要望 2026-12-10）。

---

## §1 目的 / 背景

Windows で Export した構成セットを macOS で Import したとき（逆も）、修飾キーの名前と相対パスの区切りを今の OS に合わせて読み替えられるようにする。

### 現状監査（2026-12-10・2 回のレビューで行番号を実測確認済み）

- Import = `presentation/controllers/config_io/keymap_set_io.py:346` の `import_config`。`confirm_save_if_dirty` → ファイル選択 → `load_legacy_runtime_data`（= `ConfigService.load`・`application/config_service/__init__.py:149`。正規化と旧形式の最上位 `triggers` の移行〔`migrate_single_json_triggers`〕まで済ませて返す・`load` を使うのは Import だけ）の結果を**直接 `self._app.data` へ入れ**、個別プリセットを捨て（`clear_individual_hotkey_presets`）、全体既定を当てる（`apply_global_defaults`）。
  Export = 同 `:373` → `ConfigService.export_runtime_data`（`:195`・runtime を正規化して `_sanitize_runtime_for_storage` を通して書く。**知らない最上位キーも残って書かれる**）。**Export に作った OS を示す値は無い**。
- 正本は OS 間の共有を保証しない: `features.md` §4.8「OS 間の設定の共有は保証しない（`\` 区切りの相対パスや `C:\` の絶対パスは変換しない）」/ `key_input.md` §7.9「既存データ: 読み込みでは拒否も変換もせず保持する。自動変換はしない」/ `key_input.md` §7.7「保存済みの hotkey の値は再検査も移行もしない」。**本書はこれらを Import に限って改める**。
- 他方の OS のキー名の拒否は backend の `accepts_key_name`（`os_backend/contracts.py:55`）。拒否の集合は各 backend に直書き（Windows = `windows/keyboard_backend.py:42` の Mac の修飾キー 7 個・macOS = `macos/keyboard_backend.py:25` の Windows の修飾キー 10 個）。backend の正規化は trim・小文字化・`_` を空白へ の 3 つだけで、別名の寄せは持たない。**OS 間の読み替えの表・関数はどこにも無い**。
- hotkey は `value`（`ctrl+c` のような `+` でつないだ文字列・`domain/hotkey.py:7` の `validate_hotkey_syntax` で分ける）で持ち、**読込で正規化されず型も変換されない**。
- `system` の `back` / `rewind` / `call` の `target` はトリガーキーを指す（`data_schema.md` §5.11.6・trim のみ・照合は `normalize_key_name`）。
- `mappings` のキーは読込で `normalize_key_name` だけを通り別名を寄せない（`domain/config.py:345`）→ `win` と `windows` が並んでいられる。
- アプリが書くパスは相対・絶対とも区切りを `/` に揃える（`to_config_relative_or_absolute`・`data_schema.md` §5.7）。`\` が残るのは手で編集した値・古い値。
- `mouse_scroll` の量は OS に依らない単位で、macOS は送るときにピクセルへ換算する（§5.11.10）→ 読み替え不要。
- カーソルグリッド（`keymaps[].grid`）のキーは修飾キーを読込で既定へ戻す（`screen_grid/normalize.py:40`・`ops.py:64`）→ 対象外。`mouse_click` はキー名を持たない。

## §2 確定事項（ユーザー 2026-12-10）

- **経路は Import だけ**。通常の構成セットの読込（split）・起動時の読込は今のまま（読み替えない）。
- **作った OS の見分け**: Export に作った OS を書く任意の最上位キーを足す。Import で今の OS と違えば読み替えるかを確認する。キーの無い古いファイルは、他方の OS のキー名を含むときだけ確認する。
- **キー名の読み替えは出力側と押す側で表を分ける**:
  - **出力側**（送るショートカット）= **意味の対応**。2 段構え: ①**組み合わせの例外表**（ショートカット全体が一致したら丸ごと置き換え）→ ②一致しなければ**修飾キーの入れ替え**。**例外表はアプリ内の固定の表**（利用者は編集しない）。
  - **押す側**（押す物理のキー）= **正本の既存の表**（`key_input.md` §7.9: `windows` 系 ⇔ `command` 系・`alt` 系 ⇔ `option` 系・`ctrl` はそのまま）。
- **相手の無いもの**（例: macOS の Fn を使う組み合わせ・`alt gr`）は読み替えずに残し、警告の一覧に出す。
- **パス**: 相対パスは区切りだけ読み替える。絶対パスはそのまま残し、読み替えられなかったものとして一覧に出す。
- **スクロール量は読み替えない**（すでに OS に依らない単位）。
- **v0.2 の Q1〜Q4（推奨どおり）**: 置換先（`mappings` の値）は**押す側の表** / macOS → Windows の出力側の `ctrl` は **`ctrl` のまま**（非対称・往復しても元へは戻らない）/ 例外表は §5.4 ①の 5 行 + 相手なし `windows+d` / `source_os` が今の OS と同じでも他方の OS のキー名を含めば**確認する**。
- **v0.3 の敵対的レビューの H1・M1・M8（推奨どおり）**:
  - **H1**: 読み替え元を**推定したとき**（`source_os` が無い・または今の OS と同じで他方の OS のキー名を含む）は、**他方の OS のキー名を含む値だけ**を読み替える（§4「範囲」）。`source_os` が他方の OS と書かれているときは全体を読み替える。
  - **M1**: `source_os` の無い古いファイルで、中身が両 OS 共通の名前（`ctrl+c` 等）だけのものは確認が出ず読み替わらない（**受容**。作った OS で Export し直せば読み替えられる、と正本に書く）。
  - **M8**: 確認は**標準のはい / いいえ / キャンセル**（`askyesnocancel`）。問いは「読み替えますか？」で、はい / いいえは問いのとおりの意味（本文でボタンに意味を割り当てる行は置かない・v0.6・ui_terms.md §4 の意図〔暫定 51 §3.5〕に合わせる）。

## §3 作った OS のキー `source_os`

- 単一 JSON（Import / Export）の最上位の任意キー `source_os`: str。値は `"windows"` / `"macos"`。
- **Export は常に今の OS で書く**（runtime に何が入っていても上書き）。上書きは `export_runtime_data` の中で行い、`_sanitize_runtime_for_storage` には入れない（sanitize は旧形式の写しの書き込みでも使われるため）。今の OS が Windows でも macOS でもない環境（テスト等）では書かない。
- 分離保存（構成セット・子ファイル）には書かない（構成セットの payload はキーを並べて作るため漏れない・`split_payloads.py`）。
- 読込: 文字列なら trim + 小文字化して `"windows"` / `"macos"` のどちらかなら有効。キー無し・非文字列・それ以外の値は「無い」として扱う（§5.1 の後方互換・エラーにしない）。
- **Import は判定に使った後 runtime から取り除く**（持ち越さない）。
- 受容: 旧版アプリは知らない最上位キーをそのまま Export に書くため、新版の Export を旧版で Import → 別の OS の旧版で Export したファイルは古い `source_os` を持ち、新版が誤った読み替え元を提示しうる。

## §4 読み替えるかの判定・確認・範囲・時点

**時点**: `confirm_save_if_dirty` → ファイル選択 → 読込（`ConfigService.load`）→ **判定・確認・読み替え** → `self._app.data` へ入れる → `clear_individual_hotkey_presets` / `apply_global_defaults`（以下今と同じ）。**読んだデータはいったんローカルに持ち、確認の後で入れる**（今は直接入れている）。読込・読み替えで例外が出たら既存の Import 失敗の経路（エラー表示・runtime は変えない）に乗る。

**判定の材料**: §5.1 の対象の値だけ（`hotkey_presets`・個別指定が false の停止 / トグルキーは見ない。`hotkey_presets` の無いファイルには読込で今の OS の既定が入るため）。「他方の OS のキー名」の定義は §5.5。

| `source_os` | 他方の OS のキー名 | 動作 | 範囲 |
|---|---|---|---|
| 有効・今の OS と違う | — | 確認する（読み替え元 = `source_os`） | 全体 |
| 有効・今の OS と同じ | 含む | 確認する（読み替え元 = 他方の OS） | 含む値だけ |
| 有効・今の OS と同じ | 含まない | 読み替えない・確認しない | — |
| 無い | 含む | 確認する（読み替え元 = 他方の OS） | 含む値だけ |
| 無い | 含まない | 読み替えない・確認しない（M1・受容） | — |

- **範囲「全体」**: §5.1 の対象の値をすべて表に通す。
- **範囲「含む値だけ」**（H1）: 他方の OS のキー名を 1 つ以上含む値だけを表に通す（値 = `mappings` の 1 対・トリガーのキー・切替キー・停止 / トグルキー・hotkey の行の `value`・key_hold の行の `value`）。含まない値（`ctrl+a` 等）は触らない。パスは「全体」のときだけ読み替える。
- `system` の `target` は範囲によらず §5.5「target」に従う。
- **確認**: `askyesnocancel`。本文 =「このファイルは <OS 名> で作られています（または: <OS 名> のキー名を含んでいます）。今の OS（<OS 名>）に合わせてキー名とパスを読み替えますか？」。**はい** = 読み替える / **いいえ** = 今と同じ Import（使う時点で他方の OS のキー名は拒否される）/ **キャンセル・× / Esc** = Import をやめる（runtime も未保存の状態も変えない）。親は今の Import の他の確認と同じ（macOS のモーダルの扱いも既存の messagebox の入口のまま）。
- 受容: `source_os` が今と違っても読み替える値が 1 つも無いファイルで確認が出る。

## §5 キー名の読み替え

### §5.1 対象と側

| 値 | 側 |
|---|---|
| `keymaps[].mappings` のキー（置換元） | 押す側 |
| `keymaps[].mappings` の値（置換先） | 押す側（物理のキーの付け替えとして読む） |
| `keymaps[].triggers[].key`（トリガーのキー） | 押す側 |
| `keymap_switch_keys` のキー（切替キー → キーマップ id の dict） | 押す側 |
| `hook_stop_key` / `hook_toggle_key`（`hook_keys_individual` を `resolve_hook_keys_individual`〔`domain/config.py:165`〕で正規化した値が true のときだけ） | 押す側 |
| `keymaps[].triggers[].actions[]` の `hotkey` の `value`（送るショートカット） | 出力側（①→②） |
| `keymaps[].triggers[].actions[]` の `key_hold` の `value`（`parse_key_hold`〔`domain/key_hold.py:57`〕がキーと判定した行だけ。マウスの行は対象外） | 出力側（②だけ） |
| `keymaps[].triggers[].actions[]` の `system`（`op` が `back` / `rewind` / `call`）の `target` | §5.5「target」 |

- 行の種類（`type` / `op`）の判定は既存と同じく trim して大文字小文字を区別しない（`data_schema.md` §5.11.1・§5.11.6）。値が文字列でないもの・空（trim 後）は対象外（触らない・一覧にも出さない）。
- 対象外（理由）: `hotkey_presets`（Import は個別プリセットを捨て全体既定を当てるため使われない。全体既定が読めないときは残るが受容）/ `keymaps[].grid`（修飾キーは読込で既定へ戻る）/ `text`・`counter_text`・`file_line` の `counter`・`mouse_click`・`mouse_scroll`（キー名を持たない）/ マウスの座標 / `keyboard_layout` の id / レイアウトのファイルの中身。

### §5.2 名前の扱い（共通）

- 照合の前に各名前を **trim・小文字化・`_` を空白へ**（backend と同じ）にし、続けて **domain の別名の表**で正規の名前へ寄せる（新しい規則・backend は別名を持たない）。別名の表（domain に明示して置く）: `win` / `left win` / `right win` → `windows` 系・`left menu` / `right menu` → `left alt` / `right alt`・`cmd` / `left cmd` / `right cmd` → `command` 系・`control` / `left control` / `right control` → `ctrl` 系・`altgr` → `alt gr`。
- 読み替えた値は正規の名前で書く。**読み替えの無かった値は元の文字列のまま**（正規化しただけで書き換えない）。
- キーごとに同時に置き換える（連鎖させない）。

### §5.3 押す側の表（正本の既存の表・1 対 1・両方向）

| Windows | macOS |
|---|---|
| `windows` / `left windows` / `right windows` | `command` / `left command` / `right command` |
| `alt` / `left alt` / `right alt` | `option` / `left option` / `right option` |
| `ctrl` 系・`shift` 系ほか | そのまま |

### §5.4 出力側の表

hotkey の `value` は `validate_hotkey_syntax` で部分に分けられたものだけ読み替える（各部分を §5.2 で正規化）。**文法エラーの値は残して一覧に出す**（空の値は対象外で一覧にも出さない）。

**① 組み合わせの例外表**（アプリ内の固定・両方向）: 部分を §5.2 で正規化し**左右を寄せた（`left ctrl` → `ctrl` 等）部分の集合**が表の一方と完全一致したら、もう一方へ丸ごと置き換える（並びは表の並び・左右のない名前）。

| Windows | macOS |
|---|---|
| `alt+tab` | `command+tab` |
| `alt+f4` | `command+q` |
| `windows+s` | `command+space` |
| `windows+l` | `ctrl+command+q` |
| `windows+e` | `option+command+space` |

- **相手の無い組み合わせ**（警告して残す）: `windows+d`（macOS は Fn + F11・Fn はアプリが送れない）。
- 受容: 完全一致なので `shift+alt+tab`・`ctrl+alt+tab` は②に回る / 例外表は 1 つの hotkey の行にしか当たらない（`key_hold` の行と `hotkey` の行に分けた Alt+Tab は②で `option` + `tab` になる）。

**② 修飾キーの入れ替え**（①に当たらなかったとき・部分ごと・並びはそのまま・左右は保つ）:

| Windows → macOS | macOS → Windows |
|---|---|
| `ctrl` 系 → `command` 系 | `command` 系 → `ctrl` 系 |
| `alt` 系 → `option` 系 | `option` 系 → `alt` 系 |
| `windows` 系 → `ctrl` 系 | `ctrl` 系 → そのまま（非対称） |

- 修飾キー以外（英字・`tab` 等）は変えない。並びは `key_input.md` §7.9 の並び順と違ってよい（送るときは書いた順に押すため実害なし・受容）。
- **1 つの値の中で同じ名前が 2 つ以上になる**（macOS の `ctrl+command+x` → `ctrl+ctrl+x` 等・左右を区別して比べる）なら、その値は読み替えずに残し一覧に出す（理由 = 重なり）。

### §5.5 他方の OS のキー名・相手の無いキー・重なり・target

- **他方の OS のキー名** = 両 backend の拒否の集合（Windows で拒否 = Mac の修飾キー 7 個・macOS で拒否 = Windows の修飾キー 10 個。§5.2 の正規化の後に照合）。**この集合を domain に置き、両 backend の `accepts_key_name` はそれを参照する**（挙動不変・両 backend のテストは `accepts_key_name` の結果で確かめているため影響なし）。
- **相手の無いキー**（domain の固定のリスト・その名前を含む値は**丸ごと**読み替えずに残し一覧に出す）: Windows → macOS = `alt gr`・`menu`・`caps lock`（`key_input.md` §7.9: macOS で割り当てられない）。macOS → Windows = `fn` 系。**このリスト以外の、今の OS で使えないキー（`print screen` 等）は対象外**（一覧に出さず残る・使う時点で拒否される・受容）。
- **重なり**（一覧の中）: 読み替えの後、同じ一覧（`mappings` のキー / 1 つのトリガー一覧のトリガーのキー / `keymap_switch_keys` のキー）で同じ名前になる値が 2 つ以上あるとき（別名の並び〔`win` と `windows`〕・両 OS の名前の混在）は、**それらをどれも読み替えずに残し**一覧に出す。dict（`mappings`・`keymap_switch_keys`）は元の並び順を保つ。**一覧をまたぐ重なり**（トリガーと置換元・切替キーとトリガー・停止 / トグルキーと他）は読み替えでは判定しない（既存の「読込で重なった場合」の扱い〔`key_input.md` の重複禁止の表〕に任せる）。
- **キー置換の 1 対**（v0.5・task_01）: `mappings` は 1 対（置換元と置換先）を単位に扱う。片側が相手の無いキー・重なりで残るときは対ごと元のまま残す（一覧には問題のあった側だけが出る）。
- **target**: `target` は表で引かず、**指しているトリガー（同じトリガー一覧の、読み替え前のキーが `normalize_key_name` で一致するもの）の結果に従う**: そのトリガーが読み替わったら同じ新しいキー / 残ったら元のまま。指すトリガーが無い `target` は触らない（一覧にも出さない・既存の実行時エラーのまま）。

## §6 パスの読み替え

- 対象: `file_line` の `path` / `external_keyboard_layouts[].path`（読込で `{"path": ...}` の形に揃う）。§4 の範囲が「全体」のときだけ。
- **絶対パス**は**文字の形で判定する**（`os.path.isabs` は使わない。macOS では `C:/` が相対になるため）: 先頭が `X:\`・`X:/`（ドライブ文字）・`\\`（UNC）・`/`・`~`。絶対パスはそのまま残し、一覧に出す。
- **相対パス**: Windows → macOS は `\` を `/` に置き換える。macOS → Windows は変えない（アプリは `/` 区切りで記録し、Windows は `/` を読める・§5.7）。

## §7 読み替えの結果の知らせ

- 読み替えたときは、Import 成功の知らせ（既存の `imported_info`）に次を足す: 読み替えた件数（キー名・パス）と、**読み替えなかったもの**の一覧（場所と値と理由〔相手が無い / 絶対パス / 重なり / hotkey の文法エラー〕）。一覧は最大 10 行・超えた分は「ほか N 件」。
- **場所の書き方**: キーマップの中 = 「キーマップ <名前（空なら id）> のキー置換 / トリガー <キー> / トリガー <キー> の <行番号> 行目」・最上位 = 「切替キー / 停止キー / トグルキー / 外部レイアウト」。
- 読み替えなかったものが 0 件なら件数だけ。文言は `ja.json` / `en.json` に足す（`ui_terms.md`）。

## §8 層の分担

- **domain**（新規モジュール）: OS の値（`"windows"` / `"macos"`）・拒否の集合・別名の表・押す側 / 出力側の表・例外表・相手の無いキーのリスト・判定と読み替えの純関数（runtime の dict を受け、読み替えた写しと結果の一覧を返す・入力を書き換えない・不完全な dict にも耐える）。
- **infrastructure**: 両 backend の拒否の集合を domain の集合の参照へ置き換える（挙動不変）。
- **application**: `source_os` の読み取りと除去・Export での書き込み（今の OS は呼び出し元から受け取る）・判定と読み替えの入口。
- **presentation**: Import の流れの組み替え（ローカルに読んで確認してから入れる）・確認・結果の知らせ。今の OS は既存の判定（backend / `tk_platform` 等）から得る。
- 実装の注意: tests_ui の Import の特性テスト（`tests_ui/test_config_io_characterization_keymap_set_startup.py:822,852,877`）は `load_legacy_runtime_data` を正規化していない dict に差し替えている → 流れの組み替えに合わせて更新する。

## §9 確認事項（ユーザー判断）

- なし（v0.2 の Q1〜Q4・v0.3 の H1・M1・M8 は §2 へ移した）。

## §10 受け入れ条件（ドラフト）

1. Export の単一 JSON に `source_os`（今の OS）が入り、runtime に別の値があっても今の OS で書く。分離保存・旧形式の写しには入らない。Import の後 runtime に `source_os` が残らない（§3）。
2. §4 の表どおりに確認が出る / 出ない（判定は §5.1 の値だけ・`hotkey_presets` は見ない）。「キャンセル」と × / Esc は runtime と未保存の状態を変えない。「いいえ」は今の Import と同じ結果（§4）。
3. 「はい」で §5.1 の各値が表どおりに変わる。範囲「全体」と「含む値だけ」の違い（推定のとき `ctrl+a` は変わらない）。例外表が②より先に当たる。別名・左右つきの名前も読み替わる。macOS → Windows で `ctrl` が変わらない（§4・§5）。
4. `system` の `target` が指すトリガーの結果に揃う（読み替わった / 重なりで残った）。call の呼び出し先が見つかる（§5.5）。
5. 読み替えの無かった値は元の文字列のまま。hotkey の文法エラー・相手の無いキー（リストのもの）・重なり（一覧の中・1 つの値の中）は残って一覧に出る。文字列でない値・空の値は触らず一覧に出ない（§5）。
6. 相対パスの区切りが読み替わり、絶対パス（`C:/` を macOS で読む場合を含む）は残って一覧に出る（§6）。
7. 通常の読込・起動時の読込は変わらない（§2）。
8. 両 backend の `accepts_key_name` の結果が変わらない（拒否の集合の domain への移し替え・§8）。

## §11 スコープ外

- 通常の構成セットの読込（split）・起動時の読込での読み替え。
- スクロール量・マウスの座標・`keyboard_layout` の id（`jis` ⇔ `jis_mac` 等）・レイアウトのファイルの中身・`hotkey_presets` の読み替え。
- 例外表を利用者が編集すること。複数の行に分けた組み合わせへの例外表の適用。
- 相手の無いキーのリスト以外の、今の OS で使えないキーの検出。一覧をまたぐ重なりの判定。
- 設定を config.json へ移す話（[idea_91](../backlog/idea_91_settings_out_of_keymap_set.md)・Import で持ち込む範囲が変わる）。
- 参考（本件と別のずれ・レビューで発見）: `data_schema.md` §5.3 `child_save_location` の「Export は書かない」は、Export が知らない最上位キーも書くため成り立っていない（別途扱う）。

## §12 正本反映（フェーズ末昇格・予定）

- `data_schema.md` §5.2（`source_os`）・§5.4（Import の手順）・§5.11.6（`target` を Import の読み替えで書き換えることがある）。
- `features.md` §4.4（Import の確認と知らせ）・§4.8（「OS 間の共有は保証しない」に Import の読み替えの例外と M1 の受容を足す）。
- `key_input.md` §7.7（「保存済みの値は再検査も移行もしない」に Import の読み替えの例外）・§7.9（「自動変換はしない」に Import の例外を足し、押す側 / 出力側の表・例外表・相手の無いキー・拒否の集合の置き場を書く）。
- 実装: domain に読み替えのモジュール（新規）・両 backend の拒否の集合・`application/config_service`（Export・Import の入口）・`presentation/controllers/config_io/keymap_set_io.py`・`ja.json` / `en.json`・`codebase_map.md`。

## 関連

- [idea_90](../backlog/idea_90_import_os_adaptation.md) / [idea_91](../backlog/idea_91_settings_out_of_keymap_set.md)
- 正本 `key_input.md` §7.7・§7.9・`features.md` §4.4・§4.8・`data_schema.md` §5.2・§5.7・§5.10.4・§5.11
