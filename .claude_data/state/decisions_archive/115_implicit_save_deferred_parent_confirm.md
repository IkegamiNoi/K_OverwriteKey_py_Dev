# decisions_archive: phase 115 暗黙の保存で親の保存を見送ったら、続けるかを確かめる

暫定仕様先行モード（暫定 [80](../../../instructions/history/80_implicit_save_deferred_parent_confirm.md)・最終 v0.4・凍結）・presentation のみ（`config_io/keymap_set_io.py`・locales 3 言語）+ テスト・保存の形は不変・起票元 = [idea_82](../../../instructions/backlog/idea_82_implicit_save_deferred_parent_refs.md)。
正本 = `spec_detail/data_schema/5_08_06_dependency_index.md` の deferred index の項「見送りの持ち越しと、保存確認での確認」。

要点: どの保存で見送っても、見送った親を未解消として持ち越す（トリガーセットは見送った時点のメンバー全員で追う）。保存確認から走った保存のあとに未解消が残っていれば「続ける / やめる」（既定・×・Esc は「やめる」・`choice_dialog.ask_choice`）を出し、名前（保存先）を並べる。「やめる」なら操作を中止して保存の完了と見送りの通知を出し直す。解けるのは親が未保存でなくなった・消えた・画面のデータ全体を置き換えたときだけ。

## 判断と経緯

### 【起票】（2026-12-19）
- ユーザー判断: idea_82 の案2（続けるかを確かめる）・暫定仕様先行モード。
- 監査（codex-explorer・主要点を実測で裏取り）: 保存確認の呼び出し元 8 か所。未使用ファイルの整理・参照元の掃除は保存のあとにデータを置き換えないので対象外（整理は画面のデータから守るファイルを集める）。キーボード配列の変更の前に保存は走らない（`data_schema.md:244` と食い違い・範囲外）。
- 起票時 deep-reviewer = 修正して採用（9 件。誰を「保存しない」にするかの取り違え〔親が正〕を含め 1〜7 を反映）→ v0.2。
- ユーザー判断: 見送った親の名前を**並べる**（提案は並べないだった）・既定ボタンは「いいえ」→ v0.3。
- Codex 敵対的 = needs-attention（5 件）。ユーザー判断: 1 = **見送りを持ち越す**（2 回目の保存では子の保存先が変わらず依存確認が出ないため・`save_plan_execution.py:465-466` で実測）/ 2・3・5 = 推奨どおり（重複は種類とキー・保存先を添える / Windows の yes-no では Esc・×が効かないので `ask_choice` / 「やめる」で通知を出し直す）/ 4 = 理由を直してスコープ外 → v0.4・ユーザー確定。
- `/phase_start` の整合確認（reviewer）= 修正して採用（実機目視と `data_schema.md:244` を task_02 に・`app.py` を読むファイルに）。

### 【task_01】（2026-12-19）
- `codex-implementer`（Luna high・単独）。1 回目はテストを書き終える前に止まり、再開で残りと 2 点の修正（行の書式キー `deferred_parent_row`・トリガーセットの名前は代表キーマップの label）。
- 実測で本体の不具合 1 件（`dict.update` にタプルを渡し未解消が崩れる）とテストの不備 1 件（偽の App に `patch.object`）→ メインが数行で修正。
- reviewer = 採用。任意の指摘のテスト（トリガーセットの解消・履歴の失敗の出し直し・同 label 2 行）をユーザー判断で追加。

### 【task_02 の完了判定・task_01b】（2026-12-19）
- deep-reviewer = 修正要（軽微・8 件）・Codex 敵対的 = needs-attention（high 1・medium 2）。
- ユーザー判断（推奨どおり）: A 共有トリガーセットをメンバー全員の id で追う（代表の削除で黙って解けるのを防ぐ・Codex high / deep 4）・B 保存が成功するたびに追加の前に刈り取る（deep 1）・C 持ち越しだけでも出し直す通知に見送りの文を入れる（Codex 3 / deep 3・実測で食い違いを確認）・D 正本の見出しを「どの保存で見送っても持ち越し、確かめるのは保存確認」へ（deep 2・メインが正本で）・E `ask_choice` の既定・cancel の assert。**保留**: キーマップの id の再利用で誤った確認が出る（Codex 2・失われる向きではない・正本に既知の限界として記載）・置き換え中の例外で古いキーが残る（deep 6）・本物の保存を通す結合テストと経路ごとのテスト（deep 5）。
- task_01b: `codex-delegating-implementer`（目安「既存のテストの期待値を変える」で delegating）。**サブエージェントは起動された**（rollout 実測: Sol が主・Luna の `thread_source: subagent` が 1 本）。reviewer = 採用（参考 3: 最初に残っている 1 人だけで解決を判定する余地・種類が混在する通知と 2 項目にまたがる統合のテスト・三項式の読みにくさ → 保留）。
- features.md には保存確認の総論の節が無いため、正本は §5.8.6 だけに置いた（phase.md の「features.md を更新」は不要と判断・deep 7）。
- 全体テスト（Mac・task_01b の前）: compile clean / tests 2668 OK（skip 36）/ tests_ui 111 モジュール 1757 件・失敗 2 モジュール = 既知（`test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` の `test_load_and_import_keep_trigger_set_state_synchronized` 1。phase 114 と同じ）/ smoke OK。task_01b の後: 新規 tests_ui 18 OK・test_per_keymap_bulk_save + test_app_on_close 50 OK・特性テストの保存確認 12 OK・tests 2669 OK（skip 36）。
- 【/refactor_check】**推奨** → [提案書 38](../../../instructions/modified_proposal/38_refactor_deferred_parent_tracker.md)（`keymap_set_io.py` 598 行・+106 = M1 境界・M3 境界〔トリガーセットの表示名の組み立て 4 か所目〕・責務 3 つ以上。見送りの持ち越しを兄弟モジュールへ）。M3 の残りは `deferred_tasks.md` へ。
- ユーザー判断: 提案書 38 は **phase 115 内で実施** = task_03_refactor_deferred_parent_tracker（`codex-implementer`・`keymap_set_io.py` 598 → 518 行・新 `keymap_set_deferred_parents.py` 101 行・テストは参照先の付け替え 27 か所）。reviewer = 採用（挙動は HEAD と一致）。verifier: 新規 tests_ui 18・関連 50・特性テストの保存確認 12・tests 2669（skip 36）・smoke OK（移動前と同じ件数）。codebase_map に 1 行。

## 残件

- 実機目視（Windows / macOS）: 確認の既定が「やめる」で、Enter・×・Esc のどれでも操作が中止される。名前（保存先）の並び。
- Windows での全体テスト。
- 保留したレビューの指摘（上の「保留」）。
- 気づいた点（範囲外）: `data_schema.md:244` は暗黙の保存に「キーボード配列の変更」を挙げるが、その前に保存は走らない。インポートの保存確認の操作名が英語の固定文字列 `"Import"`（`keymap_set_io.py` の `import_config`）のまま、新しい確認の本文にも入る。
- 保存が成功したときに出し直す文の中身（完了文）を確かめる assert は無い（履歴の失敗と持ち越しの通知は確かめている）。
