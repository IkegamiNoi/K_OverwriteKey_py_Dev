# phase.md

## フェーズ名

キーの取得中にフックの開始を受け付けない（hook_start_during_capture）

## フェーズの目的

キーの取得・キーボードUI の編集などでフックを一時停止している間（`hook_suspend_count > 0`）は、**フックの開始ボタンを無効にし、開始の共通の入口 `start_hook` でも開始を断る**。取得のための打鍵がフックに流れて実行・送信されるのを防ぐ。一時停止がすべて解けたら、今までどおり元の状態へ戻す（`resume_hook_after_dialog`）。

**対象レイヤ = presentation のみ（`controllers/hook_controller.py`）。保存の形・domain / application・文言は変えない。OS 差なし。**

- 起票元: [idea_48](../../backlog/idea_48_hook_resume_during_key_capture.md)（2026-10-16 暫定 44 の Codex 敵対的レビューから分離）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（`hook_controller.py` 1 か所 + テスト + 正本 `key_input.md` §7.2 の 1 項）。番号対応: phase 112 / 暫定なし / decisions 112。

## 確定（ユーザー 2026-12-19）

- 一時停止中の開始は**受け付けない**（「取得の後に開始する」「取得を終えて開始する」案は採らない）。
- 断る場所は 2 つ: 開始ボタン（詳細表示・簡易表示）を無効にする / `start_hook` が一時停止中は何もせず戻る（ボタン以外の経路の安全網。案内は出さない）。
- 一時停止がすべて解けたら、元の状態へ戻す動き（止める前に動いていたら開始）は変えない。`resume_hook_after_dialog` は数を 0 にしてから `start_hook` を呼ぶので断られない。
- ボタンを無効にするのはフックが止まっていて一時停止中のときだけ（フック動作中の停止ボタンは無効にしない）。
- 対象は一時停止のすべて（モーダルのダイアログ・ヘルプの絞り込み欄・終了の流れ〔`hold_for_quit`〕を含む）。モーダルの間やヘルプの絞り込み欄にフォーカスがある間、メイン窓の開始ボタンが灰色になる（受容）。

## スコープ

### 含む

- `keyseq/presentation/controllers/hook_controller.py`（`start_hook` の拒否・`sync_hook_toggle_buttons` の無効化・一時停止の開始 / 解除でのボタンの同期）
- テスト（tests_ui。一時停止中の開始ボタンの状態・`start_hook` の拒否・解除後の復帰）
- 正本 `key_input.md` §7.2 の 1 項と、同節の終了の流れの項（36-37 行）の括弧書きの理由の書き換え・`features.md` §4.5「UI 編集中はフックを停止する」への 1 句（task_01）

### 含まない（後送り）

- 取得中の IME（phase 60 で扱い済み）
- 一時停止中の「取得の後に開始する」予約
- 一時停止の仕組み（数の数え方・ネスト）の変更

## このフェーズで読むファイル

1. `instructions/common/spec_detail/key_input.md:22-38`（§7.2 フックの停止制御）
2. `keyseq/presentation/controllers/hook_controller.py:40-56`・`66-145`・`156-231`
3. `keyseq/presentation/controllers/key_capture.py:70-90`（#1 の一時停止）・`keyseq/presentation/keyboard_window.py:600-620`（#7 の一時停止）
4. 既存のテストで一時停止・ボタンに触るもの（`tests_ui/test_capture_hook_entries.py` ほか。task_02 の起票時に期待値の変わるものを洗う）

## タスク

- task_01: 正本 `key_input.md` §7.2 に「一時停止中はフックの開始を断る（ボタンの無効化・`start_hook` の拒否）」を足し、終了の流れの項（36-37 行）の「一時停止の数は遅れて来る再開しか止めないため」を新しい規定に合わせて書き換え、`features.md` §4.5 に 1 句足す（メインセッション・実装の前）
- task_02: `hook_controller.py` で開始を断り・ボタンを無効にし、テストを足す（`codex-implementer`）。フックが止まっていた状態で一時停止 → 解除したとき（`resume_hook_after_dialog` の `was_on` が偽の経路・今はボタンを同期しない）にボタンが有効へ戻るテストと、フックが止まっていた状態で一時停止したとき（`suspend_hook_for_dialog` が `stop_hook` を通らない経路）にボタンが無効になるテストを必須にする
- task_02b: 最後の解除で再開が例外でも開始ボタンを有効に戻す（完了判定レビューの指摘・`codex-implementer`）
- task_03: 締め（`decisions_archive/112_hook_start_during_capture.md`・`decisions.md`「アーカイブ索引」・`current.md`・idea_48 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Windows の全体テスト・実機目視は残件に書く）

## レビュー方針

- 一時停止中（取得・キーボードUI の編集・ダイアログ）は開始ボタンが無効で、`start_hook` を直接呼んでもフックが動かないこと
- 一時停止が解けると、止める前の状態へ戻り、ボタンが有効に戻ること（ネストでは最後の解除まで無効のまま）
- 終了の流れ（`hold_for_quit` / `release_for_quit`）・フック動作中の停止ボタン・キーマップ一時停止ボタンの動きを変えていないこと
