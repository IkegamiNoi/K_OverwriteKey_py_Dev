# task_01_close_guard_and_wait_guard

## 目的

モーダルの間に、途中のダイアログの閉じる操作（✕）が効かないようにする（暫定 65 §3.1・§3.3）。あわせて、破棄された台帳の窓を最小化の記録から外し（§3.5）、`wait_window()` の後の処理を破棄済みの窓から守る（§4）。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変**。App の終了の流れ（§3.2）と、選ばずに消えたダイアログの結果（§3.4）は本タスクに含めない。

## 対象範囲（presentation 限定）

### `keyseq/presentation/modal.py`

1. **判定** `_close_allowed(window) -> bool`（名前は任意・非公開でよい）
   - `_message_boxes > 0` なら `False`。
   - 台帳 `_active_modals` を末尾から見て、存在する最初の窓（`winfo_exists()`。`TclError` は「存在しない」とみなす。表示の有無と `help_follow` は見ない）を「いちばん内側」とし、`window` がそれと同じなら `True`、違えば `False`。
   - 台帳に存在する窓が 1 つも無ければ `True`。
2. **前に出す** `_present_innermost()`（名前は任意）
   - メッセージボックスを開いている間は何もしない。
   - いちばん内側の窓が存在して表示中（`winfo_viewable()`）なら、`lift()` してから、`last_input(窓)`（無ければ窓自身）へ `focus_force()` する。表示中でなければ何もしない。`TclError` は吸収する。音は鳴らさない。
3. **台帳の窓の包み**（`grab_modal` の中）
   - 二重呼び出しの早期 return より後で、引数なしの `window.protocol("WM_DELETE_WINDOW")` を呼んで元のコマンドを取り出し、窓ごとに覚える（task_03 の終了の流れで使うため、窓から元のコマンドを引ける非公開の辞書に置き、破棄時の `restore_grab` で消す）。
   - 包むハンドラを `window.protocol("WM_DELETE_WINDOW", …)` で登録し直す。ハンドラは `_close_allowed(window)` が真なら元のコマンドを呼び、偽なら `_present_innermost()` を呼ぶ。
   - 元のコマンドの呼び方: 取り出した値が**文字列**（実 Tk の Tcl のコマンド名。tkinter の既定の `destroy` を含む）なら `window.tk.call(値)`、**呼べるもの**（テストの偽物の窓が返す Python の関数）ならそのまま呼ぶ。空・`None` のときは `window.destroy()`。
   - `grab_modal` の説明文に「**`grab_modal` の後で `WM_DELETE_WINDOW` を登録し直さない**（保護が外れる）」を足す。
4. **台帳の外の窓の包み** `protect_close(window, handler, *, owner)`（公開・名前は任意）
   - `window.protocol("WM_DELETE_WINDOW", …)` を登録する。呼ばれたら `_close_allowed(owner)` が真なら `handler()`、偽なら `_present_innermost()`。
5. **破棄された窓の記録の掃除**（`grab_modal` の `restore_grab` の中・§3.5）
   - `_detached_transients` から破棄された窓を外す。
   - `_custody_window` が破棄された窓を指していれば、その窓の `previous`（`grab_modal` が控えた、前に grab を持っていた窓）が存在すれば `previous` へ、存在しなければ `None` へ置き換える。
   - 既存の処理（台帳・`_hidden_by_minimize`・`_opened_while_minimized` から外す・grab を戻す・通知）の順と結果は変えない。
6. **`window_alive(window) -> bool`**（公開）: `window.winfo_exists()` が真なら `True`。`TclError` を含む例外・`None` は `False`。

### `keyseq/presentation/screen_grid/grid_editor_panel.py`

- `:35` の `self.protocol("WM_DELETE_WINDOW", editor.destroy)` を `modal.protect_close(self, editor.destroy, owner=editor)` に置き換える（操作パネルは持ち主の編集の窓がいちばん内側のときだけ閉じられる・§3.1）。

### `wait_window()` の後の保護（§4）

判定する窓は箇所ごとに決まっている。窓が無ければ、後続（保存を含む）をしないで戻る。

- `keyseq/presentation/dialogs/action_dialog.py:669-670`: `wait_window()` の後、`modal.window_alive(self)` が偽なら `_rebuild_preset_buttons()` を呼ばずに戻る。
- `keyseq/presentation/app.py:836-839`（`open_preset_manager`）: `wait_window()` の後、`modal.window_alive(self)` が偽なら戻る。
- `keyseq/presentation/controllers/config_io/orphan_sweep_io.py:29`: `wait_window()` の後、`modal.window_alive(self._app)` が偽なら戻る（`startup.json` へ書かない）。ダイアログ側では判定しない（通常の閉じ方でもダイアログは破棄済み）。
- `keyseq/presentation/dialogs/keymap_edit_dialog.py:137-142`: `self.winfo_exists()` を `modal.window_alive(self)` に置き換える。偽なら、フォーカスの戻しと `editor.result` の反映をどちらもしないで戻る。真なら今のまま。

### テスト

- **新規** `tests_ui/test_modal_close_guard.py`（実 Tk）:
  - 入れ子 2 段（外・内）で、外の窓の包んだハンドラを呼んでも外は閉じず、内は残る。内のハンドラを呼ぶと内が閉じる。
  - 既定の `destroy` のまま（自前の登録なし）の窓と、自前のハンドラを `grab_modal` より前に登録した窓の両方で、包みが効き、許されたときに元のコマンドがちょうど 1 回呼ばれる。
  - `enter_message_box()` の間は、いちばん内側のハンドラも効かない（`leave_message_box()` で元に戻す）。
  - 止めたとき、いちばん内側が表示中なら `lift` と `focus_force` が呼ばれる（`last_input` を優先）。非表示なら呼ばれない。
  - `protect_close` の `owner` が、いちばん内側なら `handler` が呼ばれ、そうでなければ呼ばれない。
  - 台帳が空のときは包んだハンドラも元のコマンドを呼ぶ。
  - `_custody_window` が破棄された窓を指すとき、その窓の `previous` が生きていれば `previous` に、死んでいれば `None` になる。`_detached_transients` から破棄された窓が消える。
  - `window_alive`: 生きた窓 / 破棄済みの窓 / `None` / `winfo_exists` が `TclError` を出す偽物。
  - `grab_modal` の後で `WM_DELETE_WINDOW` を登録し直すと保護が外れることを、説明文の条項の根拠として 1 件で示す（期待値 = 包みが外れる）。
- **§4 の 4 か所**: 判定する窓が破棄されているときに後続が呼ばれないことを、各 1 件で確かめる（既存のテストモジュールへの追記でも新規でもよい。既存テストの途中に差し込まない）。`orphan_sweep_io` は App が生きていてダイアログだけ破棄されたとき、今までどおり探す場所が保存されることも確かめる。
- **既存テストの追随**（期待値は変えない。偽物の窓の作りだけ直す）:
  - `tests_ui/test_child_save_dialog.py:262` の `_FakeSaveDialog.protocol(self, name, command)` → `command` を省略できるようにし、省略時は登録済みの値を返す（無ければ `None`）。
  - `tests_ui/test_config_io_characterization.py:115` の `protocol(self, name, command)` も同じ。
  - 上の 2 つの偽物で `protocols["WM_DELETE_WINDOW"]` を直接呼ぶテスト（`test_child_save_dialog.py:482,1433,1646`・`test_config_io_characterization.py:127,534`）は、包んだハンドラを呼ぶ形になる。その偽物が台帳のいちばん内側なら結果は変わらない見込み。結果が変わるなら止めて報告する（期待値を推測で直さない）。
  - 実 Tk で `protocol("WM_DELETE_WINDOW")` を取り出して呼ぶテスト（`test_keymap_set_history_flow.py:313,335`・`test_nested_modal_grab.py:172`・`test_welcome_window.py:118`・`test_choice_dialog.py:122`・`test_help_window.py:656`・`test_help_follow.py:232`・`test_quarantine_manage_flow.py:325`・`test_orphan_sweep_flow.py:546`・`test_keymap_switch_batch_dialog.py:177`）は、包んだハンドラを呼ぶ形になる。呼ぶ窓がいちばん内側なら結果は変わらない見込み。変わるものがあれば止めて報告する。

## 設計メモ / 制約

- 取り出しを引数なしの `protocol` でできることは実測済み（暫定 65 §1）。今の 13 か所の自前の登録は、どれも `grab_modal` より前にある。
- `front_modal()` は「いちばん内側」の判定に使わない（`help_follow=False` の窓を飛ばすため）。
- ヘルプ（`help/help_window.py:44`）・ライセンス（`help/license_window.py:20`）・キーボードの窓（`keyboard_window.py:157`）・App（`app.py:391`）の閉じる操作の登録は変えない。
- `_close_allowed` の結果は「台帳の窓自身か」で決まる。台帳の外の窓を `grab_modal` の包みの対象にしない。
- 例外は握りつぶさずに、`TclError` の吸収にとどめる（終了中・破棄中の名前解決の失敗）。
- `modal.py` は 300 行の目安を既に超えているので、追加は最小限にする（新しいファイルに分けるかは実装者に任せる。分ける場合は `presentation/modal/` のような親ごとのフォルダにせず、`modal.py` から呼ぶ補助として置き、互換の再輸出を作らない）。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md` の §3.1・§3.3・§3.5・§4（§1 の現状監査も）
2. `keyseq/presentation/modal.py`（全体・編集対象）
3. `keyseq/presentation/screen_grid/grid_editor_panel.py:1-40`
4. `keyseq/presentation/dialogs/action_dialog.py:665-671` / `dialogs/keymap_edit_dialog.py:120-143` / `app.py:834-840` / `controllers/config_io/orphan_sweep_io.py:20-40`
5. `tests_ui/test_nested_modal_grab.py`（手本・実 Tk の入れ子と `protocol` の取り出し・`:150-190`）
6. `tests_ui/test_minimize_grab_custody.py`（`_custody_window` の扱いの手本・必要な範囲だけ）
7. `tests_ui/test_child_save_dialog.py:250-275` / `tests_ui/test_config_io_characterization.py:100-130`（偽物の窓）

## 含まない

- App の終了の流れ・App の ✕ とメニューの「終了」の扱い・メニューの待ち行列・フックの一時停止（task_03）
- 選ばずに消えたダイアログの結果を「中止」にすること・窓ごとの「終了の流れが閉じる」印（task_02）
- 包む前の元のコマンドを使って閉じていく処理（task_03。本タスクでは覚えて引けるようにするだけ）
- 正本 `features.md` / `codebase_map.md` の改訂（task_05）
- 実機目視（task_04）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui`（Windows は `..\..\..\.venv\Scripts\python.exe`）がエラーなし。
- `tests_ui/test_modal_close_guard.py` と、上で列挙した既存テストのモジュールがすべて pass（Mac ではモジュールを指定して流す）。
- `python -m unittest discover -s tests` が pass。
- `python -m tests.smoke_app` が pass。
- 差分に、`help_window.py`・`license_window.py`・`keyboard_window.py`・`app.py:391`・`views/` の変更が無い。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う。
