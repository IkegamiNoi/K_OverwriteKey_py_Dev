# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-05T09:00:00
phase: instructions/phase/90_save_destination_check_covers_all_writes（task_01・01b・02 完了）。次採番 = phase 91 / 暫定 70 / decisions 91 / 提案書 33 / idea 86
直前の完了フェーズ = **phase 89**（`decisions_archive/89_save_location_prompt_only_on_save_as.md`）
last_commit_location: worktree `claude/idea-80-explanation-d32a2a`（task_01b + task_02 をまとめてコミット）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 90 進行中（暫定 69 v0.5）。task_01〜04b 完了・コミット済（59ea508f）。task_05 = 統合の検証は pass（tests 2385・tests_ui 88/89 OK〔test_preset_manager_range_drag の 1 件は phase 90 前からの失敗〕・smoke OK）、統合レビューの指摘の採否をユーザーに確認中。目視は修正の後。**
mode: blocked

## last_action
ts: 2026-12-05T09:00:00
who: main
summary: |
  task_05 起票。verifier: compileall clean・tests 2385 OK・tests_ui 89 モジュール中 88 OK（除外 4 は mac_test_baseline どおり）・失敗 1 = tests_ui.test_preset_manager_range_drag の test_escape_closes_dialog_when_not_dragging（728f6ab4 でも同じ失敗 = 以前から・mac_test_baseline に未記載）・smoke OK。
  deep-reviewer = 条件付き完了可（中 3・低 4）/ codex-reviewer = P1 1・P2 3。主張は main がコードで裏取り済。

## next_action
- **【ユーザー判断待ち】統合レビューの指摘の採否**（推奨 = 下の A〜E を採用し task_05a で修正・暫定 69 を v0.6 へ）:
  - A（codex P1・データ消失）: 「キーマップを保存」の依存の親の判定（`keymap_file_io._save_required_trigger_sets`・application `_validate_keymap_save_plan`）が絞り込み後の runtime だけで計算 → 予約で出力シーケンスが `_2` へ移っても親トリガーセットが SKIP のまま・再読込で編集が消える。`find_dependency_blocked_parents`（save_plan_execution.py:429）に reservation_runtime を通す。
  - B（codex P2・deep 2）: トリガーセットを保存の書き込みで明示先を先に使用済みにしない（child_file_io・used_paths 未指定）→ プレビューと採番がずれて理由の分からない中止。`_used_save_as_paths` を渡す。
  - C（codex P2・deep 3・仕様判断）: 個別保存の一覧外の行の判定が仮の保存先の実在のまま（順序依存・変更の無い共有相手が黙って別ファイルへ書かれる）→ §3.6 を個別保存にも適用（`original_paths` を渡す）。
  - D（deep 1・仕様判断）: 付け替えの無い保存で、トリガーセットの保存先変更による従来の通知（ja.json:458「トリガーセットの保存先が変わったため…」）まで消えた（暫定 69 §1 の前提の誤り・main の起票ミス）→ 通知を消すのは §4 で新しく入った経路だけ・§1/§4 の文言を直す。
  - E（deep 4・低）: トリガーセットを保存の予約で短い行識別子と合成キーが重なりうる（`X::2`）→ 同じファイルなので一緒に直す。
  - F（codex P2・低・以前から）: 予約が子の種類ごとで、種類をまたぐ採番の衝突は照合での中止になる → idea_86 として起票（本フェーズ外）。
  - G（deep 5〜7・低）: 非公開関数の越境・再確認の判定の並立・キーマップの明示先の事前印 → task_06 の /refactor_check で判断。
- 採否の後: v0.6 → task_05a（修正）→ verifier → reviewer → 実機目視（task_05 の目視の手順）→ 完了判定前レビュー（deep-reviewer + Codex 敵対的）→ task_06。
- push はユーザー（ブランチは未 push）。

## blockers
- なし。注記: Mac で落ちうる probe・GUI テストを流すときは、画面のロック中は Tk が止まる・Python が落ちると次の起動で「ウインドウを再度開きますか？」で止まる（decisions_archive/83 の残存リスク）。 **Mac で tests_ui を通しで走らせない**（モーダルで止まるモジュールがある・モジュール指定で流す。verifier にも明記）。Mac の python は `../../../.venv/bin/python`
- **【解消・2026-11-22】Codex の書き込み実行（2026-10-14 以降の不具合）**: ユーザーが `~/.codex/config.toml` の `[windows] sandbox` を `elevated` に戻し、Codex 0.171.0 で書き込みのテスト OK（`setup refresh ... errors=[]`）。再発したら `unelevated` に変えて回避（ユーザー操作・常駐の broker〔`app-server-broker.mjs`〕と app-server を止めないと効かない）

## resume_hints
- **【phase 90】task の連続実行を許可済み（ユーザー 2026-12-05）**: task_01〜04 は実装 → 差分直読み → verifier → reviewer → `/task_commit` を確認なしに続ける。止まるのは task_05 の目視・仕様変更・設計に及ぶ指摘・Codex 不可（decisions.md の phase 90 節）。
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
