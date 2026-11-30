# task_02_attach_menubar_to_windows

## 目的

macOS（Aqua）で、ダイアログ・付属の窓が前にあるときもメニューバーを App のメニューにする（暫定 66 §3.1・§3.2）。
App の Menu（`app.menubar`）を各窓の `menu` に付ける仕組み（登録・付ける・作り直しの付け直し）を新モジュールに置き、
`build_menu_bar` と各窓から呼ぶ。**presentation 限定・domain / application 不変・スキーマ不変・Windows の挙動は不変**。
項目の状態（無効化）は task_03。

## 対象範囲（presentation 限定・新規 1 + 既存 6・テスト 3）

### `keyseq/presentation/window_menubar.py`（新規・`tk_platform.py` と同列）

- モジュールの状態: 登録中の Menu（無ければ `None`）と、付けた窓の一覧。
- `register(menu: tk.Menu) -> None`: 登録を `menu` に替える。前の登録があり、それが `menu` と違うときは、
  覚えている窓への**付け直しを `menu.after(0, ...)` で予約**する（暫定 66 §3.2「作り直し」。即時に付け直さない）。
  付け直しの実行時は、まだ存在する窓（`winfo_exists`）にだけ、そのときの登録の Menu を付ける。存在しない窓は忘れる。
  `TclError` は吸収する（終了中・破棄済みの Menu）。同じ Menu の再登録では何もしない。
- `attach(window: tk.Toplevel) -> None`: 次の**すべて**を満たすときだけ `window.config(menu=<登録の Menu>)` をして窓を覚える:
  Aqua（`tk_platform.is_aqua(window)`）/ 登録がありその Menu が存在する（`winfo_exists`）/ `window.overrideredirect()` が偽。
  同じ窓は二重に覚えない。窓の `<Destroy>`（`event.widget is window` のときだけ）で忘れる（`bind(..., add="+")`）。
  `TclError` は吸収する。
- 関数は 30 行以内を目安。モジュール全体は小さく保つ（項目の状態の処理は置かない・task_03）。

### `keyseq/presentation/views/menu_bar.py`

- `build_menu_bar` の末尾（`app.menubar = menubar` の後）で `window_menubar.register(menubar)` を呼ぶ。それ以外は変えない。

### `keyseq/presentation/modal/modal.py`

- `grab_modal` の二重呼び出しの早期 return（`if previous is window or state._custody_window is window: return`）の**直後**に
  `window_menubar.attach(window)` を呼ぶ。import は `from keyseq.presentation import window_menubar`（`views` は import しない）。

### 付属の窓の生成時に付ける（各 `__init__` で `attach(self)` を 1 行）

- `keyseq/presentation/screen_grid/grid_editor_panel.py` `GridEditorPanel.__init__`（`self.transient(editor)` の後）
- `keyseq/presentation/help/help_window.py` `HelpWindow.__init__`（`self.title(...)` の後）
- `keyseq/presentation/help/license_window.py` `LicenseWindow.__init__`（`self.title(...)` の後）
- `keyseq/presentation/keyboard_window.py` `KeyboardWindow.__init__`（`super().__init__(parent)`・`self.title(...)` の後）
- グリッド編集の窓（`dialogs/grid_editor_window.py`）は変えない（`:55` で `overrideredirect` → `:88` の `grab_modal` で `attach` が除外する）。

### テスト

- `tests/test_window_menubar.py`（新規）: Tk を作らず偽の窓・偽の Menu と `patch` で `is_aqua` を差し替えて確かめる。
  - Aqua でない → 付けない / 登録なし → 付けない / 登録の Menu が存在しない → 付けない / `overrideredirect` が真 → 付けない
  - Aqua・登録あり → `config(menu=...)` が呼ばれ覚える・同じ窓の二度目で二重に覚えない
  - `<Destroy>` の通知（自分の窓）で忘れる・子の部品の `<Destroy>` では忘れない
  - 別の Menu の登録 → `after(0, ...)` が予約され、即時には付け直さない。予約を実行すると、**登録前から付けていた窓**に新しい Menu が付く。破棄済みの窓には付けず忘れる
  - 同じ Menu の再登録 → 予約しない
  - テストはモジュールの状態を各テストで初期化する（`patch.object` 等）。
- `tests/test_menu_bar_deferral.py`: `build_menu_bar` が作った menubar を `window_menubar.register` へ渡すことを 1 件追加（既存テストの途中に差し込まず末尾に足す）。
- `tests_ui/test_modal_grab.py`: `grab_modal` が `window_menubar.attach(window)` を 1 回呼び、二重呼び出しでは再度呼ばないことを 1 件追加（`patch` で `attach` を差し替え・末尾に足す）。

### 設計メモ / 制約

- 付け直しを `after(0)` にする理由: フォントのラジオは即時で、非モーダルの窓のメニューから押すとその処理の中で自分の `-menu` を替えることになり、Tk が押された項目の複製を壊すため（暫定 66 §3.2）。
- 付け直しは必須（task_01 の実測: 付け直さない窓は古い複製のまま・古い Menu は残る）。
- `overrideredirect` の窓にも Tk は例外なく付けてしまう（task_01 の実測）ので、除外は `attach` が自前で判定する。
- 互換レイヤー・将来用の抽象化（窓の種類ごとの分岐・設定値）を足さない。

## 読むファイル

- `instructions/history/66_mac_dialog_menubar.md` §3.1・§3.2
- `keyseq/presentation/views/menu_bar.py:7-95`（`build_menu_bar`）
- `keyseq/presentation/modal/modal.py:237-282`（`grab_modal` の早期 return の位置）
- `keyseq/presentation/tk_platform.py`（`is_aqua`）
- 編集対象の各窓の `__init__` の冒頭: `screen_grid/grid_editor_panel.py:18-36`・`help/help_window.py:13-30`・`help/license_window.py:10-20`・`keyboard_window.py:83-100`
- テストの手本: `tests/test_menu_bar_deferral.py:1-60`・`tests_ui/test_modal_grab.py:1-60`

## 含まない

- 制限の間の項目の状態（無効化・ガイド / FAQ の即時と実行時の判定・作り直した Menu への状態の適用）・`app.py` / `quit_flow_controller.py` の変更（task_03）
- 統合確認・Windows / macOS の目視（task_04）/ 正本 `features.md`・`codebase_map.md` の更新（task_05）
- messagebox・OS のファイル選択・ツールチップ等 `overrideredirect` の窓への対応（暫定 66 §3.1 対象外）

## 確認

- verifier（Mac・`../../../.venv/bin/python`）:
  - `-m compileall -q keyseq tests tests_ui` が clean
  - `-m unittest discover -s tests` 全 pass（新規 `test_window_menubar` を含む）
  - tests_ui はモジュール指定で: `test_modal_grab`・`test_modal_global_grab`・`test_nested_modal_grab`・`test_grid_editor_window`・`test_help_window`・`test_help_follow`・`test_keyboard_window_left_right` が pass（通しでは走らせない）
- `git diff` が対象範囲のファイルだけであること（無関係な整形なし）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて実施（M1・M2〔グリッド編集の条件〕・M3・M5 本体を含む）。
