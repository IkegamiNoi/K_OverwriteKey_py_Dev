# phase.md

## フェーズ名

記録した記号キーの名前をフックと揃える・入力側（input_key_symbol_names）

## フェーズの目的

トリガー・停止 / トグル・切替キーを「記録」すると、記号キーが Tk の名前（`period` 等）で保存され、フックの名前（`.` 等）と一致せず反応しない不具合を直す。
カーソルグリッドの編集の窓の名前の決め方を共通の関数にし、この 4 つの記録でも使う。
**対象レイヤ = presentation のみ。JSON スキーマ・domain / application は変えない。**

- 起票元: [idea_45](../../backlog/idea_45_tk_key_capture_symbol_names.md)（入力側だけ。出力側は idea に残す。着手はユーザー 2026-12-13）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**。番号対応: phase 105 / 暫定なし / decisions 105。

## 確定（ユーザー 2026-12-13）

- 範囲は**入力側だけ**。出力側（置換先・hotkey・key_hold）の記録・名前・送信は変えない。
- **保存済みの `period` 等は読み替えない**（記録し直すまで反応しない・一覧の表示が `.` のままで区別できないことも受容）。
- Shift を押しながら記録しても、Shift なしの名前にする。

## 正本の改訂（実装の前に済み・ユーザー承認 2026-12-13）

- `key_input.md` §7.4「カーソルグリッドの編集の窓のキーの記録」: 「既存のキー記録はこの方法に変えていない」を、4 つの記録も同じ方法で決める条項へ差し替え。`??` の扱いと、§7.8「記録」からの参照を 1 か所ずつ補った（起票の整合チェックの指摘）。

## スコープ

### 含む

- 名前を決める共通の関数（`keyseq/presentation/tk_keys.py`）と、グリッド・4 つの記録からの利用
- テスト・Mac の実機目視

### 含まない（後送り）

- 出力側の名前の整理・macOS の hotkey の `option+comma`・キーボードUI の `grave`（idea_45 に残す）
- 保存済みの名前の読み替え・トリガーの追加の画面で手で打った `period` 等の読み替え
- 一覧での古い名前の見分け

## このフェーズで読むファイル

1. `instructions/common/spec_detail/key_input.md` §7.4 の先頭〜「キーボードUI の編集のキーの名前」（139〜150 付近）
2. `keyseq/presentation/tk_keys.py`
3. `keyseq/presentation/controllers/keymap_panel/keymap_panel_controller.py` の `_grid_key_name_from_event`（518 付近）
4. 記録の 4 か所: `keyseq/presentation/controllers/key_capture.py`・`keyseq/presentation/dialogs/trigger_dialog.py`・`keymap_edit_dialog.py`・`keymap_switch_batch_dialog.py`

## タスク

- task_01: 共通の関数と、グリッド・4 つの記録からの利用・テスト
- task_01b（完了判定前のレビューと `/refactor_check` で追加・ユーザー承認 2026-12-13）: 停止 / 一時停止・再開キーへの `+` の記録・提案書 35
- task_02: Mac の実機目視・記録と締め（`codebase_map.md`・`decisions_archive/105`・idea_45 への追記・`current.md`・`/refactor_check`・`/save_state` → `/save_handoff`）

## レビュー方針

- 記号以外のキー（英字・数字・F キー・Enter / Esc・矢印・テンキー・修飾キー・`??`）の名前が変わらないこと（例外 = 選んでいる配列に走査コードの行がある JIS の特殊キー。フックの名前と揃う）
- 出力側の記録（`action_dialog.py`・`action_key_hold_fields.py`・`keyboard_window.py`）を変えていないこと
- `keycode` が無い・0 のイベントを、Mac で別のキー（vk 0 = `a`）と読まないこと
