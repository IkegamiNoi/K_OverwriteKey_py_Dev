# task_03_mac_manual_check

## 目的

task_01・task_02 の変更を Mac の実機で確かめ、暫定 75 §3.3 の 1〜7 の結果を記録する（受け入れ条件 §6 の 1〜7・9）。
目視は**ユーザーが行う**（Q3 = 開発実行と `.app` の両方）。メインは手順書の用意・`.app` のビルドの依頼・結果の記録を行う。**コードは変えない。**

## 対象範囲（文書と `.app` のビルドのみ）

### `instructions/phase/104_mac_quit_entry/manual_check.md`（新規）

- 暫定 75 §3.3 の 1〜7 を、画面の操作の手順・期待・記録する項目（Tk の版・経路・結果）に落とした手順書。M1〜M8 の各項に「実際」欄を置く。
- §3.3 の 7（待ち行列に並んだ「終了」と待ち行列の外のファイル選択）は、人の手では時機を合わせられないため tests_ui（`test_queue_waits_for_file_dialog_and_then_runs`）で確認済みとし、実機では「待ち行列の外で開いたファイル選択の間の Dock の『終了』」で代える。

### `.app` のビルド（verifier に依頼）

- メインのフォルダの `packaging/sources/` の 2 つのアーカイブを worktree の `packaging/sources/` へ写し（どちらも gitignore の対象かを確かめる）、`../../../.venv/bin/python -m PyInstaller packaging/macos/keyseq.spec` で worktree の `dist/K-KeyBridge.app` を作る（`packaging/README.md`「macOS」の 1〜3）。
- 再ビルドで署名が変わるため、ユーザーがアクセシビリティの許可を取り直す（`tccutil reset Accessibility io.github.ikegaminoi.k-keybridge` → 起動して許可）。

### 結果の記録

- `manual_check.md` の「実際」欄と、暫定 75 §2 の「実機の結果」（§3.3 の各項・Tk の版）。
- 受け入れ条件を満たさない結果（確認を経ずに終わる・ファイル選択が戻る前に親が閉じる・ログアウトで「保存しない」でも App が終わらない等）が出たら、**直さずに止めてユーザーへ報告する**（設計の見直しは暫定 75 の改訂から）。

## 読むファイル

- `instructions/history/75_mac_quit_entry.md` §3.3・§6
- `packaging/README.md`「macOS」（ビルドの手順と再許可）

## 含まない

- コードの変更（不具合が見つかったら報告して止める）
- 正本 `features.md`・`codebase_map.md` の更新（task_04）
- Windows の目視（Windows の挙動は変えていない。全体テストで確認済み）

## 確認

- `manual_check.md` の M1〜M8 の「実際」欄がすべて埋まっている（開発実行と `.app` の別を含む）
- 暫定 75 §2 に実機の結果が記録されている
- `.app` のビルドが通り、`codesign --verify --deep --strict dist/K-KeyBridge.app` が通る

## 完了条件

- 上記確認・受け入れ条件 §6 の 1〜7・9 を満たす結果（満たさないものはユーザーの判断で扱いを決めた記録）・**reviewer 採用**（手順書と記録の整合）。
