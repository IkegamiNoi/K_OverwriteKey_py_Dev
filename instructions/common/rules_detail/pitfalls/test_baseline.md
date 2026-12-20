# テストの基準線（既知の失敗・不安定・ノイズ）

> **読むとき**: 全体テストの結果を退行かどうか判定するとき。自動読込の対象外。
> 追記は該当節へ 1 件 1〜2 行。解消したものは消す。

## 実行コマンド

```bash
# worktree ルートで実行。python は必ずリポジトリルートの .venv を使う
../../../.venv/Scripts/python.exe -m compileall -q keyseq main.py tests tests_ui
../../../.venv/Scripts/python.exe -m unittest discover -s tests
../../../.venv/Scripts/python.exe -m unittest discover -s tests_ui
../../../.venv/Scripts/python.exe -m tests.smoke_app
```
Mac では `../../../.venv/bin/python` に読み替え、**tests_ui は通しで走らせない**（`mac_test_baseline.md` の手順でモジュールごと）。

## 最新の実測（各 OS 1 件だけ。更新時は上書きし、履歴を積まない）

- **Windows（phase 118 task_03a の後・2026-12-21）**: compile clean / tests 2765・skip 21・failures は既知の 39 件のみ / tests_ui 1775・skip 1・failures は既知の 2 件（`test_save_nearby_relocation_rows`・パス区切り）のみ / smoke OK。
- **Mac（phase 92 完了時・2026-12-06）**: compile clean / tests 2446・skip 35 / tests_ui 96 モジュール 1480 件・失敗 0（task_04 の統合時・除外 4 本を除く）/ smoke pass。
  （その後 phase 105 完了時・2026-12-13 に tests 2621・skip 35・失敗 0 / smoke pass。tests_ui は関係するモジュールだけ）
- **件数が減ったら退行を疑う**。過去の件数は `decisions_archive/<phase>.md`。

## 既知の失敗

- **Windows の tests 全体の既知の失敗 39 件**（2026-12-10 実測・phase 95 の前の HEAD でも同じ）: パス予約・保存先の重なり系 9 モジュール（`test_save_destination_overlap` 10 / `test_child_path_reservation` 9 / `test_cross_kind_child_path_reservation` 4 / `test_final_review_application_fixes` 4 / `test_save_nearby_relocation` 4 / `test_vacated_paths` 4 / `test_disk_reference_check` 2 / `test_disk_reference_chain` 1 / `test_integration_review_fixes` 1）。パス区切り `\` と `/` の期待値。回帰判定はこの件数と比べる。
- **Mac の tests_ui の既知の失敗**（phase 91 前 f38114f7 でも同じ・mac_test_baseline に未記載）: `test_preset_manager_range_drag` 1・`test_action_dialog_control` 5（フォーカス）・`test_dialog_initial_focus` 1・`test_keymap_set_history_flow` 1。
- **Windows の `test_minimize_grab_custody.test_repeated_restore_cancels_previous_reattach_reservation` は phase 85 の前から常に fail**（`deferred_tasks.md:174`）。
- Windows の tests_ui の `test_help_follow` の geometry の 1 件は単独でも落ちることがある（2026-11-28 実測・phase 98 の全体実行の既知 2 件には含まれない）。
- **Mac の `tests.test_macos_keyboard_backend.test_import_does_not_load_pyobjc` は単独・少数のモジュールで流すと落ちる**（`pyautogui` の `import Quartz` を先に読んでいないため。tests 全体では pass・phase 107 の変更の前でも同じ・2026-12-17 実測）

## 既知の不安定

- `tests_ui.test_compact_window`（サイズ保存のタイミング系 3 件）が全体実行時だけ落ちることがある（単独 pass・current.md「テスト負債」）。`tests_ui/test_action_dialog_control.py` の 2 件は Tk ルートを作るモジュールの後に同じプロセスで走らせると落ちる（既存の実行順依存・名前順の一括実行では落ちない・current.md「テスト負債」。例: `test_dialog_help_buttons` の後に続けて走らせると落ちる）。
- `tests_ui/test_dialog_teardown_flows.py` の t4a / t4b / t5 が全体実行で `1 != 0`（setUp のフック一時停止の数）で落ちることがある（2026-10-18 にも 1 回。単独 2 回・全体再実行 1 回で再現せず）。再発が続くなら下記の flaky 対処を当てて idea 化を検討。

## 環境依存・ノイズ

- skip 9 件は**シンボリックリンク作成の特権不足**（`WinError 1314`）で環境依存（phase 77 のサンプルの symlink テスト 2 件を含む）。
- **Mac の注意（phase 83 で実測）**: 画面のロック中は Tk が止まり、フォーカスを見るテストが落ちる。Python が落ちると次の起動で「ウインドウを再度開きますか？」の確認で止まる。
- **既知の stderr ノイズ（退行ではない）**: `invalid command name "..._clear_flash_message"`（ステータスバーのタイマー）/
- `ResourceWarning: unclosed file`（`tests/test_config_service.py`）。
- **Mac は画面のロック中 `tkinter.Tk()` が返らず tests_ui が止まる**（ロックを解いてから流す）。
- **Mac で `tests_ui.test_config_io_characterization_keymap_set_startup` が止まる**（phase 104 で実測・phase 104 の変更の前から）: 19 件目の後の `test_load_and_import_keep_trigger_set_state_synchronized` で本物の「Windows のキー名を読み替えますか」のダイアログが出て戻らない。Mac では timeout を付けて流し、止まったら既知として扱う。
- **Mac で `tests_ui.test_compact_keymap_height` の 2 件が落ちる**（2026-12-18 phase 111 で実測・phase 111 の前の 40b5ff3c でも 2 回とも同じ・画面ロックなし）: `test_reopening_after_short_window_restores_desired_height`・`test_short_window_shrinks_display_only_and_retains_desired_height` が `181 != 36`。原因は未調査。
- **Mac の `tests_ui.test_grid_editor_window` の異常終了は phase 106 task_01 で解消**（後始末で `root.update()`・入力ソースを切り替えない偽の tracker。5 回続けて 47 件 OK）。**変更前と比べるときは 3 回以上流す**（phase 105 で、2 回が偶然通って見誤った）。
- **Mac の画面がロックされていると `test_action_dialog_control` のフォーカス 5 件が落ちる**（2026-12-14 実測・変更の有無に関係なし。ロックを解くと 44 件 OK）。ロックの確認 = `ioreg -n Root -d1 -a | grep -A1 CGSSessionScreenIsLocked`。
- **`test_action_dialog_control` の 5 件は順番で落ちる**（Windows・phase 103 で実測）: モジュールを並べて流すとき、ほかの Tk のテストを先に置くと `focus_get()` が None になる。先頭に置くか単独で流す。`application has been destroyed` の大量の出力は元からある（テストは通る）。
