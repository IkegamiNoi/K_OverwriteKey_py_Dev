# idea_76_mac_grid_editor_panel_buttons_focus.md

## 概要

**macOS だけ**、カーソルグリッドの編集（グリッド編集）で、横の**操作パネルのボタンを押そうとするとグリッド側にフォーカスを取られて押せない**。Windows では押せる。

## 起票経緯（2026-11-29）

phase 85 task_04 の Mac 目視（ユーザー）。phase 85 より前のコード（`Operation_check`）でも同じ → 既存の欠陥。Windows の目視では押せた。

## 現状

- 編集の窓 `dialogs/grid_editor_window.py`（全画面・`-topmost`・`grab_modal(... focus=self.canvas, help_follow=False)`・`_reapply_stacking` で編集の窓 → パネルの順に `lift`）。
- 操作パネル `screen_grid/grid_editor_panel.py`（`transient(editor)`・`-topmost`・ボタンは `_then_focus_editor` で押した後に `editor.canvas.focus_set()`）。
- **未調査**: クリックの時点で編集の窓が前に出てパネルを覆うのか、grab がパネルへのクリックを編集の窓へ回しているのか（Mac の重なり順・`-topmost` 同士の扱い・phase 75 task_11b の窓の重なり順の口との関係）。

## 提案（方向性・要設計）

- まず実機で、押した時点のイベントの宛先と重なり順を記録する（一時的なログ）。
- 候補: パネルを編集の窓の子の階層で常に上に置く / パネルのクリックで `_reapply_stacking` を走らせない / Mac の窓の重なり順の口（backend）を使う。

## 想定スコープ

- 含む: macOS のグリッド編集のパネルの操作。影響レイヤ = presentation（・必要なら macOS backend）。仕様変更 = 見込みなし（不具合の修正）。
