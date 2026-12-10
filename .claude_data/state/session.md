# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-11T01:30:00
phase: **phase 97（Import 時の OS への読み替え・idea_90・暫定 73 v0.6）・暫定仕様先行モード・task_01〜03 完了・task_04 の統合レビューと正本反映まで完了（2c993281）・次はユーザーの実機目視 → 締め**。次採番 = phase 98 / 暫定 74 / decisions 98 / 提案書 35 / idea 92
直前の完了フェーズ = **phase 96**（簡易表示のキーマップ一覧の欄・`decisions_archive/96_compact_keymap_list.md`）
last_commit_location: worktree `claude/adoring-kowalevski-3de9a1`（phase 97 の task_01〜04 途中）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 97: 実装（domain os_adaptation・application import_adaptation・presentation import_os_adaptation）・統合レビュー 2 本の採否反映・正本反映（key_input §7.10 新設ほか）・refactor_check = 不要 まで完了。ユーザーの実機目視待ち。**
mode: in_progress

## last_action
ts: 2026-12-11T01:30:00
who: main
summary: |
  phase 97 task_01（b533b5c9）・task_02（96bf0407）・task_03（6adde110・0da8e634 確認の本文の割り当て行の削除〔ui_terms §4 の意図をユーザーと確認〕）を Codex 実装 → verifier → reviewer 採用で完了。
  task_04: deep-reviewer + codex-reviewer → ユーザー判断（P3・L5 を直す / M1・M2・L1〜L3・data_schema 3 点を正本へ / P2・L4 保留 / L6 除外）→ 修正・正本反映（b2daba4b・2c993281）。正本反映の reviewer = 採用。refactor_check = 不要（M1〜M6 該当なし・12 ファイル）。
result_files:
  - keyseq/domain/os_adaptation/
  - keyseq/application/config_service/import_adaptation.py
  - keyseq/presentation/controllers/config_io/import_os_adaptation.py
  - instructions/common/spec_detail/key_input.md（§7.10）
verified: tests 全体 = 既知 39 件のみ / tests_ui 全体 = 既知 2 件（test_save_nearby_relocation_rows）のみ（task_03 時点）・修正後の対象モジュール pass

## next_action
- ユーザーの Windows 実機目視の結果を待つ（Export のファイルに source_os・他方の OS のキー名を含むファイルの Import で確認 はい / いいえ / キャンセル・結果の知らせ）。
- OK なら締め: 暫定 73 の凍結・history/README の 73・decisions_archive/97_import_os_adaptation.md + decisions の索引・current.md の完了記載（次採番 98/74/98/35/92・直近 3 件）・idea_90 を INDEX_done へ・refactor_check 不要を記録・/save_state → /save_handoff・コミット。push はユーザー。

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
