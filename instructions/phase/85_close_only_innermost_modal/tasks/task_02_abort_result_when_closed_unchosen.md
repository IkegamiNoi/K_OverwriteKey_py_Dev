# task_02_abort_result_when_closed_unchosen

## 目的

結果を呼び出し元へ返すダイアログが、**利用者が選ばずに消えたとき**（終了の流れが閉じた・親ごと破棄された）に「中止」を返し、呼び出し元が書き込みや選び直しの画面の開き直しへ進まないようにする（暫定 65 §3.4）。
**presentation 限定・domain / application 不変・JSON スキーマ不変**。利用者が押した ✕・Escape・ボタンの結果は変えない。終了の流れそのもの（印を付けて閉じていく処理）は task_03。

## 洗い出しの結果（2026-11-28・調査エージェント + メインの直読みで確認）

| ダイアログ | 呼び出し元 | 利用者の ✕ / Escape | 選ばずに消えた（今） | 判定 |
|---|---|---|---|---|
| 構成セットの保存場所（`ask_choice`・`cancel="default"`） | `config_io/keymap_set_io.py:777-792` → `save_keymap_set_to`（`:135`） | `""` = 既定の場所に保存して続ける | 同じ（初期値が `cancel`・`choice_dialog.py:28`）→ 保存へ進む | **要対処** |
| 子ファイルの依存の確認（`confirm_trigger_set_dependency`） | `keymap_set_io.py:255-264` | `""` = 子ファイルの保存の選択を開き直す | 同じ（初期値 `""`・`child_save_dialog.py:202`）→ 開き直す | **要対処** |
| 保存先の衝突（`ask_choice`・`cancel="cancel"`） | `config_io/io_dialogs.py:17-42` | 中止 | 中止 | 不要 |
| 言語の再起動（`ask_choice`・`cancel="later"`） | `app.py:619-631` | 再起動しない | 同じ | 不要 |
| 入力の権限の案内（`ask_choice`・`cancel="close"`） | `controllers/hook_controller.py:426-442` | 設定を開かない | 同じ | 不要 |
| 再計算先の上書き（`ask_choice`・`cancel="abort"`） | `config_io/child_save_dialog.py:284-298` | 中止 | 中止 | 不要 |
| 子ファイルの保存の選択（`ask_child_save_actions`） | `keymap_set_io.py:227-230`・`trigger_set_file_io.py:185` | `None` = 中止 | `None` = 中止 | 不要 |
| リンクのラベル（`io_dialogs.py:44-89`） | `sequence_file_io.py:51` | 中止（例外） | 中止 | 不要 |
| プリセットの上書き（`hotkey_presets_io.confirm_overwrite`） | `dialogs/preset_manager.py:398` | `"cancel"` | `"cancel"` | 不要 |
| `dialogs/` の結果を返すダイアログ（`trigger_dialog`・`preset_dialog`・`keymap_edit_dialog`・`grid_editor_window`・`layout_delete_dialog`・`keymap_switch_batch_dialog`・`keymap_set_history_dialog`・`reference_cleanup_dialog`・`orphan_sweep_dialog`・`quarantine_manage_dialog`） | 各呼び出し元 | 結果なし | 結果の初期値は `None` / `False`。OK のときだけ入る | 不要 |
| 未使用ファイルの整理の「探す場所」（`orphan_sweep_dialog.scan_dirs`） | `orphan_sweep_io.py:29-34` | 保存する（利用者の編集） | 保存する（App が生きているとき） | 不要（§3.4「該当しないもの」） |
| 初回の Welcome（`welcome_window.py:25`・✕ = 選択を採って進む） | `app.py:396-413` | 選択を採る（仕様） | — | 対象外（初回起動の間は App が未表示でメニューも未構築〔`app.py:161` が `build_menu_bar`〔`:513`〕より前〕のため、終了の流れの入口が無い） |

## 対象範囲（presentation 限定）

### `keyseq/presentation/modal.py`

- 窓ごとの「選ばずに閉じる」印の口を足す（名前は任意）:
  - `mark_closed_unchosen(window) -> None`: 印を付ける（task_03 の終了の流れが、元の閉じ方を呼ぶ直前に呼ぶ）。
  - `closed_unchosen(window) -> bool`: 印が付いているか。
  - 印は窓の破棄で消す（`grab_modal` の `restore_grab` で、task_01 の `_original_close_commands` と同じ所で消す。台帳の外の窓に付けた印も残らないようにする）。

### `keyseq/presentation/controllers/config_io/choice_dialog.py`

- `ask_choice` にキーワード引数 `abort: str | None = None` を足す。
  - `abort` が `None` なら今と完全に同じ（結果の初期値 = `cancel`）。
  - `abort` を渡したときは、結果の初期値を `abort` にする。ボタンは押した id、利用者の ✕ と Escape は `cancel`（今と同じ）を入れてから破棄する。ただし `modal.closed_unchosen(dialog)` が真なら、✕ のハンドラは結果を入れずに破棄する（= `abort` のまま返る）。
  - ✕ と Escape は同じハンドラを使う（正本 §4.6「Escape は × と同じ結果」）。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `choose_split_base_dir_for_keymap_set`（`:777-792`）: `ask_choice(..., abort=<choices に無い id>)` を渡し、中止なら `None` を返す（戻り値の型を `str | None` に）。`nearby` / `default` の戻り値は今と同じ。
- `save_keymap_set_to`（`:135`）: `split_base_dir` が `None` なら、書き込まずに `False` を返す。`modal.window_alive(self._app)` が真のときだけ、今の保存の中止と同じ一時メッセージ（`config_io.keymap_set.save_cancelled`）を出す。
- `_collect_child_save_plan`（`:255-264`）: 依存の確認が「中止」を返したら、子ファイルの保存の選択を開き直さずに `None, "", False` を返す（呼び出し元 `:140-142` が保存の中止として扱う）。

### `keyseq/presentation/controllers/config_io/child_save_dialog.py`

- `confirm_trigger_set_dependency`（`:189-216`）と `_create_dependency_dialog`（`:218-258`）:
  - モジュールの定数で「中止」を表す値を足し（例 `DEPENDENCY_ABORTED`。今の戻り値 `""` / `ACTION_SAVE` / `ACTION_SKIP` / `ACTION_SAVE_AS` と重ならない値）、結果の初期値をそれにする。
  - 利用者の取り消し（「キャンセル」ボタン・✕・Escape・別名保存のパスの選択を取り消した場合）は、今と同じ `""` を結果に入れてから破棄する。✕ と Escape と「キャンセル」は同じハンドラを使う。
  - `modal.closed_unchosen(dialog)` が真なら、✕ のハンドラは結果を入れずに破棄する（= 中止のまま返る）。
  - 「保存」「スキップ」「別名保存」は今と同じ。

### テスト

- `tests_ui/test_choice_dialog.py` に追記（ファイル末尾へ。実 Tk）:
  - `abort` なし: 今の挙動（✕・Escape = `cancel`）が変わらない。
  - `abort` あり: ボタン = その id / ✕・Escape = `cancel` / 印を付けてから ✕ のハンドラを呼ぶ = `abort` / どのハンドラも通らずに破棄（`dialog.destroy()` を直接・親の破棄）= `abort`。
- `tests_ui/test_child_save_dialog.py` に追記（ファイル末尾へ）:
  - 依存の確認: キャンセル・✕・Escape・別名保存の取り消し = `""` / 印を付けて ✕ = 中止 / どのハンドラも通らずに破棄 = 中止。
  - `_collect_child_save_plan`: 依存の確認が中止を返すと、子ファイルの保存の選択を開き直さずに `None` を返す（`ask_child_save_actions` の呼び出しが 1 回だけ）。`""` のときは今どおり開き直す。
- `tests_ui/test_config_io_characterization.py` か新規 `tests_ui/test_keymap_set_save_abort.py`:
  - `choose_split_base_dir_for_keymap_set`: `nearby` → ディレクトリ / `default` → `""` / 中止 → `None`。
  - `save_keymap_set_to`: 保存場所の選択が中止を返すと `save_runtime_data` が呼ばれず `False`。App が生きていれば中止の一時メッセージ、`window_alive` が偽ならメッセージを出さない。
- `tests_ui/test_modal_close_guard.py` に追記: `mark_closed_unchosen` / `closed_unchosen` と、破棄で印が消えること。
- 既存テストの期待値は変えない（`abort` を渡さない `ask_choice` と、利用者の取り消しの結果は今と同じため）。変わるものがあれば止めて報告する。

## 設計メモ / 制約

- 「選ばずに消えた」を判定するのは、**結果の初期値**（親ごとの破棄でハンドラが通らない場合）と**窓ごとの印**（終了の流れが元の閉じ方を呼ぶ場合）の 2 つだけ。全体の印（終了の流れの間か）では判定しない（暫定 65 §3.2 の 1・3 回目のレビューの中 4）。
- 保存場所の選択は `ask_choice` を使う 5 か所のうち、`abort` を渡すのはここだけ。ほかの 4 か所は渡さない（表のとおり不要）。
- 依存の確認の「中止」は、`application` の `save_plan` の `ACTION_*` に足さない（presentation の中の戻り値）。
- 画面の文言を足さない（中止の一時メッセージは既存の `config_io.keymap_set.save_cancelled`）。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md` の §3.4（と §3.2 の 2 の印の使われ方）
2. `keyseq/presentation/controllers/config_io/choice_dialog.py`（全体・編集対象）
3. `keyseq/presentation/controllers/config_io/child_save_dialog.py:185-260`
4. `keyseq/presentation/controllers/config_io/keymap_set_io.py:128-145`・`:225-275`・`:777-792`
5. `keyseq/presentation/modal.py`（task_01 で足した `_original_close_commands` と `restore_grab` の周り）
6. `tests_ui/test_choice_dialog.py`（手本・全体）
7. `tests_ui/test_child_save_dialog.py:250-275`（偽物の窓）と、依存の確認を扱う既存テスト（`confirm_trigger_set_dependency` で grep）

## 含まない

- 終了の流れ・`mark_closed_unchosen` を呼ぶ側（task_03）
- 上の表で「不要」「対象外」としたダイアログの変更
- 正本の改訂（task_05）・実機目視（task_04）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- `tests_ui.test_choice_dialog`・`tests_ui.test_child_save_dialog`・`tests_ui.test_config_io_characterization`・`tests_ui.test_modal_close_guard`（と新規を作ったらそのモジュール）・`tests_ui.test_keymap_set_history_flow`・`tests_ui.test_app_ui_flows` が pass（Mac はモジュール指定）。
- `python -m unittest discover -s tests` が pass。`python -m tests.smoke_app` が pass。
- 差分が上の対象範囲のファイルとテストだけ。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_04 でまとめて行う（保存場所の選択を開いたまま終了 → 「保存しない」でファイルが変わらない = 暫定 65 §6 の 6）。
