# task_01_mac_key_button_selection

## 目的

カーソルグリッドの編集の窓の操作パネルにある**細分化のキー**と**操作キー**のボタンは、選んだボタンを凹ませて橙色にする作りになっている（`grid_editor_panel.py` の `update_sub_selection`・`update_op_buttons`）。
しかし macOS の Tk（aqua）の `tk.Button` は `background` と `relief` を無視するため、Mac ではどれを選んでいるか見えない（ユーザー報告 2026-12-18）。
macOS でも選んでいるボタンが見分けられるようにする。根拠は正本 `features.md` §4.7「編集の窓」の細分化のキー・操作キーの欄。

**presentation 限定（`grid_editor_panel.py` のみ）。domain / application・JSON スキーマは変えない。Windows（aqua 以外）では今の `tk.Button` のままで、見た目を変えない。**

## 対象範囲（presentation 限定・`keyseq/presentation/screen_grid/grid_editor_panel.py`）

### aqua 用のキーのボタン

- モジュール内に `tk.Label` の派生クラス（例: `_AquaKeyButton`）を足す。`tk.Label` は aqua でも `background`・`relief` が効く。
  - `command` を受け取り、`invoke()` で呼ぶ（`tk.Button.invoke` と同じく、command の戻り値を返す）。
  - 左クリック（`<ButtonRelease-1>`。押した Label の上で離したときだけ）で `invoke()` を呼ぶ。
  - 見た目: `relief=tk.RAISED`・`borderwidth=2`・`background=_KEY_BUTTON_BG`・`foreground` は黒に固定（Mac のダークモードで文字が白くなり読めなくなるのを避ける）。左右に少し余白（`padx`）を置き、ボタンらしく見えるようにする。
  - `configure(text=..., relief=..., background=...)`・`cget("text")`・`cget("relief")` は `tk.Label` のものがそのまま使える。`activebackground` は渡さない。
- キーのボタンを作る関数（例: `_make_key_button(parent, *, text, command, width=None)`）を足し、`is_aqua(parent)`（`keyseq.presentation.tk_platform`）なら `_AquaKeyButton`、そうでなければ今と同じ引数の `tk.Button` を返す。
- 操作キーのボタン（`__init__` 内・今の `tk.Button(self.ops_frame, ...)`）と細分化のキーのボタン（`rebuild_sub_key_entries` 内）をこの関数で作る。`width=6` などの今の引数は保つ。
- `update_op_buttons`・`update_sub_selection` は今のまま（`relief` と `background` を変える）。両方のクラスで効く。
- `op_key_buttons` の型注釈は両方を含む形に直す。

### 設計メモ / 制約

- 選択の排他・Esc の順・`_capture_target_changed`・フォーカスを編集の窓へ戻す処理（`select_sub_key`・`select_op_key` の中）は変えない。
- macOS の入力先の受け渡し（phase 86・ポインタがパネルの上ならパネルへ）は窓の単位で働くため、Label にしても変わらない。パネルの Label が編集の窓のキー入力を奪わないこと（`takefocus` は既定の 0 のまま）。
- マウスホイールの bind（`_bind_mousewheel_tree(button)`）は今どおり付ける。
- `ttk.Button`（段の追加・OK など）は対象外。aqua でも今の見た目で問題がない。

## 読むファイル

- `keyseq/presentation/screen_grid/grid_editor_panel.py`（編集対象・全体）
- `keyseq/presentation/tk_platform.py:1-6`（`is_aqua`）
- `tests_ui/test_grid_editor_window.py:400-480`（細分化のボタンのテストの手本）・`:505-570`（操作キーのボタン）・`:870-900`（`is_aqua` を patch する手本）
- `instructions/common/rules_detail/pitfalls/tk_gui.md`（Tk の注意。該当しそうな節だけ）

## 含まない

- 追加の画面の「カーソルグリッドを編集…」ボタン（task_02）
- 正本・ヘルプの改訂（task_03）
- 操作パネルのそのほかの見た目の変更・Windows の見た目の変更

## 確認

- `tests_ui/test_grid_editor_window.py` にテストを足す:
  1. `is_aqua` を True に patch して編集の窓を開くと、細分化のキー・操作キーのボタンが `_AquaKeyButton` で作られる
  2. その状態で細分化のボタンを `invoke()` すると選択され、`cget("relief") == tk.SUNKEN`・`cget("background")` が選択色になり、ほかのボタンは `RAISED` と通常の色のまま
  3. 同じく操作キーのボタンでも 2 と同じ
  4. `_AquaKeyButton` の上で `<ButtonRelease-1>` を発生させると command が呼ばれる（Label の外で離したときは呼ばれない）
  5. `is_aqua` を False に patch すると、両方のボタンが `tk.Button` で作られる
- 既存の `tests_ui/test_grid_editor_window.py`・`tests_ui/test_grid_editor_pointer_focus.py`・`tests_ui/test_grid_editor_command_keys.py` が通る（Mac で流すと既定で aqua の経路を通る）

## 完了条件

- 上記の確認が通り、**reviewer が採用**と判定する。
- **Mac の実機目視は本タスクで行う**（ユーザー）: 編集の窓を開き、細分化のボタンと操作キーのボタンを押すと、押したボタンが凹んで橙色になり、別のボタンを押すと移ること。文字が読めること（ライト / ダーク）。
- Windows の目視は不要（`tk.Button` のまま変えないため）。
