# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-03T23:30:00
phase: instructions/phase/89_save_location_prompt_only_on_save_as（task_02 完了・コミット済）。主入力 = 暫定 68 v0.3（ユーザー確定済）。次採番 = phase 90 / 暫定 69 / decisions 90 / 提案書 33 / idea 83
直前の完了フェーズ = **phase 88**（`decisions_archive/88_save_nearby_relocates_children.md`）
last_commit_location: worktree `claude/idea-79-9e8c1e`（起票 = 706b5b3d・task_01 = 6f15f714・state = 5149738e・task_02 = 直近の task_02 コミット）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 89 task_02 完了（presentation: 問いかけは名前を付けて保存と記録なしの上書き保存だけ・付け替えは問いかけの nearby のときだけ・reviewer 採用）。次 = task_03（統合確認・Windows / macOS の目視・統合レビュー）。**
mode: in_progress

## last_action
ts: 2026-12-03T23:30:00
who: main
summary: |
  task_02: codex-delegating-implementer（Sol + Luna サブ 2 を rollout で実測）が `config_io/save_location_decision.py`（`decide_save_location` 純関数）・`keymap_set_io.ask_save_location`（× / Esc = dismissed）・`save_keymap_set_to(save_as=)`・collector の付け替えの条件を `relocation is not None` へ・tests 1 新規・tests_ui 8 ファイル（置き換え + 新規の流れ 7 件）。
  verifier: compileall clean / tests 2351 pass（skip 35）/ tests_ui 8 モジュール pass（Mac・モジュール指定）。reviewer 採用（任意 1 = 重複した正規化を削除・再確認 pass / 任意 2 は見送り）。
result_files:
  - keyseq/presentation/controllers/config_io/{save_location_decision.py,keymap_set_io.py,keymap_set_child_save_collection.py} / tests/test_save_location_decision.py / tests_ui 8 ファイル / instructions/phase/89_*/tasks/task_02_save_location_decision.md / .claude_data/state/decisions.md
verified:
  compile: clean
  tests: pass 2351（skip 35・Mac）
  tests_ui: 8 モジュール pass（save_nearby_relocation_rows / keymap_set_save_abort / keymap_set_history_record / child_save_dialog / app_ui_flows / orphan_sweep_flow / config_io_characterization_keymap_set_startup / config_io_characterization）

## next_action
- task_03 を `/task_new` で起票: verifier で tests / tests_ui（Mac はモジュール指定・基準線 `instructions/phase/75_mac_support/mac_test_baseline.md`）/ smoke・統合レビュー（deep-reviewer + codex-reviewer）・ユーザーの目視（暫定 68 §8 の 1〜9 を Windows / macOS で）。
- push はユーザー（ブランチ `claude/idea-79-9e8c1e`）。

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
