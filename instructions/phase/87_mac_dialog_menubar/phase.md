# phase.md

## フェーズ名

macOS でダイアログが前にあるときも App のメニューを出す（mac_dialog_menubar）

## フェーズの目的

macOS で、ダイアログ・付属の窓が前にあるとメニューバーが Tk の既定になり App の「終了」などを押せない（モーダルの間の終了〔phase 85〕がメニューから使えない）のを直す。付属の窓にも App と同じメニューを付け、モーダル・終了の流れの間は「終了」「ガイド」「FAQ」以外を無効の表示にする。
**対象は presentation 層のみ（macOS だけ・Windows 不変）・JSON スキーマ不変**。

- 起票元: [idea_77](../../backlog/idea_77_mac_menubar_while_dialog_front.md)（2026-11-29・phase 85 task_04 の Mac 目視）。
- 主入力（暫定仕様）: [66_mac_dialog_menubar.md](../../history/66_mac_dialog_menubar.md)（v0.7・ユーザー確定済 2026-11-30）
- モード: **暫定仕様先行モード**。番号対応: phase 87 / 暫定 66 / decisions 87。

## 確定（ユーザー 2026-11-30）

- 案 A（付属の窓にも App のメニューを出す）・Q1〜Q5（暫定 66 §2）・確定前の Codex 敵対的レビューの指摘 1〜5 は推奨どおり反映（暫定 66 v0.5。以後 v0.6・v0.7 で目視とレビューの結果を反映）。
- 設計の前提は task_01 の Mac 実機の実測（暫定 66 §4 M1〜M7）で確かめる。**M1・M2・M5・M7 のどれかが成り立たなければ止めてユーザーに相談する**。

## スコープ

### 含む

- 暫定 66 §3.1〜§3.3（付ける窓・付け方と付け直し・制限の間の項目の状態・ガイド / FAQ の即時と実行時の判定・終了の流れからの状態の更新）
- tests のテスト（Aqua を模して）・Windows / macOS の目視（ユーザー）
- 正本 `features.md` §4.6・§4.8・`codebase_map.md` への昇格と暫定 66 の凍結

### 含まない（後送り）

- 暫定 66 §7（Cmd+Q・Dock の「終了」〔idea_75〕/ messagebox・OS のファイル選択の間のメニュー / ダイアログ上のキーボードのショートカット / 待ち行列の規則の変更）
- 他の idea（idea_74・75）

## このフェーズで読むファイル

1. `instructions/history/66_mac_dialog_menubar.md`（主入力）
2. `keyseq/presentation/views/menu_bar.py`・`keyseq/presentation/views/menu_command_queue.py`
3. `keyseq/presentation/modal/modal.py`（`grab_modal`・`is_modal_active`・`front_modal`・`innermost_modal`・`set_modal_presence_listener` / `set_modal_front_listener`）・`modal/state.py`
4. `keyseq/presentation/app.py`（`build_menu_bar` の呼び出し `:515`・`:602-603`・リスナーの登録 `:394-395`・`_on_modal_presence_changed`）
5. `keyseq/presentation/controllers/quit_flow_controller.py`（流れの受け付け・中止・確定）
6. `keyseq/presentation/help/help_window_controller.py`（`open`・`_owner`）・`help/help_window.py`・`help/license_window.py`・`keyboard_window.py`・`screen_grid/grid_editor_panel.py`・`screen_grid/grid_editor_pointer_focus.py`・`dialogs/grid_editor_window.py`（`:55` の `overrideredirect` → `:88` の `grab_modal`）・`tk_platform.py`（`is_aqua`）
7. `instructions/common/spec_detail/features.md` §4.6「モーダルダイアログの作法」「ヘルプの窓」・§4.8「メニューの処理」
8. テスト: `tests/test_menu_bar_shortcut.py`・`tests/test_menu_bar_deferral.py`・`tests/test_menu_command_queue.py`・`tests_ui/test_quit_flow.py`

## タスク

- task_01: Mac 実機の実測（暫定 66 §4 M1〜M7。一時の probe で確かめ、結果を decisions へ・probe は残さない。不成立があれば止めて相談）
- task_02: 付ける仕組み（暫定 66 §3.1・§3.2: 新モジュールの登録・付ける・付け直し / `build_menu_bar` の登録 / `grab_modal`・パネル・ヘルプ・ライセンス・キーボードUI の窓での呼び出し）とテスト
- task_03: 制限の間の項目の状態（暫定 66 §3.3: モーダルの有無・いちばん前の替わり・終了の流れの受け付けと中止での当て直し / ガイド・FAQ の即時と実行時の判定）とテスト
- task_04: 統合確認（verifier で tests / tests_ui〔Mac はモジュール指定〕）・Windows / macOS の目視（ユーザー・暫定 66 §6。task_01 から移した **M2 のグリッド編集の条件・M5 本体・M3** を含む。M2・M5 が成り立たなければ止めて相談）・統合レビュー
- task_04a: 統合レビューの採用分の修正（tests_ui の偽の窓で attach を差し替え・on_close の間も終了の流れの間とする・App の配線のテスト）
- task_04b: メニューのガイド・FAQ でも、いちばん内側のダイアログの「?」と同じ前処理（キー記録の停止）を呼ぶ（暫定 66 v0.7・フェーズ完了判定前の Codex 敵対的レビューの指摘 1）
- task_05: 正本反映（暫定 66 §8 の `features.md` / `codebase_map.md` への昇格・暫定 66 の凍結と `instructions/history/README.md` の 66 の行の更新）・`decisions_archive/87_mac_dialog_menubar.md`・current.md の完了記載・idea_77 を `INDEX_done.md` へ・`/refactor_check`

## レビュー方針

- Windows の挙動を変えていないか（付ける処理・無効化・ガイドの即時が Aqua だけか）。
- 依存方向: 新モジュールは presentation 直下で、`modal` から `views` を import していないか。
- 付け直しの漏れ（作り直し前から開いていた窓・破棄された窓の扱い）と、項目の状態を当て直す時点の漏れ（グリッド編集の出入り・終了の流れの中止）。
- §4.8 の待ち行列の規則・§4.6 のモーダルの間の終了の流れを変えていないか。
