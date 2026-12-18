# task_03_promote_and_close

## 目的

暫定 78 §11 を正本へ昇格し、暫定 78 を凍結して phase 109 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書作業のみ（メインセッションが直接行う・`agent_selection.md`）。コードは変えない。**

## 対象範囲（文書のみ）

### 正本

- `instructions/common/spec_detail/features.md` §4.6「出力シーケンスの編集」（905 行〜）:
  - 種類の候補（制御 / カウンター・制御の操作からカウンターを外す・制御の操作の既定と未知の op）
  - カウンターの操作と欄（増やす / リセット / 値を入力 / ファイルの行・共有のカウンター名・開始値は名前に属す・往復で値を残す）
  - 「開始値の確定」の「op を「カウンター」以外にして OK したら書かない」→ 操作 増やす以外
  - 既存の行の復元（4 種 → カウンター・保存値 `counter` 等は未知の種類のまま）
  - 「種別ごとの表示」の「system / file_line の欄」・「開いたときの入力先」の種別の列挙と、**隠れた欄からのフォーカスの移し**（対象外 → 移す・カウンターの操作の切替は操作のドロップダウンへ）
- `instructions/common/spec_detail/ui_terms.md`「アクションの種類の表示名」: 表にカウンター（`counter_group`・画面の上だけ）・`file_line` / `counter_text` は種類の候補に出ず操作の表示名になる旨・78 行の注記を 増やす / リセット / 値を入力 / ファイルの行 へ
- `instructions/common/codebase_map.md:148` 付近: `action_control_fields.py` の説明（制御の欄）と `action_counter_fields.py` の行を足す

### 締め

- 暫定 78 のヘッダを凍結へ・`instructions/history/README.md` の 78 の行
- `.claude_data/state/decisions_archive/109_counter_action_group.md`（`decisions.md` の phase 109 節を移し、本体の「アーカイブ索引」に 1 行）
- `instructions/phase/current.md`（アクティブなフェーズ = なし・直近の領域・完了フェーズのリンクは直近 3 件）
- idea_94 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer
- `/save_state` → `/save_handoff`

## 読むファイル

1. `instructions/history/78_counter_action_group.md`（全体）
2. 上記正本の該当節のみ
3. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`

## 含まない

- コードの変更
- Windows の目視と全体テスト（残件として decisions_archive に書く）

## 確認

- 正本の記述が暫定 78 §2〜§7 と実装（`action_dialog.py` / `action_control_fields.py` / `action_counter_fields.py`）に一致すること（deep-reviewer）
- 相対リンクが実在すること

## 完了条件

- deep-reviewer 採用・Codex 敵対的レビューの指摘をユーザーが採否。
- Mac の実機目視（task_01・task_02 分）はユーザー。Windows の目視と全体テストは残件。
