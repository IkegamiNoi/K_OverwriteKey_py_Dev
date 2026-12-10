# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-10T21:00:00
phase: **phase 96（簡易表示のキーマップ一覧の欄・idea_89）・直接改訂モード・task_02b（統合レビューの指摘 A〜D）完了 2026-12-10・次は task_03 の残り（ユーザーの実機目視待ち → decisions_archive/96・current.md 完了・idea_89 の INDEX_done・refactor_check・handoff）**。次採番 = phase 97 / 暫定 73 / decisions 97 / 提案書 35 / idea 92
直前の完了フェーズ = **phase 95**（`decisions_archive/95_key_symbols_minor_cleanups.md`）
last_commit_location: worktree `claude/adoring-kowalevski-3de9a1`（idea_89〜91 の起票・phase 96 の起票）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 96 task_02（境界のドラッグ・`compact_keymap_view` の高さの保存・最小 2 行）完了・reviewer 採用。次は task_03（統合の確認・codebase_map・decisions_archive・実機目視・refactor_check）。**
mode: in_progress

## last_action
ts: 2026-12-10T21:00:00
who: main
summary: |
  phase 96 統合レビュー → ユーザー判断で task_02b（A〜D）を追加・完了（Codex 実装 + メインのテスト修正・reviewer 採用）。
  phase 96 task_02 完了: Codex（delegating）で実装 → verifier（新規の失敗は言語固定の 1 件のみ・メインが修正）→ reviewer 採用。
  phase 96 task_01 完了: 正本改訂（bb05d6c5）→ Codex（delegating）で実装 → verifier・HEAD との比較で既存の失敗を切り分け → test_compact_sequence_view の窓の高さを 900 に → reviewer 採用。
  idea_89〜91 を起票（簡易表示のキーマップ欄・Import の OS 読み替え・設定値を config.json へ）。idea_89 の方針をユーザーと確定し、phase 96 を直接改訂モードで起票（phase.md・current.md・INDEX の着手）。reviewer の整合確認 = 修正して採用（task_01 で決めて明記する点・task_02 の正本照合を追記）。
  （以下は phase 95 の完了時の記録）
  ユーザーが Windows で実機目視 OK（切替・追加・選んでいる外部レイアウトの削除）。macOS の目視は不要とメインが判断（OS 差の無い presentation のロジックのみ）。
  current.md を完了の記載へ切り替え（直前の完了 = 95・94・93）・decisions_archive/95 の残件を更新。
  ユーザー指示「フェーズ完了時は handoff.md も更新」→ `.claude/rules/task_execution.md`「フェーズ完了時」・CLAUDE.md・`/phase_start` の参考の節に `/save_state` → `/save_handoff` を追加し、handoff.md を再生成。
result_files:
  - instructions/phase/current.md
  - .claude_data/state/decisions_archive/95_key_symbols_minor_cleanups.md
  - .claude_data/state/session.md
  - .claude/rules/task_execution.md
  - CLAUDE.md
  - .claude/skills/phase_start/SKILL.md
  - .claude_data/state/handoff.md
verified: Windows 実機目視 OK（ユーザー）・テストは 99e88d2f の時点で実測済み（tests 全体は既存の 39 件の失敗のみ）

## next_action
- phase 96 task_03: ユーザーの Windows 実機目視の結果を待つ（開閉・選んで有効化・境界のドラッグ・再起動後の開閉と高さ・つまみの見た目）。OK なら締め（decisions_archive/96・current.md・INDEX_done・/refactor_check・/save_handoff）。push はユーザー。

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
