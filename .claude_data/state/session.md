# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-11-29T16:00:00
phase: instructions/phase/85_close_only_innermost_modal（モーダルの間は、いちばん内側のダイアログだけを閉じられるようにする・2026-11-28 起票・未着手）。主入力 = 暫定 65 v0.8（ユーザー確定済）。番号対応 phase 85 / 暫定 65 / decisions 85。次採番 = phase 86 / 暫定 66 / decisions 86 / 提案書 31 / idea 75
直前の完了フェーズ = **phase 84**（レイアウトごとのキー名の記号の上書き・`decisions_archive/84_layout_key_symbols.md`）/ その前 = phase 83
last_commit_location: `Operation_check`（origin へ push 済・d31bcbd8）。phase 85 の起票は worktree `claude/idea-59-0bb939` で**未コミット**
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 85 実施中。目視は全部 OK。フェーズ完了判定前のレビュー 2 本の採否が決まり（X1 は除外で確定）、task_04d（X2・X3・暫定 65 v0.9）完了。Windows の tests_ui の 1 件の再実行の結果と Mac の手順 4・8 の目視し直しを待つ。**
mode: pending_review

## last_action
ts: 2026-11-29T16:00:00
who: main
summary: |
  フェーズ完了判定前のレビュー（deep = 完了可 / Codex = high 1・medium 2）を裏取りし、`phase_end_review_findings.md` にまとめた。ユーザー判断「他は推奨で良い」。X1 はユーザーの疑問を受けて除外の方向（decisions 参照）。
result_files:
  - instructions/phase/85_close_only_innermost_modal/phase_end_review_findings.md（新規）

## next_action
- （済）task_04d: `/task_new` → codex-implementer（X2 = `menu_command_queue.py:30-33` のモーダルの間の枝で `command()` をその場で呼ぶ / X3 = `hook_controller.py:100-105` の印を try/finally で立てる + テスト）→ メインが暫定 65 を v0.9（D1 §6 の 11・D2 §3.2 の macOS のメニュー・D3 確定時はフックを外さない）・phase.md の主入力の版 → verifier → reviewer → コミット。X1 はユーザーが除外を確定したら decisions を確定に書き換え。
- Windows の tests_ui の通し = `test_minimize_grab_custody.test_repeated_restore_cancels_previous_reattach_reservation`（`:232`）だけ fail。`deferred_tasks.md:174` の既知の不安定なテストに同名あり（基準 8f1a7b8d でも 3 回中 2 回 fail）・phase 85 の変更（破棄時の片付け）は通らない経路 → **【ユーザー】Windows で単独 3 回の再実行の結果待ち**（通る回があれば既知の不安定さとして台帳に追記 / 毎回なら基準 b4ce91e3 で比較）。task_04d 完了・コミット済。
- Mac で手順 4 と 8 の目視し直し（X2 が終了の流れに触れるため・短い確認）→ task_05（D11〜D15 を含む）。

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
