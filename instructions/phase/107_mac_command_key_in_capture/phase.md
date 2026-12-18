# phase.md

## フェーズ名

macOS のキーの記録中の Command 付きのキー（mac_command_key_in_capture）

## フェーズの目的

macOS でカーソルグリッドの編集の窓を開いている間も Cmd+Q で終了の流れへ進めるようにし、Command 付きのキーを記録しないようにする。記録用のフックは、ホットキー以外の入口では Command 付きのキーを通す。
**対象レイヤ = presentation と infrastructure（macOS のイベントタップ）。JSON スキーマ・domain / application は変えない。Windows の挙動は不変。**

- 起票元: [idea_93](../../backlog/idea_93_mac_cmd_q_blocked_in_grid_editor.md)（着手はユーザー 2026-12-17）。
- 主入力（暫定仕様）: [77_mac_command_key_in_capture.md](../../history/77_mac_command_key_in_capture.md)（v0.5・ユーザー確定済）。
- モード: **暫定仕様先行モード**。番号対応: phase 107 / 暫定 77 / decisions 107。

## 確定（ユーザー 2026-12-17）

暫定 77 §2 が正（ここへ書き写さない）。

## スコープ

### 含む

- 編集の窓・操作パネルの Command 付きのキー（暫定 77 §3.1）と、記録用のフック（§3.2）
- 実装の前提の実測（§5「最初に実測すること」）・Mac の実機目視・正本への昇格（§7）

### 含まない（後送り）

暫定 77 §6 が正。ホットキーの記録中の Cmd+Q は、実測の結果を見てユーザーが決める（§2）。

## このフェーズで読むファイル

1. [暫定 77](../../history/77_mac_command_key_in_capture.md)（全体）
2. `keyseq/presentation/dialogs/grid_editor_window.py`・`screen_grid/grid_editor_panel.py`・`controllers/mac_quit_entry.py`
3. `keyseq/presentation/key_capture_hook.py`・`key_capture_ime.py`・`dialogs/action_dialog.py`（記録の開始）・`app.py`（フックの設定）
4. `keyseq/infrastructure/os_backend/macos/event_tap.py`
5. テスト: `tests/test_key_capture_hook.py`・`tests/test_key_capture_ime.py`・`tests_ui/test_grid_editor_window.py`

## タスク

- task_01: 実装の前提の実測（§5「最初に実測すること」）と、結果による §3.1 の止め方の確定。本体は変えない
- task_02: 本体とテスト（§3.1・§3.2）
- task_02b: ホットキーの記録中の OS からの終了の要求を捨てる（§3.3・task_03 の目視の後のユーザーの決定 2026-12-18）
- task_02c: 操作パネルの上で、Command を先に離した Esc のリピートを無視する（フェーズ完了前のレビューの指摘・ユーザー判断 2026-12-18）
- task_03: Mac の実機目視（§5 の 1〜5・目視はユーザー）と結果の記録。ホットキーの記録中の Cmd+Q をこのフェーズで直すか分けるかをユーザーが決め、暫定 77 §2・§3（直すとき）か §6（分けるとき）へ書く
- task_04: 正本反映・フェーズの締め（§7・暫定 77 の凍結・`decisions_archive/107`・`current.md`・idea_93 の行を `backlog/INDEX_done.md` へ移す・`/refactor_check`・`/save_state` → `/save_handoff`）

## レビュー方針

- Command 付きのキーがどの経路（Tk・フック）からも編集の窓に記録されないこと
- フックの「押下中」・余韻の今の規則と、Windows の挙動が変わらないこと
- 押下と離しの対が、抑止と素通しの間で割れないこと
