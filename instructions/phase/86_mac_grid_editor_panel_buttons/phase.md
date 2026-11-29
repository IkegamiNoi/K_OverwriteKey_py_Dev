# phase.md

## フェーズ名

macOS でグリッド編集の操作パネルのボタンを押せるようにする（mac_grid_editor_panel_buttons）

## フェーズの目的

macOS だけ、カーソルグリッドの編集で操作パネル（`GridEditorPanel`）のボタンを押そうとするとグリッド側にフォーカスを取られて押せない（Windows は押せる・phase 85 より前からの欠陥）を直す。
**不具合の修正。対象は presentation 層（必要なら macOS backend）・JSON スキーマ不変**。

- 起票元: [idea_76](../../backlog/idea_76_mac_grid_editor_panel_buttons_focus.md)（2026-11-29・phase 85 task_04 の Mac 目視）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**。番号対応: phase 86 / decisions 86。

## 確定（ユーザー 2026-11-29）

- 直接改訂モード・3 タスク（実測 → 修正 → 記録）で進める。
- 原因の当たり（未実測）: 編集の窓は `grab_modal` でローカル grab を持ち、操作パネルはその子の窓。macOS の Tk ではローカル grab の間、grab の窓以外へクリックが届かない（phase 83 でヘルプの窓について確認済み・`features.md` §4.6「ヘルプの窓」の「macOS の grab の受け渡し」）。パネルには受け渡しが入っていない。
- ~~修正の第一候補: `help/grab_handoff.py` の受け渡しを操作パネルにも使う~~ → task_01 の実測で取り下げ。**確定（ユーザー 2026-11-29）: macOS だけ グローバル grab ＋ ポインタ位置で入力先を移す**（decisions_archive/86）。

## スコープ

### 含む

- macOS の実機での原因の実測（一時的なログ。task_01 の終わりに外す）
- 操作パネルのボタン・コンボボックス・操作キーの欄を macOS で押せるようにする修正と tests_ui のテスト
- 正本の追記（`features.md` §4.6「編集の窓」に「macOS の操作パネルの入力」の項）・`codebase_map.md` の追随
- Windows / macOS の目視（ユーザー）

### 含まない（後送り）

- 窓を切り替えた直後の 1 回目のクリックが前面にするだけになること（phase 83 と同じく受容）
- グリッド編集のほかの挙動の変更・他の idea（idea_74・75・77）

## このフェーズで読むファイル

1. `keyseq/presentation/dialogs/grid_editor_window.py`（`__init__` の `grab_modal`・`switch_monitor`・`_reapply_stacking`・`on_press`）
2. `keyseq/presentation/screen_grid/grid_editor_panel.py`（`__init__`・`_then_focus_editor`）
3. `keyseq/presentation/help/grab_handoff.py`・`keyseq/presentation/welcome/welcome_window.py`（受け渡しの既存の使い方）
4. `keyseq/presentation/modal/modal.py`（`grab_modal`・`mark_grab_delegate` / `resolve_grab_holder`・`protect_close`）
5. `instructions/common/spec_detail/features.md` §4.6（「ヘルプの窓」の「ダイアログとの関係」・「モーダルダイアログの作法」の閉じる操作）
6. テスト: `tests_ui/test_grid_editor_window.py`・`tests_ui/test_help_grab_handoff.py`

## タスク

- task_01: macOS の実機で原因を実測する（パネルを押したときのイベントの宛先・`grab_current()`・重なり順を一時ログで記録 → 結果を decisions へ・ログは外す）
- task_02: 修正（実測で決まった方針で実装。正本に足す文言は実装の前にユーザーに確認する。tests_ui のテスト・Windows / macOS の目視）
- task_02b: フェーズ完了判定前のレビューの採用分（ポインタの見張りの条件に App の前面・最小化・表示中を足す）
- task_03: 記録（正本 `features.md` / `codebase_map.md` の反映・`decisions_archive/86_mac_grid_editor_panel_buttons.md`・current.md の完了記載・idea_76 を `INDEX_done.md` へ・`/refactor_check`）

## レビュー方針

- パネルが grab を持つ間も、grab の持ち主の判定（`resolve_grab_holder`）・閉じる操作の保護（phase 85・パネルは持ち主がいちばん内側のときだけ閉じられる）・最小化の預かり・ヘルプの付け替え（`help_follow=False`）が今どおり働くか。
- Windows の挙動を変えていないか（`hands_grab_to_active_child_window` が False の経路）。
- （task_01 で受け渡しの流用を取り下げたため、置き場所の観点は不要になった）
