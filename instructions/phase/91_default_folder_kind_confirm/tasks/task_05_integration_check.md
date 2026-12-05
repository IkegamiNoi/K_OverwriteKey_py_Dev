# task_05_integration_check

## 目的

phase 91（暫定 70）の task_01〜04 を通しで確認する: 統合退行（tests / tests_ui / smoke）・統合レビュー（Claude 側 `deep-reviewer` + Codex 側 `codex-reviewer`）・Windows / macOS の実機目視（ユーザー）。
**コードの変更は原則なし**（指摘があれば修正タスク task_05a… を起票する）。

## 対象範囲（確認のみ）

- 差分の範囲: `f38114f7`（phase 91 の起票）..HEAD の `keyseq/`・`tests/`・`tests_ui/`
- verifier:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest discover -s tests`
  - tests_ui: Mac はモジュール指定（`instructions/phase/75_mac_support/mac_test_baseline.md` の手順・基準線）で流し、基準線との差を報告する。Windows で流す場合は通し
  - `python -m tests.smoke_app`（あれば）
- 統合レビュー: `deep-reviewer`（複数タスクを跨ぐ差分・暫定 70 §7 の受け入れ条件 1〜17 の達成）と `codex-reviewer`（標準レビュー・`--base f38114f7`）
- 実機目視（ユーザー・Windows / macOS）: 下の目視項目

### 目視項目（ユーザー）

1. 構成セットの「名前を付けて保存」で `config/user/keymaps/` を選ぶ → 確認が出る（「構成セット」「キーマップ 用の保存先」）。キャンセルで保存されない・「保存する」で保存される
2. 同じ操作で `config/user/keymap_sets/` や任意のフォルダを選ぶ → 確認が出ない
3. Export で `config/` 直下の `config.json` を選ぶ → 「アプリの設定用のフォルダ」と「起動設定」の文言が出る
4. キーマップ / トリガーセット / 出力シーケンスの「名前を付けて保存」で別の種類のフォルダ（例: キーマップを `config/user/sequences/`）→ 確認が出る。キャンセルでラベルが変わらない
5. 構成セット保存ダイアログで子を「別名保存」にして別の種類のフォルダを選ぶ → 確認が出る。キャンセルで行の選択ダイアログに戻る
6. 英語表示（言語設定 en）で 1 の確認の文言が英語になる
7. ダイアログの見た目（長いパスの折り返し・ボタンの並び「保存する / キャンセル」・Enter でキャンセル）

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§7）
2. `instructions/phase/91_default_folder_kind_confirm/tasks/task_01〜04`（各タスクの範囲）

## 含まない

- 正本反映・暫定 70 の凍結・decisions_archive・refactor_check（task_06）
- idea_86（スコープ外）

## 確認

- verifier の結果が pass（Mac の tests_ui は基準線から新しい失敗が無い）
- 統合レビュー 2 系統の指摘を採否判断（ユーザー）し、必要な修正を task_05a 以降で反映
- ユーザーの目視 1〜7 が OK

## 完了条件

- 上記確認 pass・統合レビューの指摘の処置済み・**目視 OK（ユーザー）**。
