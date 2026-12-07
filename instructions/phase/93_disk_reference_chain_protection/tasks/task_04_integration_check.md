# task_04_integration_check

## 目的

phase 93（暫定 72 v0.7）の task_01〜03 を通しで確認する: 統合退行（tests / tests_ui / smoke）・統合レビュー（Claude 側 `deep-reviewer` + Codex 側 `codex-reviewer`）・実機目視（ユーザー）。
**コードの変更は原則なし**（指摘があれば修正タスク task_04a… を起票する）。

## 対象範囲（確認のみ）

- 差分の範囲: `1d00117c`（phase 93 の起票）..HEAD の `keyseq/`・`tests/`・`tests_ui/`
- verifier:
  - `../../../.venv/bin/python -m compileall -q keyseq tests tests_ui`
  - `../../../.venv/bin/python -m unittest discover -s tests`（task_03 の時点で 2498 pass・skip 35）
  - tests_ui: Mac はモジュールごとに別プロセスで流す（`instructions/phase/75_mac_support/mac_test_baseline.md` の流し方・除外モジュール）。phase 92 完了時の基準 = 96 モジュール 1480 件 pass。失敗したモジュールは `git stash` を使わず、`1d00117c` を別の作業フォルダ（`git worktree add` を scratchpad に）で流して phase 93 の前から失敗していたかを切り分ける。
  - `../../../.venv/bin/python -m tests.smoke_app`
- 統合レビュー:
  - `deep-reviewer`: 複数タスクを跨ぐ差分・暫定 72 §5 の受け入れ条件 1〜25 の達成・今の照合（W・K・移す子の元ファイル）の挙動が 1 段の補いの削除以外で変わっていないこと・V に足す呼び出しの漏れ・正本 §5.8.3 / §5.8.7 / §5.8.10 との整合。
  - `codex-reviewer`（標準レビュー）: 同じ差分。
- 各タスクで保留にした軽微指摘（decisions の task_01〜03 の節）は、統合レビューの指摘と合わせて採否を決める。

### 目視項目（ユーザー・macOS / Windows）

1. **idea_84 の例**: キーマップ A のトリガーセットを「名前を付けて保存」で別名にし（A は未保存のまま）、別のキーマップのトリガーセットを A の元のトリガーセットのファイル名で「名前を付けて保存」すると、何も書かれずに「保存した後も … から読まれるファイルには保存できません」と出る。
2. 同じ状態で構成セットを保存（A も書く）した後なら、1 の保存はできる。
3. 出力シーケンスの「名前を付けて保存」で別名にした後、別のトリガーの出力シーケンスを元のファイル名で保存すると、同じメッセージで止まる。構成セットを保存した後ならできる。
4. ふだんの保存（構成セットの保存・キーマップ / トリガーセット / 出力シーケンスの個別保存・上書き保存）が今までどおりできる。トリガーの行の削除・貼り付け・キーマップの削除の後も保存できる。

## 読むファイル

1. `instructions/history/72_disk_reference_chain_protection.md`（§3・§5・§3.8）
2. `instructions/phase/93_disk_reference_chain_protection/tasks/task_01〜03`（各タスクの範囲）
3. `.claude_data/state/decisions.md` の phase 93 の節（保留にした指摘）

## 含まない

- 正本反映・暫定 72 の凍結・decisions_archive・refactor_check（task_05）
- idea_83・idea_85

## 確認

- verifier の結果が pass（tests_ui は phase 92 の完了時と比べて新しい失敗が無い）
- 統合レビュー 2 系統の指摘を採否判断（ユーザー）し、必要な修正を task_04a 以降で反映
- 実機目視 1〜4 がユーザーから OK

## 完了条件

- 上記確認 pass・統合レビューの指摘の処理済み・実機目視 OK。
