# 提案書 31: phase 85 由来のリファクタ（`modal.py` の最小化の預かりを分ける）

> 状態: **実施済（2026-11-29・phase 85 task_05_refactor・ユーザー「このフェーズで」）**。phase 85 の `/refactor_check`（PHASE_BASE = `b4ce91e3`）。挙動不変が前提。

## 判定の根拠

- **M1 該当**: `keyseq/presentation/modal.py` = 604 行・phase 85 で +121（600 行超かつ +100 以上）。
- M2〜M5 該当なし。M6 は厳密な該当なし（参考: `quit_flow_controller.py:76,102,110,136` の `100` の直値 4 か所。既存定数との同値ではない）。
- 再提案の抑止: 既存の提案書・別タスク化候補（`deferred_tasks.md:61,68,185` は別の論点）・過去の保留に当たらない。
- `modal.py` の中のまとまり（いずれも同じモジュールの状態 `_active_modals` などを共有）:
  台帳と通知・入力先（`:9-66`・`:168-233`）/ **閉じる操作の保護と終了の流れの口**（`:69-166`・phase 85）/ **最小化の預かりと復元**（`:235-497`・約 260 行）/ `grab_modal`（`:506-604`）。

## 項目 0: 安全網の確認

- 対象の領域は `tests_ui/test_minimize_grab_custody.py`（39 件）・`test_modal_grab.py`・`test_modal_front.py`・`test_nested_modal_grab.py`・`test_modal_close_guard.py`・`test_quit_flow.py` がカバー。**ただし 7 ファイルがモジュールの非公開の状態を直接 patch している**（`patch.object(modal, "_active_modals", ...)` など: `tests/test_message_box.py`・`tests_ui/test_app_ui_flows.py`・`test_minimize_grab_custody.py`・`test_modal_grab.py`・`test_modal_front.py`・`test_quit_flow.py`・`test_modal_close_guard.py`）。分けると patch の先が変わるので、**状態の置き場所を決めてから**テストの patch を一括で直す必要がある。
- 完了条件: Mac で上の各モジュールと `tests` 全体・smoke が pass（Windows の `test_repeated_restore_cancels_previous_reattach_reservation` は既存の fail・`deferred_tasks.md:174`）。

## 項目 1: 最小化の預かりと復元を別のモジュールへ

- **対象**: `modal.py:235-497`（`is_app_foreground`・`is_own_process_foreground`・`_restore_modal_focus`・`_belongs_to_app`・`_transient_depth`・`_deferred_check`・`_detach_deep_transients`・`_take_custody`・`_return_custody`・`_deferred_return`・`_reattach_transients`・`install_minimize_grab_custody`・`_return_grab`）。
- **問題**: M1。1 ファイルに 4 つのまとまりがあり、「最小化の部分だけ直して」と頼むときに範囲を説明しにくい。
- **どう変えるか**（親フォルダ方式・`file_organization_rules.md`）:
  ```
  keyseq/presentation/modal/
      __init__.py          # 公開面の再輸出（grab_modal・window_alive・… 今の import 先を変えない）
      modal.py             # 台帳・閉じる操作の保護・grab_modal（今の modal.py の残り）
      minimize_custody.py  # 最小化の預かりと復元（項目 1 の関数群）
      state.py             # 共有の状態（_active_modals・_custody_window・_app_minimized など）
  ```
  呼び出し側の `from keyseq.presentation import modal` / `modal.grab_modal(...)` は変えない（`__init__.py` の再輸出は互換レイヤーの禁止の対象外）。テストの `patch.object(modal, "_xxx")` は `modal.state` を patch する形へ直す。
- **完了条件**: 項目 0 のテストが pass・`git grep "presentation.modal import\|presentation import modal"` の呼び出し側に差分が無い・`modal/modal.py` が 400 行以下。
- **リスクと戻し方**: テストの patch の直し漏れ（状態の別名を patch して効かない = 黙って通る）が最大のリスク。直し漏れを防ぐため、patch の対象を `grep "patch.object(modal,"` で全件列挙してから直す。戻すときは 1 コミットを revert。
- **依存**: なし（項目 0 の後）。

## 実施のタイミング（ユーザーが選ぶ）

- (a) phase 85 の追加タスク `task_05_refactor` / (b) 次フェーズの前の独立ミニフェーズ / (c) 見送り（別タスク化候補へ）
