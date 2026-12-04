# decisions_archive: phase 89 保存場所の選択は名前を付けて保存したときだけ聞き、上書き保存は記録に従う

暫定仕様先行モード（暫定 68 v0.4・凍結）・JSON スキーマ = 構成セットの最上位に任意キー `child_save_location`（後方互換）・起票元 [idea_79](../../../instructions/backlog/idea_79_save_location_prompt_only_on_save_as.md)。

要点: 構成フォルダの外の構成セットで、保存場所の選択は名前を付けて保存と記録の無い上書き保存だけ出し、選んだ値を構成セット JSON に記録する。記録のある上書き保存は問いかけず記録に従い、既存の子を移さない（新しい子だけ記録の行き先へ）。記録は runtime に持たず保存の開始時にファイルから読む。× / Esc は記録を変えない。`split_base_dir` ありの保存では既存の子の source_path を付け替えの有無に関わらず予約する。正本 = `data_schema.md` §5.3「child_save_location」・§5.4「構成セットの保存先と『ファイルなし』状態」の表・§5.1・`data_schema/5_08_03_save_plan.md`「既存の子の保存先の予約」・§5.8.10・`features.md` §4.6「保存先の確認ダイアログ」・`codebase_map.md`。

## タスクと実装エージェント

- task_01（application）= codex-implementer / task_02（presentation）= codex-delegating-implementer（サブエージェント起動あり・実測）/
  task_03 = 統合の検証・統合レビュー・目視（Mac 1〜8・Windows 1〜5 とも問題なし）・完了判定前レビュー / task_03a（A〜C）= codex-delegating-implementer（子 1・自己申告）/
  task_03b（C3・C4・deep 3）= codex-implementer / task_04（正本反映）= メイン。

## 保留・除外の行き先

- 完了判定前レビュー: deep 4（`keymap_set_io.py` の変数 `recorded` の付け直し）・5（`"nearby"` / `"default"` の定数が presentation と application に別々）・7（暗黙の保存の自動テストなし・目視で確認済み）= 保留 → `instructions/backlog/deferred_tasks.md` / deep 12（`isfile` と open の間の TOCTOU・`MemoryError`）= 除外（受容）。
- Codex 敵対的: C1 → idea_83 / C2 → idea_80（ユーザー判断）。task_03b の reviewer 任意指摘 2 件は見送り。

## 判断の記録（decisions.md から移動）

### 【起票】idea_79 の案3 を採用・記録の持ち方と境界（2026-12-03・ユーザー確定）
- 別名保存時の選択（nearby / default）を構成セット JSON の `child_save_location` に記録し、上書き保存はそれに従う（案1 既定の保存先・案2 常に nearby は採らない）。
- 問いかけを出さない上書き保存では外の既存の子を移さない。記録の無い外の構成セットは初回の上書き保存だけ聞いて記録する。問いかけを出した保存の nearby は移す。
- deep-reviewer の代替案を採用: 記録は runtime に持たず上書き保存の時点でファイルから読む（Export への漏れ・失敗時に記録だけ進む問題・読み込み時の正規化が無くなる）。× / Esc はその回だけ default で記録しない（閉じたつもりで default が固定されるのを防ぐ）。
- Codex 敵対的（needs-attention 5 件）: 1 起動設定だけ失敗後の再試行で参照が戻る = 受容・idea_81 へ追記 / 2 付け替えの無い保存でのずれの再確認 = 既存の挙動・idea_80 へ追記 / 3 既定の領域の親の新しいシーケンス = 既存の規則として明記 / 4 保存中の外部変更 = 受容・開始時に 1 回読むと明記 / 5 暗黙の保存で親の参照の更新が失われる = 既存の挙動・idea_82 を起票。
### 【task_01】application の記録の読み書き（2026-12-03・メイン判断）
- codex-implementer（Luna high・目安に当たらず）。Codex は引数を `save_plan_execution.save_runtime_data` ではなく対象外の `preview_child_payloads` に足していた → メインで戻して正しい経路へ通し、`tests/test_config_service_contracts.py` の `INTERNAL_MODULE_NAMES` に新モジュールを追加（契約テストの期待値の更新）。
- 引数なしの再保存ではキーが消える（task_01 の仕様どおり）。上書き保存で記録を保つには task_02 が読んだ値を渡し直す（reviewer の参考指摘・task_02 の書く値の決定で扱う）。
### 【task_02】presentation の判定と付け替えの値（2026-12-03・メイン判断）
- codex-delegating-implementer（目安: テスト 8 ファイル・既存の期待値の変更）。**サブエージェントは実際に起動された**（`~/.codex/sessions/2026/12/03/` の rollout で Sol の主 1 + `thread_source: subagent` の Luna 2。既存テストの置き換えと新規の流れのテスト 7 件）。結果: verifier で一発 pass・reviewer 採用。
- 問いかけの関数は `ask_save_location`（ask_choice の id を返す・× / Esc = `dismissed`）に置き換え、判定は純関数 `save_location_decision.decide_save_location` へ（`keymap_set_io.py` は 300 行超のため呼び出しだけ）。reviewer の任意指摘 1（呼び出し側の重複した正規化）は削除。任意指摘 2（新規テスト 2 の「移す子の行が無い」の検証が `allow_skip` 経由で弱い）は source_path 不変・新しい子の位置の検証で足りるため見送り。
### 【task_03 統合レビュー】deep-reviewer 完了可（指摘 10）/ codex-reviewer 3 件 → task_03a（2026-12-03・ユーザー判断「推奨どおり」）
- 統合の検証: tests 2351・tests_ui 86 モジュール 1411 件・smoke すべて pass（既知の除外 4 本・新規の失敗 0）。
- A（codex P2・退行）: 記録 nearby の上書き保存は付け替えないため既存の子のパスの予約が外れ、新しい子が既存の子の名前を先に取る → `split_base_dir` ありの保存では常に予約（暫定 68 §4 v0.4）。`split_base_dir` が空の保存の同種の問題は以前からで idea_80 へ追記（「すべての保存で直す」案は変更が広がるため採らない）。
- B（codex P3 ×2・deep #5）: 通常のファイルでないパスを開かない・`RecursionError` も未記録（§3 v0.4）。C（deep #1〜3）: 条件 3・8・11 のテスト。
- D（deep #4 Import でキーが runtime に入る・知らないキー一般の既存の挙動）は task_04 で §3 の書き方を直す。E（deep #6・7・9・10）は目視 / task_04 / `/refactor_check`。
### 【task_03a】指摘 A〜C の修正（2026-12-04・メイン判断）
- codex-delegating-implementer（サブ 1 は自己申告）。tests_ui の新規 2 件は setUp が `message_box._default_parent` を None にしているため `message_box_module` の showerror / showinfo を差し替える必要があった → メインで修正。偽 pass の確認: A 3 件・B 2 件は task_02 のコードで落ちる。reviewer 採用。
- 参考指摘: `_reserve_existing_children` の引数 `relocate_existing` が未使用になった → task_04 の `/refactor_check` で扱う。条件 3 の spy が位置引数を見ない点は現状 keyword 渡しのため見送り。
### 【task_03 目視・完了判定前レビュー】目視 OK / deep-reviewer 条件付き完了可（12 件）/ codex 敵対的 needs-attention（3 件 + next step）→ task_03b（2026-12-04・ユーザー判断「他は推奨で良い」）
- 目視: Mac 1〜8・Windows 1〜5 とも問題なし（ユーザー報告）。
- C1（high・macOS の大文字小文字だけ違う子が同じ実ファイルへ）: `canonical_path` の normcase は phase 89 前から同じ → idea_83 を起票。
- C2（medium・記録 nearby の上書き保存で既定の領域の新しいシーケンスが既存の名前を先に取る）: idea_80 の追記（`split_base_dir` が空の保存）と同じ種類（領域に関わらず既存の子を予約するか）→ idea_80 へまとめる（ユーザー提案・メイン推奨で合意）。付け替えなしの保存は default と同じ挙動で、従来より悪化しない。
- C3（Windows でのテストのパス区切り）・C4（記録が変わる保存の失敗テスト）・deep 3（未使用の引数）→ task_03b。
- deep 1・2・6・8〜11 → task_04（昇格の書き方）/ 4・5・7 保留 / 12 除外。
### 【task_03b】完了判定前レビューの指摘の修正（2026-12-04・メイン判断）
- codex-implementer（Luna high・目安に当たらず）。verifier: tests 2356 pass（skip 35）・tests_ui `test_save_nearby_relocation_rows` 26 件 pass・偽 pass の確認（本体を子より先に書く一時変更で新しいテストが落ちる）OK。reviewer 完了可。
- reviewer の任意指摘 1（新しいテストの `call.args[0] == save_path` が素の文字列比較）・2（空行 2 行）は見送り: `:1131` の JSON 全体の比較で二重に守られ、偽 pass の確認でも落ちることを実測済み。

## refactor_check（2026-12-04・PHASE_BASE `151c4585`・対象 keyseq/ 7 ファイル・+140 / -32）

- 判定: **不要**。
- M1: 600 行超は `config_service/__init__.py`（912・+5）・`save_plan_execution.py`（608・+4）・`split_payloads.py`（650・+7）で、いずれも +100 未満 → 非該当。
- M2: 新規の 80 行超の関数なし。既存の `save_keymap_set_to`（106 → 118 行）は変更約 29 行で 40 行未満 → 対象外（deferred_tasks に再判定の 1 行）。
- M3: `relocate_existing` の条件つきの展開 5 箇所は phase 88 から同じ形で条件の置き換えのみ → 既知（phase 88 の H5 除外）。
- M4: 増加なし（5 → 5）。M5: 0 件。
- M6: `"nearby"` / `"default"` の定数が application と presentation に 2 つ・`ask_save_location` の直値 → 既知（deep 5 の保留・deferred_tasks「定数・直値の重複」に記載）。
