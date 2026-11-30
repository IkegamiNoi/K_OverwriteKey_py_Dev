# task_02_presentation_rows

## 目的

nearby を選んだ保存で、task_01 の付け替え（`relocate_existing=True`）を使い、移す子とその直接の親を子ファイル保存ダイアログの行に出して
「保存しない」を選べなくする（暫定 67 §4・§2）。
**presentation 限定（`keyseq/presentation/controllers/config_io/` の 2 ファイル）・application 不変（task_01 の公開面を使うだけ）・JSON スキーマ不変**。

## 対象範囲（presentation 限定・config_io の 2 ファイル）

### `keyseq/presentation/controllers/config_io/keymap_set_io.py`

- `save_keymap_set_to` で、`choose_split_base_dir_for_keymap_set` が返した `split_base_dir` が空でないとき（= nearby を選んだ保存）を
  「付け替える保存」とする（`relocate = bool(split_base_dir)`）。
- この保存の中で `split_base_dir` を渡している ConfigService の呼び出し**すべて**（`resolve_child_save_targets`〔`_collect_rows_and_targets`・
  `_rebuild_plan_with_targets`・`_trigger_target_changed`〕・`find_dependency_blocked_parents`〔`_blocked_parents`〕・`save_runtime_data` ほか）に
  `relocate_existing=relocate` を渡す。既定の保存・構成フォルダ内への保存（`split_base_dir` が空）では今と同じ呼び出しになる。
  実装は `split_base_dir` から `bool(split_base_dir)` を各所で作るか、引数で持ち回すかは任せる（シグネチャの変更は最小に）。
- 保存の開始時に 1 回だけ `config_service.resolve_relocation(...)` を呼び、得た `RelocationPlan` を行の組み立て（`collect_child_save_rows`）へ
  毎回同じものとして渡す（確認ダイアログの選択・計算し直しで取り直さない。暫定 67 §3）。`split_base_dir` が空なら呼ばずに `None` でよい。
- `_dependency_parent_row` の `has_source_path` も下の「移す子か」の扱いに揃える。

### `keyseq/presentation/controllers/config_io/child_save_rows.py`

- `collect_child_save_rows` にキーワード引数 `relocation: RelocationPlan | None = None` と `relocate_existing: bool = False` を足す。
  `resolve_child_save_targets` へ `relocate_existing` を渡す。
- 行に出す条件（キーマップ・トリガーセット・シーケンス）に「**移す子か直接の親**（`relocation.moved` か `relocation.required_parents` に入る）」を
  **または**で足す（dirty でなくても出す）。トリガーセットの「`trigger_target and (source_path or triggers)`」の前提は今のまま
  （0 件のトリガーセットは**実際の source_path**で判定・暫定 67 §4）。
- その行の `allow_skip` は False（既存の移行の `allow_skip` と「かつ」で組む）。
- `build_row` へ渡す `has_source_path` は、移す子なら False 扱いにする（`SHARE_NEW_COLLIDES` を移す子にも効かせる・暫定 67 §4）。
  直接の親（移さない親）は実際の値のまま。
- 行の既定のアクションは既存の `default_action_for(share_state)` のまま（移す先が無ければ SHARE_NEW で「保存」）。

### テスト（新規 `tests_ui/test_save_nearby_relocation_rows.py`）

既存の `tests_ui/test_config_io_characterization.py:2345` 付近（`test_keymap_save_plan_lists_dirty_children_and_cancel_writes_nothing`）の準備の仕方に倣う。

1. nearby の保存で、dirty でない・外のフォルダに source_path を持つキーマップ・トリガーセット・シーケンスが行に出て、`allow_skip` が False・
   保存先の表示が `<構成セットのフォルダ>/keymaps|trigger_sets|sequences` の下（§8-7）。
2. 移す子の直接の親（既に移す先のフォルダにあるキーマップで、トリガーセットだけが外にある場合）が行に出て `allow_skip` が False（§8-7）。
3. 既に移す先のフォルダにある子（移さない子）とその親は、dirty でなければ行に出ず、dirty なら今どおり `allow_skip` が True（§8-8）。
4. 移す先に同名のファイルがあり、その `_parent_refs` がこの構成セットだけ（単独所有）のとき、行の共有状態が `SHARE_NEW_COLLIDES`・既定が別名保存（§8-9）。
5. 既定の保存（`split_base_dir` が空）では、行の出方・`allow_skip` が今と同じ（`relocation` を渡さない呼び出しと同じ結果）（§8-6）。
6. `save_keymap_set_to` を nearby で通すと（ダイアログは既存テストの差し替え方に倣って「保存」を返す）、`save_runtime_data` に `relocate_existing=True` が渡り、
   子が移す先へ書かれる（§8-1・§8-2 の配線）。default を選ぶと `relocate_existing` は False。

### 設計メモ / 制約

- 「nearby を選んだ保存か」はこの層だけが知る。application へは `relocate_existing` で伝える（`split_base_dir` の有無で application に判断させない）。
- `RelocationPlan` は保存の開始時の 1 回だけ。`_collect_child_save_plan` のループ・計算し直しで取り直さない。
- ダイアログ（`child_save_dialog.py`）は `allow_skip` で「保存しない」を既に無効にできる（`:126`・`:185`）。変更しない。

## 読むファイル

1. `instructions/history/67_save_nearby_relocates_children.md` §2・§4（主入力）
2. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象。`:131-300`・`:309-375`・`:479-530`・`:786-804`）
3. `keyseq/presentation/controllers/config_io/child_save_rows.py`（編集対象・全体）
4. `keyseq/application/save_plan.py` の `RelocationPlan`・`keyseq/application/config_service/__init__.py` の `resolve_relocation` と `relocate_existing` の付いたメソッド（task_01 の公開面。シグネチャだけ）
5. `tests_ui/test_config_io_characterization.py:2330-2400`（テストの準備の手本）

## 含まない

- application 層の変更（task_01 で完了。足りないものがあれば実装せず報告する）。
- 統合確認・Windows / macOS の目視・統合レビュー（task_03）。正本 `spec_detail/`・`codebase_map.md`（task_04）。
- 暫定 67 §9 のスコープ外の事項すべて。

## 確認

- 新規テスト 1〜6 が pass（verifier: `../../../.venv/bin/python -m unittest tests_ui.test_save_nearby_relocation_rows -v`）。
- 既存の保存まわりの tests_ui が pass（Mac はモジュール指定）: `tests_ui.test_config_io_characterization`・
  `tests_ui.test_config_io_characterization_keymap_set_startup`・`tests_ui.test_keymap_set_save_abort`。
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass・`../../../.venv/bin/python -m compileall -q keyseq` が clean。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて実施。
