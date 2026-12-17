# task_04_spec_promotion

## 目的

暫定 76 の確定した内容と実機の結果を正本へ昇格し（暫定 76 §8）、phase 106 を締める。**コード・テスト・スキーマは変えない**（レビューで不具合が見つかったら止めてユーザーへ報告する）。

## 対象範囲（文書のみ）

### 正本 `instructions/common/spec_detail/`

- `key_input.md` §7.9「記録中の入力ソース」: 切替の呼び方・切替待ちの間の扱い・成否の確かめ方（「読み直して確かめる」を差し替え）・アプリの終了・受容。
- `key_input.md` §7.4「記録中の IME」: 終了のための復元をしないのは Windows の記述とし、macOS は §7.9 を参照する。
- `architecture.md` §3.6: `ImeBackend` に終了時の口があることと、`main.py` が呼ぶ位置。

### `instructions/common/codebase_map.md`

- `main.py`・`macos/input_source.py`（と `MacImeBackend`）の行、phase 60 のテストの行に `tests_ui/capture_tracker_stub.py`。

### フェーズの締め

- 完了判定前のレビュー（`deep-reviewer` と `codex-adversarial-reviewer`。採否はユーザー）。
- 暫定 76 の凍結（ヘッダ）と `instructions/history/README.md` の状態。
- `.claude_data/state/decisions_archive/106_mac_input_source_switch.md` の作成・`decisions.md` の phase 106 の節を索引 1 行へ。
- `instructions/backlog/INDEX.md` の idea_92 を完了にして `INDEX_done.md` へ移す。
- `pitfalls/test_baseline.md`: `test_action_dialog_control` の 5 件はロックを解くと通る（44 件 OK）。
- `/refactor_check`（測定は verifier・PHASE_BASE = 890eec90）→ `instructions/phase/current.md`・`residuals.md` の差し替え。
- `/save_state` → `/save_handoff` を完了のコミットに含める。

## 読むファイル

- `instructions/history/76_mac_input_source_switch.md` §2・§3・§8
- `instructions/common/spec_detail/key_input.md` §7.4「記録中の IME」・§7.9「記録中の入力ソース」
- `keyseq/infrastructure/os_backend/macos/ime_backend.py`・`input_source.py`・`main.py`（書いた内容と実装の照合）

## 含まない

- コードの変更・暫定 76 §7 のスコープ外の項目・idea_93（編集の窓の間の Cmd+Q）

## 確認

- 正本の記述が暫定 76 §3 と実装に一致し、「読み直して確かめる」の古い記述が正本と `codebase_map.md` に残っていない
- `tests/` 全体が pass（Mac）
- 2 つのレビューの指摘が、反映・不採用・後送りのどれかに決まっている
- handoff.md が 1,500 文字以内・session.md が 3,000 文字以内

## 完了条件

- 上記確認 pass・**レビューの指摘の採否をユーザーが確定**（文書は完了判定前の 2 本を必須レビューとする）。
- 実機目視は task_03 で済み（本タスクでは行わない）。
