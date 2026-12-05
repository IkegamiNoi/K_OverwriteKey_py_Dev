# task_04_child_save_as_entries

## 目的

暫定 70 §4 の確認を、子の別名保存 E3（`ChildSaveDialog._ask_save_as_path` と、それを呼ぶ E3a〜E3d の 4 経路）に組み込む。
基準の構成セットは「この保存の構成セット」（R2）: 構成セットの保存中は保存先 `save_path`、個別保存では開いている構成セット `app.keymap_set_path`。
あわせて確認を出さない保存の網羅テスト（§7-7）と、既存 tests_ui 8 ファイルの確認（§7-10）を行う。
**presentation 限定（`child_save_dialog.py`・`keymap_set_child_save_collection.py`）・application / domain 不変・スキーマ不変・文言キーの追加なし**。

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/config_io/child_save_dialog.py`

- `ChildSaveDialog.__init__` に `self.base_keymap_set_path = ""` を足す（構成セットの保存中だけ呼び出し側が入れる。既存の `trigger_set_save_as_path` と同じ持ち方）。
- `_ask_save_as_path` を `@staticmethod` から**インスタンスメソッド** `def _ask_save_as_path(self, row: ChildSaveRow) -> str` に変える。
  ファイル選択（既存のまま）が空でなければ
  `destination_kind_confirm.confirm_save_destination(self._app, path, _FOLDER_KIND_BY_CHILD_KIND[row.kind], base_keymap_set_path=self.base_keymap_set_path or self._app.keymap_set_path)`
  を呼び、False なら `""` を返す（= ファイル選択のキャンセルと同じ。呼び出し元の既存の扱い〔E3a = 行の選択ダイアログに戻る・E3b = 依存の確認のキャンセル・E3c / E3d = 保存全体の中止〕にそのまま乗る）。
- `_FOLDER_KIND_BY_CHILD_KIND`（モジュール定数）: `CHILD_KEYMAP → FOLDER_KIND_KEYMAP` / `CHILD_TRIGGER_SET → FOLDER_KIND_TRIGGER_SET` / `CHILD_SEQUENCE → FOLDER_KIND_SEQUENCE`（`keyseq.application.save_plan` の定数と `keyseq.presentation.config_paths` の定数）。
- 呼び出し 3 か所（`:187`・`:249`・`:312`）は `self._ask_save_as_path(row)` のままで動く（変更不要の見込み）。

### `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`

- `_collect_child_save_plan(self, save_path, split_base_dir, relocation=None)`（`:35`）の本体を `try / finally` で包み、開始時に `self._app.child_save_dialog.base_keymap_set_path = save_path`、`finally` で `""` に戻す（R2: 構成セットの保存中の E3a〜E3d は保存先の横のフォルダを判定する）。
- `:293` の `self._app.child_save_dialog._ask_save_as_path(row)`（E3d）は、インスタンスメソッド化の後もそのまま動く（変更不要の見込み）。

### 新規 `tests_ui/test_child_save_as_destination_kind.py`

`tests_ui/test_destination_kind_confirm.py` の `KeymapSetIoDestinationKindTest`（SimpleNamespace の app + 実際の `ConfigPaths`・tempfile）に倣う。`ChildSaveDialog` は実物で作る（`hook` は Mock）。`filedialog.asksaveasfilename` と `choice_dialog.ask_choice` を差し替える。項目:

1. `_ask_save_as_path`: 行の種類と違う種類の既定のフォルダ → 確認が出て、`"cancel"` なら `""`・`"save"` ならそのパス。同じ種類・任意のフォルダ → 確認なしでそのパス。ファイル選択の取り消し → 確認なしで `""`（§7-1・§7-3）
2. 基準の構成セット: `base_keymap_set_path` が空なら `app.keymap_set_path` の横（`X/sequences`）が当たり、入っていればそちらの横（`Y/sequences`）が当たる（§7-12・R2）
3. E3a: `_resolve_action_targets(rows, choice_vars)` で別名保存の行の確認をキャンセル → `None`（行の選択ダイアログに戻る）。`choice_vars` は `.get()` を持つ簡単な偽物でよい（§7-15）
4. E3a の 3 か所の呼び出し元が同じ `ask_child_save_actions` を通ること: 構成セット保存（`keymap_set_child_save_collection.py:44`）・キーマップの個別保存（`keymap_file_io.py:159`）・トリガーセットの個別保存（`trigger_set_file_io.py:178`）で `ask_child_save_actions` が `None` を返すと保存本体へ進まないことは既存の扱い。ここでは **3 と組み合わせて「確認のキャンセル → `None` → 書き込みなし」**を構成セット保存の経路で 1 つ確かめる（`_collect_child_save_plan` が `(None, "", False)` を返す）
5. `_collect_child_save_plan` の間だけ `child_save_dialog.base_keymap_set_path == save_path`、終わると（例外でも）`""` に戻る（`_collect_rows_and_targets` を差し替えて中で値を記録する）（R2）
6. 確認を出さない保存（§7-7）: `confirm_save_destination` を Mock に差し替え、次のどれでも呼ばれない — 構成セットの上書き保存（`KeymapSetIo.save_keymap_set`・`keymap_set_path` あり・`save_keymap_set_to` は差し替え）/ キーマップの上書き保存（source_path あり・保存本体は差し替え）/ 個別保存の初回で衝突なし（`IoDialogs.choose_save_path_with_collision`・提案先が存在しない）

### 既存テスト（期待値は変えない）

- `_ask_save_as_path` を `ChildSaveDialog._ask_save_as_path(row)`（クラスから staticmethod として）呼んでいる既存テストがあれば、インスタンス経由に直す。`patch.object(..., "_ask_save_as_path", ...)` の差し替えはそのままでよい。
- 暫定 70 §1 の既存 tests_ui 8 ファイル（`test_save_nearby_relocation_rows`・`test_reference_cleanup_flow`・`test_child_save_dialog`・`test_app_ui_flows`・`test_final_review_presentation_fixes`・`test_keymap_set_history_record`・`test_config_io_characterization_keymap_set_startup`・`test_config_io_characterization`）で、子の別名保存のファイル選択の差し替えが別の種類の既定のフォルダ・アプリの設定フォルダを返していれば `choice_dialog.ask_choice` を `"save"` で差し替える行を足す。Mock の app（`app.paths` が Mock）で E3 を通るものは `app.paths.classify_save_destination.return_value = SaveDestinationKind(False, (), False)` を足す。足した箇所は `ファイル:行` で報告する（§7-10）。

### 設計メモ / 制約

- 確認は `_ask_save_as_path` の中の 1 か所だけ（呼び出し元ごとに書かない）。
- `base_keymap_set_path` は `_collect_child_save_plan` 以外で入れない（個別保存は空 = 開いている構成セット）。

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§1 の E3a〜E3d の表・§3 の基準の構成セット・§4・§7 の 1・7・10・12・15）
2. `keyseq/presentation/controllers/config_io/child_save_dialog.py`（`:1-45`・`:170-335`・編集対象）
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`（`:1-60`・`:285-300`・編集対象）
4. `keyseq/presentation/controllers/config_io/destination_kind_confirm.py`（使う関数）
5. `tests_ui/test_destination_kind_confirm.py`（`KeymapSetIoDestinationKindTest`・手本）・`tests_ui/test_individual_save_destination_kind.py`（手本）

## 含まない

- E1・E2・E4〜E7（task_02・03 で済み）
- 統合確認・目視（task_05）
- 正本・ui_terms・codebase_map（task_06）

## 確認

- verifier（Mac: `../../../.venv/bin/python`。tests_ui はモジュール指定・1 本ずつ・300 秒のタイムアウト）:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest tests_ui.test_child_save_as_destination_kind -v`
  - 暫定 70 §1 の既存 8 ファイルと `tests_ui.test_destination_kind_confirm`・`tests_ui.test_individual_save_destination_kind` を 1 本ずつ
  - `python -m unittest discover -s tests`
- 差分の直読み: 変更が上の 2 ファイル + 新規テスト 1 + 既存テストの差し替えの追加だけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
