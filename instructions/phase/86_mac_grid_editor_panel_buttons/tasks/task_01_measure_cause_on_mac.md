# task_01_measure_cause_on_mac

## 目的

macOS でグリッド編集の操作パネルのボタンが押せない原因を、実機で確かめる（phase.md「確定」の原因の当たり = 編集の窓のローカル grab がパネルへのクリックを奪う）。
task_02 の修正方針を決める材料を集めるだけで、**成果物のコードは残さない**（一時ログと試しの変更は終わりに外す・コミットしない）。presentation 限定・スキーマ不変。

## 対象範囲（一時的な変更のみ・終わりに全部戻す）

### 一時ログ（`keyseq/presentation/dialogs/grid_editor_window.py`）

- `GridEditorWindow.__init__` の `grab_modal` の直後に、一時の記録を入れる。出力は `print(..., file=sys.stderr, flush=True)`・行頭に `[idea76]`。
  - 編集の窓と操作パネルの両方: `<ButtonPress-1>`（`bind_all` で 1 つ。`event.widget`・`winfo_containing(x_root, y_root)`・`grab_current()`・`focus_get()`）
  - 編集の窓と操作パネルの各 Toplevel: `<Activate>` / `<Deactivate>` / `<FocusIn>`（`event.widget` が Toplevel 自身のときだけ）
  - `_reapply_stacking` の呼び出し時と、`wm stackorder`（`self.tk.call("wm", "stackorder", ".")`）
- 記録だけを行い、既存の処理の順番や戻り値は変えない（`bind` は `add="+"`）。

### 試し（A/B・同じファイル内）

- 記録を見たあと、パネルへ `install_grab_handoff(self.panel, self)`（`keyseq/presentation/help/grab_handoff.py`）を一時的に入れて、ボタンが押せるようになるかを見る。押せるようになったら、ボタンを押したあとの `_then_focus_editor`（`canvas.focus_set()`）のあとで、グリッド側のキーの取り込み・ドラッグ・Esc が今どおり効くかも見る。

### 記録（`.claude_data/state/decisions.md` に phase 86 の節を作る）

- 実測の結果（クリックがどの窓に届いたか・grab の持ち主・`<Activate>` の有無・A/B の結果）と、task_02 の方針の候補を 3〜6 行で残す。

### 設計メモ / 制約

- 一時ログと試しはメインセッションが入れて外す（成果物ではなく、コミットしない調査用の差分のため。実装の委任の対象外として扱う）。task_01 の完了時に `git diff -- keyseq/` が空であること。
- 起動はリポジトリの `main.py` を Mac の `.venv` で動かす（`../../../.venv/bin/python main.py`・ユーザーの Terminal から。ログは stderr）。
- 操作はユーザー: キーマップの編集のダイアログ → グリッドの編集 → パネルのボタン（モニターの選択・操作のボタン・操作キーの欄・OK / キャンセル）を押す。

## 読むファイル

- `keyseq/presentation/dialogs/grid_editor_window.py`（全体・一時ログを入れる先）
- `keyseq/presentation/screen_grid/grid_editor_panel.py:20-135`・`:205-230`（ボタンの作りと `_then_focus_editor`）
- `keyseq/presentation/help/grab_handoff.py`（A/B で使う受け渡し）
- `keyseq/presentation/modal/modal.py:160-300`（`mark_grab_delegate` / `resolve_grab_holder` / `grab_modal`）
- `keyseq/presentation/dialogs/keymap_edit_dialog.py:119-140`（編集の窓の開き方）
- `instructions/common/spec_detail/features.md` §4.6 の「macOS の grab の受け渡し」（1078 行付近）

## 含まない

- 修正の実装・テストの追加・正本の追記（task_02）
- 記録の decisions_archive への集約・current.md の完了記載（task_03）
- Windows の実測（Windows は押せる。task_02 の目視で今どおりかを確かめる）

## 確認

- ユーザーの Mac の目視で、修正前に押せないことが再現する（ログの取得を含む）。
- 記録から次の 3 点に答えられる: ①パネルのクリックの `event.widget` はパネルの部品か編集の窓の部品か ②そのときの `grab_current()` ③A/B（受け渡しあり）で押せるようになるか。
- 終わりに一時の変更を外し、`git diff -- keyseq/` が空。

## 完了条件

- 上記確認を満たし、decisions.md の記録を **reviewer 採用**（記録と方針の候補が実測と合っているかを見る）。
- 実機目視は本タスクで実施（ユーザー・macOS）。
