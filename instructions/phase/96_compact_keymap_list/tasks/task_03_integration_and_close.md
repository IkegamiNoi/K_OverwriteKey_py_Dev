# task_03_integration_and_close

## 目的

phase 96 の締め。task_01〜02 の統合の確認・正本と実装の照合・記録・フェーズ完了の手続き（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**コードの変更は統合レビューの指摘で必要になったものだけ。**

## 対象範囲（文書・記録が主）

- 統合レビュー: `deep-reviewer`（task_01〜02 の差分全体・正本 `features.md` §4.6「簡易表示の上部の開閉」「簡易表示のキーマップ一覧」「簡易表示のウィンドウ」・`data_schema.md` §5.4 との照合）+ `codex-reviewer`（標準レビュー・`--base 2c33a453`）
- `instructions/common/codebase_map.md`: CompactView（keymap_frame.py）・CompactHeaderController（keymap の欄）・`CompactKeymapLayout`・`compact_keymap_view.py`・KeymapPanelController（簡易表示の一覧）の行
- `.claude_data/state/decisions_archive/96_compact_keymap_list.md`（decisions.md の phase 96 の節を移す）と decisions.md「アーカイブ索引」
- `instructions/phase/current.md` の完了記載（直前の完了 = 96・95・94）・`instructions/backlog/INDEX.md` の idea_89 を完了にして `INDEX_done.md` へ移動
- `/refactor_check`・ユーザーの実機目視（Windows: 開閉・選んで有効化・境界のドラッグ・再起動後の開閉と高さ）
- `/save_state` → `/save_handoff`

## 読むファイル

1. `instructions/phase/96_compact_keymap_list/phase.md`
2. task_01・task_02 のタスク定義
3. `git diff 2c33a453..HEAD -- keyseq tests tests_ui`

## 含まない

- idea_90・idea_91・既存のパス区切りのテストの失敗（tests 39 件・tests_ui 2 件）の修正

## 確認

- 統合レビューの指摘への対応（採否はユーザー）・必要な修正の後の verifier の再実行
- ユーザーの実機目視 OK

## 完了条件

- 上記がすべて済み、**reviewer 採用**（統合は deep-reviewer + codex-reviewer）。
