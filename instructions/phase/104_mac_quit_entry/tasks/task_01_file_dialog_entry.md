# task_01_file_dialog_entry

## 目的

OS のファイル選択（開く・保存・フォルダの選択）を presentation の 1 つの入口に通し、開いている間の数を modal に持つ（暫定 75 §3.4・§4・ユーザー確定 Q4 = 案 B）。
この数は task_02 で `::tk::mac::Quit` の受け付けとメニューの待ち行列の判定に使う。本タスクは**入口と数と呼び出し元の書き換えまで**。
**presentation 限定・domain / application / infrastructure は不変・JSON スキーマ不変。ファイル選択の引数・戻り値・挙動は変えない（両 OS）。**

## 対象範囲（presentation 限定・既存テストの差し替え先の移動を含む）

### `keyseq/presentation/modal/state.py`・`modal.py`・`__init__.py`

- `state.py`: `_file_dialogs: int = 0` を `_message_boxes` の隣に足す。
- `modal.py`: `file_dialog_open() -> bool`・`enter_file_dialog() -> None`・`leave_file_dialog() -> None` を `message_box_open` 等の隣に足す。
  `leave` は 0 未満にしない（`max(0, …)`）。**`is_modal_active()` には含めない**。モーダルの有無の通知（`_notify_modal_presence_changed`）も呼ばない。
- `__init__.py`: 3 つを公開 API に足す。

### `keyseq/presentation/file_dialog.py`（新規・`message_box.py` の隣）

- `askopenfilename(**options)`・`asksaveasfilename(**options)`・`askdirectory(**options)` の 3 つ（いま使っているものだけ）。
- 共通の内部関数で `modal.enter_file_dialog()` → `getattr(tkinter.filedialog, name)(**options)` → `finally: modal.leave_file_dialog()`。戻り値はそのまま返す。
  - **`tkinter.filedialog` の関数は呼ぶ時点で引く**（`from tkinter import filedialog as _filedialog` の後に `getattr(_filedialog, name)`）。
    既存のテストの多くが `patch.object(tkinter.filedialog, …)` で差し替えており、呼ぶ時点で引けばそのまま通る。
- `parent` の補い・前面化・例外の変換など、数える以外の振る舞いは持たない。

### 呼び出し元 9 ファイル・16 か所（2026-12-13 の `grep -rn filedialog keyseq`）

`from tkinter import filedialog` を外して `from keyseq.presentation import file_dialog` を足し、`filedialog.ask…(…)` を `file_dialog.ask…(…)` に置き換える（引数は変えない）。
同じ行で他の名前を import している場合（`from tkinter import filedialog, ttk` 等）は `filedialog` だけ外す。

| ファイル | 行（呼び出し） |
|---|---|
| `keyseq/presentation/dialogs/orphan_sweep_dialog.py` | 55 |
| `keyseq/presentation/dialogs/action_control_fields.py` | 214 |
| `keyseq/presentation/controllers/layout_controller.py` | 349 |
| `keyseq/presentation/controllers/config_io/io_dialogs.py` | 35 |
| `keyseq/presentation/controllers/config_io/trigger_set_file_io.py` | 68・234 |
| `keyseq/presentation/controllers/config_io/keymap_set_io.py` | 117・297・351・389・445 |
| `keyseq/presentation/controllers/config_io/sequence_file_io.py` | 46・116 |
| `keyseq/presentation/controllers/config_io/keymap_file_io.py` | 77・252 |
| `keyseq/presentation/controllers/config_io/child_save_dialog.py` | 339 |

### 既存テスト: 呼び出し元のモジュール経由で差し替えている 10 ファイル（21 か所）

呼び出し元から `filedialog` の属性が無くなるため、差し替え先を `file_dialog` へ移す（**検査の中身・期待値は変えない**）。例:
`patch.object(keymap_set_io.filedialog, "askopenfilename", …)` → `patch.object(keymap_set_io.file_dialog, "askopenfilename", …)` /
`patch("keyseq.presentation.controllers.config_io.keymap_file_io.filedialog.askopenfilename", …)` → `…keymap_file_io.file_dialog.askopenfilename`。

- `tests/test_layout_controller_registration.py`・`tests/test_per_keymap_bulk_save.py`・`tests/test_per_keymap_triggers_load.py`
- `tests_ui/test_app_ui_flows.py`・`tests_ui/test_environment_settings_apply.py`・`tests_ui/test_environment_settings_write.py`・
  `tests_ui/test_keymap_set_history_record.py`・`tests_ui/test_orphan_sweep_flow.py`・`tests_ui/test_task06_keymap_management_ui.py`・
  `tests_ui/test_reference_cleanup_flow.py`（64・69。`keymap_set_io_module` の別名で import しているため下の `grep` に当たらない・実測で追加）

見つけ方: `grep -rnE "keyseq\.presentation[a-z_.]*\.filedialog|(keymap_set_io|keymap_file_io|layout_controller|orphan_sweep_dialog|action_control_fields|io_dialogs|trigger_set_file_io|sequence_file_io|child_save_dialog)\.filedialog" tests tests_ui`（19 件）。
`patch.object(tkinter.filedialog, …)` / `from tkinter import filedialog` の `patch.object(filedialog, …)` で差し替えている残り 10 ファイルは**変えない**（入口が呼ぶ時点で引くので通る）。

### 新規テスト

- `tests/test_file_dialog_entry.py`（tkinter の窓は作らない・`tkinter.filedialog` の 3 関数を偽装）:
  - 3 関数それぞれ、呼んでいる間 `modal.file_dialog_open()` が真で `state._file_dialogs == 1`、戻った後 0。引数がそのまま渡り、戻り値がそのまま返る。
  - 偽装が例外を出しても 0 に戻り、例外はそのまま外へ出る。
  - 入れ子: 外側の偽装の中で内側を呼び、内側が例外で抜けても 2 → 1 に戻り、外側が戻ると 0。
  - 数がある間も `modal.is_modal_active()` が変わらない。
  - 各テストの前後で `state._file_dialogs` を 0 に戻す。
- `tests/test_file_dialog_imports.py`（`tests/test_message_box_imports.py` と同じ AST の形）: `keyseq/` の全 `.py` から `keyseq/presentation/file_dialog.py` だけをパスで除き、次を見つけたら失敗:
  - `from tkinter import filedialog`（別名を含む）・`import tkinter.filedialog`（別名を含む）・`from tkinter.filedialog import …`
  - 属性 `filedialog` の参照（`tkinter.filedialog.…` 等の `ast.Attribute(attr="filedialog")`）
  - 文字列の定数 `tk_getOpenFile`・`tk_getSaveFile`・`tk_chooseDirectory`（`::` 付きを含む）

### 設計メモ / 制約

- 数をモーダルに含めない理由: メニューの待ち行列・最小化・メニューの項目の状態を今のまま保つため（暫定 75 §3.4）。待ち行列の判定に数を足すのは task_02。
- `message_box.py` を手本にしてよいが、`_default_parent` や前面化は真似しない（数えるだけ）。

## 読むファイル

- `instructions/history/75_mac_quit_entry.md` §3.4・§4（設計の正）
- `keyseq/presentation/message_box.py`（入口の形の手本・全体 40 行ほど）
- `keyseq/presentation/modal/modal.py:183-205`（`is_modal_active`・メッセージボックスの数の関数）・`keyseq/presentation/modal/state.py`・`keyseq/presentation/modal/__init__.py`
- 呼び出し元 9 ファイル（上の表の行の前後と import の行）
- `tests/test_message_box_imports.py`（禁止テストの手本）
- 差し替えを移す 10 テストファイル（`grep` で当たる行の前後のみ）

## 含まない

- `::tk::mac::Quit` の登録・入口での判定（task_02）
- メニューの待ち行列（`menu_command_queue.py`）の取り出しの判定に数を足すこと（task_02）
- 入れ子の間の `::tk::mac::Quit` を捨てるテスト（task_02。本タスクは数の増減まで）
- Mac の実機目視（task_03）
- 正本 `features.md`・`codebase_map.md` の更新（task_04）
- `simpledialog` など、ファイル選択以外のダイアログ

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` が clean
- 新規 `tests/test_file_dialog_entry.py`・`tests/test_file_dialog_imports.py` が pass
- 差し替えを移した 10 ファイルと、変えない 10 ファイル（`grep -rl filedialog tests tests_ui` の残り）が pass（Mac は tests_ui をモジュール指定で流す・基準線 `instructions/phase/75_mac_support/mac_test_baseline.md`）
- `tests/` 全体が pass（基準線との比較は `instructions/common/rules_detail/pitfalls/test_baseline.md`）
- `grep -rn "filedialog" keyseq --include=*.py` の当たりが `keyseq/presentation/file_dialog.py` だけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて行う（本タスクでは行わない）。
