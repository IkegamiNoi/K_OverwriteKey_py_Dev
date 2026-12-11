# task_03_dialog_hint_fixed_size

## 目的

記録・取得のボタンを押すと説明の行の文言が変わり、その長さと行数でダイアログの大きさが変わる（日本語でも高さが変わり、ドイツ語では幅も広がる）。
説明の行を**折り返し、取りうる文言のうち一番大きい大きさで固定**して、大きさが変わらないようにする。あわせて、幅が文字数で固定された選択欄（Combobox）で項目が切れるのを直す。
根拠 = ユーザー指摘 2026-12-12（ドイツ語の目視）・正本 `features.md` §4.6（「折り返す文」の下の 2 条項）。
**presentation 限定。文言・言語ファイル・スキーマ・記録と取得の挙動は不変。**

## 対象範囲

### `keyseq/presentation/fixed_hint.py`（新規。`dialogs/` に置くと `screen_grid/` からの import が循環する）

```python
class FixedHint(ttk.Label):
    """取りうる文言のどれを出しても要求する大きさが変わらない、折り返しつきの説明の行。"""
    def __init__(self, parent, *, texts: Sequence[str], wrap_chars: int = 60) -> None: ...   # 最初は texts[0] を出す
    def show(self, text: str) -> None: ...
```

- 幅: Label の `width=wrap_chars`（文字数単位）と `wraplength`（px）を合わせる。`wraplength` は Label の実際のフォントの「0」の幅 × `wrap_chars`。`justify="left"`・`anchor="nw"`
- 高さ: 生成時に `texts` を 1 つずつ入れて `winfo_reqheight()` を測り、最大値を控える。`show` は文言を入れて、足りない分を下側の `padding` に足し、要求の高さをいつも最大値にする
- `show` に `texts` に無い長い文言が来て最大値を超えたら、その高さを新しい最大値にする（切らない）
- `cget("text")` で今の文言が読めること（既存のテストが使う）

### 説明の行を `FixedHint` にする

| ファイル | 対象 | `texts`（先頭 = 最初に出すもの） |
|---|---|---|
| `dialogs/keymap_edit_dialog.py` | `self.hint` | `keymap_edit.hint` / `keymap_edit.capture_hint` / `unknown_capture_key_hint_text()` |
| `dialogs/trigger_dialog.py` | `self.hint` | `trigger_dialog.hint` / `trigger_dialog.capture_hint` / 同上 |
| `dialogs/keymap_switch_batch_dialog.py` | `self.hint` | `keymap_switch_batch.hint` / `keymap_switch_batch.capture_hint` / 同上 |
| `dialogs/action_dialog.py` | `self.mouse_hint`・`self.mouse_to_hint` | `action_dialog.coordinates.capture_hint` / `action_dialog.mouse.capture_in_progress` / `action_dialog.mouse.capture_completed`（x・y は `-99999` で測る） |
| `dialogs/action_mouse_scroll_fields.py` | `self.capture_hint` | 同上 |
| `dialogs/action_key_hold_fields.py` | `self.capture_hint`・`self.key_hint` | 座標 = 同上 / キー = この行に出しているすべての文言 |
| `screen_grid/grid_editor_panel.py` | `self.hint` | `screen_grid.editor.hint` の 1 つ。`wrap_chars` は、今の日本語・英語の窓の幅を広げない値（`monitor_combo` の `width=38` を目安に 40 前後） |

- 文言を変えている所（`.configure(text=...)`）を `show(...)` にする。`rg -n "hint" keyseq/presentation/dialogs` で漏れを確かめる
- 座標の取得の完了（`self.after(0, ...)`）はスケジュールの仕方を変えない

### 文言が切り替わるボタンの幅を固定

`action_dialog.py` の `capture_btn` と `action_key_hold_fields.py` の `record_button` に、ほかのダイアログと同じ `apply_fixed_button_width` を、取りうる文言を渡して当てる。

### 選択欄の幅

- `keyseq/presentation/controllers/button_width.py` に `apply_combobox_width(combo, texts, *, minimum: int)` を足す。Combobox の実際のフォントで測り、`width` を `max(minimum, 必要な文字数)` にする（計算は `fixed_button_width_chars` を使う）
- 当てる欄（`minimum` = 今の `width`）: `action_dialog.py` の `type_combo`（18）・`mouse_btn_combo`（10）/ `action_mouse_scroll_fields.py` の `direction_combo`（8）/ `action_key_hold_fields.py` の `edge_combo`（10）・`target_combo`（16）・`button_combo`（10）/ `action_control_fields.py` の `system_op_combo`（20）・`out_of_range_combo`（18）
- カウンター名・呼び出し先・文字コード・モニタの欄は変えない

### テスト（各テストクラスの最後に足す）

- `tests_ui/test_fixed_hint.py`（新規）: 短い文言・長い文言・改行つきの文言を切り替えても `winfo_reqwidth` / `winfo_reqheight` が同じ / 一覧に無い長い文言では高さが増え、戻しても縮まない / `cget("text")`
- 同ファイルか既存の各ダイアログのテスト: `ja`・`en`・`de` で、トリガー・キーマップの編集・まとめて設定・アクション（mouse_click・ドラッグあり・mouse_scroll・key_hold のキーと座標）を開き、記録・取得の前・最中・「記録できないキー」・後で `winfo_reqwidth` / `winfo_reqheight` が同じ。言語の変え方・後始末は既存のテストの書き方（`fix_language`・`addCleanup`）に合わせ、`ja` に戻す。backend の取得は既存のテストと同じ方法で差し替え、本物のマウスの監視を始めない
- 上の 8 つの選択欄: 3 言語で、各項目の文言の幅が欄の文字数の幅（`width` ×「0」の幅）に収まる
- 説明の行や幅の期待値を持つ既存のテスト（`tests_ui/test_action_dialog_*.py`・`test_capture_ime_entries.py`・`test_grid_editor_window.py`・`test_prohibited_assign_keys_ui.py`）が変更で落ちるなら直す

## 読むファイル

- 編集対象（上の表）と `keyseq/presentation/controllers/button_width.py`・`keyseq/presentation/button_width_rules.py`
- `keyseq/presentation/controllers/key_capture.py`（`capture_texts`・`unknown_capture_key_hint_text` の定義を `rg` で探す）
- 手本のテスト: `tests_ui/test_action_dialog_mouse_scroll.py`・`tests_ui/test_action_dialog_key_hold.py`・`tests_ui/test_capture_ime_entries.py`

## 含まない

- 文言の変更・訳の短縮
- ホットキーの記録ボタンの右の説明（`capture_hint`・文言が変わらない）・プリセットの説明・簡易表示と詳細表示
- 種類を切り替えたときの窓の大きさの変化（欄が変わるので今のまま）

## 確認（実測は verifier）

- compileall clean / tests・tests_ui の失敗が既知の分だけ / smoke OK
- 3 言語で、上のダイアログの大きさが記録・取得の前後で同じ

## メモ

- 完了（2026-12-12）。経緯と実測は `.claude_data/state/decisions_archive/103_german_ui.md`。座標の取得の説明は `dialogs/coordinate_capture_hint.py` にまとめた。
