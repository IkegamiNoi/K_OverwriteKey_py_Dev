# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-08T00:30:00
phase: instructions/phase/93_disk_reference_chain_protection（暫定 72 v0.7・task_01〜03 完了・task_04 実施中）。次採番 = phase 94 / 暫定 73 / decisions 94 / 提案書 35 / idea 89
直前の完了フェーズ = **phase 92**（`decisions_archive/92_cross_kind_child_path_reservation.md`）
last_commit_location: worktree `claude/modest-mcnulty-5bad61`（task_03 = 47908b52）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 93 task_01〜03 完了（鎖と D・離れたパスの記録 V・照合と適用・暫定 72 v0.7）。task_04 = 統合退行（verifier）と統合レビュー（deep-reviewer + codex-reviewer）を実行中。ユーザーからタスクの連続実行を許可済み。**
mode: pending_review

## last_action
ts: 2026-12-08T00:30:00
who: main
summary: |
  task_03: disk_reference_check（照合・V*・prepare_disk_check）を 4 つの保存とプレビューへ適用・1 段の補いを削除・保存成功後の prune・理由キー追加。実測 8 件失敗 → 7 件は修正、1 件はユーザー判断で暫定 72 v0.7（共有の行の片方が離れても同じ実体に残る行があれば記録しない）。
  tests 2498 pass（skip 35）・tests_ui 関連モジュール pass。reviewer 採用。コミット 47908b52。
  task_04 を起票（tasks/task_04_integration_check.md・未コミット）し、verifier（tests・tests_ui モジュールごと・smoke）・deep-reviewer・codex-reviewer を並行で起動。
result_files:
  - keyseq/application/config_service/disk_reference_check.py
  - instructions/history/72_disk_reference_chain_protection.md
  - instructions/phase/93_disk_reference_chain_protection/tasks/task_04_integration_check.md
verified: compile clean / tests pass 2498（skip 35）/ tests_ui 関連モジュール pass（全体は task_04 で実測中）

## next_action
- task_04 の統合レビュー 2 系統の結果を受領済み（deep-reviewer = 修正要: H1 prune の葉の判定が payload 由来の参照を見ず残しすぎ〔実測で正当な保存が止まる・test_vacated_paths.py:305-310 の期待値が逆〕/ M1 個別のトリガーセット・出力シーケンス保存で presentation が掃除の後にもう一度記録 / M2 条件 11 のテストが K で止まっている / M3 未確認の受け入れ条件 / M4 §3.8 の書き方。codex-reviewer = P2 大文字小文字〔idea_83〕・P2 `..` を含むリンク・P2 名前付きパイプで固まる・P3 prune〔H1 と同根〕）。H1・M1 はメインが裏取り済み。
- verifier（統合退行）の結果を待ち、task_04a の範囲（推奨 = H1・M1・M2・名前付きパイプ・Codex P3 を直す / 大文字小文字は idea_83 で除外 / `..` リンクと M5・L* は保留）をユーザーに確認 → task_04a を起票・委任。その後ユーザーに実機目視。

## blockers
- なし。注記: Mac で落ちうる probe・GUI テストを流すときは、画面のロック中は Tk が止まる・Python が落ちると次の起動で「ウインドウを再度開きますか？」で止まる（decisions_archive/83 の残存リスク）。 **Mac で tests_ui を通しで走らせない**（モーダルで止まるモジュールがある・モジュール指定で流す。verifier にも明記）。Mac の python は `../../../.venv/bin/python`
- **【解消・2026-11-22】Codex の書き込み実行（2026-10-14 以降の不具合）**: ユーザーが `~/.codex/config.toml` の `[windows] sandbox` を `elevated` に戻し、Codex 0.171.0 で書き込みのテスト OK（`setup refresh ... errors=[]`）。再発したら `unelevated` に変えて回避（ユーザー操作・常駐の broker〔`app-server-broker.mjs`〕と app-server を止めないと効かない）

## resume_hints
- **【phase 93】暫定 72 の要点**: 照合は「実際に書く先」×「書かないファイルが記録する参照 D」。D との一致は「保存後に読まれる中身が変わるか」（§3.1 の項目判定）で、W・K は今どおり `_paths_refer_to_same_file`。V に足す呼び出しの漏れが最大のリスク（単一 / 範囲の削除・共有の解除・個別読込）。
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
