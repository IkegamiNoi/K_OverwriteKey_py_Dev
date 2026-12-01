# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-02T13:00:00
phase: instructions/phase/88_save_nearby_relocates_children（暫定 67 v0.3・idea_74）。次採番 = phase 89 / 暫定 68 / decisions 89 / 提案書 33 / idea 82
直前の完了フェーズ = **phase 87**（`decisions_archive/87_mac_dialog_menubar.md`）。phase 88 の記録は `decisions_archive/88_save_nearby_relocates_children.md`
last_commit_location: worktree `claude/idea-74-72ecc9`（phase 88 task_03a まで・HEAD 9008df0d）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 88（暫定 67）task_04（正本反映）完了・reviewer 修正して採用。`/refactor_check` = 推奨（提案書 32）。次 = 提案書 32 の実施時期をユーザーが選ぶ（task_05_refactor / 次フェーズ前 / 保留）→ phase 88 完了。**
mode: blocked

## last_action
ts: 2026-12-02T13:00:00
who: main
summary: |
  task_04（文書のみ）: 正本に新節 §5.8.10（`data_schema/5_08_10_nearby_relocation.md`）+ §5.8.3〜§5.8.6・`data_schema.md:198`・`features.md` §4.6・`codebase_map.md`。
  暫定 67 凍結・history/README・decisions_archive/88（decisions.md の phase 88 の節を移動・索引 1 行）・deferred_tasks・current.md（アクティブなし・完了 88/87/86）・idea_74 を INDEX_done へ。
  reviewer: 修正要（refactor_check の判定が未記載）→ 追記して解消・参考 2（繰り返しの上限）も §5.8.5 に 1 句。
  /refactor_check: 推奨（M1 境界 + 責務 3 つ以上・`keymap_set_io.py`）→ 提案書 32 を起票・INDEX・次採番 提案書 33。
result_files:
  - instructions/common/spec_detail/{data_schema.md,data_schema/5_08_0{3,4,5,6}_*.md,data_schema/5_08_10_nearby_relocation.md,features.md} / instructions/common/codebase_map.md / instructions/history/{67_*.md,README.md} / .claude_data/state/{decisions.md,decisions_archive/88_*.md} / instructions/backlog/{INDEX.md,INDEX_done.md,deferred_tasks.md} / instructions/phase/current.md / instructions/modified_proposal/{32_*.md,INDEX.md} / tasks/task_04_promote_and_record.md
verified:
  compile: clean（task_03b 後・task_04 は文書のみ）
  tests: pass 2343（skip 35）
  tests_ui: 5 モジュール pass（task_03b 後）
  smoke: pass

## next_action
- **【ユーザー待ち】** 提案書 32（`instructions/modified_proposal/32_refactor_keymap_set_child_save_collection.md`）の実施時期: (a) phase 88 の `task_05_refactor` / (b) 次フェーズ前の独立ミニフェーズ / (c) 保留。
  (a) なら task_05_refactor を起票 → codex-delegating-implementer（本体の移動 + テストの差し替え先の修正）→ verifier → reviewer → コミット → phase 88 完了。(b)(c) なら INDEX.md と decisions_archive/88 に記録して phase 88 完了。
- 完了後 `/save_handoff`。push はユーザー。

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
