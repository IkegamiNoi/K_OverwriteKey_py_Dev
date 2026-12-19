# 38_refactor_deferred_parent_tracker.md

> 状態: **実施済＝phase 115 task_03_refactor_deferred_parent_tracker**（2026-12-19・`keymap_set_io.py` 598 → 518 行・新 `keymap_set_deferred_parents.py` 101 行・reviewer 採用・件数は移動前と同じ）。phase 115 の `/refactor_check` 由来（2026-12-19）。挙動不変。

## 判定の根拠

- 対象: `keyseq/presentation/controllers/config_io/keymap_set_io.py`（598 行・phase 115 で +97 / −9）。
- M1 = 境界（600 行に 2 行足りず・増分 +106）。M3 = 境界（トリガーセットの表示名の組み立て `tr("config_io.child_save.name.trigger_set", …)` が `keymap_set_child_save_collection.py:460`・`:487`・`child_save_rows.py:197` に続く 4 か所目）。M2・M4・M5・M6 = 該当なし。
- 境界の判断材料: このファイルは「保存（`save_keymap_set_to`）」「読み込み・インポート・書き出し・復元」「起動時に読む構成セット」に加え、phase 115 で「見送った親の持ち越しと確認」を持つ（責務のまとまりが 3 つ以上）→ **推奨**。phase 88 でも同じ理由で推奨（提案書 32・子の保存の計画の収集を兄弟モジュールへ分けた）。

## 項目 0: 安全網の確認

- 対象領域のテスト: `tests_ui/test_keymap_set_deferred_parent_confirm.py`（18 件）・`tests/test_per_keymap_bulk_save.py`（見送り・刈り取り・履歴の失敗の 4 件を含む 50 件と `test_app_on_close`）・`tests_ui/test_config_io_characterization_keymap_set_startup.py` の保存確認（12 件）。
- 完了条件: 上の 3 つと `tests` 全体が移動の前後で pass（verifier・Mac は特性テストを `-k confirm_save_if_dirty -k save_keymap_set` で絞る・`pitfalls/test_baseline.md`）。

## 項目 1: 見送った親の持ち越しを兄弟モジュールへ分ける

- **対象**: `keymap_set_io.py:54-55`（状態 2 つ）・`:76-90`（確認の窓）・`:92-156`（`_remove_resolved_deferred_parents`・`_deferred_parent_name`・`_remember_deferred_parent`・`_deferred_notice`・`_replay_deferred_flash`）・呼び出し `:175`・`:313`・`:330-333`・`:508`・`:572`。
- **何が問題か**: M1 境界 + 責務の混在（上の判定の根拠）。見送りの規則（§5.8.6）を直すたびに 600 行の保存・読み込みのファイルを開くことになり、依頼で「このファイルの見送りの部分だけ」と修飾が要る。
- **どう変えるか**: `config_io/keymap_set_deferred_parents.py`（兄弟モジュール。提案書 32 と同じく、テストがモジュールの属性を差し替えるためパッケージ化しない）に `DeferredParentTracker` を置く。

  ```python
  # 変更後（スケッチ）
  class DeferredParentTracker:
      def __init__(self, app) -> None: ...          # _parents / _flash を持つ
      def clear(self) -> None: ...                  # データ全体の置き換え 3 か所から
      def record_save(self, deferred_parents, *, completion: str, had_notice: bool, failure_reason: str | None) -> None: ...
          # 刈り取り → 覚える → 出し直す文を覚える（今の :330-333）
      def confirm_continue(self, action_name: str) -> bool: ...  # 今の :76-90 と _replay
      @staticmethod
      def notice(parents) -> str: ...               # 今の _deferred_notice（save_keymap_set_to からも使う）

  # keymap_set_io.py 側
  self._deferred = DeferredParentTracker(app)
  ...
  if not saved:
      return False
  return self._deferred.confirm_continue(action_name)
  ```
- **テスト**: 私的属性（`io._deferred_parents`・`io._deferred_flash`）を直に触る既存テストは `io._deferred.<属性>` へ書き換える（期待値は変えない）。
- **完了条件**: 項目 0 のコマンドが pass・`keymap_set_io.py` が約 500 行・`compileall` clean。
- **リスクと戻し方**: 挙動は不変の移動のみ。テストの差し替え先がずれると落ちる（落ちれば移動のずれ）。戻すときはコミットを revert。
- **依存**: 項目 0。

## 別タスク化候補へ送ったもの

- M3 (b)・(c)（トリガーセット・キーマップの表示名の組み立てが 4 か所）: phase 115 で触っていない `keymap_set_child_save_collection.py`・`child_save_rows.py` を含むため本提案書に入れず、`instructions/backlog/deferred_tasks.md` へ 1 行。
- M6 の候補（`ask_choice` の選択肢 id の直値 `"continue"`・`"abort"`）: `deferred_tasks.md:120`（`ask_save_location` の直値）と同じ扱い・既知。
