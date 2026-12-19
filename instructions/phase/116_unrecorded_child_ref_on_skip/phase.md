# phase.md

## フェーズ名

子の新しい保存先をまだ記録していない親も、未解消として確かめる（unrecorded_child_ref_on_skip）

## フェーズの目的

phase 115 の穴を塞ぐ。個別保存・個別読込で子の参照先が先に変わり、直接の親だけが未保存で残る経路でも、保存一覧でその親を「保存しない」にしたら未解消として持ち越し、保存確認で「続ける / やめる」を確かめる。あわせて共有のトリガーセットの解ける判定をメンバー全員で見る形へ改め、確認の本文を個別読込にも合う言い方へ変える。

**対象レイヤ = presentation のみ（`controllers/config_io/` の `keymap_set_deferred_parents.py`・`keymap_set_io.py`・`trigger_set_file_io.py`・`sequence_file_io.py`・`keymap_file_io.py`・`keyseq/shared/i18n/locales/{ja,en,de}.json`）。保存の形・domain / application は変えない。**

- 起票元: [idea_99](../../backlog/idea_99_unrecorded_child_ref_on_skip.md)（2026-12-19・phase 115 の後のユーザーの実機確認）。
- 主入力（暫定仕様）: [81_unrecorded_child_ref_on_skip.md](../../history/81_unrecorded_child_ref_on_skip.md)（v0.3・ユーザー確定済 2026-12-20）。
- モード: **暫定仕様先行モード**。番号対応: phase 116 / 暫定 81 / decisions 116。

## 確定（ユーザー 2026-12-19〜20）

暫定 81 の §2 が正。要点:

- 経路を問わず、子の新しい参照先をまだ記録していない親を一覧で「保存しない」にした場合も未解消として確かめる（依存確認・個別保存・個別読込）。
- 個別読込も対象にし、確認の本文を「書いた」に限らない言い方へ変える。
- キーマップの個別保存で共有のトリガーセットの保存先が変わったとき、保存しなかったメンバーも対象（起票時レビュー H1）。刈り取りを個別保存の成功後と追加の前にも行う（M1）。
- 共有のトリガーセットは、覚えたメンバーのうち自分の一覧が未保存の人が 1 人でもいれば解けない（Codex high）。
- 不要な確認が出る 2 つの場合（記録済みのパスへの読み戻し・同じパスへの別名保存）は既知の限界として保留。

## スコープ

### 含む

- `keymap_set_deferred_parents.py`（公開の `remember`・`prune`・§3-6 の判定と表示名）と `keymap_set_io.py`（委譲の口）
- 個別保存・個別読込の呼ぶ側: `trigger_set_file_io.py`・`sequence_file_io.py`・`keymap_file_io.py`
- `keyseq/shared/i18n/locales/{ja,en,de}.json` の `config_io.keymap_set.deferred_parent_confirm_prompt`
- テスト（`keymap_set_io` を持たない偽 app のテストの手直しを含む）
- 正本への昇格（`5_08_06_dependency_index.md`・`5_08_07_individual_save.md`）と暫定 81 の凍結（最終タスク）

### 含まない（後送り）

暫定 81 §6 が正（保存したキーマップ自身の親〔構成セット〕/ `_parent_refs` のためだけの未保存 / 依存確認の 4 択 / phase 115 で保留した指摘 / 未保存の印に理由を持たせる作り直し / 既知の限界 2 つ）。

## このフェーズで読むファイル

1. `instructions/history/81_unrecorded_child_ref_on_skip.md`（主入力・全体）
2. `instructions/common/spec_detail/data_schema/5_08_06_dependency_index.md:11-27`（phase 115 の規定）
3. `keyseq/presentation/controllers/config_io/keymap_set_deferred_parents.py`（全体）・`keymap_set_io.py` の委譲の箇所
4. `keyseq/presentation/controllers/config_io/trigger_set_file_io.py:112-128`・`231-280`
5. `keyseq/presentation/controllers/config_io/sequence_file_io.py:60-145`
6. `keyseq/presentation/controllers/config_io/keymap_file_io.py:100-130`・`168-183`
7. `keyseq/application/config_service/keymap_save_plan.py:215-233`（キーマップの個別保存で見送られるメンバー・読むだけ）
8. `tests_ui/test_keymap_set_deferred_parent_confirm.py`・`tests/test_per_keymap_bulk_save.py:130-160`・`340-360`・`460-475`・`1230-1308`
9. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`

## タスク

- task_01: 実装とテスト（暫定 81 §3〜§5・§5b）。実装エージェントは着手時に `agent_selection.md` の量の目安で選ぶ（本体 6 ファイル以上の見込み）
- task_01b: 完了判定のレビュー（deep-reviewer・Codex 敵対的）でユーザーが直すと決めた 3 点（個別読込で共有に加わったメンバーを足す・呼ぶ順序に頼らない・本物の流れを通す結合テスト）。`codex-implementer`
- task_02: 締め（正本反映: 暫定 81 を `5_08_06_dependency_index.md`・`5_08_07_individual_save.md` へ昇格し凍結・全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/116_unrecorded_child_ref_on_skip.md`・`decisions.md`「アーカイブ索引」・`current.md`・`history/README.md`・idea_99 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。実機目視〔ユーザーの再現の流れで確認が出る・新しい文言・Enter / × / Esc〕は phase 115 の残件とまとめてユーザーへ依頼する）

## レビュー方針

- ユーザーの再現（トリガー一覧の別名保存 → 一覧でキーマップを「保存しない」）で確認が出ること。§5b の各経路（共有一覧・個別読込・出力シーケンス・キーマップの個別保存）で加わり、保存先が変わらないときは加わらないこと
- 親を個別保存・Ctrl+S・データ全体の置き換えの後は確認が出ないこと（刈り取りの追加）
- 共有一覧のメンバーが別の一覧へ離れても、残りのメンバーの一覧が未保存なら確認が出ること
- phase 115 のテスト・保存確認の特性テストを壊していないこと。新しい文言が 3 言語で揃っていること
