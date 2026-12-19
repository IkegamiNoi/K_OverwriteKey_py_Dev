# task_01_remember_unrecorded_parents

## 目的

個別保存・個別読込で子の参照先が変わり、直接の親だけが未保存で残ったとき、その親を phase 115 の未解消へ加える（暫定 81 §3〜§5・§5b）。あわせて刈り取りを増やし、共有のトリガーセットの解ける判定をメンバー全員で見る形へ改め、確認の本文を変える。
**presentation 限定（`controllers/config_io/` と locales）。domain / application・保存の形・戻り値は変えない。**

## 対象範囲（presentation とテスト）

### `keyseq/presentation/controllers/config_io/keymap_set_deferred_parents.py`

- 公開メソッドを足す: `remember(kind, key)`（先に `_remove_resolved_deferred_parents()` を呼び、`_remember_deferred_parent(kind, key)` で加える）・`prune()`（`_remove_resolved_deferred_parents()` だけ）。
- **§3-6**: トリガーセットの項の判定を改める。覚えたメンバーの id のうち、`self._app.data["keymaps"]` に残っていて、`trigger_set_members(self._app.data, member)` の先頭の `INTERNAL_TRIGGER_SET_DIRTY` が真のメンバーが 1 人でもいれば**解けない**。そういうメンバーが 1 人もいなければ解ける（全員消えた場合も）。
- 表示名（`_deferred_parent_name` のトリガーセットの分岐）は、上の条件を満たす最初のメンバーのキーマップの label（空なら id）で作り、保存先はそのメンバーの一覧の先頭の `INTERNAL_TRIGGER_SET_SOURCE_PATH`。

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- 委譲の口を足す: `remember_unrecorded_parent(kind: str, key: str) -> None`（`self._deferred.remember`）・`prune_unresolved_parents() -> None`（`self._deferred.prune`）。

### 呼ぶ側（§3-1・§3-2）

- `trigger_set_file_io.py`
  - `_save_trigger_set`（112-128）: `source_path_changed` が真なら、未保存にしたメンバー全員について `remember_unrecorded_parent(CHILD_KEYMAP, <id>)`。保存が成功したら（変わらなくても）`prune_unresolved_parents()`。
  - 個別読込（`_apply_loaded_trigger_set` 付近・277-278）: `self._path_changed(previous_path, stored_path)` が真なら `remember_unrecorded_parent(CHILD_KEYMAP, <その時のキーマップの id>)`。
- `sequence_file_io.py`
  - `save_sequence_to_path`: `source_path_changed` が真なら `remember_unrecorded_parent(CHILD_TRIGGER_SET, <その時のキーマップの id>)`（`mark_trigger_set_dirty()` の後）。中身だけの保存では呼ばない。
  - `load_sequence_file`: 読込の前の出力シーケンスの保存先（`INTERNAL_SEQUENCE_SOURCE_PATH`）を覚え、読込の後の保存先（無ければ読み込んだパス）と `config_service.canonical_path(…, config_root)` で比べる。**前の保存先が空なら「変わった」**。変わったら `remember_unrecorded_parent(CHILD_TRIGGER_SET, <その時のキーマップの id>)`。
- `keymap_file_io.py`（`_perform_keymap_save` 付近・109-130）
  - 保存の前に、保存するキーマップのトリガーセットの保存先（`trigger_set_members(self._app.data, <保存するキーマップの id>)` の先頭の `INTERNAL_TRIGGER_SET_SOURCE_PATH`）と、そのメンバーの id を覚える。
  - 保存の後に同じ保存先を求め、`canonical_path` で比べて変わっていれば、保存したキーマップ以外のメンバーのうち未保存の印（`INTERNAL_KEYMAP_DIRTY`）が立っているものについて `remember_unrecorded_parent(CHILD_KEYMAP, <id>)`。
  - 保存が成功したら `prune_unresolved_parents()`。
- 呼ぶのは `self._app.keymap_set_io.<口>`（前例: `trigger_set_file_io.py:232`）。

### 文言（§3-5・§5）

- `keyseq/shared/i18n/locales/{ja,en,de}.json` の `config_io.keymap_set.deferred_parent_confirm_prompt` を書き換える。ja は暫定 81 §5 のとおり（`{action}`・`{parents}` はそのまま）。en / de は同じ趣旨（"have not yet recorded the new location of their child files" 相当）。`pitfalls/ui_text.md` に従う。

### テスト

- 偽 app に `keymap_set_io` が無い既存テストを直す（`Mock()` などを置く）: `tests/test_per_keymap_bulk_save.py:137`・`345`・`465`（`:152`・`:351`・`:470` の経路）。ほかに `keymap_file_io`・`trigger_set_file_io`・`sequence_file_io` を偽 app で動かすテストがあれば同様に（`grep -rn "TriggerSetFileIo\|SequenceFileIo\|KeymapFileIo" tests tests_ui` で探す）。**期待値は変えない**。
- 追加（新規 `tests_ui/test_unrecorded_child_ref_on_skip.py` または既存の `tests_ui/test_keymap_set_deferred_parent_confirm.py`）:
  - トリガー一覧の別名保存で保存先が変わる → メンバーのキーマップが未解消に入る。保存先が変わらない保存では入らない。
  - トリガー一覧の個別読込で別のパス → 入る。同じパス → 入らない。
  - 出力シーケンスの保存で保存先が変わる → その時のトリガーセットが入る。中身だけ → 入らない。読込で前の保存先が空 → 入る・同じパス → 入らない。
  - キーマップの個別保存で共有のトリガーセットの保存先が変わる → 保存しなかったメンバーのキーマップが入る。
  - 刈り取り: 未解消の親を個別保存した後（未保存の印が下りた）、再び未保存にしても、次の `confirm_continue` で確認が出ない。
  - §3-6: 共有一覧（メンバー a・b）を未解消にし、a の一覧を別の未保存でない一覧へ差し替えても、b の一覧が未保存なら解けず、表示名は b。b の一覧も未保存でなくなれば解ける。
  - 文言: 3 言語の `deferred_parent_confirm_prompt` が `{action}`・`{parents}` を持つ。
  - 呼ぶ側のテストは、`keymap_set_io` を `Mock` にして `remember_unrecorded_parent` の呼び出しを確かめる形でよい（tracker の振る舞いは tracker 単体で確かめる）。

### 設計メモ / 制約

- 親の未保存の印は今のとおり各経路が立てる（その後に加える）。
- 依存方向: presentation の config_io の中だけ。application から tracker を呼ばない。
- 関数はおおむね 30 行以内。`_perform_keymap_save` が長くなるなら前後の保存先の比較を小さな私的メソッドへ。

## 読むファイル

1. `instructions/history/81_unrecorded_child_ref_on_skip.md` §3〜§5b（主入力）
2. `keyseq/presentation/controllers/config_io/keymap_set_deferred_parents.py`（編集対象・全体）
3. `keyseq/presentation/controllers/config_io/keymap_set_io.py:40-100`（委譲の箇所）
4. `keyseq/presentation/controllers/config_io/trigger_set_file_io.py`（編集対象・全体）
5. `keyseq/presentation/controllers/config_io/sequence_file_io.py`（編集対象・全体）
6. `keyseq/presentation/controllers/config_io/keymap_file_io.py:90-190`
7. `tests_ui/test_keymap_set_deferred_parent_confirm.py`（手本）・`tests/test_per_keymap_bulk_save.py:125-160`・`335-360`・`455-475`
8. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`

## 含まない

- 正本 `spec_detail/` の改訂・暫定 81 の凍結・全体テスト・完了判定のレビュー（task_02）
- 暫定 81 §6 のすべて（構成セット自身・`_parent_refs` のためだけの未保存・既知の限界 2 つ・phase 115 の保留）
- `deferred_*_notice` の文言の変更

## 確認

- verifier（`.venv`）: `compileall -q keyseq`
- verifier: 新規/追加テスト・`tests_ui.test_keymap_set_deferred_parent_confirm`・`tests.test_per_keymap_bulk_save`・`tests.test_app_on_close`・`tests_ui.test_config_io_characterization_keymap_set_startup -k confirm_save_if_dirty -k save_keymap_set`（Mac は -k で絞る）・`tests_ui.test_config_io_characterization`（個別保存の特性テスト）・`tests` 全体が pass
- 上の「追加」の各場合がテストに 1 件以上ある

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_02 でユーザーへ依頼する（phase 115 の残件とまとめて）。
