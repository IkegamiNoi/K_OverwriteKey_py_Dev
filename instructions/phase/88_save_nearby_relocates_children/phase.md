# phase.md

## フェーズ名

「構成セットと同じフォルダ」を選んだら既存の子ファイルも同じフォルダへ保存する（save_nearby_relocates_children）

## フェーズの目的

構成セットを構成フォルダの外へ保存し、保存場所の選択で「構成セットと同じフォルダに保存」を選んでも、source_path を持つ子ファイル（キーマップ・トリガーセット・出力シーケンス）が既存の参照先のまま保存されるのを直す。既存の子も構成セットのフォルダの下へ写しを書き、参照を付け替える（元のファイルは残す）。
**対象は application 層（config_service の保存先の決定・書き込み前検証）と presentation 層（config_io の子ファイル保存の行）・JSON スキーマ不変**（保存先の値が変わるだけ）。

- 起票元: [idea_74](../../backlog/idea_74_save_nearby_keeps_child_paths.md)（2026-11-29・phase 85 task_04 の Mac 目視）。
- 主入力（暫定仕様）: [67_save_nearby_relocates_children.md](../../history/67_save_nearby_relocates_children.md)（v0.3・ユーザー確定済 2026-12-01）
- モード: **暫定仕様先行モード**（正本 `features.md` §4.6 と `data_schema.md:198` の食い違いを解消するため）。番号対応: phase 88 / 暫定 67 / decisions 88。

## 確定（ユーザー 2026-12-01）

- 案 A（既存の子も同じフォルダへ移す）・共有の子は写しを作る・元のファイルは残す（暫定 67 §2）。
- 起票時の deep-reviewer の指摘 1〜12 を反映（v0.2）。確定前の Codex 敵対的レビュー（needs-attention）を受け、**移す子と直接の親は「保存しない」を選べない**（v0.3）。指摘 4〜6 も反映。
- 移す子と直接の親は、衝突の有無に関わらず全部を子ファイル保存ダイアログの行に出す（「衝突する子だけ出す」案は採らない）。

## スコープ

### 含む

- 暫定 67 §3〜§6（移す子の判定・移す先のフォルダ〔シーケンスは `<構成セットのフォルダ>/sequences` に固定〕・予約と採番・行に出す / `allow_skip` / `SHARE_NEW_COLLIDES`・元ファイルの保護による中止）と §7 の中止の文言（`ja.json` / `en.json`）
- tests / tests_ui のテスト・Windows / macOS の目視（ユーザー）
- 正本 `features.md` §4.6・`data_schema.md`（:198 の項・§5.8.3・§5.8.4・§5.8.6 ほか）・必要なら `codebase_map.md` への昇格と暫定 67 の凍結

### 含まない（後送り）

- 暫定 67 §9（元の子ファイルを消す・移す / 元の子の `_parent_refs` に残る親の解消 / 出力シーケンスの構成セット内の共有を保つ / default で既定の保存先へ戻す / 問いかけを出す条件の変更）
- 他の idea（idea_75・78）

## このフェーズで読むファイル

1. `instructions/history/67_save_nearby_relocates_children.md`（主入力）
2. `keyseq/application/config_service/split_payloads.py`（`:32-61` 分割先・`:230-298` キーマップ・`:350-382` シーケンス）
3. `keyseq/application/config_service/save_path_resolution.py`（`:15-37` トリガーセット・`:40-69` シーケンス・`:180-195` `default_trigger_set_path`・`allocate_unique_*`）
4. `keyseq/application/config_service/save_plan_execution.py`（`:373-394` `find_dependency_blocked_parents`・`:465-485` 書き込み前検証・`:491-520` `apply_saved_child_paths`）
5. `keyseq/presentation/controllers/config_io/child_save_rows.py`（`:30-75` 行と共有判定・`:130-190` 行の組み立て / `allow_skip`・`:280-320` `SHARE_NEW_COLLIDES`）
6. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（`:99-170` `save_keymap_set_to`・`:230-292` `_collect_child_save_plan`・`:786-804` `choose_split_base_dir_for_keymap_set`）
7. `instructions/common/spec_detail/features.md` §4.6「保存先の確認ダイアログ」・`data_schema.md:198` 付近・`data_schema/5_08_01_parent_refs.md`・`5_08_03_save_plan.md`
8. テスト: `tests_ui/test_config_io_characterization.py`（`:2345`・`:2375` 付近の保存計画）・`tests_ui/test_config_io_characterization_keymap_set_startup.py`（`:584-604`）・`tests_ui/test_keymap_set_save_abort.py`・`tests/test_per_keymap_bulk_save.py`

## タスク

- task_01: application 層（暫定 67 §3・§5・§6: 移す子の判定と移す先のフォルダ・シーケンスの固定・移さない子の予約と採番先・元ファイルの保護による中止と文言キー・**保存の開始時に決めた移す子の集合を presentation へ返す口**）とテスト
- task_02: presentation 層（暫定 67 §4: task_01 の移す子の集合を受け取って行の組み立てに使う・移す子と直接の親を行に出す・`allow_skip=False`・「移す子か」と実際の source_path の判定の分離・`SHARE_NEW_COLLIDES`・移す先の表示）とテスト
- task_03: 統合確認（verifier で tests / tests_ui〔Mac はモジュール指定〕/ smoke）・Windows / macOS の目視（ユーザー・暫定 67 §8）・統合レビュー
- task_03a: 統合レビューの指摘 F1〜F5 の修正（別名保存でずれた行の上書き確認・計算し直しの行の移す子の判定・元ファイルの保護に構成セットの保存先を加える・中止時にプリセットの複製を残さない・移す先の名前を元の stem のまま）とテストの追加
- task_03b: フェーズ完了判定前レビューの C1・C2・D2・D6 の修正（元ファイルの保護を実体のパスでも照合・計算し直しの確認を確定するまで繰り返す・同じ確認を 2 回出さない・§8-9 共有 / §8-15 のテスト）。C3〜C5 は idea_80・81 へ分離
- task_05_refactor: 提案書 32 の実施（`keymap_set_io.py` から子ファイル保存の計画の収集を `keymap_set_child_save_collection.py` の別クラスへ・挙動不変・ユーザー 2026-12-02）
- task_04: 正本反映（暫定 67 §10 の `features.md` / `data_schema.md` / 必要なら `codebase_map.md` への昇格・暫定 67 の凍結と `instructions/history/README.md` の 67 の行の更新）・`decisions_archive/88_save_nearby_relocates_children.md`・current.md の完了記載・idea_74 を `INDEX_done.md` へ・`/refactor_check`

## レビュー方針

- default を選んだ保存・構成フォルダ内への保存・2 回目の nearby 保存の挙動を変えていないか（暫定 67 §8 の 5・6）。
- 元のファイルを書き換える経路が残っていないか（別名保存の明示先・衝突時の採番・書き込み途中の失敗）。
- 移す子の集合が確認ダイアログの選択・計算し直しに依存していないか。
- 依存方向: 保存先の決定は application、行の表示と `allow_skip` は presentation に置かれているか。
- 「移す子か」と実際の source_path の判定が混ざっていないか（0 件のトリガーセット §5.13.5）。
