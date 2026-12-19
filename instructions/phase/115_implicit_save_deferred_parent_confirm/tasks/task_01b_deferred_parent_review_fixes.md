# task_01b_deferred_parent_review_fixes

## 目的

task_02 の完了判定レビュー（deep-reviewer「修正要（軽微）」・Codex 敵対的 needs-attention）のうち、ユーザーが直すと決めた A・B・C・E を実装する（2026-12-19 ユーザー判断）。D（正本の見出し）はメインが正本 §5.8.6 で済ませた。
根拠 = 正本 `spec_detail/data_schema/5_08_06_dependency_index.md` の「見送りの持ち越しと、保存確認での確認」の項（task_02 で改訂済み・暫定 80 は凍結済みなので根拠に引かない）。

**presentation 限定（`keymap_set_io.py` とテスト）。locales・domain / application・戻り値（bool）は変えない。**

## 対象範囲（`keymap_set_io.py` とテストのみ）

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- **A. 共有トリガーセットの識別**: 未解消の値に、トリガーセットなら**見送った時点のメンバー全員の id**（`trigger_set_members(self._app.data, key)` の各 `id`。順を保つ）を持たせる（キーマップは空のタプル）。
  - 追加のとき、覚えている別のトリガーセットの項とメンバーが 1 人でも重なれば、新しく加えず既存の項のメンバーへ合わせる（同じ一覧を重ねて覚えない）。
  - 解けたかの判定: 覚えたメンバーの id のうち、`self._app.data["keymaps"]` に残っている最初の id で `trigger_set_members` を引く。誰も残っていなければ解けた。残っていれば、その一覧の先頭メンバーの `INTERNAL_TRIGGER_SET_DIRTY` が偽なら解けた。
  - 表示名: 覚えたメンバーのうち残っている最初のキーマップの label（空なら id）で `config_io.child_save.name.trigger_set` を作る。保存先は今どおり一覧の先頭メンバーの `INTERNAL_TRIGGER_SET_SOURCE_PATH`。
- **B. 保存ごとの刈り取り**: `save_keymap_set_to` の成功で未解消へ加える直前に、`_remove_resolved_deferred_parents()` を呼ぶ（見送った親を dirty に戻した後なので、今回見送った親は消えない）。
- **C. 出し直す通知**: 「やめる」で出し直す文は次のとおり。
  - 履歴の記録に失敗した保存なら、今どおりその理由（`auto_clear=False`）。
  - そうでなければ保存の完了文。**その保存で見送りの通知が入っていなければ**、刈り取り後に残っている未解消の種類で通知を足す（全部トリガーセットなら `config_io.keymap_set.deferred_trigger_set_notice`、そうでなければ `config_io.keymap_set.deferred_child_files_notice`。今の `save_keymap_set_to:282-288` と同じ決まり。共通の小関数にしてよい）。
  - 覚えておく値の形は自由（例: 完了文・その保存に見送りの通知が入ったか・履歴の失敗の理由）。

### テスト（`tests_ui/test_keymap_set_deferred_parent_confirm.py`・`tests/test_per_keymap_bulk_save.py`）

- 値の形の変更に合わせて既存テストを直す（期待値・前提の書き換え）:
  - `tests_ui/test_keymap_set_deferred_parent_confirm.py:25`・`99`・`120`・`175`・`186`・`200`・`201`（`= None` で入れている。トリガーセットの 175・186 はメンバーの id を入れる形へ）・`:31`（`_deferred_flash` の形）
  - `tests/test_per_keymap_bulk_save.py:1277`（`_deferred_flash` の形）
- 追加:
  - A: 共有トリガーセット（メンバー a・b）を見送った後、代表 a を `data` から消しても未解消が残り確認が出る・表示名は b の label。同じ一覧を別のキー（b）で再び見送っても 1 行のまま。メンバーが全員消えたら解ける。
  - B: `save_keymap_set_to` の成功で、未保存の印が偽になった既存の未解消が除かれ、今回見送った親は残る。
  - C: 持ち越しだけの確認（今回の保存は見送りなし）で「やめる」→ 出し直す文に見送りの通知が入る。今回見送った保存では通知が 2 度入らない。履歴の記録の失敗は理由が優先（既存テストを保つ）。
  - E: `ask_choice` に `default="abort"`・`cancel="abort"` が渡ること。

### 設計メモ / 制約

- 戻り値（bool）・locales・正本は変えない。キーマップの id の再利用は既知の限界として保留（正本に記載済み）。
- 関数はおおむね 30 行以内。

## 読むファイル

1. `instructions/common/spec_detail/data_schema/5_08_06_dependency_index.md:11-27`（根拠）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象・全体）
3. `tests_ui/test_keymap_set_deferred_parent_confirm.py`（編集対象・全体）
4. `tests/test_per_keymap_bulk_save.py:1230-1290`（task_01 で足した 3 件）

## 含まない

- 保留にした指摘（id の再利用・置き換え中の例外・本物の保存を通す結合テスト・経路ごとのテスト）→ decisions_archive の残件（task_02）
- 正本・暫定仕様・state の文書（task_02）

## 確認

- verifier: `compileall -q keyseq`・`tests_ui.test_keymap_set_deferred_parent_confirm`・`tests.test_per_keymap_bulk_save`・`tests.test_app_on_close`・`tests` 全体が pass
- 上の追加テストが各 1 件以上ある

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_02 でユーザーへ依頼する。
