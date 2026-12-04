# phase.md

## フェーズ名

保存場所の選択は名前を付けて保存したときだけ聞き、上書き保存は記録に従う（save_location_prompt_only_on_save_as）

## フェーズの目的

構成フォルダの外の構成セットを上書き保存するたびに出る保存場所の選択（構成セットと同じフォルダ / 既定の保存先）をやめる。
名前を付けて保存で選んだ値を構成セット JSON の `child_save_location` に記録し、上書き保存はその記録に従う（問いかけを出さない上書き保存では既存の子を移さない）。
**対象は presentation 層（config_io の問いかけの条件・付け替えの値の受け渡し）と application 層（記録の読み取り・構成セット本体への書き出し）。
JSON スキーマ変更あり（構成セット JSON の最上位に任意キー `child_save_location` を追加・後方互換・runtime には載せない）**。

- 起票元: [idea_79](../../backlog/idea_79_save_location_prompt_only_on_save_as.md)（2026-12-01・phase 88 task_03 の実機目視後のユーザー提案）。
- 主入力（暫定仕様）: [68_save_location_prompt_only_on_save_as.md](../../history/68_save_location_prompt_only_on_save_as.md)（v0.3・ユーザー確定済 2026-12-03）
- モード: **暫定仕様先行モード**（案の選択を伴う探索的な変更・正本 `features.md` / `data_schema.md` の複数節に跨るため）。番号対応: phase 89 / 暫定 68 / decisions 89。

## 確定（ユーザー 2026-12-03）

- 記録は idea_79 の案3（別名保存時の選択を構成セット JSON に記録）。問いかけを出さない上書き保存では既存の子を移さない。記録の無い外の構成セットは初回の上書き保存だけ聞いて記録する（暫定 68 §2）。
- 起票時の deep-reviewer（修正して採用・12 件）を受け、記録は runtime に持たず上書き保存の時点でファイルから読む・× / Esc は記録しない・問いかけを出した保存の nearby は移す（v0.2）。
- Codex 敵対的レビュー（needs-attention・5 件）: 1 = 既知の制約として受容し idea_81 へ追記・2 = スコープ外で idea_80 へ追記・3・4 = 明記・5 = スコープ外で [idea_82](../../backlog/idea_82_implicit_save_deferred_parent_refs.md) を起票（v0.3）。

## スコープ

### 含む

- 暫定 68 §3（`child_save_location` の読み取り・書き出し・未記録の判定）・§4（問いかけの条件の表・上書き / 名前を付けて保存の区別・× / Esc の区別・付け替えの値を 1 つにして全経路へ渡す）・§5（境界の挙動）
- tests / tests_ui のテスト・Windows / macOS の目視（ユーザー）
- 正本 `features.md` §4.6・`data_schema.md`（§5.1・§5.3 または §5.4・:198 の項）・`data_schema/5_08_10_nearby_relocation.md`・必要なら `codebase_map.md` への昇格と暫定 68 の凍結

### 含まない（後送り）

- 暫定 68 §7（元の子の `_parent_refs` に残る親ほか §5.8.10 の既知の制約 / 記録を画面から見る・変える / 記録 nearby で外の子を検知して問う / default で既定の保存先へ戻す）
- idea_80（付け替えの無い保存での保存先のずれの再確認）・idea_81（起動設定の失敗後の再試行）・idea_82（暗黙の保存での親の参照の更新）

## このフェーズで読むファイル

1. `instructions/history/68_save_location_prompt_only_on_save_as.md`（主入力）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（`:35-52` `confirm_save_if_dirty`・`:88-117` `save_keymap_set` / `save_as`・`:119-224` `save_keymap_set_to`・`:458-476` `choose_split_base_dir_for_keymap_set`）
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`（`:34-56` 計画の収集・`:118`・`:140`・`:151`・`:198`・`:326-338`・`:359` の付け替えの条件）
4. `keyseq/application/config_service/__init__.py`（`:338-423` `save_runtime_data` ほか `split_base_dir` / `relocate_existing` の受け渡し）
5. `keyseq/application/config_service/split_payloads.py`（`:32-72` 分割の入口・`:489-560` `build_keymap_set_payload`）・`split_loading.py`（`:99-138`・キーを載せないことの確認のみ）
6. `keyseq/application/config_service/save_plan_execution.py`（`:81-` payload の組み立て・`:180-190` 書き込み順）
7. `instructions/common/spec_detail/features.md` §4.6「保存先の確認ダイアログ」（`:1270-1284`）・`data_schema.md` §5.1（`:3-45`）・§5.3・§5.4（`:119-205`）・`data_schema/5_08_10_nearby_relocation.md`
8. テスト: `tests_ui/test_config_io_characterization_keymap_set_startup.py`（`:584-604`）・`tests_ui/test_save_nearby_relocation_rows.py`・`tests_ui/test_keymap_set_save_abort.py`・`tests_ui/test_child_save_dialog.py`（`:372`）・`tests_ui/test_app_ui_flows.py`（`:2286`）・`tests_ui/test_config_io_characterization.py`・`tests_ui/test_orphan_sweep_flow.py`・`tests_ui/test_keymap_set_history_record.py`

## タスク

（タスク定義ファイルは着手するタスクから順に `/task_new` で `tasks/` へ起票する）

- task_01: application 層（暫定 68 §3: 構成セット JSON の `child_save_location` の読み取り〔trim・完全一致・読めなければ未記録〕・`save_runtime_data` → `build_keymap_set_payload` へ書く値の引数〔既定 = 書かない〕・runtime / Export に載らないこと）とテスト（暫定 68 §8 の 10〜12）
- task_02: presentation 層（暫定 68 §4・§5: `save_keymap_set_to` の上書き / 名前を付けて保存の区別〔既定値つき引数〕・問いかけの条件の表・× / Esc と中止の区別・付け替えの値を `keymap_set_io.py` と `keymap_set_child_save_collection.py` の全経路へ・書く記録の決定）とテスト（§8 の 1〜9。期待値を変える既存テストはタスク定義で `ファイル:行` を列挙し、`agent_selection.md` の「量が多い」目安で実装エージェントを選ぶ）
- task_03: 統合確認（verifier で tests / tests_ui〔Mac はモジュール指定〕/ smoke）・Windows / macOS の目視（ユーザー・暫定 68 §8）・統合レビュー（§8 の 13 と全条件の目視）
- task_03a: 統合レビューの指摘 A〜C の修正（A = 付け替えなしの nearby でも構成セットのフォルダの下の既存の子のパスを予約〔codex P2・退行〕/ B = 読み取りで通常のファイルでないパスを開かない・`RecursionError` も未記録 / C = 受け入れ条件 3・8・11 のテスト）。暫定 68 v0.4
- task_03b: フェーズ完了判定前レビューの指摘の修正（C3 = 予約のテストのパス比較を区切りに依らない形へ / C4 = 記録が変わる保存での子の書き込み失敗のテスト / deep 3 = `_reserve_existing_children` の未使用の引数を削除）。C1 → idea_83・C2 → idea_80
- task_04: 正本反映（暫定 68 §9 の `features.md` / `data_schema.md` / `5_08_10_nearby_relocation.md` / 必要なら `codebase_map.md` への昇格・暫定 68 の凍結と `instructions/history/README.md` の 68 の行の更新）・`decisions_archive/89_save_location_prompt_only_on_save_as.md`・current.md の完了記載・`backlog/INDEX.md` の idea_79 の行を完了にして `INDEX_done.md` へ移す（idea_80〜83 は未着手のまま残す）・current.md の phase 88 の領域の残件から idea_79 を外す・`/refactor_check`

## レビュー方針

- 名前を付けて保存・構成フォルダの中への保存・記録 default の上書き保存の挙動を変えていないか（暫定 68 §8 の 1・4・9）。
- 付け替えの有無が `split_base_dir` の有無で決まる箇所が残っていないか（§1 の列挙の全経路）。
- 記録が runtime・Export・dirty に入り込んでいないか（§3）。記録の更新が構成セット本体の書き込みの成功に結び付いているか。
- 依存方向: ファイルの読み取り・JSON への書き出しは application、問いかけと区別は presentation に置かれているか。
- 既存テストの期待値の変更が §8 の範囲に収まっているか。
