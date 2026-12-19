# phase.md

## フェーズ名

暗黙の保存で親の保存を見送ったら、続けるかを確かめる（implicit_save_deferred_parent_confirm）

## フェーズの目的

読み込み・新規・終了などの前の保存確認から走った保存で、依存確認で親（トリガーセット / キーマップ）を「保存しない」にして保存を見送ったとき、**操作へ進む前に「続けますか？」を確かめる**。見送った親は「未解消」として持ち越し、後の保存で書くか画面のデータ全体を置き換えるまで、保存確認のたびに確かめる。

**対象レイヤ = presentation のみ（`controllers/config_io/keymap_set_io.py` と、画面のデータ全体を置き換える処理の入口・`locales/{ja,en,de}.json`）。保存の形・domain / application・依存確認の 4 択は変えない。OS 差なし（確認の窓は既存の `choice_dialog.ask_choice`）。**

- 起票元: [idea_82](../../backlog/idea_82_implicit_save_deferred_parent_refs.md)（2026-12-03 暫定 68 の Codex 敵対的レビュー 5 から分離）。
- 主入力（暫定仕様）: [80_implicit_save_deferred_parent_confirm.md](../../history/80_implicit_save_deferred_parent_confirm.md)（v0.4・ユーザー確定済 2026-12-19）。
- モード: **暫定仕様先行モード**。番号対応: phase 115 / 暫定 80 / decisions 115。

## 確定（ユーザー 2026-12-19）

暫定 80 の §2・§6 が正。要点:

- 保存確認（`confirm_save_if_dirty`）から走った保存のあと、未解消の見送りが残っていれば「続ける / やめる」を確かめる（idea_82 の案2）。「やめる」なら操作を中止して画面のデータを残し、保存の通知を出し直す。
- 確認には見送った親を「名前（保存先）」で 1 行に 1 件ずつ並べる。重複は `(種類, キー)` で除く。
- 既定・×・Esc は「やめる」。
- 見送った親は未解消として持ち越す（Codex 敵対的レビュー指摘 1）。解けるのは、親が未保存でなくなった・画面のデータから消えた・画面のデータ全体を置き換えたとき。
- 戻り値（bool）は変えない。整理・掃除の前の保存、子の「保存しない」は対象外。

## スコープ

### 含む

- `keyseq/presentation/controllers/config_io/keymap_set_io.py`（未解消の集合・確認・通知の出し直し）
- 画面のデータ全体を置き換える処理の入口（新規・読み込み・インポート・サンプル設定の復元・履歴から開く・起動時に読む構成セットの変更）での集合の消去（入口が別ファイルなら、そのファイルも）
- `keyseq/shared/i18n/locales/{ja,en,de}.json`（確認の本文・ボタン）
- テスト
- 正本への昇格（§5.8.6・`features.md` の未保存確認・必要なら `ui_terms.md`）と暫定 80 の凍結（最終タスク）

### 含まない（後送り）

暫定 80 §8 が正（依存確認・deferred index 自体の仕様 / 子の「保存しない」と旧ファイルが無いときの参照の扱い / 整理・掃除の前の保存 / 再起動をまたぐ持ち越し / `data_schema.md:244` のキーボード配列の記述 / インポートの操作名 `"Import"` / 暫定 68 の問いかけ）。

## このフェーズで読むファイル

1. `instructions/history/80_implicit_save_deferred_parent_confirm.md`（主入力・全体）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py:49-135`・`137-256`・`293-330`・`347-480`
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py:448-466`（`_dependency_parent_row` の名前の決まり）
4. `keyseq/presentation/controllers/config_io/choice_dialog.py:13-80`（`ask_choice`）
5. `keyseq/presentation/controllers/dirty_state.py:20-31`・`88-123`（親ごとの未保存の印）
6. `keyseq/presentation/controllers/config_io/keymap_set_history_io.py:50-70`・`trigger_set_file_io.py:225-260`
7. `tests_ui/test_config_io_characterization_keymap_set_startup.py:140-160`・`340-384`（保存確認の特性テストと App の共有）
8. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`（文言・テストの前）
9. `keyseq/presentation/app.py:1020-1035`（終了の呼び出し元。言語の切替による再起動もここへ入る）

## タスク

- task_01: 実装とテスト（暫定 80 §3〜§5・§7。未解消の集合・確認・通知の出し直し・データ全体の置き換えでの消去・文言 3 言語）。実装エージェントは着手時に `agent_selection.md` の量の目安で選ぶ
- task_01b: 完了判定のレビュー（deep-reviewer・Codex 敵対的）でユーザーが直すと決めた A〜C・E（共有トリガーセットの識別・保存ごとの刈り取り・出し直す通知・既定の assert）。D は正本 §5.8.6 の改訂（メイン）。`codex-implementer`
- task_03_refactor_deferred_parent_tracker: `/refactor_check` 推奨の提案書 38（見送りの持ち越しを兄弟モジュールへ・挙動不変）。ユーザー判断でフェーズ内で実施（2026-12-19）。`codex-implementer`
- task_02: 締め（正本反映: 暫定 80 を `5_08_06_dependency_index.md`・`features.md`・必要なら `ui_terms.md` へ昇格し凍結・全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/115_implicit_save_deferred_parent_confirm.md`・`decisions.md`「アーカイブ索引」・`current.md`・`history/README.md`・idea_82 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。実機の目視〔Windows / macOS: 確認の既定が「やめる」で Enter・×・Esc のどれでも中止される〕はユーザーが行い結果を報告する。`data_schema.md:244`〔キーボード配列の変更の前の保存〕と実装の食い違いは完了報告に残す）

## レビュー方針

- 見送り → 「やめる」→ 再試行（依存確認が出ない 2 回目）でも確認が出ること（持ち越し）。後の保存で親を書いた・親を削除した・データ全体を置き換えた後は出ないこと
- 読み込み・起動時に読む構成セットの変更でファイル選択を取り消したとき、未解消が残ること
- 見送りの無い保存・保存しない・キャンセル・保存の失敗・`save_as` の中止では確認が出ず、既存の挙動・戻り値が変わらないこと
- ×・Esc・既定が「やめる」に結ばれていること。表示名が `(種類, キー)` ごとに保存先付きで並ぶこと
- テストが App を共有しても前のテストの未解消を読まないこと
