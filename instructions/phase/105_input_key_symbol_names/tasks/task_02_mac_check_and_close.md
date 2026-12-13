# task_02_mac_check_and_close

## 目的

task_01 の変更を Mac の実機で確かめ、phase 105 を締める。目視は**ユーザーが行う**。**コードは変えない**（期待と違えば直さずに止めてユーザーへ報告する）。
目視は開発実行だけで行う（名前の決め方は `.app` でも同じコードを通り、ビルドで変わらないため）。

## 対象範囲（文書のみ）

- `instructions/phase/105_input_key_symbol_names/manual_check.md`（新規）: M1〜M4 の手順・期待・「実際」欄。結果を転記する。
- `instructions/common/codebase_map.md`: `tk_keys.py` の行に `resolve_input_key_name` を足し、`_grid_key_name_from_event` とテンキーの「記録」の呼び出し元の記述を合わせる。
- `instructions/backlog/idea_45_tk_key_capture_symbol_names.md`: 入力側が済んだことと残り（出力側）を追記。`INDEX.md` の idea_45 は出力側の残りとして未着手へ戻す（完了へは移さない）。
- `.claude_data/state/decisions_archive/105_input_key_symbol_names.md` の作成・`decisions.md` の phase 105 の節を索引 1 行へ。
- `/refactor_check`（測定は verifier）→ `instructions/phase/current.md`・`residuals.md` の差し替え → `/save_state` → `/save_handoff`。

## 読むファイル

- `instructions/common/codebase_map.md:223`・`905`・`1099`
- `.claude_data/state/decisions_archive/104_mac_quit_entry.md`（書式）

## 含まない

- コードの変更・出力側（idea_45 の残り）・Mac の異常終了（idea_92）
- Windows の目視（main への取り込みの後に全体テスト。記号キーの記録の目視は残件に書く）

## 確認

- `manual_check.md` の M1〜M4 の「実際」欄が手順ごとに埋まっている
- `grep -rn "この方法に変えていない" instructions/common/spec_detail` が 0 件
- handoff.md が 1,500 文字以内・session.md が 3,000 文字以内

## 完了条件

- 上記確認・目視の期待どおりの結果（違うものはユーザーの判断で扱いを決めた記録）・**完了判定前のレビュー**（`deep-reviewer` と `codex-adversarial-reviewer`。文書の整合も含む。reviewer は重ねない）の指摘の採否が決まっていること。
