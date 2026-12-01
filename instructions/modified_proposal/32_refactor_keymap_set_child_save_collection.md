# 32_refactor_keymap_set_child_save_collection

phase 88 の `/refactor_check` 由来（2026-12-02）。**挙動不変**。状態: **実施済（phase 88 task_05_refactor・2026-12-02）**。パッケージ化は採らず、同じフォルダの兄弟モジュール `keymap_set_child_save_collection.py` にした（理由は task_05_refactor.md）。

## 判定の根拠

- M1（境界）: `keyseq/presentation/controllers/config_io/keymap_set_io.py` は 886 行。phase 88 で 804 → 886（純増 +82・差分 +117 / -35）。
  「+100 行以上」は純増では届かない境界のため、定性材料で判断した。
- 定性材料: 責務のまとまりが 3 つ以上ある（①構成セットの新規・読込・Import・Export・既定に戻す・起動構成セット ②保存の入口 `save_keymap_set_to` と保存場所の選択
  ③子ファイル保存の計画の収集・計算し直し・依存の確認〔`:243-668`・約 425 行〕）。③の修正依頼は「`keymap_set_io.py` の計算し直しの部分だけ」と修飾が要る。
- M2〜M6: 該当なし（M3 の `relocate_existing` の条件つき展開 9 箇所は H5 として除外済み・decisions_archive/88）。

## 項目 0: 安全網の確認

- 対象領域のテスト: `tests_ui/test_save_nearby_relocation_rows.py`・`test_config_io_characterization*.py`・`test_keymap_set_save_abort.py`・`test_app_ui_flows.py`（phase 88 task_03b の後に全 pass）。
- `_collect_child_save_plan` は tests / tests_ui の 8 ファイルが差し替えに使う。他の private メソッド（`_blocked_parents` 2・`_recalculate_for_trigger_target`・`_recalculated_existing_rows`・
  `_trigger_target_changed`・`_dependency_parent_row`・`_collect_rows_and_targets`・`_skipped_dirty_children`・`_has_source_path` 各 1）もテストが参照する。
  → 移す前に参照するテストを `grep` で列挙し、差し替え先を新しいクラスへ直す（期待値は変えない）。

## 項目 1: 子ファイル保存の計画の収集を別クラスへ移す

- **対象**: `keymap_set_io.py:243-668`（`_collect_child_save_plan` 〜 `_is_skipped`）。
- **何が問題か**: M1（境界）+ 責務の混在。phase 88 で計算し直しの繰り返し・`_relocation_targets_changed` が足され、③だけで約 425 行。
- **どう変えるか**（`.claude/rules/file_organization_rules.md` の親フォルダ方式）:

  ```
  # 変更前
  config_io/keymap_set_io.py          # KeymapSetIo（①②③）

  # 変更後
  config_io/keymap_set_io/__init__.py           # from .keymap_set_io import KeymapSetIo（公開面の再輸出）
  config_io/keymap_set_io/keymap_set_io.py      # KeymapSetIo（①②）。_collect_child_save_plan は collector へ 1 行で委ねる
  config_io/keymap_set_io/child_save_collection.py  # KeymapSetChildSaveCollector(app)（③。メソッドは今の名前のまま）
  ```

  - `KeymapSetIo.__init__` で `self._child_save = KeymapSetChildSaveCollector(app)`。`save_keymap_set_to` からの呼び出しは `self._collect_child_save_plan(...)` のまま（テストの差し替え点を保つ）。
  - `_skipped_dirty_children` / `_clear_saved_child_dirty_flags` / `_is_skipped`（保存後の印）は②に残すか③へ移すかを実施時に決める（呼び出し元が `save_keymap_set_to` だけなら②に残す）。
- **完了条件**: `../../../.venv/bin/python -m compileall -q keyseq` clean / `-m unittest discover -s tests` が 2343（skip 35）/
  tests_ui の上記モジュールが pass / `-m tests.smoke_app` pass / `keymap_set_io/keymap_set_io.py` と `child_save_collection.py` がそれぞれ 500 行未満。
- **リスクと戻し方**: テストの差し替え先の直し漏れ（失敗で分かる）。`codebase_map.md` の `keymap_set_io.py` の記述の更新が要る。戻しは 1 コミットの revert。
- **依存**: なし（idea_79〜81 より前でも後でもよい。idea_79 は保存場所の選択〔②〕を、idea_80 は application を触る）。

## 実施タイミング（ユーザー選択）

- (a) phase 88 の追加タスク `task_05_refactor` / (b) 次フェーズ前の独立ミニフェーズ / (c) 保留
