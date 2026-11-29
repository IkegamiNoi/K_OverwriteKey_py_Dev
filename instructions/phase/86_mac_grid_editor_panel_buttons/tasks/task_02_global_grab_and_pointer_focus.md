# task_02_global_grab_and_pointer_focus

## 目的

macOS でグリッド編集の操作パネルを押せるようにする（idea_76）。task_01 の実測（decisions.md の phase 86 の節）で決まった組み合わせを入れる:
①編集の窓の grab を **グローバル grab** にする（ローカル grab だと子の窓のパネルへのクリックが捨てられる）
②ポインタがパネルの上にある間はパネルへ、外へ出たら編集の窓のキャンバスへ **入力先を移す**（編集の窓がキーウインドウだと Tk がパネル上のクリックを編集の窓へ回す）。
**どちらも macOS だけ**（`WindowBackend.hands_grab_to_active_child_window()` が真のとき）。Windows の挙動は変えない。presentation 限定・backend / JSON スキーマ不変。
正本に足す文言（下の「正本の文言」）は実装の前にユーザー確認済みであること。

## 対象範囲（presentation 限定・backend 不変）

### `keyseq/presentation/modal/state.py`

- グローバル grab で開いた窓を覚える台帳を 1 つ足す（例: `_global_grab_windows: list[tk.Misc]`。他の台帳と同じ持ち方）。

### `keyseq/presentation/modal/modal.py`

- `grab_modal(..., global_grab: bool = False)` を足す。真なら台帳に覚え、`window.grab_set()` の代わりに `grab_set_global()` を呼ぶ。`grab_set_global()` が `TclError` なら記録してローカル grab で続ける（例外で落とさない・`logging` の警告 1 回）。
- grab の取り直しを 1 つの関数にまとめる（例: `_regrab(window)` = 台帳にあればグローバル、無ければローカル。`TclError` は呼び出し元の今の扱いのまま）。`restore_grab` の `previous.grab_set()`（今の 309 行付近）をこれに替える。
- `restore_grab`（`<Destroy>`）で台帳から外す（他の台帳の掃除と同じ場所）。
- docstring に `global_grab` の意味（macOS の子の窓のための・Windows では呼び出し側が偽を渡す）を 1〜2 行。

### `keyseq/presentation/modal/minimize_custody.py`

- 最小化から戻すときの `candidate.grab_set()`（今の 259 行付近）を `modal.py` の取り直しの関数に替える（グローバル grab の窓はグローバルで取り直す）。`minimize_custody.py` は既に `from .modal import resolve_grab_holder` しているので、同じ import に足す。

### `keyseq/presentation/screen_grid/grid_editor_pointer_focus.py`（新規・GridEditorWindow 専用の補助）

- `install_pointer_focus(editor, panel, *, interval_ms: int = 50) -> None`: `editor.after(interval_ms, ...)` でポインタの位置（`winfo_pointerxy`）を見て、パネルの矩形（`winfo_rootx/rooty/width/height`）の中に入ったら `panel.focus_force()`、出たら `editor.canvas.focus_force()`。**入った / 出たの変わり目だけ**動かす。
- 動かす条件: `modal.innermost_modal() is editor`（編集の窓がいちばん内側。メッセージボックスの間 = `modal.message_box_open()` も動かさない）。条件を満たさない間は変わり目の印も更新しない（戻ったときに改めて判定する）。
- `editor` が破棄されたら止める（`winfo_exists` が偽 / `TclError` で次を予約しない）。例外は `TclError` だけを吸収する。

### `keyseq/presentation/dialogs/grid_editor_window.py`

- `__init__` の `grab_modal(self, parent, focus=self.canvas, help_follow=False)` に `global_grab=<backend の可否>` を渡す（`get_backend().window.hands_grab_to_active_child_window()`。取得できなければ偽）。同じ可否が真のときだけ `install_pointer_focus(self, self.panel)` を呼ぶ（`grab_modal` より前。`grab_modal` の後に初期化を残さない規約〔docstring〕を守る）。

### テスト（追加・既存の期待値の変更はしない見込み）

- `tests_ui/test_modal_global_grab.py`（新規）: `global_grab=True` で `grab_set_global` が呼ばれ、子の窓を閉じたとき・最小化から戻したときにグローバルで取り直す / `False` は今のまま `grab_set` / `grab_set_global` が `TclError` ならローカルで続く / 破棄で台帳から外れる。
- `tests_ui/test_grid_editor_window.py` に追記（既存のテストの途中に差し込まない・末尾にクラスかメソッドを足す）: 可否が真なら `grab_modal` に `global_grab=True` が渡り見張りが入る / 偽なら `global_grab=False` で見張りが入らない。
- `tests_ui/test_grid_editor_pointer_focus.py`（新規）: 入る→パネルへ・出る→キャンバスへ・変わり目だけ・いちばん内側でない間は動かさない・破棄で止まる（`winfo_pointerxy` と `after` は差し替え）。

### 正本の文言（実装の前にユーザー確認。反映は task_03）

`features.md` §4.6「カーソルグリッド」の「編集の窓」の「重なり順」の項の次に 1 項:

> * **macOS の操作パネルの入力**（phase 86）: Tk のローカル grab の間は grab の窓以外（子の窓の操作パネルを含む）へクリックが届かないため、macOS では編集の窓の grab を**グローバル grab** にする（子のダイアログを閉じた後・最小化から戻した後も同じ種類で取り直す）。また編集の窓を押すと Tk がパネルの上のクリックを編集の窓へ回すため、**ポインタがパネルの上にある間はパネルへ、外へ出たら編集の窓へ入力先を移す**（編集の窓がいちばん内側のときだけ）。キーは入力先のあるグリッドに入る（ポインタをパネルに乗せたまま押したキーはマスに入らない・受容）。Windows は今のまま（ローカル grab・入力先は移さない）

## 設計メモ / 制約

- 可否の口は新設せず `hands_grab_to_active_child_window()` を使う（意味 = 「Tk のローカル grab の間、grab の窓以外にクリックが届かない」で同じ事実。`contracts.py` の docstring と `codebase_map.md` の説明を「ヘルプの受け渡し・グリッド編集のグローバル grab で使う」に直すのは task_03）。
- ヘルプの受け渡し（`help/grab_handoff.py`）はグリッド編集には使わない（task_01 で除外）。`help_follow=False` は今のまま。
- グローバル grab はグリッド編集の窓だけ。他のダイアログは変えない。

## 読むファイル

- `keyseq/presentation/modal/modal.py`（全体・320 行）・`modal/state.py`（全体）・`modal/minimize_custody.py:100-130`・`:235-266`
- `keyseq/presentation/dialogs/grid_editor_window.py:28-75`（`__init__`）
- `keyseq/presentation/screen_grid/grid_editor_panel.py:20-40`（パネルの作り）
- `keyseq/infrastructure/os_backend/contracts.py:98-115`（`WindowBackend`）
- 手本のテスト: `tests_ui/test_help_grab_handoff.py`（backend の差し替え方）・`tests_ui/test_grid_editor_window.py` の先頭 60 行（編集の窓の作り方）
- `.claude_data/state/decisions.md` の phase 86 の節（実測の結果と確かめる事）

## 含まない

- 正本 `features.md` / `codebase_map.md` / `contracts.py` の docstring の反映（task_03）
- ヘルプの受け渡しの変更・他のダイアログの grab・Windows の挙動
- 子の窓（`addChildWindow`）・窓の段の付け直し（task_01 で不要と確認）

## 確認

- verifier: `compileall keyseq` clean / `tests` 全 pass / Mac は tests_ui を通しで走らせず、変更に関わるモジュール（`test_modal_global_grab`・`test_grid_editor_pointer_focus`・`test_grid_editor_window`・`test_help_grab_handoff`・`test_help_follow`・`test_minimize_grab_custody`・`test_modal_front`）を指定して pass。
- ユーザーの目視（Mac）: task_01 の操作 1〜6・追加の 2 点（編集中にキーマップ編集のダイアログが反応しない・OK 後に普通に操作できる）に加え、**編集中に他のアプリ（Terminal 等）をクリックしたときの挙動**・Esc / キャンセル / OK / パネルの ✕ のどれで閉じても他の窓が普通に操作できること・編集中のメッセージボックス（OK の検査のエラー）を閉じた後もパネルが押せること・最小化から戻した後もパネルが押せること。
- ユーザーの目視（Windows）: パネルのボタンが今どおり押せる（退行なし）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実装は `codex-delegating-implementer`（本体 5 ファイル・テスト 3 ファイルで目安に当たる）。
- 実機目視は本タスクで実施（Mac・Windows とも）。

## 追補（2026-11-29・Mac の目視で「最小化から戻すとパネルが編集の窓の後ろへ回って押せない」）

- 原因の見立て: 最小化の預かりは編集の窓を `withdraw` → 戻すとき `deiconify`（`modal/minimize_custody.py:187-199`）。パネルは台帳に入らない子の窓で、表示し直しの後の重なり順を誰も付け直さない（今の付け直しは開いた直後と画面の切替の `_reapply_stacking` だけ）。
- 対象: `keyseq/presentation/dialogs/grid_editor_window.py` のみ。`global_grab` が真（macOS）のときだけ、編集の窓とパネルの `<Map>`（`event.widget` が窓そのもののときだけ）で `after_idle(self._reapply_stacking)` を予約する（既存の `_on_first_map` とは別のハンドラで `add="+"`。破棄後に走っても `TclError` を吸収して止まる）。Windows は触らない（`switch_monitor` の注記の `-topmost` の再設定で位置が 0,0 に戻る問題があるため）。
- テスト: `tests_ui/test_grid_editor_window.py` の `GridEditorWindowPointerFocusTest`（または同じ場所の新しいクラス・`__main__` ガードより上）に、可否が真なら窓 / パネルの `<Map>` で `_reapply_stacking` が予約される・子の部品の `<Map>` では予約されない・可否が偽なら予約されない、を足す。
- 正本の文言（task_03）: 「macOS の操作パネルの入力」の項に「最小化から戻した後も重なり順（パネルが上）を付け直す」を足す。
- 確認: verifier で `test_grid_editor_window`・`test_minimize_grab_custody` を指定して pass / ユーザーの Mac 目視で最小化 → 戻す → パネルが前で押せる。
