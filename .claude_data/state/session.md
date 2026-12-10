# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-10T15:00:00
phase: instructions/phase/95_key_symbols_minor_cleanups（2026-12-10 起票・直接改訂モード・起票元 idea_73）。次採番 = phase 96 / 暫定 73 / decisions 96 / 提案書 35 / idea 89
直前の完了フェーズ = **phase 94**（`decisions_archive/94_capture_field_clipboard_guard.md`）
last_commit_location: worktree `claude/zealous-ellis-54eae4`（phase 95 task_01 のコミット）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 95（key_symbols の小さな整理）: task_01（L2〜L4）完了・reviewer 採用。次は task_02（L1 の二重の描き直し + フェーズの締め）の起票。**
mode: implementing

## last_action
ts: 2026-12-10T15:00:00
who: main
summary: |
  phase 95 を /phase_start で起票（phase.md・task_01・current.md・backlog INDEX）。整合チェックの指摘（tests_ui の破損の漏れ・行番号）を反映。
  task_01: 正本 features.md §4.6 の警告の名前を改訂 → codex-delegating-implementer で実装（LayoutController.current_key_symbols / _layout_display_label・trigger_panel と call_view は公開名で呼ぶ・keyboard_window は dict をループ前に 1 回）。presentation のみ。
  reviewer = 採用（参考 2 件・対応不要）。tests 全体の 39 failures は HEAD でも同じ（既存）。
result_files:
  - instructions/phase/95_key_symbols_minor_cleanups/phase.md
  - instructions/phase/95_key_symbols_minor_cleanups/tasks/task_01_l2_l4_cleanups.md
  - instructions/phase/current.md
  - instructions/backlog/INDEX.md
  - instructions/common/spec_detail/features.md
  - keyseq/presentation/controllers/layout_controller.py
  - keyseq/presentation/controllers/trigger_panel/trigger_panel_controller.py
  - keyseq/presentation/controllers/call_view_controller.py
  - keyseq/presentation/keyboard_window.py
  - tests/test_layout_controller_registration.py
  - tests_ui/test_key_hold_presentation.py
  - .claude_data/state/decisions.md
verified: compileall clean・tests.test_layout_controller_registration 18 OK・tests_ui（key_hold_presentation / call_view_frame / action_list_rendering）48 OK・tests 全体 fail 39（変更前の HEAD でも同じ 39 件・Windows のパス区切りの既存の失敗）

## next_action
- task_02 を /task_new で起票する: L1 = `layout_controller.py` の `set_keyboard_layout_selection`（refresh_keyboard_window の後に `_refresh_lists_after_layout_change` → `refresh_triggers` 末尾〔trigger_panel_controller.py:258 付近〕で再度描き直し）・`on_keyboard_layout_selected`（reload → sync で描き直し + 一覧の描き直し）・`delete_keyboard_layout`（選んでいるレイアウトの削除で set_keyboard_layout_selection と末尾の reload + 一覧の描き直しが重なる）の二重を 1 回にする。`refresh_triggers` の他の呼び出し元は変えない。締め = codebase_map（LayoutController.current_key_symbols）・decisions_archive/95・current.md 完了記載・idea_73 を INDEX_done へ・/refactor_check。

## blockers
- なし。注記: Mac で落ちうる probe・GUI テストを流すときは、画面のロック中は Tk が止まる・Python が落ちると次の起動で「ウインドウを再度開きますか？」で止まる（decisions_archive/83 の残存リスク）。 **Mac で tests_ui を通しで走らせない**（モーダルで止まるモジュールがある・モジュール指定で流す。verifier にも明記）。Mac の python は `../../../.venv/bin/python`
- **【解消・2026-11-22】Codex の書き込み実行（2026-10-14 以降の不具合）**: ユーザーが `~/.codex/config.toml` の `[windows] sandbox` を `elevated` に戻し、Codex 0.171.0 で書き込みのテスト OK（`setup refresh ... errors=[]`）。再発したら `unelevated` に変えて回避（ユーザー操作・常駐の broker〔`app-server-broker.mjs`〕と app-server を止めないと効かない）

## resume_hints
- **ユーザーへの提示は日本語で行う**（2026-09-16 指示）。
- **phase 78 の要点**: hotkey のアクションの OK は `action_dialog.py` の `on_ok` で `accepts_key_name`（他方 OS の修飾キー・phase 75 の文言）→ `self.parent.validate_hotkey`（`App.validate_hotkey` → `HotkeyService.validate`）→ 正規化値を保存。tests_ui の fake root で ActionDialog の hotkey の OK を呼ぶなら `root.validate_hotkey` を設定する（`test_action_dialog_key_hold.py` / `labels.py` の setUp）。
- **phase 77 の要点**: 初回のサンプルは `config/user/`（`sample_install.SAMPLE_DIR = "user"`）。構成セットが無いときは `_find_conflicting_children` が `save_plan_execution.preview_child_payloads` と既存の子を照合（lexists・sort_keys の json 文字列比較）。旧 `config/sample/` は書かない・孤児の掃除の経路 5 で参照だけ残す。symlink のテストは Windows の特権不足で skip（Mac で一度流すと確証）。
- **phase 76 の要点**: 実効値（値が入った名前は値・それ以外は開始値・それも無ければ 0）は `keyseq/application/counter_values.py`（`CounterValues(dict)`・`counter_value`・`counter_start`・`counter_display_values`・`counter_starts_of`）に 1 か所。保留は `(op, name, amount)`。開始値は構成セットの `counter_starts`（`domain/sequence_control.normalize_counter_starts`）→ `App._sync_control_vars_from_data` で `AppState.set_counter_starts`。ダイアログは開始値を `_dialog_counter_start` で返し、`action_edit._apply_counter_start_result` が行の追加・置換の成立後に書く。新しい種類 `counter_text` は `ActionExecutor.execute` の 1 分岐。
- **Codex の傾向（phase 76 で実測）**: テストを書き漏らす（task_01・04 は 2 回目の依頼で追加）・既存テストの途中に新しいテストを差し込む（task_01）・タスク定義の一部（通知のラベル）を落とす（task_03）。依頼文に「既存テストの途中に差し込まない」を書き、差分を直読みしてから verifier へ。
- **tests_ui は同時に 1 本だけ**走らせる。verifier には **`taskkill` で python.exe を一括終了しないこと**を必ず書く。
- **画面の文言（phase 72 以降）**: 新しい文言は `keyseq/shared/i18n/locales/ja.json` と `en.json` の両方にキーを足し、ソースに日本語を書かない（静的テスト）。`tr` はモジュール定数・import 時に評価しない。`App(` を作る / 文言を assert する新しいテストモジュールは import 直後に `fix_language("ja")`。英語は `ui_terms.md` §2・§3（E1〜E7）に従う。
- tests_ui の窓の大きさのテスト（`test_compact_window.py:298`・`test_pane_window_width_persistence.py:236,275` の `pending`）が負荷で落ちることがある。**tests_ui の App() は worktree の `config/config.json`（ユーザーの手元の設定・gitignore）を読む**ので結果が手元の設定に左右される。Codex は python を実行できずテスト修正が手探りになる → 失敗はメインがトレースを読んで原因を絞ってから委任する。
- **`__version__`** はユーザーが直接またはユーザーの指示でだけ変更する（Claude が独断で上げない）。
- **Codex は Python で既存ファイルを編集しようとして失敗することがある** → 依頼文に「apply_patch で編集・Python を使わない」と書く（phase 71）。
- **素の `python` を Bash で呼ばない**（必ず `..\..\..\.venv\Scripts\python.exe`）。Bash の heredoc の前に `cat > file` を単独で書かない（stdin 待ちでハングする）。
- **Codex は互換の工夫・テストの期待値の推測を足すことがある**。差分を直読みしてから verifier / reviewer へ。Codex は LF を混ぜることがある（コミットは git が正規化）。
- `tests_ui/test_action_dialog_control.py` の 2 件は Tk ルートを作るモジュールの後に同じプロセスで走らせると落ちる（既存の実行順依存・current.md「テスト負債」）。
- 過去の判断は `decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md`。凍結済の暫定仕様（`instructions/history/` の 04〜46・48〜59）の条項を実装の根拠に引かない（正本 `spec_detail/` が正）。
- **【Codex のプロセス】** companion は作業フォルダごとに `app-server-broker.mjs serve` を常駐させ、`codex app-server` は呼び出し後も残る。worktree を多く使うと codex.exe が溜まる。`codex-delegating-implementer` は 180 秒を超えるとバックグラウンドへ移る → 出力ファイルの更新時刻で進み具合を見る。
- **Windows の tests 全体の既知の失敗（2026-12-10 実測）**: path 予約・保存先の重なり系 9 モジュールで 39 件（パス区切り `\` と `/` の期待値）。HEAD でも同じなので回帰判定はこの件数と比べる。
- **【罠・phase 58】ttk.LabelFrame の `labelwidget` に既定の ttk.Label を使うと枠の要求高さが 4px 増える**（`style="TLabelframe.Label"` なら同じ）
