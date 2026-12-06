# task_04_integration_check

## 目的

phase 92（暫定 71）の task_01〜03 を通しで確認する: 統合退行（tests / tests_ui / smoke）・統合レビュー（Claude 側 `deep-reviewer` + Codex 側 `codex-reviewer`）・実機目視（ユーザー）。
暫定 71 §7 の残存リスク（tests_ui のずれ確認〔§5.8.5〕の期待値への影響）もここで確かめる。
**コードの変更は原則なし**（指摘があれば修正タスク task_04a… を起票する）。

## 対象範囲（確認のみ）

- 差分の範囲: `3b48b52e`（phase 92 の起票）..HEAD の `keyseq/`・`tests/`・`tests_ui/`
- verifier:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest discover -s tests`
  - tests_ui: Mac はモジュールごとに別プロセスで流す（`instructions/phase/75_mac_support/mac_test_baseline.md` の流し方・除外モジュール）。失敗したモジュールは、phase 92 の前のコミット（`8f58030c`）でも同じく失敗するかを確かめ、**新しい失敗かどうか**を報告する
  - `python -m tests.smoke_app`
- 統合レビュー: `deep-reviewer`（複数タスクを跨ぐ差分・暫定 71 §5 の受け入れ条件 1〜11 の達成・同じ種類の中の挙動が変わっていないこと）と `codex-reviewer`（標準レビュー・`--base 3b48b52e`）
- task_01 の reviewer の任意指摘（`tests/test_cross_kind_child_path_reservation.py` の test_05 が例外の型だけを見る・test_01 の古いコメント）は、統合レビューの指摘とあわせて採否を決める

### 目視項目（ユーザー・macOS / Windows）

1. 構成セットの保存で、出力シーケンスのフォルダ（`config/user/sequences/`）に、新しく作るキーマップと同じ名前のファイル（例: キーマップ名 `Foo` に対して `Foo.json`）を置いた状態で、新しいキーマップを加えて保存する → **中止にならず**保存できる（新しい子は `_2` などの別名になる）
2. トリガーセットの「名前を付けて保存」（個別保存）で、確認ダイアログに出た出力シーケンスの保存先と、保存後に実際にできたファイルの場所が同じ
3. キーマップのファイル（`config/user/keymaps/*.json`）を出力シーケンスとして読み込み（トリガーの出力シーケンスの「読み込み」）、そのまま出力シーケンスを「保存」する → **中止のメッセージ**が出て、キーマップのファイルは書き換わらない
4. ふだんの保存（構成セットの保存・キーマップ / トリガーセット / 出力シーケンスの個別保存）が今までどおりできる

## 読むファイル

1. `instructions/history/71_cross_kind_child_path_reservation.md`（§5・§7）
2. `instructions/phase/92_cross_kind_child_path_reservation/tasks/task_01〜03`（各タスクの範囲）

## 含まない

- 正本反映・暫定 71 の凍結・decisions_archive・refactor_check（task_05）
- idea_84（ディスク上の親の古い参照）・idea_83

## 確認

- verifier の結果が pass（tests_ui は phase 92 の前と比べて新しい失敗が無い）
- 統合レビュー 2 系統の指摘を採否判断（ユーザー）し、必要な修正を task_04a 以降で反映
- ユーザーの目視 1〜4 が OK

## 完了条件

- 上記確認 pass・統合レビューの指摘の処置済み・**目視 OK（ユーザー）**。
