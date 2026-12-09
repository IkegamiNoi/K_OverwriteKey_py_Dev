# phase.md

## フェーズ名

キーの記録中に記録欄が貼り付けをしない（capture_field_clipboard_guard）

## フェーズの目的

キーの記録中に ⌘V（Windows は Ctrl+V）を押すと、フォーカスを持つ記録欄（`ttk.Entry`）の標準の貼り付け
（`TEntry` クラスの `<<Paste>>` = `ttk::entry::Paste`）が、ダイアログ / ルート側の記録の処理より先に走る
（bindtags の順 = `(widget, TEntry, toplevel, all)`。記録の処理が返す `"break"` は後段しか止めない）。
クリップボードの中身を全部 Entry へ入れてから記録したキー名で上書きするため、大きなデータがあると固まる
（実測 2026-12-09・macOS・`.venv` の tk: 10 万字 0.03 秒 / 100 万字 0.21 秒 / 300 万字 0.76 秒 / 3000 万字は 2 分超）。
**記録中だけ、記録欄で貼り付け等の標準処理を走らせない。対象は presentation 層のみ・JSON スキーマ変更なし。**

- 起票元: ユーザー要望（2026-12-09・「アクションのキー入力で ⌘V など貼り付け系を登録するとき、クリップボードに大きなデータがあると固まる」）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（正本 `key_input.md` §7.4 への 1 項目の追加・タスク 3 で、探索的でないため）。番号対応: phase 94 / 暫定なし / decisions 94。

## 確定（ユーザー 2026-12-09）

- 原因は上記のとおり（本会話で実測）。記録中の貼り付け系キーで固まらないように直す。
- 進め方 = フェーズとして起票する（idea にはしない）。
- 止める仮想イベント = `<<Paste>>`・`<<Cut>>`・`<<Copy>>` の 3 つ（Cut / Copy は固まらないが、記録欄の選択中の文字でユーザーのクリップボードを黙って書き換えるため）。
- 部品の置き場 = 記録欄の bind を付け外しする小さな専用モジュールを presentation 直下に置き、4 つの入口の開始 / 終了から呼ぶ
  （`key_capture_ime.py` は IME と記録用のフックの寿命の部品のため混ぜない）。


## スコープ

### 含む

- 記録中に記録欄の Entry へフォーカスを置く 4 つの入口（正本 `key_input.md` §7.4「記録の入口」の番号）:
  #1 停止キー / トグルキー（`controllers/key_capture.py:79`）/ #2 トリガーキー（`dialogs/trigger_dialog.py:99`）/
  #5 アクションの hotkey（`dialogs/action_dialog.py:451`）/ #6 key_hold の「1キーを記録」（`dialogs/action_key_hold_fields.py:220`）
- 記録の開始で記録欄に付け、終了（Esc・ボタン・記録できた・閉じる 等の既存の終了の経路）で外す
- 正本 `key_input.md` §7.4 への項目の追加・`codebase_map.md` の追従
- tests_ui のテスト（記録中は記録欄で `<<Paste>>` / `<<Cut>>` / `<<Copy>>` がクリップボードを読み書きしない / 終了後は戻る）

### 含まない（後送り）

- #3・#4（記録中のフォーカスはボタン）・#7（キャンバス）: Entry にフォーカスがないため対象外
- #8 カーソルグリッドの編集の窓: 窓を開いている間ずっと記録中で、Spinbox へ普通に貼り付ける用途があるため対象外
- 記録中にユーザーが記録欄以外の入力欄（ラベル欄 等）をクリックしてから押した場合（その欄の通常の貼り付けとして扱う）
- 記録欄以外の場面（通常の編集）での大きなクリップボードの貼り付けの速さ

## このフェーズで読むファイル

1. 正本 `instructions/common/spec_detail/key_input.md` §7.4（「記録の入口」「記録中の IME」の項）
2. `keyseq/presentation/controllers/key_capture.py`（`start` / `stop`）
3. `keyseq/presentation/dialogs/trigger_dialog.py`（`_start_capture` / `_stop_capture`）
4. `keyseq/presentation/dialogs/action_dialog.py`（`_start_recording` / `_stop_recording`）
5. `keyseq/presentation/dialogs/action_key_hold_fields.py`（`start_recording` / `stop_recording`）
6. `keyseq/presentation/key_capture_ime.py`（開始 / 終了の寿命の参考のみ・変更しない想定）
7. 既存テスト: `tests_ui/test_capture_ime_entries.py`・`tests_ui/test_capture_hook_entries.py`（入口の開始 / 終了の駆動の仕方の参考）
8. `instructions/common/codebase_map.md`（presentation の部品一覧・`key_capture_ime.py` の行）

## タスク

1. task_01: 正本 `key_input.md` §7.4 の改訂（上の確定事項の項目を追加。直接改訂モードのため実装より先）
2. task_02: 実装とテスト（4 つの入口・部品・tests_ui）。実装エージェントへ委任（量の目安に当たらなければ `codex-implementer`）
3. task_03: 正本反映と記録（`codebase_map.md` の追従・`decisions_archive/94_capture_field_clipboard_guard.md`・current.md の完了記載・`/refactor_check`）

## レビュー方針

- 記録の終了のすべての経路で bind が外れること（外れ残りで通常の編集の貼り付けが効かなくなるのが最大の退行）
- 入口が記録中に再び開始されたとき（同じ入口の二重の開始）に bind が重ならないこと・終了の重複で落ちないこと
- 既存の記録の処理（ダイアログ / ルートの `<KeyPress>`）の結果を変えないこと（⌘V を押せば今どおり `command+v` 等が記録される）
- Windows / macOS の両方で同じ仮想イベントで効くこと（`<<Paste>>` の割り当ては OS で違うが、仮想イベントを止めれば両方に効く）
