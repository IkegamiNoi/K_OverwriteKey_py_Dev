# session.md

> セッション再開時に最優先で参照する「現在状態」。
> 通常は SubagentStop / PreCompact の自動セーブと `/save_state` の手動セーブで更新される。
> 過去の会話履歴は参照せず、このファイルから状態を復元する。

last_updated: 2026-12-05T02:10:00
phase: instructions/phase/90_save_destination_check_covers_all_writes（起票済・タスク未着手）。次採番 = phase 91 / 暫定 70 / decisions 91 / 提案書 33 / idea 86
直前の完了フェーズ = **phase 89**（`decisions_archive/89_save_location_prompt_only_on_save_as.md`）
last_commit_location: worktree `claude/device-visual-inspection-084e62`（task_04 = c1c98ed6・handoff 728f6ab4）。push はユーザー。phase 90 の起票は worktree `claude/idea-80-explanation-d32a2a` で未コミット
※現在地・SHA はセッション開始時の git 実測値が正

## current
presence: away（戻る予定 未定）
focus: **phase 90 進行中（暫定 69 v0.4）。task_01 完了・コミット済（bed116e1）。task_02 は実装途中（未コミット）で、暫定 69 §5 の条項間の矛盾が見つかりユーザー判断待ち（下の next_action 先頭）。**
mode: blocked

## last_action
ts: 2026-12-05T02:10:00
who: main
summary: |
  task_02（W・K の照合と文言）: 本体 `save_plan_execution._validate_destination_overlaps` と文言キー `destination_overlaps_unsaved_child`（ja/en）は codex-implementer が実装・main が差分を確認。新規テスト `tests/test_save_destination_overlap.py` は codex-implementer（1〜8・4〜7 が空）→ codex-delegating-implementer（Sol・Luna 不使用）で 4〜7 を書き直し。
  実行: 12 件中 2 件 error（test_2・3 が公開の `ConfigService.preview_child_payloads` に無い引数 `additional_destination_paths` を渡している = テスト側の誤り・未修正）。
  発見（仕様の矛盾・spec_change_workflow の B）: 既存の子 B の source_path を A の別名保存先に選ぶと、B（上書き保存）が §5 の帰結・§8-8 に反して黙って別のパスへずれ中止しない（トリガーセットは行の順序に関わらず・キーマップは a→b の順だけ）。再現 = /private/tmp/claude-501/s/926140407934/scratchpad/order_check.py（消える可能性あり）。
result_files:
  - keyseq/application/config_service/save_plan_execution.py / keyseq/shared/i18n/locales/{ja,en}.json / tests/test_save_destination_overlap.py / instructions/phase/90_*/tasks/task_02_write_target_overlap_check.md（すべて未コミット）

## next_action
- **【ユーザー判断待ち・最優先】暫定 69 §5 の条項間の矛盾**:
  - 内容: §5 の「予約を外すとき、別名保存先として先に入れた使用済みの印は消さない」（`instructions/history/69_save_destination_check_covers_all_writes.md:123`）を task_01 がそのとおり実装した結果、既存の子 B の元のパスを A の別名保存先に選ぶと、上書き保存の B は自分の元のパスを取れず採番で `config/user/.../b.json` へずれ、中止しない。§5 の帰結（`:127-`・`:109`）と受け入れ条件 §8-8（`:157`）は「B はずれず中止」。
  - 実装の該当: 明示先を先に使用済みへ入れる `split_payloads.py:57-58`（トリガーセット・出力シーケンス）・`:353`（キーマップは付け替え時のみ）・`:313`（キーマップの明示先を処理時に追加 → 行の順序で結果が変わる）・判定 `save_path_resolution.py:18` の `can_use_path`。
  - 選択肢:
    - **A（推奨）**: 上書き保存する既存の子は、**自分の source_path を、他の子の明示先の使用済みの印より優先して取る**（ずれない）。結果として W の重複（`destination_duplicate`）で中止する。§5 の「印は消さない」は「新しい子・移す子・別名保存の子の採番に対して」と限定して書き直す（v0.5）。上書き保存どうしの共有（先の子が取り後の子がずれる）は変えない。修正 = task_01 のコードの追補（`can_use_path` か明示先の印の扱い）+ task_01 / task_02 のテスト（行の順序 2 通り・キーマップ / トリガーセット / 出力シーケンス）。根拠: §5 の帰結・§8-8 が明記・phase 89 の nearby の保存ではこの場面は中止だった（deep-reviewer の指摘 2）・ずれると B の新しいファイルが黙って作られ A が B の元のファイルを上書きする。
    - B: 現在の挙動を正とし、B は採番でずれる（中止しない）。§5 の帰結・§8-8・§4 を改訂し、ずれは task_03 の再確認（既存ファイルへのずれのときだけ確認）に任せる。ただし A が B の元ファイルを黙って上書きし、他の構成セットが B の元ファイルを共有していると中身が変わる。
  - 判断後: v0.5 に反映（decisions に記録）→ task_01 の追補（codex 実装エージェント）→ task_02 の残り（test_2・3 の引数の誤りの修正・test_6 を行の順序 2 通りへ）→ verifier → reviewer → task_01 追補と task_02 の `/task_commit` → task_03・04 を連続実行。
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
