# task_04_promote_and_record

## 目的

暫定 68 v0.4 と task_03a・03b の内容を正本へ昇格し、暫定 68 を凍結し、フェーズの記録を行う。
文書だけの作業で、コードは変えない（`.claude/rules/task_execution.md`「フェーズ完了時」）。

## 対象範囲（文書のみ）

- `data_schema.md` §5.3: 新しい項 `child_save_location`（phase 89）。値・読み方（trim・完全一致・未記録・通常のファイルでないパスは開かない・`RecursionError`）・
  runtime に載せない（単一 JSON の Import で入っても保存・Export は書かない = 知らないキー一般の既存の挙動・指摘 D）・書く契機（本体の書き込みの成功時だけ）・
  保存の開始時に 1 回だけ読む・旧版で消える受容・起動設定だけ失敗した後の再試行の既知の制約（idea_81）。
- `data_schema.md` §5.1: 条件付きで出力しないキーの例に加える。
- `data_schema.md` §5.4（`:198`）: nearby の例外を「問いかけで nearby を選んだ保存」に限定し、上書き保存は記録に従う旨（deep 11）。
- `data_schema/5_08_03_save_plan.md`: **既存の子の source_path の予約**の規定（`split_base_dir` のある保存すべて・付け替えの有無に関わらず。deep 2）。§5.8.10 からはここを参照する。
- `data_schema/5_08_10_nearby_relocation.md`: 対象を「問いかけで nearby を選んだ保存」に限定・記録 nearby の上書き保存は移さない。予約は §5.8.3 を参照。
  既知の制約の 2 点目は前半（毎回の問いかけ）だけ消し、後半を「問いかけで nearby を選んだ保存では」として残す（deep 10）。コピーした構成セットの子の共有（暫定 68 §5）・
  既定の領域の新しい子の予約の不足（idea_80）を足す。`data_schema.md` の §5.8 の一覧の 1 行も追従。
- `features.md` §4.6「保存先の確認ダイアログ」: 表示する条件（名前を付けて保存・記録の無い上書き保存）・× / Esc は今回だけ既定の保存先で記録を変えない・
  「既存の子も写して付け替え」は問いかけを出した保存で選んだとき・記録の保存（deep 9）。
- 暫定 68 §4 の表の書き方（deep 1: 名前を付けて保存でも × / Esc に備えて保存先の記録を読む・× / Esc の意味は「保存先ファイルの記録を保つ」）は正本の文面に反映する。旧名 `choose_split_base_dir_for_keymap_set` を正本で使わない（deep 8）。
- `codebase_map.md`: `:71` の旧名（E）を `ask_save_location` / `save_location_decision.decide_save_location` へ・`child_save_location.py` を ConfigService の表へ（ファイル数も）・`ConfigService.read_child_save_location`（deep 6）。
- 台帳類
  - 暫定 68 の凍結（状態行）と `instructions/history/README.md` の 68 の行
  - `decisions_archive/89_save_location_prompt_only_on_save_as.md`: `decisions.md` の phase 89 の節を移し、保留・除外の中身を残す。`decisions.md` のアーカイブ索引に 1 行
  - `instructions/backlog/deferred_tasks.md` に保留の点（deep 4・5・7）
  - `current.md` の完了記載（完了フェーズのリンクは直近 3 件・次採番）・phase 88 の領域の残件から idea_79 を外す
  - idea_79 を完了にして `INDEX_done.md` へ移す（idea_80〜83 は残す）
  - `/refactor_check`（メトリクス収集は verifier）

## 読むファイル

- `instructions/history/68_save_location_prompt_only_on_save_as.md`（全体）・`tasks/task_03a_*.md`・`tasks/task_03b_*.md`
- `.claude_data/state/decisions.md` の phase 89 の節
- 正本の該当箇所（上の各節）

## 含まない

- コードの変更・idea_80〜83 の内容

## 確認

- reviewer（文書の整合）: 正本が暫定 68 v0.4・task_03a/03b と実装に合っているか / deep-reviewer の 1・2・6・8〜11 と D・E の漏れ / リンクと番号の誤り

## 完了条件

- **reviewer 採用**。`/refactor_check` の判定を完了報告に書く。実機目視は不要。

## 結果（2026-12-04）

- 正本反映・凍結・台帳はメイン。reviewer 採用（参考 1 = `codebase_map.md` の ConfigService の表に `sample_install.py` が無くファイル数が 1 少ない → 行を足して 19 に・参考 2 = deep 12 の除外理由の書き足しは任意で見送り）。
- `/refactor_check`: **不要**（M1〜M6 の根拠は `decisions_archive/89` の末尾）。
