# task_05_promote_and_record

## 目的

暫定 66 v0.7 を正本へ昇格し、暫定 66 を凍結し、フェーズの記録を行う。文書だけの作業で、コードは変えない（`.claude/rules/task_execution.md`「フェーズ完了時」）。

## 対象範囲（文書のみ）

- `instructions/common/spec_detail/features.md`
  - §4.8「窓」に「付属の窓のメニュー」の項を足す（対象・対象外〔初回の Welcome を含む〕・作り直しと `after(0)` の付け直し・ショートカット）。
  - §4.8「メニューの処理」に「制限の間の項目」を足す。中身は次のとおり。
    - 制限の間の定義（`on_close` の処理中を含む）
    - 例外にする 3 項目
    - ガイド / FAQ の扱い: 即時に開く・開く時点の判定・キー記録の停止・`after(0)` までにモーダルが閉じても開く
    - 当て直す時点（メッセージの窓の出入りでは当て直さない）
    - モーダルの無い終了の扱い
  - §4.6「モーダルダイアログの作法」の例外の列挙と、「ヘルプの窓」に参照を足す。
  - Cmd+Z は書かない（idea_78 に任せる）。
- `instructions/common/codebase_map.md`: 次を書く。
  - `window_menubar.py`・`menu_item_state.py`
  - `menu_bar.py` の `menu_exempt_items` / `_help_command`（ラベルで照合する前提を含む）
  - `QuitFlowController` の `in_progress` / `on_state_changed`（`_closing` の正しい理由を含む）
  - `grab_modal` の `attach`
  - `menu_command_queue` の例外
  - `help_button.run_before_open`
- 台帳類
  - 暫定 66 の凍結と `instructions/history/README.md` の 66 の行。
  - `decisions_archive/87_mac_dialog_menubar.md`: 保留・除外にした指摘の中身を書き、`decisions.md` から phase 87 の節を移す。
  - `decisions.md` のアーカイブ索引。
  - `deferred_tasks.md` に保留の 5 点と refactor_check の境界を書く。
  - `current.md` の完了記載（完了フェーズのリンクは直近 3 件）。
  - idea_77 を `INDEX_done.md` へ移す。
  - `/refactor_check` を流す。

## 確認

- reviewer（文書の整合）に次を確かめてもらう。
  - 正本が暫定 66 v0.7 と実装に合っているか。
  - 漏れがないか（フェーズ完了判定前の deep-reviewer のチェックリスト）。
  - リンクと番号に誤りがないか。

## 完了条件

- **reviewer 採用**。
- `/refactor_check` の判定を完了報告に書く。
