# decisions_archive: phase 93 保存後も読まれるディスク上の参照を照合で守る

暫定仕様先行モード（暫定 72 v0.8・凍結）・JSON スキーマ不変（runtime の内部キー `_vacated_paths` を追加・永続化しない）・起票元 = [idea_84](../../../instructions/backlog/idea_84_individual_save_as_old_parent_path_protection.md)（R2・R5・R7・R8 を含む）。

要点: 子を個別に別名保存した後、ディスク上の親が指し続ける古いパスへ別の子が書くのを止める。保存のたびに根（構成セットの保存 = 保存先 + 書く payload / 個別保存 = ディスク上の開いている構成セット）から再読込と同じ参照の鎖を辿り、書き込みで中身が変わらないファイルに記録された参照 D を求める（`disk_reference_chain.py`）。古い参照かは runtime 全体で 1 つ持つ離れたパスの一覧 V（`vacated_paths.py`）で判定し、実際に書く先が D の参照に当たるとき (a) V* に無い・(b) 同じ種類の自分の元ファイルへの上書き、を満たすときだけ通す（`disk_reference_check.py`）。1 段の補い `_save_as_sources_with_unsaved_parents` は削除。UX は不変。正本 = `data_schema/5_08_02`・`5_08_03`・`5_08_07`・`5_08_10`・`codebase_map.md`。残件 = §5.8.3 の既知の制約・[deferred_tasks](../../../instructions/backlog/deferred_tasks.md)「保存先の照合・予約」の phase 93 の行。

## 判断の経緯


### 【暫定 72】方向性と判定方式（2026-12-07・ユーザー判断）
- 直し方: 「親も同時に保存させる」（UX 変更）→ **除外** / ディスク上の参照を守る → **採用**。
- ディスク上の参照の把握: runtime に親ごとの参照先を記録 → **除外**（更新箇所が散る）/ 保存時にディスクを辿る → **採用**。
- 古い参照の持ち主: v0.2 = 行の位置・キーマップ ID で対応づけ（Codex 指摘 2・4・5・6 で漏れ）→ v0.3〜v0.4 = 子ごとの「移る前のパス」（削除・読み直し・旧形式・親の重複で漏れ）→ **v0.5 で runtime 全体の「離れたパス」V（離れたパス・種類・親のファイル）に切り替え・採用**。
  代償として元のパスへ戻す保存は親を保存するまで止まる（既知の制約として受け入れ）。
- §4 の 3 点（理由キー `destination_overlaps_disk_reference` の新設 / `_save_as_sources_with_unsaved_parents` の削除 / 採番が古いパスに当たれば中止）→ **推奨どおり採用**。
- 保存の途中の失敗 → **既知の制約**（今の best-effort と同じ・同じ保存の中の引き渡しは今どおり通す）。
- Codex 敵対的レビュー v0.5 の X1〜X5（V に足す時の漏れ・リンクの判定・掃除が早すぎる）は判断不要の修正として v0.6 に反映。v0.6 は追加レビューなしで確定（ユーザー判断 2026-12-07・残るリスクは呼び出し箇所の数え上げで、タスクのレビューと verifier で拾う）。

### 【task_01】保存後の参照の鎖と D（2026-12-07・reviewer 採用）
- 置き場: `reference_scan.py` と共有せず新規 `disk_reference_chain.py` → **採用**（reference_scan は整理用でパスの集合だけを返す。解決規則は `resolve_config_path` = `_resolve_config_relative_path` で同じ）。
- 実装は codex-implementer（Luna 単独）。初回の差分でメインが 4 点（payload の親の参照を D に入れていた・違う種類の書くファイルでディスクを読んでいた・read_files に payload が無い・不要分岐）を差し戻し → 修正して採用。テストの期待値 1 件（参照 10 → 7）と contracts の登録はメインが修正。
- reviewer の任意指摘: 確認 6 の補強（両方の種類で読まれること）はメインが反映。持ち越し 2 点 →
  - 根が書く先に当たる場合の payload 置き換えを個別保存で適用していない（今は個別保存が根を書かないので実害なし）→ **task_03 で根が書く先になる経路が無いことを確かめる**。
  - 違う種類の書くファイルも `read_files` に入る → **task_02 の掃除の前提として採用**（そのファイルは書き換わるので古い参照は残らない）。

### 【task_02】離れたパスの記録 V（2026-12-07・reviewer 採用）
- 実装は codex-delegating-implementer（Sol medium・サブエージェント Luna high 2 つ起動と自己申告・未実測）。メインが 3 点差し戻し: 行の削除を apply 前の写しで比べる（その場で書き換える呼び出し元のため）/ presentation の内部モジュール直接 import → ConfigService の委譲メソッド経由（phase 12 の公開面）/ 構成セットの保存で渡すパス。3 点目はメインの誤りで、`migration_source_keymap_set_path`（= 保存前に開いていた構成セット・`keymap_set_io.py:143`）が正しく元に戻した。
- Codex が範囲外の codebase_map を更新 → **除外**（task_05 で行う）。`tests/test_per_keymap_bulk_save.py` の簡易 app に `keymap_set_path=""` を追加（期待値は不変）。
- reviewer の軽微指摘 → いずれも**保留（対応しない）**: キーマップ削除の失敗経路でも V が増える（止めすぎ側・削除の失敗はまれ）/ `merge_entries` が表記違いの同じ組を重ねうる（害なし）/ Import 経路で V が空になることの確認は task_04 の統合で見る。

### 【暫定 72 v0.7】共有の行の片方が離れた場合（2026-12-07・ユーザー判断）
- task_03 の実測で `tests/test_save_plan.py` の保留した索引の 2 件が止まった（写した行 f2 が採番で別名へずれると、v0.6 の規則では f2 の離脱が `(X, 出力シーケンス, T)` として記録され、X に残る f1 の正当な上書きを止める）。
- A: 同じ実体に X に残る行があれば記録しない（行の削除と同じ規則）→ **採用**（既存の保存を今どおり通す・共有の片方を移した後の上書きは既知の制約）/ B: v0.6 のまま止める → **除外**（今の挙動の後退）。

### 【task_03】照合の規則と適用（2026-12-07・reviewer 採用）
- 実装は codex-delegating-implementer（Sol medium・サブエージェント未使用と自己申告）。実測で 8 件失敗 → 7 件は判断不要の修正（KeyError・contracts 登録・理由の優先順位どおりの期待値 2 件・掃除の導入に合わせた task_02 のテスト 2 件・保留した索引は下）、1 件は暫定 72 v0.7 のユーザー判断で解消。
- 期待値を変えた既存テスト: `test_final_review_application_fixes.py` の 4 件（列挙済み）+ `test_cross_kind_child_path_reservation.py` test_07（理由のキーのみ。列挙漏れ・同じ種類）→ **採用**。`test_save_plan.py` の保留した索引 2 件は不変。
- task_02 の退行: `tests_ui/test_sequence_control_review_fixes.py` の簡易 app 3 つに `config_service`・`config_root`・`trigger_set_source_path` を追加（期待値は不変）→ **採用**。
- reviewer の参考指摘: プレビューの呼び出しに保存前の構成セットを渡していない → **メインが修正**（`keymap_set_io.py` の 1 行）。`keymap_file_io.py` の presentation 側の記録が置き換えで実質効かない（application 側が同じ組を残す）/ `_copy_vacated_runtime` の private 呼び出し・遅延 import / `save_plan_execution.py` の肥大（734 行）→ **保留**（task_05 の `/refactor_check` で判断）。

### 【task_04】統合確認の結果と採否（2026-12-08・ユーザー判断）
- 統合退行（verifier）: compile clean・tests 2498 pass（skip 35）・tests_ui 97 モジュール 1490 件 pass（除外 4 本は基準線どおり）・smoke OK → 退行なし。
- 統合レビュー: deep-reviewer = 修正要 / codex-reviewer = P2×3・P3×1。
- **task_04a で直す（ユーザー判断）**: H1（prune の「読めない祖先」の誤判定・残しすぎで正当な保存が止まる・`test_vacated_paths.py:305-310` の期待値が逆。Codex P3 も同根）/ M1（個別のトリガーセット・出力シーケンス保存で presentation が掃除の後にもう一度記録）/ M2（条件 11 のテストが K で止まっている）/ Codex P2 名前付きパイプ（通常のファイルでないものは開かない・暫定 72 v0.8）/ M3（未確認の受け入れ条件のテスト）/ L2（保存で離れる子の記録処理を vacated_paths.py へ移し遅延 import と private 呼び出しをなくす）。
- **除外**: Codex P2 大文字小文字だけが違う別名（idea_83 の範囲）。
- **保留**: Codex P2 `..` を含むリンクの既読キー（まれ）/ M5（個別のトリガーセット保存の V* と保存後の記録の対応づけの違い・未実測）/ L1 肥大（task_05 の refactor_check）/ L3〜L6。
- **task_05 で直す**: M4（暫定 72 §3.8 の v0.7 の既知の制約の書き方）・正本への提案（deep-reviewer の task_05 節）。

### 【task_04a】統合レビューの指摘 6 点の反映（2026-12-08・reviewer 採用）
- 実装は codex-delegating-implementer（Sol medium・前半でサブエージェント Luna high 2 つ起動と自己申告）。`tests/test_vacated_paths.py:179` の手組みの鎖で一度停止 → fixture に `unread_files` を足す追従（期待値不変）をメインが許可して再開。
- 実測（メイン）: compile clean・tests 2512 pass（skip 35）・tests_ui 6 モジュール pass。reviewer の参考指摘 2 点は回帰なし・対応不要。

### 【task_04 実機目視】（2026-12-09・ユーザー）
- 目視 1〜4（トリガーセット・出力シーケンスで止まる / 構成セットの保存後に解除 / ふだんの保存・削除・貼り付け）すべて OK。

### 【task_05】正本反映・凍結・refactor_check（2026-12-09）
- 正本へ移すとき、§3.8 の v0.7 の既知の制約を統合レビュー M4 の書き方に直した（もとから共有していたかは問わない）。Import が JSON の `_vacated_paths` を読む件（L6）は止めすぎ側の既知の制約として §5.8.2 に書いた。
- 保留した指摘（Codex P2 `..` のリンク・M5・L3〜L5）は `deferred_tasks.md` へ。phase 90 由来の `_save_as_sources_with_unsaved_parents` の誤検知の行は、関数の削除で解消したので消した。
- refactor_check: **不要**（測定 = verifier・判定 = メイン。M1 600 行超で +100 行以上なし〔`save_plan_execution.py` 689 行・実質 +11 / `__init__.py` 981 行・+47 は既知〕・M2 80 行超なし〔`collect_disk_references` 68 行〕・M3 同型は 2 箇所・M4 新しい型の内側 1 か所で境界・非該当・M5・M6 なし）。境界の事例は `deferred_tasks.md` へ。

### 【task_05】フェーズ完了判定前のレビュー（2026-12-09）
- deep-reviewer = **修正して採用**（M1・M2・L1〜L13）/ codex-adversarial-reviewer = needs-attention（指摘 1〜5）。
- 掃除の条件（deep M1・Codex 4）: 暫定 72 §3.2 の「F を読めて X の参照が無い」は、F をこの保存で書き直す場合に §3.3 の帰結 V3（同じ保存の引き渡しの後に A の上書きが通る）と矛盾する。実装は「F を書く → 消す」→ **正本の文言を実装に合わせる**（ユーザー判断・コードは変えない）。書き直した F の新しい参照は W・K で守る。
- リンクのフォルダを経由する `..`（Codex 1・実測で確認 = `canonical_path` はリンクを解決しない）→ **既知の制約**（ユーザー判断）。正本 §5.8.3 に書き、deferred_tasks の誤った影響の記載（読む回数が増えるだけ）を訂正。
- 判断不要の文言修正として反映: 大文字小文字だけが違うパスの既知の制約（Codex 2・idea_83）/ 書かないアプリのファイルは W と K の照合にも入る（Codex 3・phase 90 からの挙動）/ 共有の出力シーケンスの採番後の保存先にも D をかける（Codex 5）/ キーマップ単位の候補（deep M2）/ 根が読めない（L1）/ 「上書き保存は止めない」を W・K の照合に限定（L2）/ 帰結の条件（L3）/ codebase_map の `keymap_save_plan.py`・`__init__.py`・古い関数名（L4・L5・L9）/ §5.8.10 の改行（L6）/ deferred_tasks の見出し（L7）/ current.md の完了済み idea_84（L8）/ Import の書き方（L11）/ 行の離脱の記録（L12）。
- L10（暫定 72 §3.6 の「深さは 3 段で止める」を正本に書かない）: 実装に深さの上限は無く、種類の連鎖と既読の集合で有限になるため、意図して落とした。L13（`keep_legacy_copy` が照合に入らない・phase 93 より前から）→ deferred_tasks。
