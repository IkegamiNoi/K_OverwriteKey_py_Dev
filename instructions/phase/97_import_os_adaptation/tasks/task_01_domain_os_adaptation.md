# task_01_domain_os_adaptation

## 目的

暫定仕様 73 §5・§6・§8 の domain 部分を作る: Import 時の OS への読み替えの**表・判定・読み替えの純関数と結果の一覧**。あわせて両 backend の「他方の OS のキー名」の拒否の集合を domain の 1 か所へ寄せる（挙動不変）。
**domain 新規 + infrastructure（両 backend の定数の参照先だけ）。application / presentation / 文言 / JSON スキーマは不変**（配線は task_02・task_03）。

## 対象範囲（domain 新規・backend は定数の参照替えのみ）

### 新規パッケージ `keyseq/domain/os_adaptation/`（親フォルダ方式・各ファイル 300 行以内目安）

- `__init__.py`: 公開面の再輸出（下の公開名）。
- `names.py`（名前と表）:
  - `OS_WINDOWS = "windows"` / `OS_MACOS = "macos"`。`parse_source_os(value: object) -> str | None`（文字列なら trim + 小文字化して 2 値のどちらかなら返す・それ以外は None）。`other_os(os_name) -> str`。
  - `MAC_ONLY_MODIFIER_NAMES`（= 今の `windows/keyboard_backend.py:42` の 7 個）/ `WINDOWS_ONLY_MODIFIER_NAMES`（= 今の `macos/keyboard_backend.py:25` の 10 個）。`foreign_key_names(current_os) -> frozenset[str]`（今の OS で拒否される名前 = 他方の OS のキー名）。
  - `canonical_key_name(name: str) -> str`: trim・小文字化・`_` を空白へ（backend と同じ）→ 別名の表で正規の名前へ（暫定 73 §5.2 の表: `win`/`left win`/`right win` → `windows` 系・`left menu`/`right menu` → `left alt`/`right alt`・`cmd`/`left cmd`/`right cmd` → `command` 系・`control`/`left control`/`right control` → `ctrl` 系・`altgr` → `alt gr`）。
  - 押す側の表（§5.3・1 対 1・両方向）/ 出力側の入れ替えの表（§5.4 ②・**macOS → Windows の `ctrl` 系は変えない**）/ 組み合わせの例外表（§5.4 ①の 5 行・両方向）と相手の無い組み合わせ（`windows+d`）/ 相手の無いキー（§5.5: Windows → macOS = `alt gr`・`menu`・`caps lock`、macOS → Windows = `fn` 系〔`fn` / `left fn` / `right fn`〕）。
  - 左右を寄せる関数（`left ctrl` → `ctrl` 等・例外表の照合用）。
- `paths.py`（§6）: 絶対パスの**文字の形**の判定（`X:\`・`X:/`・`\\`・`/`・`~` で始まる。`os.path` を使わない）と、相対パスの区切りの読み替え（Windows → macOS は `\` → `/`・macOS → Windows は変えない）。
- `adapt.py`（判定と読み替え）:
  - `decide_adaptation(runtime: Mapping, source_os_value: object, current_os: str) -> AdaptationDecision | None`: §4 の表どおり。`AdaptationDecision(source_os: str, scope: "all" | "foreign_only", inferred: bool)`（frozen dataclass）。判定の材料は §5.1 の対象の値だけ（`hotkey_presets`・個別指定が false の停止 / トグルキーは見ない）。`current_os` が 2 値以外なら None。
  - `adapt_runtime(runtime: Mapping, decision: AdaptationDecision, current_os: str) -> tuple[dict, AdaptationReport]`: 入力を書き換えず `copy.deepcopy` した写しを読み替えて返す。不完全な dict（キー欠落・型違い）でも例外を出さない（対象外として飛ばす）。
    - 対象と側は §5.1 の表どおり（`mappings` のキー・値 = 押す側 / トリガーの `key` / `keymap_switch_keys` のキー / `hook_keys_individual` を `config.resolve_hook_keys_individual` で見て true のときだけ `hook_stop_key`・`hook_toggle_key` = 押す側 / `hotkey` の `value` = 出力側①→② / `key_hold` の `value`〔`key_hold.parse_key_hold` がキーと判定した行だけ〕= 出力側② / `system` の `back`・`rewind`・`call` の `target` = §5.5「target」）。`type` / `op` は trim して大文字小文字を区別せず判定。文字列でない値・空の値は触らない。
    - 範囲 `foreign_only` は他方の OS のキー名を含む値だけ（値の単位は §4「範囲」）。パスは `all` のときだけ（`file_line` の `path`・`external_keyboard_layouts[].path`）。
    - hotkey は `hotkey.validate_hotkey_syntax` で分けられたものだけ（文法エラーは残して一覧へ・空は対象外）。部分ごとに `canonical_key_name`。①は左右を寄せた部分の集合の完全一致で丸ごと置き換え（並びは表の並び）→ 当たらなければ②を部分ごとに同時に（連鎖させない・並びと左右を保つ）。1 つの値の中で同じ名前が 2 つ以上になれば残して一覧へ（重なり）。
    - 相手の無いキーを含む値は丸ごと残して一覧へ。読み替えの無かった値は元の文字列のまま。読み替えた値は正規の名前で書く。
    - 一覧の中の重なり（§5.5: `mappings` のキー / 1 つのトリガー一覧のトリガーのキー / `keymap_switch_keys` のキー）はどれも読み替えず残して一覧へ。dict は元の並び順を保つ。一覧をまたぐ重なりは見ない。
    - `target` は同じトリガー一覧の、読み替え前のキーが `config.normalize_key_name` で一致するトリガーの結果に従う（読み替わった → 同じ新しいキー / 残った → 元のまま / 指すトリガーが無い → 触らず一覧にも出さない）。
  - `AdaptationReport`（frozen dataclass）: `converted_keys: int` / `converted_paths: int` / `skipped: tuple[SkippedItem, ...]`。`SkippedItem(location: ItemLocation, value: str, reason: str)`。`reason` は定数 `REASON_UNMAPPED` / `REASON_ABSOLUTE_PATH` / `REASON_OVERLAP` / `REASON_HOTKEY_SYNTAX`。`ItemLocation(kind: str, keymap_id: str = "", keymap_label: str = "", trigger_key: str = "", line: int | None = None)`（`kind` = `mapping` / `trigger` / `action` / `switch_key` / `stop_key` / `toggle_key` / `external_layout`）。**文言は持たない**（表示は task_03）。

### `keyseq/infrastructure/os_backend/windows/keyboard_backend.py` / `macos/keyboard_backend.py`

- `_REJECTED_MAC_MODIFIER_NAMES` / `_REJECTED_WINDOWS_MODIFIER_NAMES` を削除し、`accepts_key_name` は domain の `MAC_ONLY_MODIFIER_NAMES` / `WINDOWS_ONLY_MODIFIER_NAMES` を参照する（`_normalize_key_name` と挙動は今のまま）。

### テスト（新規 `tests/test_os_adaptation_names.py` / `tests/test_os_adaptation_adapt.py` 等）

- 名前と表: `parse_source_os`・`canonical_key_name` の別名・両方向の表・非対称の `ctrl`・2 つの拒否の集合が backend の旧定数と同じ中身（直書きの期待値で）。
- パス: 絶対パスの形（`C:/` を含む）・区切りの読み替え・macOS → Windows は変えない。
- `decide_adaptation`: §4 の表の 5 行 + `current_os` が不明 + `source_os` の不正な値。
- `adapt_runtime`: 暫定 73 §10 の受け入れ条件 3〜6 に当たる各規則（例外表が②より先・`foreign_only` で `ctrl+a` は変わらない・別名と左右・macOS → Windows で `ctrl` が変わらない・`target` の追従と重なりで残った場合・文法エラー / 相手の無いキー / 重なり〔一覧の中・値の中〕が一覧に出る・文字列でない値と空は触らない・読み替えの無い値は元の文字列のまま・入力の dict を書き換えない・不完全な dict で例外を出さない）。
- 両 backend の `accepts_key_name` の既存テスト（`tests/test_input_gateway_send.py`・`tests/test_macos_keyboard_backend.py`）は変えない。

## 読むファイル

1. `instructions/history/73_import_os_adaptation.md` §4〜§6・§8・§10（主入力）
2. `keyseq/domain/config.py:118-130`（`normalize_key_name`）・`:160-180`（`resolve_hook_keys_individual`）
3. `keyseq/domain/hotkey.py`（`validate_hotkey_syntax`）・`keyseq/domain/key_hold.py:1-80`（`MODIFIER_KEY_NAMES`・`parse_key_hold`）
4. `keyseq/infrastructure/os_backend/windows/keyboard_backend.py:40-55, 145-150`・`macos/keyboard_backend.py:1-35, 85-90`
5. `instructions/common/spec_detail/data_schema.md` §5.11.1・§5.11.6（`target`）・§5.11.9（key_hold）
6. 手本のテストの形: `tests/test_hotkey.py`

## 含まない

- `source_os` の Export・Import での読み書き・判定の呼び出し（task_02）。
- Import の流れ・確認・結果の文言（task_03）。
- 正本の改訂・codebase_map（task_04）。

## 確認

- `..\..\..\.venv\Scripts\python.exe -m compileall -q keyseq` clean。
- 新規テストと `tests.test_input_gateway_send`・`tests.test_macos_keyboard_backend`・`tests.test_hotkey`・`tests.test_key_hold` が pass。
- `tests` 全体: 既知の 39 件（パス区切りの期待値）以外の失敗が無い。`tests.test_i18n_test_language_fixed`・`tests.test_no_japanese_ui_literals` pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は task_04 でまとめて行う。
