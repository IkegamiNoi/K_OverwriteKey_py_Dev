# decisions_archive: phase 85 モーダルの間は、いちばん内側のダイアログだけを閉じられるようにする

暫定仕様先行モード（暫定 [65](../../../instructions/history/65_close_only_innermost_modal.md) v0.9・凍結）・JSON スキーマ不変・起票元 [idea_59](../../../instructions/backlog/idea_59_close_app_during_wait_window.md)。

要点: モーダルの間は、台帳の窓の閉じる操作をいちばん内側のときだけ効かせ（止めたらいちばん内側を前に出す）、App の ✕ / メニューの「終了」は「ダイアログを内側から全部閉じる → 最小化の間なら復元して完了を待つ → 未保存の確認・保存・終了」の流れ（`controllers/quit_flow_controller.py`）で進める。選ばずに消えたダイアログ（保存場所の選択・依存の確認）は「中止」を返して書き込まない。`wait_window()` の後は窓の存在を確かめる（`modal.window_alive`）。モーダルでなくても最小化の間の終了は流れに入る（v0.8）。正本 = `features.md` §4.6「モーダルダイアログの作法」・§4.8 macOS「メニューの処理」/ `key_input.md` §7.2 / `codebase_map.md`。

## タスクと実装エージェント

- task_01 閉じる操作の保護と待ちの後の保護 688b5509 / task_02 選ばずに消えたダイアログの結果 eac6fd88 / task_03 終了の流れ 1f0833bf（いずれも codex-delegating-implementer・reviewer 採用）。
- task_04 統合確認と実機目視 ebc8731e（統合レビュー → task_04a b31c1c5f / 目視で見つけた不具合 → `wm_state` の修正 51245c2b・task_04b 0e9ab2c3・task_04c 7aacd9d6 / フェーズ完了判定前のレビュー → task_04d 0e57de5c）。
- task_05 正本反映と記録 f0d0d5c4 + 本コミット / task_05_refactor 提案書 31 f7a16abb。
- refactor_check: **推奨**（M1 = `modal.py` 604 行・+121）→ 提案書 31 を task_05_refactor で実施済。

## 残る挙動・別件

- L7: macOS で、モーダルでないときに並んだ「終了」の後でタイマーからダイアログが開くと、閉じるまで待つ（受け入れ条件 9 の範囲外）。
- X1（除外）: 終了の流れの間に利用者が自分で最小化し直すと、最小化のまま確認へ進みうる（戻せば確認と保存のダイアログはある）。
- 復元の待ちの 2 秒の打ち切り・Cmd+H で隠したままの終了（D5）・OS のファイル選択の間の終了は流れの外（保証の範囲外）。
- 起票した idea: [idea_74](../../../instructions/backlog/idea_74_save_nearby_keeps_child_paths.md)（保存場所の選択で同じフォルダを選んでも子ファイルが既存の参照先のまま）・[idea_75](../../../instructions/backlog/idea_75_mac_cmd_q_dock_quit_skips_confirm.md)（Cmd+Q / Dock の終了）・[idea_76](../../../instructions/backlog/idea_76_mac_grid_editor_panel_buttons_focus.md)（Mac のグリッド編集のパネル）・[idea_77](../../../instructions/backlog/idea_77_mac_menubar_while_dialog_front.md)（Mac のメニューバー）。
- Windows の `test_minimize_grab_custody.test_repeated_restore_cancels_previous_reattach_reservation` は phase 85 の前から常に fail（`deferred_tasks.md:174`）。

---

## 2026-11-28〜 (phase 85: モーダルの間は、いちばん内側のダイアログだけを閉じられるようにする・暫定 65)

### 【起票】idea_59 の直し方（2026-11-28・ユーザー判断）
- 案 C（途中のダイアログの ✕ を効かせない）+ 案 A（`wait_window()` の後の保護）→ **採用**。案 B・D（閉じる前に内側を順に閉じる）は途中のダイアログには**除外**。暫定仕様先行モード。
- キーボードの窓・ライセンスの窓の ✕ は今のまま効かせる（ユーザー判断）。止めたときに音は鳴らさない。

### 【設計の変遷】App の終了の扱い（2026-11-28・ユーザー判断 3 回）
- v0.2: モーダルの間は App の ✕ も止める → **修正**（ユーザー: 目的は「ダイアログが変に閉じて動かなくなる」の防止で、終了自体を防ぐ必要は低い）。
- v0.3: App の ✕ はそのまま `on_close` → **除外**（Codex 敵対的レビュー 1 回目の高 1: 待っていた保存の処理が破棄後に再開し、選択ダイアログの ✕ =「既定の場所に保存」として捨てたはずの変更を書きうる。`choice_dialog.py:28`・`keymap_set_io.py:788` で確認）。
- v0.4〜: **ダイアログを内側から全部閉じてから未保存の確認・終了**（ユーザー案）→ **採用**。選ばずに消えたダイアログは「中止」を返す・確認でキャンセルしても閉じたダイアログは戻さない（いずれもユーザー判断・推奨どおり）。
- macOS のメニューの「終了」: 今はダイアログを閉じるまで終了しない（ユーザー: 意図しない動作）→ 待ち行列で待たせず `after(0)` で始める（正本 §4.8 の既知のハングを避ける）。

### 【レビュー】起票時 deep-reviewer（修正して採用）と Codex 敵対的レビュー 3 回（2026-11-28）
- deep-reviewer: protocol 未登録の 7 ダイアログの漏れ・既存ハンドラは Tcl 名で取り出せる（`grab_modal` で包む形へ）・最小化・Mac の待ち行列 → すべて反映（v0.2）。
- Codex 2 回目の 6 件（選ばずに消えた結果・再要求の重複・待ち行列を早く捨てる・フック再開・復元の完了判定→閉じてから復元・閉じたかを対象の窓で判定）・3 回目の 5 件（並んだ「終了」の統合・`start_hook` の拒否・破棄済みの預かり・窓ごとの印・予約の順）→ **すべて反映**（v0.5・v0.6）。
- **敵対的レビューは 3 回で打ち切り、v0.6 をユーザー確定**（ユーザー判断）。残る境目は task のテスト（暫定 65 §6 の 10a〜10d ほか）と目視で押さえる。

### 【task_01】ダイアログの閉じる操作と待ちの後の保護（2026-11-28）
- 実装 = `codex-delegating-implementer`（目安: 本体 6 ファイル）。**サブエージェント使用あり**（Luna high に `tests_ui/test_modal_close_guard.py` の作成を委任・Codex の自己申告）。
- 既存テスト 2 件（Escape と元の閉じ方の同一性）の比較相手を `modal._original_close_commands` へ → **修正して採用**（メインが数行で修正・趣旨不変）。
- reviewer 採用。任意の 2 点（`_protect_modal_close` の `TclError` の吸収が Python の元ハンドラの中まで及ぶ・`modal` の import の重複）は**保留**（完了を妨げない。必要なら後続タスクのついでに）。

### 【task_02】選ばずに消えたダイアログの結果（2026-11-29）
- 洗い出し（codex-explorer + メインの直読み）: 要対処 = 保存場所の選択・依存の確認の 2 件のみ。**調査エージェントは保存場所の選択の ✕（`""`）を「中止」と誤判定**していた（実際は既定の場所に保存して続ける・`keymap_set_io.py:135-170`）→ 直読みで是正（裏取りルールの実例）。Welcome は初回起動中に App が未表示・メニュー未構築のため対象外。
- 実装 = `codex-delegating-implementer`（サブエージェント使用あり・自己申告）。`ask_choice` の引数の完全一致の検査（`test_config_io_characterization_keymap_set_startup.py` の `_SPLIT_BASE_DIR_CHOICE_KWARGS`）に `abort` を足す追随をメインが 1 行で → **修正して採用**。
- reviewer 採用。軽微 1（新しいテストクラスが `if __name__` の後ろ）はメインが移動。

### 【task_03】App の終了の流れ（2026-11-29）
- 実装 = `codex-delegating-implementer`（サブエージェント使用あり・自己申告）。新規 `controllers/quit_flow_controller.py`（130 行）。
- reviewer 完了可。指摘 M1（流れの途中に並んだ「終了」がキャンセル後に走る）は**暫定 65 §3.2 の 1 の明文に反する**ため**修正して採用**（`_abort` で `resume` の前に `discard_quit`）。M2（`hold_for_quit` の印を一時停止の後に）・T1（`on_close` の例外のテスト）も採用。修正 = `codex-implementer`。既存の新規テスト 1 件の偽物の `on_close` を「確定」の場面に揃える追随はメイン。
- `test_minimize_grab_custody` の 2 件（b1・deep_transient の最小化から戻した後の `focus_get` が `None`）が 3 回とも落ちた → task_02 の基準 eac6fd88 でも同じく落ち、画面がロック中（`CGSSessionScreenIsLocked = true`）だった → **環境要因と判定**（今回の変更ではない）。ロックを解いて task_04 で流し直す。

### 【task_04 / task_04a】統合レビューの指摘の採否と修正（2026-11-29）
- ユーザー判断「推奨どおり採る」: C1・C2・M1・L1・L3 + テスト M2 (a)(b) を task_04a で修正して採用 / M2 (c)(d)(e) は目視へ / L2・L4・L5 は保留 / L6・L7・L8 は除外（L7 = macOS で並んだ「終了」の後にタイマーからダイアログが開くと閉じるまで待つ、は残る挙動として記録）。一覧は `instructions/phase/85_close_only_innermost_modal/task04_review_findings.md`。
- 実装 = `codex-delegating-implementer`（目安: テスト 4 ファイル）。**サブエージェント使用あり**（テストの追加を委任・Codex の自己申告・実測なし）。
- 検証: 画面のロックが解けた状態で `test_minimize_grab_custody` 39 件が pass → task_03 の 2 件の失敗は**環境要因で確定**。
- reviewer 完了可。参考 3 点（観測の条件式の重複・M2 (b) が印と破棄を区別しない・`window_alive.assert_called_once_with` の壊れやすさ）は**保留**（完了を妨げない）。
- **Mac 実機目視の不具合（2026-11-29）**: モーダルを開いたまま App の ✕ / メニューの終了 → `_restore` の `self.app.state()` が `TypeError`（App の `state` は `AppState`・`app.py:260` が Tk の `state()` を覆う）→ 中止し、ダイアログが閉じるだけで終了へ進まない。テストの偽物の App が `state` を呼べる Mock だったため見逃した。→ `wm_state()` に直し、偽物を `state=object()` に揃え、本物の App で流れを通すテストを追加（メインが数行で修正・verifier pass・reviewer 完了可・衝突はほかに無し）。
- **Dock の「終了」で未保存の確認が出ずに終わる**（ユーザーの目視）: Cmd+Q と同じ `tk::mac::Quit` の経路で、暫定 65 §7 のスコープ外（既存の欠陥）。task_05 で起票する idea（Cmd+Q）に Dock の終了も含める。
- **暫定 65 v0.7（ユーザー判断 2026-11-29「A で進めて」）**: Mac の目視で、最小化から終了すると最初の未保存の確認は出るが、子ファイルの保存の確認のダイアログが最小化の扱いに巻き込まれた。見立て（未確認・目視で確かめる）= `_restore` が `deiconify` の完了を待たずに `_confirm` へ進み、`<Map>` で解ける最小化の印（`modal.py:396-399`）が残ったまま台帳のダイアログが開く。→ 案 A（§3.2 の 3 を「復元の完了〔`iconic` でない + 最小化の印が解けた〕を待つ・約 2 秒で打ち切り」に改訂）を採用。案 B（ダイアログ側で最小化の扱いを避ける）は範囲が広がるため不採用。修正は task_04b。
- **グリッド編集で操作パネルのボタンがグリッド側にフォーカスを取られて押せない（Mac）**: phase 85 より前のコードでも同じ（ユーザーの目視）→ 既存の欠陥。本フェーズでは直さず、task_05 で idea 起票。
- 目視の手順 8（最小化してタスクバー / Dock から閉じる）は Mac の Dock に「終了」しか出ないため、Mac では「最小化 → Cmd+Tab → メニューバーの終了」で代える。
- **task_04b**: 実装 = `codex-implementer`（本体 2・テスト 1）。verifier pass。reviewer = 本体採用・追加テスト 2 件は修正前のコードでも通る（呼ばれたことしか見ていない）→ **修正して採用**（メインが「待ちの間は呼ばれない」を足し、修正を一時的に外すと 2 件とも落ちることを verifier で確認）。`modal.app_minimized()` の置き場所（定数の間）をメインが整えた。
- **暫定 65 v0.8（ユーザー判断 2026-11-29「v0.8 で進めて」）**: 一時的な DEBUG85 のログ（ユーザーの Mac 目視・未保存 → 最小化 → メニューの終了 → yes → 子ファイルの保存のダイアログが消える）で、`DEBUG85 restore` が出ず、子のダイアログが `minimized=True` で開いていた → **原因はモーダルでない間の終了が流れに入らず、最小化のまま `on_close` へ進むこと**（v0.7 の見立て「復元の完了を待たない」は外れ）。→ §3.2 の受け付けに「モーダルでなくても App が `iconic` なら流れに入る」を足す。task_04b の待ちは残す（この経路で使う）。一時的なログは削除済み（コミットしていない）。修正は task_04c。
- **Mac でダイアログが前にあるとメニューバーがダイアログ側のものになり、App の「終了」を押せない**（ユーザーの目視）: 既存の挙動 → task_05 で idea。目視の手順 9（ダイアログを開いたままメニューの終了）は Mac では行えない（Windows はメニューが App の窓にあるため対象外）。
- **task_04c**: 実装 = `codex-implementer`（本体 1・テスト 1）。verifier pass。reviewer 完了可（参考: 最小化の間の終了が中止になる経路の専用テストは無い〔`_abort` は他で検証済み〕・Windows でも最小化から終了するといったん復元する〔v0.8 は OS を限定しない・仕様どおり〕）→ **採用**。
- **Mac 開発実行の目視（2026-11-29・ユーザー）**: アクションの追加ダイアログを開いたままのメニューの終了・✕ = OK（task_04 の wm_state の修正後）。未保存 → 最小化 → Cmd+Tab → メニューの終了 → App が戻り、子ファイルの保存のダイアログから保存して終了 = OK（task_04c の後）。手順 9 は Mac では不可（メニューバーがダイアログ側）。
- **Mac 開発実行の目視の追加（2026-11-29・ユーザー）**: 手順 4（入れ子を開いたまま ✕ → キャンセルで App が残りダイアログは閉じたまま）・5（流れと確認の間はフックが止まる）・6（アプリの「保存場所の選択」を開いたまま ✕）= OK。1・2・3・11 は修正の前の確認で OK（以後の修正は §3.1 の判定に触れていない）。OS のファイル保存の画面（`filedialog.asksaveasfilename`）の間は ✕・終了が反応せず、閉じた後に届く = 既存の Mac の挙動（本フェーズの対象外）。
- **idea_74 起票（2026-11-29・ユーザー「別途修正の必要がある」）**: 「保存場所の選択」で「構成セットと同じフォルダ」を選んでも子ファイルが既存の参照先のまま（既存の欠陥・phase 85 の変更は中止の分岐のみ）。次採番 idea 75。
- **Mac `.app` と Windows 開発実行の目視（2026-11-29・ユーザー）**: 提示どおり OK（Windows の 8 = タスクバーから閉じる・9 = ダイアログを開いたままメニューの終了を含む）。Windows ではグリッド編集の操作パネルのボタンを押せた → グリッドのフォーカスの件は **Mac だけ**（task_05 の idea に明記）。Windows の tests_ui の通しはユーザーが後で報告。
- **フェーズ完了判定前のレビュー（2026-11-29）**: deep-reviewer = 完了可（高なし）/ codex-adversarial-reviewer = needs-attention（high 1・medium 2）。一覧 = `instructions/phase/85_close_only_innermost_modal/phase_end_review_findings.md`。ユーザー判断「他は推奨で良い」: X2・X3 + 暫定 65 の文言 D1〜D3（v0.9）+ phase.md の版 = task_04d で修正して採用 / D11〜D15 = task_05 / D4〜D7・D9 保留 / D8 除外 / D10 は /refactor_check。**X1**（確認の直前に最小化し直されると最小化のまま確認へ）= ユーザー「利用者が自分で最小化したなら戻せばダイアログがある・問題はシステムが消すこと」→ **除外（ユーザー確定 2026-11-29「除外で確定」）**（メインの説明: システム起因で残るのは 2 秒の打ち切り・Cmd+H〔D5〕・Cmd+Q / Dock のみ。「戻せば表示される」は未確認）。
- **task_04d**: 実装 = `codex-implementer`（本体 2・テスト 3）。メインが暫定 65 v0.9（§3.2 の macOS のメニュー・フックの外す時点・§6 の 11・:41 の文言）と phase.md の版。reviewer 完了可（参考: :41 の文言を v0.9 に揃える → メインが反映）。verifier: 追加テスト 1 件がテストの作り（偽物の `stop_hook` が効いたまま `release_for_quit` → 開始し直しで同じ例外）で error → **メインがテストを修正**（開始し直しは偽物の `start_hook` で 1 回を確かめる）・X3 を外すと落ちることを verifier で確認 → 採用。
- **task_04 完了（2026-11-29）**: 統合の検証（Mac の関連 tests_ui・tests・smoke pass / Windows の tests_ui の通しは `test_minimize_grab_custody` の 1 件だけ fail = phase 85 の前の `b4ce91e3^` でも fail する既存の不具合〔`deferred_tasks.md:174` に追記〕）・統合レビュー 2 本と task_04a・目視（Mac 開発実行・`.app`・Windows）とその不具合の修正（wm_state・task_04b・04c）・フェーズ完了判定前のレビュー 2 本と task_04d。
- **/refactor_check（2026-11-29）**: M1 該当（`modal.py` 604 行・+121）→ リファクタ推奨・提案書 31。ユーザー「このフェーズで」→ task_05_refactor（`presentation/modal/` パッケージ = `state.py`・`modal.py`・`minimize_custody.py`・`__init__.py` は公開名の再輸出のみ。テストの非公開への参照は `modal.state` / `modal.modal` / `modal.minimize_custody` へ向け直し、grep 0 件を終了条件にする）。M6 の参考（`quit_flow_controller.py` の `100` の直値 4 か所）は対象外。
- **task_05_refactor（2026-11-29）**: 実装 = `codex-delegating-implementer`（Sol 単独・サブエージェントは起動されず＝自己申告）。`presentation/modal/` = `__init__.py` 30 行・`state.py` 24・`modal.py` 320・`minimize_custody.py` 266。import は `minimize_custody` → `modal.resolve_grab_holder` の一方向。Codex がタスク定義の 7 ファイル外の `test_modal_app_foreground.py`（8 か所）も向け直した → 採用（reviewer が patch 先を照合）。reviewer 修正要 = 別名・変数名の patch で grep に漏れた 3 ファイル 5 か所（`test_keymap_set_save_abort.py`・`test_config_io_characterization.py`・`test_child_save_dialog.py`）→ **メインが向け直して採用**。verifier: 関連 tests_ui 15 + 4 モジュール・tests 2288・smoke pass。`test_child_save_dialog` の stderr の `_FakeSaveDialog ... 'attributes'` は HEAD でも同じ（既存）。
- **Windows の tests_ui 通し（2026-11-29・verifier）**: 1463 件・失敗 1（`test_minimize_grab_custody` の `test_repeated_restore_cancels_previous_reattach_reservation`・232 行目）。phase 85 着手前の b4ce91e3 でも再現 → **既存の失敗**（phase 85 の変更ではない）。計測で原因 = Windows では deiconify の後の `update()` が約 0.6〜0.7 秒かかり、その中で 300ms の付け直しの予約が実行済みになる（本体は正しい）。ユーザー判断「修正を依頼」→ テストの中だけ `_REATTACH_DELAY_MS` を 60_000 に差し替え（1 行・`codex-implementer`）。verifier = モジュール 39 件 × 2 回 pass。reviewer 採用（参考: 2 本目の予約は Tk 側に残るが App の破棄で消える・`_restore_and_wait_for_transients` は付け直しの実行を確かめていない → 保留）。
