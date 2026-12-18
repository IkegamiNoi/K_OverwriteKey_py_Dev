# phase.md

## フェーズ名

カーソルグリッド編集の追加の画面からの入口と Mac での選択の表示（grid_editor_add_and_mac_select）

## フェーズの目的

1. キーマップの追加の画面（切替キーのまとめて設定のダイアログ）の新規の行から、カーソルグリッドの形を編集できるようにする。
2. macOS でカーソルグリッドの編集の窓の操作パネルにある細分化のキー・操作キーのボタンを押しても、選んだことが見えない不具合を直す（`tk.Button` の背景色と凹みは macOS の Tk では効かない）。

**対象レイヤ = presentation のみ。JSON スキーマ・domain / application は変えない。Windows の見た目は変えない。**

- 起票元: ユーザー要望（2026-12-18）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（ユーザー判断 2026-12-18）。番号対応: phase 108 / decisions 108（暫定仕様なし）。

## 確定（ユーザー 2026-12-18）

- 追加の画面の「カーソルグリッドを使う」チェックがある行（= 新規の行）に「カーソルグリッドを編集…」ボタンを置く。チェックが無くても押せる（既存の編集ダイアログと同じ）。
- 編集した形は追加の画面の OK で保存する。チェックが無ければ `enabled` = false のまま形だけ残す（編集ダイアログと同じ扱い）。キャンセルなら何も残さない。
- 形の編集で予約するキー（マスに使えないキー）= 停止 / 切替のキー・既存のキーマップの切替キー・追加の画面で入力中の全行の切替キー。
- 1 つ目の追加（ダイアログなし）・既存・読込・貼り付けの行には出さない（今のチェックと同じ範囲）。
- Mac の選択の表示: 細分化のキーと操作キーのボタンで、選んでいるボタンが macOS でも見分けられるようにする。Windows の見た目は今のまま。

## スコープ

### 含む

- 追加の画面のボタンと、編集した形の保存（`keymap_switch_batch_dialog.py`・`keymap_add_flow.py`）
- 操作パネルのキーのボタンの選択の表示（`grid_editor_panel.py`）
- 正本 `spec_detail/features.md` の改訂: §4.3 のカーソルグリッドの行・§4.7「ダイアログ」「編集の窓」（Mac の選択の表示）「他機能との関係」（スコープ外の削り）
- ヘルプ `help/content/help_{ja,en,de}.json` のカーソルグリッドの節（追加の画面からも編集できること）

### 含まない（後送り）

- 1 つ目の追加（ダイアログなし）での形の編集
- 操作パネルのその他の見た目の変更

## このフェーズで読むファイル

1. `instructions/common/spec_detail/features.md` §4.3（カーソルグリッドの行）・§4.7（`#### ダイアログ`・`#### 編集の窓`・`#### 他機能との関係`）
2. `keyseq/presentation/dialogs/keymap_switch_batch_dialog.py`・`keymap_edit_dialog.py`（`_edit_grid` を手本にする）
3. `keyseq/presentation/controllers/keymap_panel/keymap_add_flow.py`・`keymap_panel_controller.py`（`_grid_editor_context`）
4. `keyseq/presentation/screen_grid/grid_editor_panel.py`
5. テスト: `tests/test_keymap_switch_batch.py`・`tests_ui/test_keymap_switch_batch_dialog.py`・`tests_ui/test_grid_editor_window.py`

## タスク

- task_01: macOS で操作パネルの細分化のキー・操作キーのボタンの選択を見えるようにする（Mac の実機目視はユーザー）
- task_02: 追加の画面の新規の行に「カーソルグリッドを編集…」ボタンを置き、編集した形を OK で保存する（正本 §4.3・§4.7 は task_02 の前に改訂済み〔ユーザー確定 2026-12-18〕・ボタンの文言は既存の `keymap_edit.grid_edit` を使い、新しい文言を足さない）
- task_03: 正本反映・フェーズの締め（`features.md` §4.7「編集の窓」へ Mac の選択の表示を追記・ヘルプ 3 言語・`decisions_archive/108_grid_editor_add_and_mac_select.md`・`current.md`・`/refactor_check`・`/save_state` → `/save_handoff`）
- task_03b_refactor_grid_shapes: 提案書 36（形を grid へ写す処理を domain の 1 関数へ・挙動不変。task_03 の /refactor_check の推奨をユーザーが承認 2026-12-18。task_03 の締めの前に行う）

## レビュー方針

- 追加の画面で編集した形が、既存の編集ダイアログで保存した形と同じ形で残ること（`enabled` の扱いを含む）
- 予約するキーに、追加の画面で入力中の切替キーが漏れなく入ること
- Windows の操作パネルの見た目と、選択の排他・Esc の順が変わらないこと
