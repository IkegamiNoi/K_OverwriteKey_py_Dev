# task_03_promote_and_close

## 目的

暫定 79 §11 を正本へ昇格し、暫定 79 を凍結して phase 110 を締める（`.claude/rules/task_execution.md`「フェーズ完了時」）。
**文書作業のみ（メインセッションが直接行う・`agent_selection.md`）。コードは変えない。**

## 対象範囲（文書のみ）

### 正本

- `instructions/common/spec_detail/features.md`:
  - 「ヘルプメニュー」（:1081）: 「ライセンス」を cascade にし子「このアプリ」「サードパーティ」
  - 「バージョン情報・ライセンス」（:1146〜）の「ライセンス」の条項（:1149）を 2 つの窓に書き分ける（題名・内容・大きさ・2 ペイン・初期選択・エラー表示・再度開いたとき・`deiconify` の条件・コピーは OS の標準のキー）
  - :1126「ライセンス窓は名前付きフォントだけを使い、変更の通知は受けない」→ 両方の窓の本文は名前付きフォントで追従し、サードパーティの窓だけが一覧の行の高さと版の列の幅のために通知を受ける
  - :1155 の「全文には ` — ` を含めない（`tests_ui/test_help_window.py` が件数をこの文字列で数える）」の理由を外す
  - :1163 の README の条項（「ライセンスの窓の Python の項」）→ 「サードパーティ」の窓の Python の項
  - 「ライセンス窓」を名指す条項（:728・:1125・:1169・:1204・:1239・:1297・:1514・:1516・:1522）を 2 つの窓に読める書き方へ
- `instructions/common/spec_detail/architecture.md:51`（`LicenseWindowController` が窓のクラスごとに 2 つ）
- `instructions/common/codebase_map.md`（:59 の `window_menubar` の呼ぶ側・:191・:523 の `effective_always_on_top` の対象の窓・:1064・:1067 の導線）

### 締め

- 暫定 79 のヘッダを凍結へ・`instructions/history/README.md` の 79 の行
- `.claude_data/state/decisions_archive/110_split_license_window.md`（`decisions.md` の phase 110 節を移し、本体の「アーカイブ索引」に 1 行）
- `instructions/phase/current.md`（アクティブなフェーズ = なし・直近の領域・完了フェーズのリンクは直近 3 件）
- idea_96 を `instructions/backlog/INDEX.md` から `INDEX_done.md` へ（完了）。idea の概要の「3 列」を確定の 2 列に整える
- `/refactor_check`（計測は verifier）→ 判定を完了報告へ
- deep-reviewer（フェーズ完了判定）と codex-adversarial-reviewer
- `/save_state` → `/save_handoff`

## 読むファイル

1. `instructions/history/79_split_license_window.md`（全体）
2. 上記正本の該当行のみ・`keyseq/presentation/help/license_window.py`（記述の裏取り）
3. `.claude/skills/refactor_check/SKILL.md`・`.claude/skills/save_handoff/SKILL.md`

## 含まない

- コードの変更
- Windows の目視と全体テスト（残件として decisions_archive に書く）

## 確認

- 正本の記述が暫定 79 §2〜§7 と実装（`license_window.py`・`menu_bar.py`・`app.py`）に一致すること（deep-reviewer）
- `grep -n "ライセンス窓\|ライセンスの窓" instructions/common/spec_detail/features.md` の各行が 2 つの窓に読めること
- 相対リンクが実在すること

## 完了条件

- deep-reviewer 採用・Codex 敵対的レビューの指摘をユーザーが採否。
- Mac の実機目視（暫定 79 §9-9）はユーザー。Windows の目視と全体テストは残件。
