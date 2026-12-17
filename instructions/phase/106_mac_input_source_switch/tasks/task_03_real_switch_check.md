# task_03_real_switch_check

## 目的

task_02 の切替が、実物の入力ソースで落ちず、元へ戻ることを確かめて記録する（暫定 76 §4「実物」・§6 の 1〜5・7・8）。**コードは変えない**（期待と違えば直さずに止めてユーザーへ報告する）。

## 対象範囲

### 実測（Claude / verifier。**画面のロックが解けていること**が条件）

- 使い捨てのスクリプトで、`tests_ui.test_grid_editor_window` を import した後に `key_capture_ime._default_tracker = None` へ戻し（偽物を外す）、実際に入力ソースを切り替えて流す。**変更前（58a2544a）と変更後を交互に 5 回ずつ**。
- 各回の前に、入力ソースが日本語（`…RomajiTyping.Japanese`）であることを id で確かめる。各回の後の id も記録する（変更後は日本語へ戻っていること）。
- 始める前の入力ソースを控え、終わったら戻す。ロックの確認 = `ioreg -n Root -d1 -a | grep -A1 CGSSessionScreenIsLocked`（何も出なければ解けている）。
- 変更前が 1 回も落ちなければ、条件がそろっていないので結果を採らない。
- あわせて `tests_ui.test_action_dialog_control` を流し直す（task_01 の残り。44 件 OK になること）。

### 実機目視（ユーザー）

- `../manual_check.md` の M1〜M6。開発実行で全項目、`.app` で M1 と M4 の 1。

### `.app` のビルド（verifier）

- `packaging/README.md`「macOS」の 1〜3（phase 104 task_03 と同じ）。

### 記録

- `manual_check.md` の「実際」欄と、暫定 76 §2「実機の結果」。

## 含まない

- コードの変更・正本と `codebase_map.md`（task_04）・Windows の目視（挙動は不変）

## 確認

- 実測: 変更後は 5 回とも落ちず 47 件 OK・入力ソースが日本語へ戻る
- `manual_check.md` の「実際」欄が手順ごとに埋まっている

## 完了条件

- 上記確認・受け入れ条件 §6 の 1〜5・7・8 を満たす結果（満たさないものはユーザーの判断で扱いを決めた記録）・**reviewer 採用**（記録の整合）。
