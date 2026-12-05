# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-05T17:00:00
phase: instructions/phase/90_save_destination_check_covers_all_writes（task_01〜05c 完了・task_05 の目視の残り待ち）。次採番 = phase 91 / 暫定 70 / decisions 91 / 提案書 33 / idea 88
直前の完了フェーズ = **phase 89**（`decisions_archive/89_save_location_prompt_only_on_save_as.md`）
last_commit_location: worktree `claude/idea-80-explanation-d32a2a`（task_05c をコミット）。push はユーザー
※現在地・SHA はセッション開始時の git 実測値が正

## current
focus: **phase 90 進行中（暫定 69 v0.8）。task_01〜05c 完了・コミット済。実機目視（macOS・Windows）完了。完了判定前レビュー（deep = 条件付き / Codex 敵対的 = needs-attention）の指摘の採否をユーザーに確認中。**
mode: blocked

## last_action
ts: 2026-12-05T17:00:00
who: main
summary: |
  目視完了（トリガーセットへの上書きは参照されていないファイル = 範囲外・Windows 問題なし）。完了判定前レビュー 2 本を実施し、主張を main がコードで裏取り済。

## next_action
- **【ユーザー判断待ち】完了判定前レビューの採否**（推奨 = 暫定 69 v0.9 で task_05d〔application〕・task_05e〔presentation〕に分けて修正）:
  - task_05d: Codex 1（high・構成セットの保存で親を保存しない別名保存の子の旧パスを K へ）・Codex 3（high・`keymap_set_history.json` を W へ・phase 90 前から）・Codex 4 / deep 9（キーマップの明示先を常に先に使用済み・split_payloads.py:383）・deep 1（keymap_save_plan.py:101 の find_dependency_blocked_parents に reservation_runtime）
  - task_05e: Codex 2（high・一覧外の自動保存の行も再確認の対象・keymap_set_child_save_collection.py:319-）・deep 2（出力シーケンスの別名保存の中止でラベルを戻す・sequence_file_io.py:50-54）
  - task_06 で直す: deep 6（phase.md:16 の版・暫定 69 の §3.5→3.6→3.4 の順・§10 の漏れ）・deep 7（§5.8.7 に個別保存 3 経路・startup の非対称・優先順位・§3.6・通知の条件・既知の制約の idea_80 部分の削除）・deep 8（codebase_map を必須に）
  - 保留: deep 3（照合が引数次第 → 正本に注記）・deep 4・5（テスト範囲の参考）・deep 10（識別子の書き方 → /refactor_check）
- 採否の後: 修正 → verifier → reviewer → task_06（正本反映・暫定 69 凍結・decisions_archive/90・idea_80 と idea_87 完了・/refactor_check）。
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
