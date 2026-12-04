# task_03b_pre_completion_review_fixes

## 目的

task_03 のフェーズ完了判定前のレビューの指摘のうち、ユーザーが採用した分を直す（ユーザー判断 2026-12-04「他は推奨で良い」）。
- C3（Codex 敵対的 medium 2）: task_03a で足した予約のテスト 3 件が Windows でパスの区切りの違いにより落ちうる → 比較を区切りに依らない形へ。
- C4（Codex 敵対的 next step）: 子の書き込みの失敗のテストが default → default の比較で、構成セット本体の先行書き込みを検出できない → 記録が変わる保存での失敗のテストを足す。
- deep-reviewer 3: `_reserve_existing_children` の引数 `relocate_existing` が未使用になった → 外す。
**テスト 2 ファイル + application 1 ファイル（引数の削除だけ）。挙動・スキーマ不変**。
C1 は idea_83・C2 は idea_80 へ分離（本タスクの対象外）。

## 対象範囲

### deep-reviewer 3: `keyseq/application/config_service/split_payloads.py`

- `_reserve_existing_children`（`:98-101` の定義）から引数 `relocate_existing` を削除し、呼び出し（`:60`）も渡さない。他の `relocate_existing` の使い方は変えない。

### C3: `tests/test_save_nearby_relocation.py`

- `test_nearby_overwrite_reserves_existing_sequence_before_new_sequence`（`:558-586`）・`..._keymap_before_new_keymap`（`:588-`）・`..._trigger_set_before_new_trigger_set`（`:614-`）。
- `preview_child_payloads` の結果の辞書を `os.path.join` で作ったパスで直接引いている箇所、保存後の source_path を `os.path.join` のパスと `assertEqual` している箇所を、
  **両方を `self.service.canonical_path(..., self.root)` で揃えて比べる**形にする（例: `preview = {self.service.canonical_path(k, self.root): v for k, v in ...}`）。
  ファイルの中身の読み取り（`self.read(...)`）はそのままでよい。検証の意味（既存は元の名前・新しいものは `_2`）は変えない。
- 同ファイルの他のテストは変えない。

### C4: `tests_ui/test_save_nearby_relocation_rows.py`

- 既存の `test_recorded_default_child_write_failure_does_not_change_record`（`:1018-`）は変えない。
- 末尾へ 1 件追加: **記録が変わる保存**で子の書き込みが失敗する場合。
  - 構成フォルダの外の既存の構成セット JSON（`{"child_save_location": "default"}` のような記録 default）へ `save_keymap_set_to(save_path, ..., save_as=True)` 相当の名前を付けて保存を行い、
    `ask_save_location` が `"nearby"` を返すようにする（既存の手本: 同ファイルの task_02 の名前を付けて保存の流れのテスト）。
  - 子の書き込み（`keymaps` / `trigger_sets` / `sequences` の下）だけ `repository.save_json` を失敗させる。
  - 確かめる: 保存は失敗（偽）・**`save_json` が `save_path` に対して 1 度も呼ばれない**・`save_path` の JSON の中身全体が保存前と同じ（記録は default のまま）。
- `save_keymap_set_to` の実際の引数名・名前を付けて保存の経路は既存のテストに合わせる（推測で新しい引数を作らない。無ければ実装せずに報告）。

### 設計メモ / 制約

- 本体のコードの変更は引数の削除だけ。既存テストの期待値は変えない（変わるものがあれば実装せずに報告）。

## 読むファイル

1. `keyseq/application/config_service/split_payloads.py:30-115`
2. `tests/test_save_nearby_relocation.py` の冒頭（`setUp`・`path`・`read`）と `:558-650`
3. `tests_ui/test_save_nearby_relocation_rows.py` の task_02 で足した名前を付けて保存の流れのテストと `:1018-` の末尾

## 含まない

- C1（idea_83）・C2（idea_80）・deep-reviewer の 1・2・6・8〜11（task_04）・4・5・7（保留）・12（除外）。

## 確認

- verifier（Mac・`../../../.venv/bin/python`・tests_ui はモジュール指定）:
  - `-m compileall -q keyseq tests tests_ui` clean
  - `-m unittest tests.test_save_nearby_relocation -v` 全 pass
  - `-m unittest discover -s tests` 全 pass（基準 2356 件・skip 35）
  - `tests_ui.test_save_nearby_relocation_rows` pass
- 偽 pass の確認: C4 の新しいテストが、構成セット本体を子より先に書く変更（`save_plan_execution.py` の書く順を入れ替えた一時的な状態）で落ちること（verifier・一時変更は戻す）。

## 完了条件

- 上記確認 pass・**reviewer 採用**。

## 結果（2026-12-04）

- codex-implementer。verifier: compileall clean・`tests.test_save_nearby_relocation` 22 件・tests 2356 件（skip 35）・`tests_ui.test_save_nearby_relocation_rows` 26 件 pass。偽 pass の確認 OK（`test_save_as_nearby_child_write_failure_does_not_change_recorded_default` が落ちる）。
- reviewer 完了可（任意指摘 2 件は見送り・decisions.md）。
