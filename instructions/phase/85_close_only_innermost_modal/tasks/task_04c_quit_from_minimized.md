# task_04c_quit_from_minimized

## 目的

モーダルでなくても App が最小化の間なら、終了の要求を終了の流れに入れ、App を復元してから確認へ進める（暫定 65 v0.8 §3.2 の受け付け・ユーザー判断 2026-11-29）。Mac の目視で、ダイアログが無いまま最小化から終了すると、App が戻らないまま確認へ進み、子ファイルの保存のダイアログが最小化の扱いに巻き込まれて消えたため。
**presentation 限定・domain / application 不変・JSON スキーマ不変・OS backend 不変・画面の文言を足さない**。

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/quit_flow_controller.py`

- `request_quit`: 受け付けの判定（流れの途中・`_closing`・メッセージボックス）は今のまま。その後の分岐を「モーダルでなく、かつ App が最小化の間でもない（`self.app.wm_state() != "iconic"`）なら `on_close` をすぐ呼ぶ」に変える。それ以外（モーダルの間、またはモーダルでなくても `iconic`）は今のモーダルの間と同じく `_prepare` を予約する。
- `wm_state()` が `tk.TclError` を出したら、最小化の間ではないとみなす（今どおり `on_close` をすぐ呼ぶ）。
- 段（準備 → 閉じる → 復元 → 待つ → 確認）は変えない。閉じるダイアログが無いときは `_close_next` がそのまま `_restore` へ進む（今の作り）。

## 設計メモ / 制約

- 最小化の判定は `wm_state()` で見る（`App.state` は `AppState` で呼べない・task_04 の修正）。
- macOS のメニューの「終了」は今のまま（モーダルでない間は待ち行列の「終了」の印つきで並び、取り出されたときに `request_quit` が呼ばれる）。
- 関数はおおむね 30 行以内。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md` §3.2 の受け付け（v0.8）
2. `keyseq/presentation/controllers/quit_flow_controller.py`（全体・編集対象）
3. `tests_ui/test_quit_flow.py`（全体・編集対象）

## テスト（`tests_ui/test_quit_flow.py`）

- 追加:
  - モーダルでなく `wm_state` が `"iconic"` → `request_quit` の直後は `on_close` が呼ばれていない。段を回すと `deiconify` が 1 回呼ばれ（偽物の中で `wm_state` を `"normal"` にする）、その後に `on_close` が 1 回。`menu_commands.hold` と `hook.hold_for_quit` も 1 回ずつ。
  - モーダルでなく `wm_state` が `tk.TclError` を出す → `on_close` がすぐ 1 回（流れに入らない）。
- 既存の `test_nonmodal_calls_on_close_immediately`（`"normal"` のとき）はそのまま通る見込み。既存テストの期待値を変える必要が出たら、変えずに `ファイル:行` で報告する。

## 含まない

- Cmd+Q / Dock の「終了」（`tk::mac::Quit`・スコープ外・task_05 で idea）
- ダイアログが前にあると Mac のメニューバーがダイアログ側になる件・グリッド編集のフォーカスの件（task_05 で idea）
- 正本反映（task_05）・実機目視（task_04）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- Mac はモジュール指定で 1 つずつ: `tests_ui.test_quit_flow`・`tests_ui.test_app_ui_flows`・`tests_ui.test_minimize_grab_custody` が pass。
- `python -m unittest discover -s tests` と `python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視（Mac: 未保存を作る → 黄色のボタンで最小化 → Cmd+Tab → メニューバーの終了 → App が戻り、確認の後に子ファイルの保存のダイアログが表示されたまま）は task_04 で行う。
