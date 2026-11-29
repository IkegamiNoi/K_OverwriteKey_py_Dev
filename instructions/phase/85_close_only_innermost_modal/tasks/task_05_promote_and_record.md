# task_05_promote_and_record

## 目的

phase 85 の最終タスク。暫定 65 v0.9（ユーザー確定済）を正本へ昇格して凍結し、判断の履歴と台帳を閉じる（`.claude/rules/task_execution.md`「フェーズ完了時」）。フェーズ完了判定前のレビューの D11〜D15（`phase_end_review_findings.md`）を含める。
**文書のみ・コード不変**（メインが行う = `agent_selection.md` の「フェーズ末の正本反映タスク」）。

## 対象範囲（文書のみ）

### 正本 `instructions/common/spec_detail/features.md`

- §4.6「モーダルダイアログの作法」に条項を足す: 閉じる操作（暫定 65 §3.1・§3.3 の「`grab_modal` の後に登録し直さない」）/ App の終了の流れ（§3.2。v0.7 の復元の完了を待つ・v0.8 の最小化の間はモーダルでなくても流れに入る・v0.9 の Mac のメニューは押した時点で受け付けを判定）/ 選ばずに消えたダイアログの結果（§3.4）/ 待ちの後の保護（§4）/ 破棄された窓と最小化の記録（§3.5）。
- 同じ節の既存の条項の例外・注記（D12）: 「開いている間、他のウィンドウは操作できない」の例外（キーボードの窓・ライセンスの窓の ✕・App の終了の要求）/ 「開いた時点では前面化しない」の例外（閉じる操作を止めたとき）/ 「Escape は × と同じ結果」の例外（流れが閉じた窓は中止）/ ネストの③の注記（利用者の ✕ では起きない）/ 「最小化の間に開いたモーダル」との関係（流れは復元の完了を待つ）。
- §4.8「メニューの処理」（D13）: 「終了」の例外・流れの間の待ち行列の保留と再開・`discard_quit`・入口が `quit_flow.request_quit` になったこと。

### 正本 `instructions/common/spec_detail/key_input.md` §7.2（D11）

- 終了の流れが一時停止を 1 つ持つ・流れの間は `start_hook` が開始を断る・中止でその 1 つだけ外す・終了が確定したら外さない。

### `instructions/common/codebase_map.md`（D14）

- `presentation/modal.py` の節に足した関数と条項・新しい `controllers/quit_flow_controller.py`・`MenuCommandQueue` / `HookController` の口・`ask_choice` の `abort`・`DEPENDENCY_ABORTED`・`choose_split_base_dir_for_keymap_set` の戻り値。

### 凍結・記録・台帳

- 暫定 65 のヘッダを凍結に書き換え、`instructions/history/README.md` の行を凍結に。
- `.claude_data/state/decisions_archive/85_close_only_innermost_modal.md` を作り、`decisions.md` の phase 85 の節を移して索引に 1 行。
- `instructions/phase/current.md` の完了記載（次採番・完了フェーズのリンクは直近 3 件）。
- idea_59 を完了にして `instructions/backlog/INDEX_done.md` へ移す。
- idea 起票（D15）: Cmd+Q と Dock の「終了」 / グリッド編集の操作パネルのボタンがフォーカスを取られて押せない（Mac だけ）/ ダイアログが前のとき Mac のメニューバーがダイアログ側になり App の「終了」を押せない。L7（macOS で並んだ「終了」の後にタイマーからダイアログが開くと閉じるまで待つ）は decisions_archive に残る挙動として記録。
- `/refactor_check`（メトリクスは verifier・判定はメイン）。

## 読むファイル

1. `instructions/history/65_close_only_innermost_modal.md`（全体）
2. `instructions/phase/85_close_only_innermost_modal/phase_end_review_findings.md`（D11〜D15）
3. `features.md:1155-1240`・`:1410`・`key_input.md:20-40`・`codebase_map.md` の `presentation/modal.py` 節

## 含まない

- コードの変更（保留・除外の指摘を含む）
- idea_74 の着手

## 確認

- 正本の追記が暫定 65 v0.9 と食い違わない（reviewer）。行番号を写すときは今のコードで引き直す。
- `instructions/` 内のリンク先が存在する（`grep` で確認）。

## 完了条件

- 上記確認・**reviewer 採用**・`/refactor_check` の判定を完了報告に記載。
- 実機目視は不要（task_04 で完了）。
