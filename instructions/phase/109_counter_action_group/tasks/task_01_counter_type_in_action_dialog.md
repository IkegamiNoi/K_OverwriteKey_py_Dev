# task_01_counter_type_in_action_dialog

## 目的

アクションの編集ダイアログに種類「カウンター」を足し、その中で 増やす / リセット / 値を入力 / ファイルの行 を選べるようにする。
制御（`system`）の操作からカウンターの 2 つを外す。根拠 = 暫定 78 §3〜§6（`instructions/history/78_counter_action_group.md`）。

**presentation 限定（`keyseq/presentation/dialogs/` と locales）。保存する dict の形・domain / application・実行時の意味・一覧の行の文字列は変えない。ヘルプは task_02。**

## 対象範囲（presentation 限定・保存の形は不変）

### `keyseq/presentation/dialogs/action_counter_fields.py`（新規）

- カウンターの枠（`ttk.LabelFrame`・題 = 新キー `action_dialog.counter.title`）を組み立てる ActionDialog 専用の補助クラス（例: `ActionCounterFields`）。手本 = `action_key_hold_fields.py` / `action_mouse_scroll_fields.py`。再輸出しない。
- 中身: 操作のドロップダウン（読み取り専用・並び = 増やす / リセット / 値を入力 / ファイルの行・既定 = 増やす）・**共有のカウンター名の欄**（既知の名前を候補に出す編集可能なドロップダウン・候補は今と同じ）・
  増やす量・開始値（増やすのとき）・ファイル・参照ボタン・文字コード・範囲外（ファイルの行のとき）。欄の中身・既定・入力チェック・エラーの文言は今の `action_control_fields.py` の counter_inc / counter_reset / file_line / counter_text と同じ。
- **開始値の入れ直し**: 共有のカウンター名の欄が変わるたびに、その名前の今の開始値を開始値の欄へ入れる（今の `_sync_counter_start`・`action_control_fields.py:248-249` の移設）。名前を変えなければ、操作を往復しても書き換えた開始値は残る。
- そのほかの欄（増やす量・ファイル・文字コード・範囲外）は操作ごとに値を持ち、操作や種類を往復しても消さない。
- `load(action)`: `system` + `counter_inc` / `counter_reset` → 増やす / リセット・`counter_text` → 値を入力・`file_line` → ファイルの行。欄の値の復元は今と同じ。
- `build_result(label)`: 選んだ操作に応じて、**今と同じ dict** を返す（`{"type": "system", "op": "counter_inc", "counter", "amount", "label"}` 等・file_line / counter_text も今の `_build_file_result` / counter_text の組立と同じキー・同じ検証）。
  開始値の結果（今の `counter_start_result`）は「操作 増やすで OK したとき」だけ返す。
- 操作の切替で隠れた欄にフォーカスがあれば、**操作のドロップダウン**へ移す。
- フォーカスの判定（`action_dialog.py:594` の `_focus_is_hidden_for_type`）は枠の直下の子しか見ないので、入れ子の枠を作るなら判定に渡す欄の一覧を補助クラスが出す。

### `keyseq/presentation/dialogs/action_control_fields.py`

- `_system_labels()` から `counter_inc` / `counter_reset` を外す（並び = ループ / 待機 / 停止 / 呼び出し / 戻す / 先頭へ）。
- file_line・counter_text の枠と欄、制御のカウンター名・増やす量・開始値の欄を `action_counter_fields.py` へ移す（このファイルからは消す）。
- **制御の操作の既定**: 今 `OP_COUNTER_INC` に頼る 3 か所（`:97` の初期値・`:220` の `sync_system` のフォールバック・`:270` の `load()` の未知の op）を「その文脈の候補の先頭」に置き換える（`add` / `mode=None` = ループ・`edit` = 待機）。
- 制御を選んだとき、制御の操作の欄に**制御の候補にある操作が入っていればそのまま残す**。入っていない（新規・カウンターの行を開いた・未知の op）ときだけ候補の先頭にする。
- `build_result` / `load` から file_line・counter_text の分岐を外す（カウンターの補助へ）。docstring と冒頭の説明を合わせる。

### `keyseq/presentation/dialogs/action_dialog.py`

- 種類の候補: hotkey / text / mouse_click / mouse_scroll / key_hold、`mode` が `None` でなければ末尾に 制御 / **カウンター**。`file_line` / `counter_text` は候補から外す。
- 種類「カウンター」は**画面の上だけの識別子**（例: `"counter_group"` のように保存値と衝突しにくい名前）で持ち、**保存値の照合に使わない**。
  保存値が `counter` などの行は今までどおり未知の種類として扱い、その文字のまま出して OK で元の dict のまま保存し直す（`:195-198`・`:248-258` の今の扱いを保つ）。
- 既存の行の復元: `system` + `counter_inc` / `counter_reset`・`counter_text`・`file_line` → 種類 カウンター（`mode=None` で候補に無くても「カウンター」を出す）。そのほかの `system` → 制御。`edit_loop` は今のまま。
- OK（`:240-246`）: 種類 カウンターならカウンターの補助の `build_result` を使い、開始値の結果を今と同じく `parent._dialog_counter_start` に渡す。
- 枠の出し分け（`_sync_capture_ui`・`:536-541`）と `_focus_is_hidden_for_type`（`:594-610`）: system / カウンターの 2 つの枠にする。種類を切り替えて隠れた枠の欄にフォーカスがあれば種類のドロップダウンへ移す（今の動き）。
- 開いたときの入力先: 種類 カウンターは種類のドロップダウン（今の system / file_line / counter_text と同じ）。

### `keyseq/shared/i18n/locales/{ja,en,de}.json`

- 足すキー（名前は実装者が既存の命名に合わせて決めてよい）:

  | 対象 | ja | en | de |
  |---|---|---|---|
  | 種類 カウンター | カウンター | Counter | Zähler |
  | 操作 増やす | 増やす | Increase | Erhöhen |
  | 操作 リセット | リセット | Reset | Zurücksetzen |
  | 操作 値を入力 | 値を入力 | Type value | Wert eingeben |
  | 操作 ファイルの行 | ファイルの行 | File line | Dateizeile |
  | 枠の題 | カウンター設定 | Counter settings | Zähler-Einstellungen |

- 参照が無くなったキー（`action.type.file_line` / `.counter_text`・`action_dialog.system.op.counter_inc` / `.counter_reset`・`action_dialog.file_line.title` 等）は消す。
  **`action.type.*` は `f"action.type.{code}"` で動的に参照される**ので、`grep` の固定文字列だけで判断せず、`keyseq/` と `tests/` `tests_ui/` の動的参照も確かめる。3 言語のキーの集合は揃える。

### テスト（追加・修正まで。実行は verifier）

期待値が変わる既存のテスト:

- `tests_ui/test_action_dialog_control.py`: `:62-64`（種類 `file_line` / `counter_text` を内部名で選ぶ）・`:221-231`（制御の操作の表示名でカウンターを選ぶ）・`:538`（制御の操作の並び）・`:638-760`（`system_counter_var` / `file_counter_combo` / `counter_text_combo` を直接使うカウンターのテスト群。共有の欄に合わせる）・ほか `type_var.set("system")` でカウンターの行を作る箇所
- `tests_ui/test_action_dialog_labels.py:78-104`（種類の候補 8 つ・`file_line` / `counter_text` の行を開いたときの表示名・`build_result(code, "")` の呼び方）
- `tests_ui/test_internal_value_codes.py:13` / `:28-44` / `:60`（`_system_labels` の対象。カウンターの操作の表示名を作る関数を足したら「呼んだ時点で翻訳する」の検査に加える）
- `tests_ui/test_fixed_hint.py:212-235`（コンボボックスの幅。カウンターの操作のドロップダウンを対象に足す）
- `tests_ui/test_dialog_initial_focus.py:104`（`file_line` の行を開いたときの入力先。期待値 `type_combo` は変わらない見込み）

足すテスト（`test_action_dialog_control.py` に寄せる）:

1. 種類の候補の並び（`add` / `edit` / `mode=None`）と、制御の操作の候補にカウンターが無いこと
2. 4 つの操作それぞれで OK したときの dict が今と同じ形
3. 既存の 4 種の行を開いたときに種類 カウンターと操作が選ばれ、欄の値が復元される
4. 保存値 `counter` の行（未知の種類）が今までどおり元の dict のまま保存し直される
5. カウンター名が操作の切替で引き継がれる / 名前を変えずに往復すると書き換えた開始値が残る / 名前を変えるとその名前の開始値に入れ直される
6. 既存の「呼び出し」の行を開いて種類をカウンターへ切り替え、制御へ戻すと「呼び出し」のままで、OK で元の op のまま保存される
7. 新規で制御を選んだときの既定（`add` = ループ・`edit` = 待機）と、未知の op の行を開いたときに候補の先頭になる
8. 操作の切替で隠れた欄にフォーカスがあれば操作のドロップダウンへ、種類の切替なら種類のドロップダウンへ移る

### 設計メモ / 制約

- 新しい tests_ui は `tk.Tk()` をクラスで共有する形の既存のファイルに足す（`pitfalls/testing.md`）。Mac で窓を壊すテストは後始末で共有の root の `update()` を 1 回呼ぶ。
- 文言は `pitfalls/ui_text.md` に従う。
- `action_control_fields.py` は今 447 行。カウンターの欄を移した後に増えないようにする。

## 読むファイル

1. `instructions/history/78_counter_action_group.md` §2〜§7（全体の正）
2. `keyseq/presentation/dialogs/action_dialog.py`（編集対象・全体）
3. `keyseq/presentation/dialogs/action_control_fields.py`（編集対象・全体）
4. `keyseq/presentation/dialogs/action_mouse_scroll_fields.py`（補助クラスの手本・全体 198 行）
5. `keyseq/shared/i18n/locales/ja.json:19-130`（`action.type.*`・`action_dialog.*`。en / de は同じキーの行）
6. `tests_ui/test_action_dialog_control.py`・`tests_ui/test_action_dialog_labels.py:1-110`・`tests_ui/test_internal_value_codes.py`・`tests_ui/test_fixed_hint.py:200-240`
7. `instructions/common/rules_detail/pitfalls/testing.md`・`pitfalls/ui_text.md`

## 含まない

- ヘルプ `help_{ja,en,de}.json` の改訂（task_02）
- 正本 `features.md` / `ui_terms.md` / `codebase_map.md` の改訂（task_03）
- 保存の形・移行・未知の op の元の値を守る扱い・idea_37 の条件分岐（暫定 78 §10）
- 一覧・簡易表示の行の文字列、controller（`action_edit.py`）の変更（開始値の確定の流れは今のまま）

## 確認

verifier が worktree で実行する（python は `../../../.venv/bin/python`・tests_ui は 1 本ずつ・`taskkill` 禁止）:

1. `python -m compileall -q keyseq` が clean
2. `python -m unittest tests_ui.test_action_dialog_control tests_ui.test_action_dialog_labels tests_ui.test_internal_value_codes tests_ui.test_fixed_hint tests_ui.test_dialog_initial_focus` が pass
3. `python -m unittest discover -s tests` が pass（退行なし）
4. locales 3 言語のキーの集合が一致する（既存の locales のテストがあればそれで）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- Mac の実機目視（ja / en / de でダイアログの高さ・欄の幅・操作の切替）はユーザーが本タスクの後に行う。Windows の目視と全体テストは task_03 の残件に書く。
