# task_04_promote_and_record

## 目的

暫定 67 v0.3 と task_03a・03b で足した規則を正本へ昇格し、暫定 67 を凍結し、フェーズの記録を行う。
文書だけの作業で、コードは変えない（`.claude/rules/task_execution.md`「フェーズ完了時」）。

## 対象範囲（文書のみ）

- `instructions/common/spec_detail/data_schema/5_08_10_nearby_relocation.md`（新節 §5.8.10「構成セットと同じフォルダへの付け替え」）を作り、
  `data_schema.md` の §5.8 の一覧に 1 行足す。中身は暫定 67 の §2〜§6 の確定内容に、次を反映したもの:
  - 移す先の名前 = **source のファイル名そのまま**（使用済みのときだけ `<stem>_N.json`・整形しない。D3・F5）
  - 移す子に別名保存を選んだら移す先の名前を割り当てない（H2）
  - 元ファイルの保護の照合先 = 書き込む子の保存先・構成セット本体・startup・個別プリセットの複製先（preview の検証で）。
    照合は比較用表記に加えて実体のパス（realpath）・同じファイルか（samefile）でも行う（F3・C1）
  - 検証は個別プリセットの複製・`hotkey_presets_path` の書き換えより前に通す（F4・D7。nearby 以外の別名保存でも同じ）
  - 付け替える保存では、計画を組んだ後に保存先がずれた行を計算し直しの確認へ回す（F1）。計算し直しの行でも移す子は source_path なしとして扱う（F2）
  - 既知の制約（暫定 67 §6 の 2 点 + H1・H3・D1）
- 既存の節へ参照の 1〜2 行を足す（中身は §5.8.10 に置く）:
  - `data_schema.md:198` 付近「既に source_path を持つ子はその保存先を使う」→ nearby の例外（§5.8.10）
  - §5.8.3: 移す子と直接の親は dirty でなくても行に出し「保存しない」を選べない
  - §5.8.4: 移す子は `SHARE_NEW_COLLIDES` で source_path なしと同じに扱う
  - §5.8.5: 再計算後の上書き確認は、確認で選択が変わったら計算し直し、確認が要る行が無くなるまで繰り返す。確認済みの「行 × 保存先」は再び聞かない（C2・D2。全部の保存に共通）
  - §5.8.6: 元ファイルの保護による中止は書き込み前（何も書かない）。暫定 67 §10 の「§5.8.6（書き込み前検証）」は誤りで、検証の規定は §5.8.10 に置く（D4）
- `features.md` §4.6「保存先の確認ダイアログ」: nearby で既存の子も移す・元は残す・共有は写し・移す子と親は保存しないを選べない（§5.8.10 を参照）。
  **default 側の文言を明確化**（新しい子だけ既定の保存先・既存の子は今の保存先）。
- `instructions/common/codebase_map.md`: `RelocationPlan`（`application/save_plan.py`）・`ConfigService.resolve_relocation` / `preview_child_payloads` の `relocate_existing`・
  `save_path_resolution.relocated_save_path` / `is_relocated_source`・`save_plan_execution._validate_relocation_sources`・`keymap_set_io` の `_relocation_targets_changed` / 計算し直しの繰り返し。
- 台帳類
  - 暫定 67 の凍結（状態行）と `instructions/history/README.md` の 67 の行
  - `decisions_archive/88_save_nearby_relocates_children.md`: `decisions.md` の phase 88 の節を移し、保留・除外の中身（task_01・03a・03b の reviewer 参考指摘・H1〜H5・D1〜D8・C1〜C5 の行き先）を残す。`decisions.md` のアーカイブ索引に 1 行
  - `instructions/backlog/deferred_tasks.md` に保留の点（reviewer 参考指摘のうち残すもの）
  - `current.md` の完了記載（完了フェーズのリンクは直近 3 件・次採番）
  - idea_74 を完了にして `INDEX_done.md` へ移す
  - `/refactor_check`（`split_payloads.py`・`keymap_set_io.py`・`_confirm_recalculated_overwrites` を含む）

## 読むファイル

- `instructions/history/67_save_nearby_relocates_children.md`（全体）
- `instructions/phase/88_save_nearby_relocates_children/task_03_review_findings.md`・`tasks/task_03a_review_fixes.md`・`tasks/task_03b_completion_review_fixes.md`
- `.claude_data/state/decisions.md` の phase 88 の節
- 正本の該当箇所（上の各節）

## 含まない

- コードの変更・idea_79〜81 の内容

## 確認

- reviewer（文書の整合）: 正本が暫定 67 v0.3・task_03a/03b と実装に合っているか / 漏れ（deep-reviewer の D1〜D8 のうち task_04 分）/ リンクと番号の誤り

## 完了条件

- **reviewer 採用**。`/refactor_check` の判定を完了報告に書く。実機目視は不要。
