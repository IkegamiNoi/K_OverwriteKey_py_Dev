# task_05_refactor

## 目的

提案書 31（`instructions/modified_proposal/31_refactor_close_only_innermost_modal.md`・ユーザー 2026-11-29「このフェーズで」）の実施。`keyseq/presentation/modal.py`（604 行）を親フォルダ方式のパッケージに分け、最小化の預かりと復元を別のモジュールへ移す。
**挙動不変・presentation 限定・domain / application / OS backend 不変・JSON スキーマ不変・画面の文言不変**。

## 対象範囲（presentation 限定）

### 新しい構成（`keyseq/presentation/modal.py` を削除して置き換える）

```
keyseq/presentation/modal/
    __init__.py          # 公開面の再輸出のみ（下の一覧）+ `from . import state`
    state.py             # 今の modal.py:9-25 のモジュールの状態と定数（_active_modals … _reattach_transients_id・_REATTACH_DELAY_MS）
    modal.py             # 台帳と通知・入力先・閉じる操作の保護・メッセージボックスの数・grab_modal（今の :28-233 と :497-604）
    minimize_custody.py  # 最小化の預かりと復元（今の :235-497 = is_app_foreground … _return_grab・install_minimize_grab_custody）
```

- 関数の中身は変えない。状態の読み書きはすべて `state.<名前>` 経由にする（`global` 文をやめ、`state._custody_window = ...` のように書く）。
- `modal.py` と `minimize_custody.py` の相互の呼び出し（`grab_modal` / `restore_grab` が最小化の側の関数を、最小化の側が `_notify_modal_front_changed` などを呼ぶ）は、循環 import を避けるため、片方を関数の中で import するか、依存を一方向（`minimize_custody` → `modal` の公開関数・`modal` → `minimize_custody` は関数の中で import）にする。どちらにしたかを報告する。
- `get_backend` は使うモジュールそれぞれで import する。
- `__init__.py` が再輸出する公開名（今の呼び出し側が使う全部）: `grab_modal`・`install_minimize_grab_custody`・`app_minimized`・`clear_closed_unchosen`・`close_with_original`・`closed_unchosen`・`enter_message_box`・`front_modal`・`innermost_modal`・`is_app_foreground`・`is_modal_active`・`is_own_process_foreground`・`last_input`・`leave_message_box`・`mark_closed_unchosen`・`mark_grab_delegate`・`message_box_open`・`present_innermost`・`protect_close`・`resolve_grab_holder`・`set_modal_front_listener`・`set_modal_presence_listener`・`window_alive`。**非公開の名前（`_` で始まる）と `get_backend` は再輸出しない**（再輸出しても patch が効かないため）。

### 本体の呼び出し側

- `keyseq/presentation/message_box.py:13` の `modal._active_modals` を `modal.state._active_modals` に替える。ほかの呼び出し側（`from keyseq.presentation.modal import grab_modal` 等・`modal.<公開名>`）は変えない。

### テスト（7 ファイル）

- 非公開の状態・関数への参照を、実体のあるモジュールへ向け直す: 状態は `modal.state._xxx`（`patch.object(modal.state, "_xxx", ...)`・代入・読み出し）、非公開の関数は `modal.modal._xxx` / `modal.minimize_custody._xxx`、`get_backend` の patch は使うモジュールごと（`patch.object(modal.modal, "get_backend")` と `patch.object(modal.minimize_custody, "get_backend")`、または `"keyseq.presentation.modal.modal.get_backend"` 等）。
- 対象: `tests/test_message_box.py`・`tests_ui/test_app_ui_flows.py`・`tests_ui/test_minimize_grab_custody.py`・`tests_ui/test_modal_close_guard.py`・`tests_ui/test_modal_front.py`・`tests_ui/test_quit_flow.py`・`tests_ui/test_modal_grab.py`。期待値は変えない（向け直しだけ）。
- **終了条件（grep で機械的に確かめる）**: `grep -rnE "modal\._[a-zA-Z]|patch\.object\(modal, \"_|patch\.object\(modal, \"get_backend\"|\"keyseq\.presentation\.modal\.get_backend\"" tests tests_ui keyseq` が 0 件（`modal.state._` / `modal.modal._` / `modal.minimize_custody._` は数えない）。

### 文書（メイン）

- `instructions/common/codebase_map.md` の `presentation/modal.py` の記述をパッケージ構成に合わせる。

## 設計メモ / 制約

- 配置は `.claude/rules/file_organization_rules.md` の親フォルダ方式（親ごとフォルダへ）。`__init__.py` の再輸出は互換レイヤーの禁止の対象外。旧 `modal.py` は残さない。
- 新しい `modal/modal.py` は 400 行以下を目安にする。

## 読むファイル

1. `instructions/modified_proposal/31_refactor_close_only_innermost_modal.md`
2. `keyseq/presentation/modal.py`（全体・分割の元）
3. `keyseq/presentation/message_box.py:1-30`
4. 上の 7 つのテストファイルは `grep -n "modal\._\|patch.object(modal" <file>` の該当行の前後だけ

## 含まない

- 関数の中身・名前・挙動の変更・`quit_flow_controller.py` の `100` の直値（M6 の参考）
- 正本 `features.md` / `key_input.md` の変更（挙動不変のため）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui` がエラーなし。
- 上の grep が 0 件。`wc -l keyseq/presentation/modal/*.py`。
- Mac はモジュール指定で 1 つずつ: `tests_ui.test_minimize_grab_custody`・`test_modal_grab`・`test_modal_front`・`test_nested_modal_grab`・`test_modal_close_guard`・`test_modal_wait_guard`・`test_quit_flow`・`test_app_ui_flows`・`test_help_window`・`test_help_follow`・`test_choice_dialog`・`test_child_save_dialog`・`test_welcome_window` が pass。
- `python -m unittest discover -s tests` と `python -m tests.smoke_app` が pass。

## 完了条件

- 上記確認 pass・**reviewer 採用**。実機目視は不要（挙動不変・テストで確認）。
