# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-11-29T01:40:00
phase: instructions/phase/85_close_only_innermost_modal（モーダルの間は、いちばん内側のダイアログだけを閉じられるようにする・2026-11-28 起票・未着手）。主入力 = 暫定 65 v0.6（ユーザー確定済）。番号対応 phase 85 / 暫定 65 / decisions 85。次採番 = phase 86 / 暫定 66 / decisions 86 / 提案書 31 / idea 74
直前の完了フェーズ = **phase 84**（レイアウトごとのキー名の記号の上書き・`decisions_archive/84_layout_key_symbols.md`）/ その前 = phase 83
last_commit_location: `Operation_check`（origin へ push 済・d31bcbd8）。phase 85 の起票は worktree `claude/idea-59-0bb939` で**未コミット**
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 85 実施中。task_01〜03 完了・コミット済（1f0833bf）。task_04 起票済・統合レビュー（deep-reviewer + codex-reviewer）実行中。目視と指摘の採否はユーザー待ち。**
mode: implementing
presence: away（戻る予定 未定）

## last_action
ts: 2026-11-29T01:40:00
who: main
summary: |
  実施: task_03（QuitFlowController・待ち行列の defer_quit / hold / resume / discard_quit・hook の hold_for_quit・App の ✕ を request_quit へ）を codex-delegating-implementer で実装 → reviewer 完了可・M1（流れの途中の「終了」がキャンセル後に走る・暫定 65 §3.2 の 1 に反する）ほかを codex-implementer で修正 → コミット 1f0833bf。task_04 の定義を起票し、統合レビュー 2 本を開始。
  判定: test_minimize_grab_custody の 2 件の失敗は基準 eac6fd88 でも同じで、画面ロック中の環境要因（decisions phase 85 節）。
result_files:
  - keyseq/presentation/controllers/quit_flow_controller.py（新規）・modal.py・hook_controller.py・views/menu_command_queue.py・views/menu_bar.py・app.py
  - tests_ui/test_quit_flow.py（新規）・tests/test_menu_command_queue.py・tests/test_menu_bar_deferral.py・tests_ui/test_hook_controller_teardown.py
  - instructions/phase/85_close_only_innermost_modal/tasks/task_04_integration_and_visual.md（新規）
verified:
  compile: clean
  tests: pass 2288（skip 35・macOS）
  tests_ui: test_quit_flow 17 / hook_teardown 8 / modal_close_guard 17 / app_ui_flows 105 OK。test_minimize_grab_custody 2 fail（画面ロック・環境要因）
  smoke: pass

## next_action
- 統合レビュー（deep-reviewer・codex-reviewer）の結果を受け取り、指摘をユーザーへ提示（採否はユーザー）。
- 画面のロックを解いた状態で task_04 の統合の検証（verifier）→ ユーザーの実機目視（task_04 の「目視の手順」1〜9・11・Windows と macOS〔開発実行と `.app`〕）。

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
- **【罠・phase 58】ttk.LabelFrame の `labelwidget` に既定の ttk.Label を使うと枠の要求高さが 4px 増える**（`style="TLabelframe.Label"` なら同じ）
