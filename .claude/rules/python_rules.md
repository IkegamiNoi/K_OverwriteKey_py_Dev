---
paths:
  - "**/*.py"
  - "requirements*.txt"
  - "pyproject.toml"
---

# Python 限定ルール

## ■ 読込範囲

- プロジェクト全体を広く読まず、必要な範囲のみ読む（原則アプリ本体のソース配下）
- **原則読まないもの**: `__pycache__/`・`.pytest_cache/`・`.mypy_cache/`・`.ruff_cache/`・
  `.venv/`・`venv/`・`build/`・`dist/`・自動生成ファイル・キャッシュ・実行ログ・バイナリ成果物
- 依存定義（`requirements.txt` / `pyproject.toml` / `setup.cfg` / `setup.py`）と
  実行環境・ビルド関連ファイルは必要時のみ参照する

## ■ 依存追加

- 必要性がある場合のみ。標準ライブラリ・既存依存で実現できるなら追加しない
- 小さな修正のために新規ライブラリを導入しない

## ■ 実装・アーキテクチャ

- UI処理と業務ロジックを混在させない（画面側・イベント層にコアロジックを直接書かない）
- core / domain 相当層にUIライブラリ依存を持ち込まない
- UI層から永続化層・外部I/Oの具象実装を無秩序に直接参照しない
- 入力処理・状態管理・描画・保存処理の責務を混在させない。状態変更の入口を散らさない
- 座標変換・入力解釈のような中核ロジックは再利用可能な形で管理する
- データ構造は明示し、必要に応じて型注釈を付ける
- 例外は握りつぶさず、失敗理由が追える形にする
- 共通化が必要なものだけを共通化する。小さな修正のために大規模構造変更をしない

## ■ python 実行コマンド（EDIT REQUIRED）

この環境の python 実行コマンドはリポジトリルートの `.venv` を使う（`keyboard` /
`pyautogui` / `pynput` 等の依存はこの `.venv` にのみ導入済み。グローバルの `py`
ランチャには入っていないため使わない）。

- 実行パス: `<リポジトリルート>\.venv\Scripts\python.exe`
  - 絶対パス例: `C:\Users\ikega\Documents\GitHub\python_dev\K_OverwriteKey_py_Dev\.venv\Scripts\python.exe`
  - worktree からの相対パス例: `..\..\..\.venv\Scripts\python.exe`
  - **Mac**（phase 75）: `<リポジトリルート>/.venv/bin/python`（worktree から `../../../.venv/bin/python`。Homebrew の Python 3.13 + `python-tk@3.13`）。Mac では tests_ui を通しで走らせず、モジュールを指定して流す（モーダルで止まるモジュールがある・基準線は `instructions/phase/75_mac_support/mac_test_baseline.md`）
- 標準検証もこの python で実行する（`compileall` / `unittest discover -s tests` /
  `unittest discover -s tests_ui` / `-m tests.smoke_app`）。
- 一部の計画書は `py` ランチャ前提で記述されているが、実環境ではこの `.venv` に読み替える。
- **python 検証を Codex に依頼しない**。Codex はサンドボックス制約で python を一切起動できない
  （venv を worktree 内へ置いても不可。理由は
  `instructions/common/rules_detail/codex_operations.md` §0）。実測は `verifier` が行う。

## ■ テスト・確認

- 変更箇所に応じて最小限の確認を行う。静的確認・簡易実行確認を省略しない
- 失敗している既存テストは、今回変更との関係を切り分けて報告する
- 新規テストは必要なものだけ追加する

## ■ 禁止事項

- キャッシュ・生成物の手編集 / 仮想環境配下の不要な横断
- UI都合だけで依存方向を壊すこと / 単純な修正への外部ライブラリ追加
- 1ファイルへの責務の過剰集中
