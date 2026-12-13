# task_04_spec_promotion

## 目的

暫定 75 の確定した内容と実機の結果を正本へ昇格し（暫定 75 §8）、phase 104 を締める。**コード・スキーマは変えない**（レビューで不具合が見つかったら止めてユーザーへ報告する）。テストは完了前レビューの指摘で承認された 1 件だけ足す。

## 対象範囲（文書と、承認されたテスト 1 件）

### `tests_ui/test_app_ui_flows.py`（完了前レビューの指摘・ユーザー承認 2026-12-13）

- 実物の App が、aqua のときだけ `::tk::mac::Quit` を登録していることを見るテストを 1 つ足す。

### `instructions/common/spec_detail/features.md`

- §4.6「モーダルの間の終了」: 冒頭の入口に macOS の OS からの終了の要求を加える。「保証の範囲外」から Cmd+Q・Dock を外し、ファイル選択の間は ✕ について残す。初期化が終わるまでの終了を範囲外に加える。
- §4.8「メニューの処理」: 次を始めない条件に OS のファイル選択の間を加える。
- §4.8 に 2 項目を足す: 「OS からの終了の要求」（登録・入口の判定・遅着・ログアウトの実機の結果）と「OS のファイル選択の入口」（数・保護の範囲）。

### `instructions/common/codebase_map.md`

- ツリーに `file_dialog.py` と `controllers/mac_quit_entry.py` を足し、QuitFlowController・modal・menu_command_queue の節に 1 行ずつ足す。

### フェーズの締め

- 完了判定前のレビュー（`deep-reviewer` と `codex-adversarial-reviewer`。採否はユーザー）。
- 暫定 75 の凍結（ヘッダ）と `instructions/history/README.md` の状態。
- `.claude_data/state/decisions_archive/104_mac_quit_entry.md` の作成・`decisions.md` の phase 104 の節を索引 1 行へ。
- `instructions/backlog/INDEX.md` の idea_75 を完了にして `INDEX_done.md` へ移す。
- `/refactor_check`（測定は verifier）→ `instructions/phase/current.md`・`residuals.md` の差し替え。
- `/save_state` → `/save_handoff` を完了のコミットに含める。

## 読むファイル

- `instructions/history/75_mac_quit_entry.md` §2・§3・§8
- `instructions/common/spec_detail/features.md:1225-1237`・`1486-1501`
- `keyseq/presentation/controllers/mac_quit_entry.py`・`keyseq/presentation/file_dialog.py`（書いた内容と実装の照合）

## 含まない

- コードの変更・暫定 75 §7 のスコープ外の項目
- 既知の止まり（`test_config_io_characterization_keymap_set_startup`・Mac）の修正（`pitfalls/test_baseline.md` に記録済み）

## 確認

- 正本の記述が暫定 75 §3 と実装に一致し、「流れを通らない」の古い記述が残っていない（`grep -rn "Cmd+Q" instructions/common/spec_detail`）
- `tests/` 全体が pass・`tests_ui.test_mac_quit_entry` と `tests_ui.test_quit_flow` が pass
- 2 つのレビューの指摘が、反映・不採用・後送りのどれかに決まっている
- handoff.md が 1,500 文字以内・session.md が 3,000 文字以内

## 完了条件

- 上記確認 pass・**レビューの指摘の採否をユーザーが確定**（文書は完了判定前の 2 本を必須レビューとする。追加のテストと指摘の反映は reviewer が見る）。
- 実機目視は task_03 で済み（本タスクでは行わない）。
