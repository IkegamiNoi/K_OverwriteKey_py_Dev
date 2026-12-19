# phase.md

## フェーズ名

窓を作ってから一時停止するダイアログで、一時停止が失敗したら途中の窓を壊す（partial_dialog_on_suspend_failure）

## フェーズの目的

`suspend_hook_for_dialog(window)` の停止処理が例外で一時停止を巻き戻すとき（phase 113）、**渡された窓を壊してから例外を上へ送る**。途中まで作ったダイアログの窓が残り、閉じると例外になって App の終了の破棄も中断し得る、のを防ぐ。あわせて、作りかけでも閉じる処理が落ちないよう `ActionDialog`・`OrphanSweepDialog` の `destroy` を直す。

**対象レイヤ = presentation のみ（`hook_controller.py`・`dialogs/action_dialog.py`・`dialogs/orphan_sweep_dialog.py`）。保存の形・domain / application・文言は変えない。OS 差なし。**

- 起票元: [idea_98](../../backlog/idea_98_partial_dialog_on_suspend_failure.md)（phase 113 の Codex 敵対的レビュー high・deep-reviewer L1）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（正本 `key_input.md` §7.2 の phase 113 の項に 1 句 + presentation 3 ファイル + テスト）。番号対応: phase 114 / 暫定なし / decisions 114。

## 確定（ユーザー 2026-12-19）

- **一時停止の入口で壊す**（各ダイアログで try を書く案は採らない。同じ形が 12 か所に増えるため。窓を作る前に一時停止する形も、窓の破棄での解除の登録と両立させる作り直しが要るので採らない）。
- `suspend_hook_for_dialog(window)` で停止処理が例外なら: phase 113 の巻き戻しの後、`window` が渡されていればその窓を壊す（`window.destroy()`）。壊す処理の例外はログに残して握り、元の例外を上へ送る。窓を渡さない呼び出しは今のまま。
- 作りかけで閉じると落ちる 2 つを直す（2026-12-19 の監査と裏取り）:
  - `ActionDialog.destroy` → `_stop_recording` が、一時停止より後に作る `key_hold_fields` を参照する（`action_dialog.py:479`・`544-547`・作成 161 行）。
  - `OrphanSweepDialog.destroy` が、一時停止より後に作る `listbox` を参照する（`orphan_sweep_dialog.py:70-72`・作成 38 行）。
  - どちらも、属性が無ければその部分を飛ばして閉じる。
- ほかの窓を渡す 10 か所（ダイアログ 8 種・`choice_dialog.py:68`・`version_dialog.py:16`）は、一時停止より前に窓の破棄で戻らない副作用がなく、閉じる処理も作りかけで落ちない（裏取り: `keymap_edit_dialog.py:171` は `getattr` で守る・`preset_manager.py` の grab〔88 行〕は一時停止〔96 行・78 行から呼ぶ〕の後・`action_dialog.py:46` の `_dialog_counter_start = None` は結果を読む前の初期化で、例外時は呼び出し元が読まない〔`controllers/trigger_panel/action_edit.py:254`〕）ので変えない。

## スコープ

### 含む

- `keyseq/presentation/controllers/hook_controller.py`（`suspend_hook_for_dialog` の失敗時に窓を壊す）
- `keyseq/presentation/dialogs/action_dialog.py`（`_stop_recording` を作りかけでも落ちないように）
- `keyseq/presentation/dialogs/orphan_sweep_dialog.py`（`destroy` を作りかけでも落ちないように）
- テスト
- 正本 `key_input.md` §7.2 の phase 113 の項（33-35 行）に 1 句（task_01）

### 含まない（後送り）

- 窓を渡さない呼び出し元（phase 113 で扱い済み）
- 一時停止より前の初期化の例外（一時停止と無関係）
- ほかのダイアログの `destroy` の作りかけ対応（落ちないことを確認済み）

## このフェーズで読むファイル

1. `instructions/common/spec_detail/key_input.md:33-35`
2. `keyseq/presentation/controllers/hook_controller.py:66-100`
3. `keyseq/presentation/dialogs/action_dialog.py:44-62`・`155-165`・`475-490`・`540-548`
4. `keyseq/presentation/dialogs/orphan_sweep_dialog.py:15-40`・`68-73`
5. `tests_ui/test_hook_controller_teardown.py`（phase 113 で足した一時停止の失敗のテスト）・`tests_ui/test_orphan_sweep_flow.py`・`tests_ui/test_action_dialog_key_hold.py` の土台

## タスク

- task_01: 正本 `key_input.md` §7.2 の phase 113 の項に「窓を渡した停止要求では、その窓を壊す（壊す処理の例外は元の例外を隠さない）」を足す（メインセッション・実装の前）
- task_02: `hook_controller.py` の失敗時に窓を壊す・`ActionDialog` と `OrphanSweepDialog` の作りかけの閉じる処理・テスト（`codex-implementer`）
- task_02b: ActionDialog のテストを本物のコンストラクタが一時停止で失敗する形へ（完了判定 deep-reviewer L1・ユーザー判断 2026-12-19・`codex-implementer`）
- task_03: 締め（全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/114_partial_dialog_on_suspend_failure.md`・`decisions.md`「アーカイブ索引」・`current.md`・idea_98 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Windows の全体テストは残件）

## レビュー方針

- 窓を渡した一時停止が失敗したとき、窓が壊れ（`winfo_exists()` が偽）、数・ボタンは phase 113 どおり戻り、元の例外が上へ届くこと。壊す処理が例外でも元の例外が優先されること
- `ActionDialog`・`OrphanSweepDialog` で一時停止が失敗しても、子の窓が残らず App を壊せること
- 成功時・窓を渡さない呼び出しの動きを変えていないこと
