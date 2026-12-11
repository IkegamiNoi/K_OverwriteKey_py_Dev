---
name: save_handoff
description: session.md から handoff.md を再生成する
---

`.claude_data/state/session.md` を読み、新セッションの最初に渡すための再開プロンプトとして
`.claude_data/state/handoff.md` を生成（または更新）してください。

## 前提（厳守）: 生成前に session.md を最新化する
handoff.md は session.md を唯一の入力にするため、**生成前に session.md が現在の作業状態を反映していること**を必ず確認する。
- `phase` / `current.focus` / `last_action` / `next_action` が、直近の会話・コミット状態・現フェーズ（`instructions/phase/current.md`）と食い違う、または古いフェーズのままなら、**先に `/save_state`（`.claude/skills/save_state/SKILL.md`）の手順（更新 + 肥大化防止ルール）に従って session.md を最新化してから** handoff.md を生成する。
- stale（陳腐化）と bloat（肥大化）は同じ扱い: どちらも「先に session.md を正す → それから handoff を作る」。
- **stale な session.md からは絶対に handoff を生成しない**（古いフェーズ情報が次セッションへ伝播し事故になる）。

## 含める内容（この節だけで構成する）
1. 「過去の会話履歴は参照しない・必要になったファイルだけを読む」の 1 行
2. 現在の作業の 1 行サマリ（`session.md.current.focus` を写す）
3. 次アクション（`session.md.next_action` から。未完了のタスクがあればタスク定義のパスを書く）
4. blockers（`session.md.blockers` から）
5. 「常に守ること」（既存の行を維持する。全作業に効くものだけ）

### 肥大化防止（厳守）

handoff.md は開始フックで毎回全文が注入される。**フック出力は 10,000 文字を超えると先頭 2,000 文字しか渡らない**ため:

- **全体で 1,500 文字以内**。超えたら下の置き場へ移してから生成する
- 次のものは handoff.md に書かない（置き場が正）:
  - 罠・傾向・Codex の癖 → `instructions/common/rules_detail/pitfalls/<話題>.md`
  - 確認コマンド・テスト結果・既知の失敗 → `pitfalls/test_baseline.md`（最新の実測は上書き）
  - 完了フェーズの要点・残件 → `decisions_archive/<phase>.md`・`instructions/phase/residuals.md`
  - ファイルの探し方 → `CLAUDE.md`「必要になったら読む索引」
  - 次採番 → `instructions/phase/current.md`

## ルール
- 既存の `handoff.md` を Read して構造を踏襲
- 機械的な再生成で十分（過剰に手を入れない）
- 出力後、変更があれば 1 行で要約
- session.md の最新化（stale / bloat の是正）は冒頭「## 前提（厳守）」に統合。入力が現状を反映していることを必ず先に担保する

## プロジェクト固有指示の連携
プロジェクト固有の確認コマンドや注意事項は `.claude/skills/save_handoff/project.md`（任意ファイル）に書く運用を想定。
存在すればそれを優先する。

## 推奨タイミング
- `/save_state` の直後に手動で実行する
- もしくは「今日の作業ここまで」と区切るタイミングで
- フェーズ切替時（例: `instructions/phase/11_node_move` → `instructions/phase/12_<topic>`）も再生成する
