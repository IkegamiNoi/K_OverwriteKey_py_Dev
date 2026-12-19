# phase.md

## フェーズ名

一時停止を始めるときの停止処理が例外なら一時停止を巻き戻す（suspend_rollback_on_stop_failure）

## フェーズの目的

一時停止を始めるとき（`suspend_hook_for_dialog`）の停止処理 `stop_hook` が例外になったら、**その呼び出しで増やした一時停止を巻き戻し（数・止める前の状態を戻し、ボタンを同期し）、例外を上へ送る**。呼び出し元は取得・編集・終了の流れの所有を始めない（始めた分は戻す）。一時停止の数だけが残って解除できず、phase 112 以降は手での開始も断られてフックが戻らない、のを防ぐ。

**対象レイヤ = presentation のみ（`hook_controller.py`・`key_capture.py`・`keyboard_window.py`）。保存の形・domain / application・文言は変えない。OS 差なし。**

- 起票元: [idea_97](../../backlog/idea_97_suspend_rollback_on_stop_failure.md)（phase 112 の Codex 敵対的レビュー指摘 1）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（正本 `key_input.md` §7.2 の 2 項 + presentation 3 ファイル + テスト）。番号対応: phase 113 / 暫定なし / decisions 113。

## 確定（ユーザー 2026-12-19）

- **巻き戻す**（「数を残して解除の登録を先にする」案は採らない。直す呼び出し元が多く、フックが止まらないまま取得が始まり得るため）。
- `suspend_hook_for_dialog` の停止処理が例外なら: 増やした数を戻す・`hook_was_active_before_dialog` を呼ぶ前の値へ戻す・開始ボタンを同期する・`window` の Destroy での解除は登録しない・例外は握りつぶさず上へ送る。
- 呼び出し元（2026-12-19 の監査で 24 か所中 3 か所が該当）:
  - #1 取得（`key_capture.py` の `start`）: 一時停止に失敗したら取得を始めない（記録の開始・`capturing`・取得ボタンの表示・クリアボタンの無効化を戻す。クリップボードの遮断・フォーカス・`<KeyPress>` の bind は一時停止より後なので戻す対象外）。
  - #7 キーボードUI（`keyboard_window.py` の `_begin_edit`）: 一時停止に失敗したら記録の開始を戻す（`end_key_capture`）。
  - 終了の流れ（`hold_for_quit`）: 一時停止に成功したときだけ「流れが持つ 1 つ」の印を立てる（失敗したら印を立てず、`release_for_quit` は何も外さない）。
  - ほかの 21 か所（ダイアログ・try/finally の呼び出し元・ヘルプの絞り込み欄）は、例外で呼び出し元も止まり解除を呼ばないので変えない。
- 停止処理の途中で例外になったとき、OS のフックが止まったか動いたままかは問わない（一時停止は無かったことにし、フックの状態はそのまま）。

## スコープ

### 含む

- `keyseq/presentation/controllers/hook_controller.py`（`suspend_hook_for_dialog` の巻き戻し・`hold_for_quit` の印）
- `keyseq/presentation/controllers/key_capture.py`（`start` の失敗時の戻し）
- `keyseq/presentation/keyboard_window.py`（`_begin_edit` の失敗時の戻し）
- テスト（期待値の変更 = `tests_ui/test_hook_controller_teardown.py:188-200` の `test_quit_hold_releases_suspension_after_stop_exception`。今は失敗後の数 1・`release_for_quit` で `start_hook` 1 回 → 数 0・`release_for_quit` は何も外さず `start_hook` も呼ばない）
- 正本 `key_input.md` §7.2 の 1 項追加と終了の流れの項（41 行）の書き換え（task_01）

### 含まない（後送り）

- `stop_hook` の途中の例外で `hook_active` が真のまま残る経路（停止ボタンは押せる・phase 112 で除外）
- 解除（`resume_hook_after_dialog`）側の例外（phase 112 task_02b で済み）
- ほかの 21 か所の呼び出し元の変更

## このフェーズで読むファイル

1. `instructions/common/spec_detail/key_input.md:22-41`（§7.2）
2. `keyseq/presentation/controllers/hook_controller.py:66-121`
3. `keyseq/presentation/controllers/key_capture.py:60-110`
4. `keyseq/presentation/keyboard_window.py:598-625`
5. `tests_ui/test_hook_controller_teardown.py:1-35`・`140-200`

## タスク

- task_01: 正本 `key_input.md` §7.2 に「停止要求の取得に失敗したら巻き戻す」を足し、終了の流れの項（41 行）の「一時停止の途中で例外が出ても、流れが持った 1 つとして外す」を「一時停止に成功したときだけ流れが 1 つ持つ。失敗したら何も持たず、中止しても外さない」の趣旨へ書き換える（メインセッション・実装の前）
- task_02: `hook_controller.py`・`key_capture.py`・`keyboard_window.py` の失敗時の巻き戻しとテスト（既存の期待値の変更を含むため `codex-delegating-implementer`）
- task_02b: ヘルプの絞り込み欄で一時停止が失敗したら欄からフォーカスを外す・巻き戻しの同期の例外をログに残す・テスト 2 件（完了判定レビューの指摘・ユーザー判断 2026-12-19・`codex-implementer`）
- task_03: 締め（全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/113_suspend_rollback_on_stop_failure.md`・`decisions.md`「アーカイブ索引」・`current.md`・idea_97 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Windows の全体テストは残件）

## レビュー方針

- 停止処理の例外で、数・止める前の状態・ボタンが呼ぶ前に戻り、例外が上へ届くこと（ネストの 2 つ目以降の一時停止は停止処理を呼ばないので影響しないこと）
- #1・#7・終了の流れで、失敗した一時停止を後で二重に解除しない・取得や記録の状態が残らないこと
- 成功時の動き（phase 112 の開始の拒否・ボタン・終了の流れ）を変えていないこと
