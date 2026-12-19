# decisions_archive: phase 116 子の新しい保存先をまだ記録していない親も、未解消として確かめる

暫定仕様先行モード（暫定 [81](../../../instructions/history/81_unrecorded_child_ref_on_skip.md)・最終 v0.3・凍結）・presentation のみ（`config_io/` の `keymap_set_deferred_parents.py`・`keymap_set_io.py`・`trigger_set_file_io.py`・`sequence_file_io.py`・`keymap_file_io.py`・locales 3 言語）+ テスト・保存の形は不変・起票元 = [idea_99](../../../instructions/backlog/idea_99_unrecorded_child_ref_on_skip.md)（phase 115 の後のユーザーの実機確認で見つかった穴）。
正本 = `spec_detail/data_schema/5_08_06_dependency_index.md` の「見送りの持ち越しと、保存確認での確認」・`5_08_07_individual_save.md`（直接の親を未保存にする項）。

要点: 個別保存・個別読込で子の参照先が変わり直接の親の記録がずれたとき（トリガー一覧の保存・別名保存・個別読込 → キーマップ／出力シーケンスの保存・別名保存・個別読込 → トリガーセット／キーマップの個別保存で共有のトリガーセットの保存先が変わった → 保存しなかったメンバー）、その親を phase 115 の未解消に加える。保存一覧で「保存しない」にすると、保存確認の後に「続ける / やめる」が出る。共有のトリガーセットは覚えたメンバーのうち一覧が未保存の人が 1 人でもいれば解けず、個別読込で共有に加わったメンバーを足す。確認の本文は「子ファイルの新しい参照先をまだ記録していません」。

## 判断と経緯

### 【起票】（2026-12-19〜20）
- ユーザーの実機確認: トリガー一覧を別名保存 → 終了 → 保存確認で「はい」→ 一覧で keymaps/ のファイルを「保存しない」→ 確認が出ずに終了。phase 115 は依存確認（4 択）の見送りだけを対象にし、一覧の「保存しない」は意図して外していた（idea_82 の文面どおりに狭く組んだ・確定前の説明で線引きをはっきり示さなかった）。ユーザー判断で、経路を問わず確かめる新しいフェーズとして直す。
- 起票時 deep-reviewer = 修正して採用（H1 = キーマップの個別保存の経路の取りこぼし〔実測で確認〕・M1 = 刈り取りを増やす・M2・M3・M4・L1〜L5）。**ユーザー判断: M2 = 個別読込も対象にして確認の本文を変える**（推奨は外すだった）・ほかは推奨どおり → v0.2。
- Codex 敵対的 = needs-attention（3 件）。ユーザー判断: high（共有一覧のメンバーが別の一覧へ離れると、代表 1 人の判定で誤って解ける・phase 115 からの穴）= メンバー全員で見る形へ直す／medium 2 件（記録済みのパスへの読み戻し・同じパスへの別名保存で不要な確認が出る）= 既知の限界として保留 → v0.3・ユーザー確定。
- 前回の書き換えで §3-5 が消え §3-6 の番号が崩れていたのを、再開時に直した（perl の置換で `$16` が `$1` + 「6」と読まれなかった）。
- `/phase_start` の整合確認（reviewer）= 採用（locales のパスと行範囲を修正）。
- ユーザーが task の連続実行を許可（Codex が使えないときは待つ）。

### 【task_01】（2026-12-20）
- 量の目安（本体 6 ファイル以上）で `codex-delegating-implementer`。**1 回目は Codex の利用上限で開始直後に失敗**（02:17・復旧 04:39）→ ユーザー指示どおり待ってから再実行。**サブエージェントは起動された**（rollout 実測: Sol が主・Luna の `thread_source: subagent` 1 本）。
- reviewer = 修正して採用（テスト 2 件の不足: 個別読込で別のパス・キーマップの個別保存で保存先が変わらない）→ Codex が追加。verifier: 新規 7・確認 22・関連 50・特性 62・保存確認 12・tests 2669・smoke OK。

### 【task_02 の完了判定・task_01b】（2026-12-20）
- deep-reviewer = 完了可（ユーザーの再現の流れで確認が出ることを経路で追って確認・M1・M2・L1〜L6）。Codex 敵対的 = needs-attention（high 1・medium 1）。
- ユーザー判断（結合テストも足す）: Codex high（個別読込で共有に加わったメンバーが覚えたメンバーに入らず、元のメンバーを削除すると誤って解ける・実測で確認）・deep L3（解けた項で表示名・覚える処理が落ちる）・deep M1（本物の保存を通す結合テスト）を task_01b で直す／L1（codebase_map）・L2（正本の「見送った時点のメンバー」→「加えた時点」・共有一覧の判定の重複を 1 か所へ）を文書で直す／**保留**: Codex medium（ダイアログ中にキーマップが切り替わると別の一覧を加える）・deep M2（キーマップの個別保存の検出が浅いコピーと保存先の直書きの前提に頼る）・L4（出力シーケンスの保存先比較の重複）・L5（意味のない差し替え）・L6（出力シーケンスの初回保存・メンバーが別の一覧を読んで保存する流れが未テスト）。
- task_01b: `codex-implementer`。reviewer = 修正要（結合テストの確認が別の ask_choice でも通る）。**メインの診断で、結合テストは `ask_choice` を丸ごと差し替えたため最初の「保存先の確認」にも差し替えの値が返り、保存そのものが中止されて両方とも偽になっていた（「保存しない」側は見かけだけ通っていた）** → Codex が問いかけを choices の id で答え分ける形へ直し、さらにメインが一覧の差し替えの戻り値を本物の形（`{(種類, キー): (操作, 保存先)}`）へ直した（`SavePlan` を返していて保存の中で落ちていた）。verifier: 特性 63・確認と新規 31・tests 2669 OK。
- 全体テスト（Mac・task_01b の前）: compile clean / tests 2669 OK（skip 36）/ smoke OK / tests_ui 111 モジュール = 既知の失敗（`test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` の止まり・`test_keymap_set_history_flow` 1・`test_preset_manager_range_drag` 1・`test_action_dialog_control` 3）+ **既知でない `test_minimize_grab_custody` のフォーカス 2 件**（単独でも再現・実行時は画面がロック中〔`CGSSessionScreenIsLocked` = true〕・phase 116 の変更〔config_io〕とは無関係の見込み。ロック解除後に未再確認）。
- 【/refactor_check】**不要**（計測は verifier。M1 = 最大 `keymap_set_io.py` 527 行・+9 / M2・M4・M5・M6 = 該当なし / M3 = 境界: 子の保存先の比較 `canonical_path(prev) != canonical_path(cur)` が `keymap_file_io._path_changed`・`trigger_set_file_io._path_changed`・`sequence_file_io` の保存と読込の 4 か所〔このフェーズで読込を追加・前が空なら変わったとする分岐付き〕。定性材料に当たらず不要に倒し、`deferred_tasks.md` へ 1 行）

## 残件

- 実機目視（Windows / macOS・phase 115 の残件とまとめて）: ユーザーの再現の流れ（トリガー一覧を別名保存 → 保存確認で「はい」→ 一覧でキーマップを「保存しない」）で確認が出る・新しい文言・既定 / Enter / × / Esc が「やめる」。
- Windows での全体テスト。
- `test_minimize_grab_custody` のフォーカス 2 件を、画面のロックを解いた状態で再確認する。
- 保留したレビューの指摘（上の「保留」）と既知の限界 2 つ（正本に記載）。
