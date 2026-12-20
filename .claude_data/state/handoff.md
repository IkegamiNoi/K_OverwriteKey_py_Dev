# handoff.md

過去の会話履歴は参照しない。**作業に必要になったファイルだけを読む**（探し方は `CLAUDE.md`「必要になったら読む索引」）。

## 現在の作業の 1 行サマリ
phase 118（Windows のキー名を入力配列の言語に依らず揃える）task_03 の締めの途中。task_01・02 はコミット済み、正本反映（`key_input.md`・`codebase_map.md`）は未コミット。

## 次アクション
- **【ユーザー確認】完了判定レビューの指摘 5 件の採否**（選択肢・推奨は `session.md` の next_action）。修正なら task_03a を起票して実装 → 検証 → task_03 の残り（`instructions/phase/118_windows_key_names_locale_independent/phase.md`）。
- 実機目視の依頼（Scroll Lock のトリガー・ドイツ語 / フランス語配列で ←・Insert・右 Ctrl・Print Screen）と phase 108〜116 の目視（`residuals.md`）。
- push はユーザーが行う。

## blockers
- 上の確認の回答待ち。

## 常に守ること
- ユーザーへの提示（応答・報告・文書）は日本語で行う。
- python は必ずリポジトリルートの `.venv`（worktree から `../../../.venv/Scripts/python.exe`、Mac は `../../../.venv/bin/python`）。素の `python` / `python3` / `py` はハングするので使わない。
- Codex は python を実行できない。実測は `verifier` が行う。
- tests_ui は同時に 1 本だけ流す（smoke とも並行しない）。verifier には `taskkill` で python.exe を一括終了しないことを必ず書く。
- `__version__` はユーザーの指示があるときだけ変える。
- 凍結済みの暫定仕様（`instructions/history/`）を実装の根拠に引かない（正本 `spec_detail/` が正）。
