# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-11T00:55:00
phase: **instructions/phase/98_settings_out_of_keymap_set（構成セットの設定値を config.json へ移す・idea_91・暫定 74 v0.4）・暫定仕様先行モード・task_01〜03 完了（a98625a3・591a16fa・ad620874）・task_04 の統合レビュー 2 本まで済・採否のユーザー判断待ち**。次採番 = phase 99 / 暫定 75 / decisions 99 / 提案書 35 / idea 92
直前の完了フェーズ = **phase 97**（Import 時の OS への読み替え・`decisions_archive/97_import_os_adaptation.md`）
last_commit_location: worktree `claude/adoring-kowalevski-3de9a1`（phase 98 task_03 + 統合レビューの記録まで）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 98: task_01〜03 完了・task_04 の統合レビュー（deep-reviewer = 採用 / codex-reviewer = 指摘 3）の採否をユーザーに確認中（不在のため停止）。**
mode: in_progress
presence: away（戻る予定 未定）

## last_action
ts: 2026-12-11T00:55:00
who: main
summary: |
  不在モードで phase 98 を連続実行。task_01（application の 5 キーの正規化・適用 API・構成セット / Export / Import から外す）・task_02（`App.replace_runtime_data` で App.data に入れるときに当てる・Welcome の配列を config.json へ）・task_03（4 つの操作を config.json に書いてから当てる・`StartupIo.write_environment_settings`）を各 codex-delegating-implementer → verifier → reviewer 採用でコミット。task_03 は reviewer の修正 1 件（未使用の `apply_keyboard_show_physical_key_labels` 削除）をメインで反映。
  task_04 の統合レビュー 2 本: deep-reviewer = 採用（条件 8 △）/ codex-reviewer = 指摘 3。採否 Q1〜Q6 を decisions.md の phase 98 節末尾にまとめて停止。
result_files:
  - .claude_data/state/decisions.md（phase 98 節・task_04 統合レビューの確認事項 Q1〜Q6）
verified: tests 2669・失敗 39 = 既知のみ / tests_ui 1665・失敗 2 = 既知のみ（task_03 時点・verifier）

## next_action
- **【ユーザー判断待ち】phase 98 task_04 の統合レビューの採否 Q1〜Q6**（`.claude_data/state/decisions.md` の phase 98 節末尾「task_04 統合レビュー」）。推奨: Q1 採用（キーボードUIは runtime の値を読む）/ Q2 受容 / Q3 採用（新規 tests_ui 2 本で `install_bundled_layouts` を差し替え）/ Q4 採用（条件 8 の保存のテスト）/ Q5 採用（起きない入力の Var の assert を消す）/ Q6 保留（refactor_check へ）。
- 採否が決まったら: 採用分を task_04 の修正として `codex-delegating-implementer`（または量が少なければ `codex-implementer`）→ verifier（tests / tests_ui 全体）→ reviewer。
- その後 task_04 の正本反映（暫定 74 §11 + 統合レビュー M1 の追加箇所 + codebase_map・L6）→ ユーザーの実機目視（配列の選択・外部配列の追加 / 削除・物理キー名・選んでから実行で構成セットが未保存にならず config.json に入る / 再起動で残る / Welcome で JIS を選ぶ）→ 締め（暫定 74 凍結・decisions_archive/98・current.md・idea_91 を INDEX_done・refactor_check・/save_state → /save_handoff）。push はユーザー。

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
