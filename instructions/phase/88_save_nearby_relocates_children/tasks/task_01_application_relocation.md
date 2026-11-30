# task_01_application_relocation

## 目的

「構成セットと同じフォルダ」（nearby）を選んだ保存で、source_path を持つ既存の子（キーマップ・トリガーセット・出力シーケンス）の
保存先を構成セットのフォルダの下へ付け替える仕組みを application 層に作る（暫定 67 §3・§5・§6・§7）。
画面側（task_02）が使う「移す子の集合」を返す口もここで作る。
**application 限定（`keyseq/application/config_service/` と文言の `ja.json` / `en.json`）・presentation 不変・JSON スキーマ不変**。
付け替えは新しい引数 `relocate_existing=True` のときだけ働き、**既定（False）では今の挙動を 1 つも変えない**。

## 対象範囲（application 限定・引数の既定で挙動不変）

### `keyseq/application/config_service/split_payloads.py`

- `build_split_save_payloads` にキーワード引数 `relocate_existing: bool = False` を足す。False なら今と同じ。
- True かつ `split_base_dir` が空でないとき、移す先のフォルダを種類ごとに固定する（暫定 67 §3）:
  キーマップ = `<split_base_dir>/keymaps`・トリガーセット = `<split_base_dir>/trigger_sets`・出力シーケンス = `<split_base_dir>/sequences`。
- **移す子の判定**（暫定 67 §3）: source_path を持ち、解決したパスの比較用表記（`service.canonical_path`）で見た**フォルダ**が、
  その種類の移す先のフォルダと違う子。キーの形は保存計画の行と同じ（`CHILD_KEYMAP` = キーマップ id / `CHILD_TRIGGER_SET` = トリガーセットの key /
  `CHILD_SEQUENCE` = `compose_sequence_key(...)`）。
- **予約の順序**（暫定 67 §5）: 移さない子の source_path を、種類ごとの使用済みのパスの集合（キーマップ = `used_relative_paths`・
  トリガーセット = `used_trigger_paths`・シーケンス = `used_sequence_paths`）へ**先に**入れてから、移す子の保存先を決める。
- **移す子の保存先**: 移す先のフォルダ + source_path の stem。使用済みと衝突したら `allocate_unique_absolute_path` で
  **同じ移す先のフォルダの中で**別名にする（キーマップで `allocate_unique_keymap_path`〔構成フォルダ〕へ落とさない）。
- 優先順位は今のまま: この保存の計画で `ACTION_SAVE_AS` の子は `entry.target_path` が勝つ。
- 出力シーケンス: 移すシーケンスは、親トリガーセットの保存先（`is_default_trigger_set_area` を含む）に関わらず `<split_base_dir>/sequences` へ置く。
  **移さない・新しいシーケンスは今の規則のまま**。
- 構成セット内で共有するトリガーセットは今の `iter_trigger_sets` のまとまりのまま 1 回だけ移す（全メンバーが同じ新しいパスを指す）。
  シーケンスの構成セット内の共有は今の衝突処理のまま（2 つ目以降は採番）。
- 各 payload 項目（`keymaps` / `trigger_sets` / `sequences`）に `"relocated": bool` を足す（移す子なら True。False 既定の保存では常に False）。
- 0 件のトリガーセットを作るか（§5.13.5）は**実際の source_path の有無**で今どおり判定する（移す子かどうかで変えない）。

### `keyseq/application/config_service/save_path_resolution.py`

- 上の付け替えに必要な分だけ、`resolve_trigger_set_save_path` / `resolve_sequence_save_path` に移す子の扱い
  （移す先のフォルダ・stem・同じフォルダ内の採番）を足す。キーワード引数の既定で今の挙動を保つ。
  キーマップの付け替えを `split_payloads.py` 側に置くか、ここへ小さな関数を足すかは実装に任せる（関数は 30 行目安）。

### `keyseq/application/config_service/save_plan_execution.py`

- `split_base_dir` を受け取る公開関数（`save_runtime_data`・`preview_child_payloads`・`resolve_child_save_targets`・
  `find_dependency_blocked_sequences`・`find_dependency_blocked_parents`・内部の `_build_and_validate_runtime_payloads` ほか
  `build_split_save_payloads` を呼ぶ経路すべて）に `relocate_existing: bool = False` を足し、`build_split_save_payloads` へそのまま渡す。
- **元ファイルの保護**（暫定 67 §5）: 書き込み前の検証（`:473-480` の保存先の重複の検査の直後）で、
  `relocated=True` の項目の `source_path`（元ファイル）の比較用表記の集合を作り、**skip でない全項目（種類をまたぐ）の `resolved_path`** が
  その集合に入れば `SavePlanError` を投げる（何も書かない）。文言キー `application.save_plan_execution.relocation_source_overwrite`（`{path}` つき）。
- 新しい公開関数 `resolve_relocation(service, data, *, config_root, keymap_set_path, split_base_dir) -> RelocationPlan`:
  `relocate_existing=True` で payload を書かずに組み立て、**移す子のキーの集合**と、**その直接の親のキーの集合**
  （トリガーセット → そのメンバーのキーマップ id / シーケンス → そのトリガーセットの key。キーマップの親〔構成セット〕は含めない）を返す。
  `split_base_dir` が空なら空の集合。`RelocationPlan` は frozen dataclass（`moved: frozenset[tuple[str, str]]`・`required_parents: frozenset[tuple[str, str]]`）で、
  置き場は `keyseq/application/save_plan.py`（保存計画の型の置き場）。
- §6 の後処理は**新しく作らない**（source_path の更新は既存の `apply_saved_child_paths`、参照元は既存の `_parent_refs_for_save` で満たす）。

### `keyseq/application/config_service/__init__.py`（ConfigService の公開面）

- 上の公開関数を包むメソッドに `relocate_existing: bool = False` を足し、`resolve_relocation` を包むメソッドを足す（既存の包み方に揃える）。

### `keyseq/shared/i18n/locales/ja.json` / `en.json`

- `application.save_plan_execution.relocation_source_overwrite` を両方に足す。
  ja 例: 「移す前の元のファイルには保存できません: {path}」/ en 例: "Cannot save over the original file of a moved child: {path}."
  （表記は `instructions/common/spec_detail/ui_terms.md` に従う）

### テスト（新規 `tests/test_save_nearby_relocation.py`）

`ConfigService` を一時フォルダ（構成フォルダと、その外の構成セットのフォルダ）で使う単体テスト。既存の `tests/test_per_keymap_bulk_save.py` の作り方に倣う。

1. `relocate_existing=True`: 外のフォルダに source_path を持つキーマップ・トリガーセット・シーケンスが、`<split_base_dir>/keymaps|trigger_sets|sequences` の source の stem で書かれ、構成セットがそれらを指す（§8-1）。
2. 元のファイルの内容と `_parent_refs` が変わらない（§8-3）。
3. 他の構成セットの親を `_parent_refs` に持つ子も写しが書かれ、元は変わらない（§8-4）。
4. 2 回目の保存（子が既に移す先のフォルダにある）では移さず（`relocated` が False）、新しいファイルが増えない（§8-5）。
5. `relocate_existing=False`（既定）では、`split_base_dir` があっても source_path を持つ子は今どおり元の保存先（§8-6）。
6. 移す先が移さない子の source_path と同じ stem のとき、移す子は移す先のフォルダの中で別名になり、移さない子のファイルは上書きされない（§8-10）。
7. 移す子の `ACTION_SAVE_AS` の先に、自分自身・他の移す子の元パスを指定すると `SavePlanError`（文言キーは上記）で何も書かれない（§8-11）。
8. 親トリガーセットを構成フォルダの既定の領域へ `ACTION_SAVE_AS` しても、移すシーケンスは `<split_base_dir>/sequences` に書かれる（§8-12）。
9. 構成セット内で 2 つのキーマップが共有するトリガーセットは 1 つの写しになり、両方のキーマップがそれを指す（§8-13）。
10. 実体のある 0 件のトリガーセットが移す先へ保存される（§8-14）。
11. `resolve_relocation` が移す子と直接の親のキーを返す・`split_base_dir` が空なら空。

### 設計メモ / 制約

- 「nearby を選んだ保存か」は presentation が知る（task_02 で `relocate_existing=True` を渡す）。**application は `split_base_dir` の有無だけで付け替えない**
  （サンプルのインストール `sample_install.py` も `split_base_dir` を渡すため。暫定 67 §3）。
- 確認ダイアログの選択で移す子の集合が変わらないこと（暫定 67 §3）: 判定は source_path と固定のフォルダだけで行い、`save_plan` の選択を見ない。
- 既存の関数のシグネチャはキーワード引数の追加だけにする（既存の呼び出し元を書き換えない）。

## 読むファイル

1. `instructions/history/67_save_nearby_relocates_children.md` §3・§5・§6・§7（主入力）
2. `keyseq/application/config_service/split_payloads.py`（編集対象・全体）
3. `keyseq/application/config_service/save_path_resolution.py`（編集対象・全体）
4. `keyseq/application/config_service/save_plan_execution.py`（編集対象。`:80-145`・`:197-260`・`:303-395`・`:428-520`）
5. `keyseq/application/config_service/__init__.py:330-395`（公開面の包み方）
6. `keyseq/application/save_plan.py`（型の置き場）
7. `tests/test_per_keymap_bulk_save.py`（テストの作り方の手本。冒頭の準備と `:447` 付近の 1 件だけ）

## 含まない

- 子ファイル保存ダイアログの行（移す子と親を出す・`allow_skip=False`・`SHARE_NEW_COLLIDES`・移す先の表示）と、`keymap_set_io.py` から
  `relocate_existing=True` / `resolve_relocation` を使う配線（task_02）。
- 統合確認・目視・統合レビュー（task_03）。正本 `spec_detail/` の改訂・`codebase_map.md`（task_04）。
- 暫定 67 §9 のスコープ外の事項すべて。

## 確認

- 上の新規テスト 1〜11 が pass（verifier: `../../../.venv/bin/python -m unittest tests.test_save_nearby_relocation -v`）。
- 既存テストの退行なし: `../../../.venv/bin/python -m unittest discover -s tests`（全 pass）。
- 保存まわりの tests_ui のモジュールが pass（Mac はモジュール指定）: `tests_ui.test_config_io_characterization`・
  `tests_ui.test_config_io_characterization_keymap_set_startup`・`tests_ui.test_keymap_set_save_abort`。
- `../../../.venv/bin/python -m compileall -q keyseq` が clean。
- `ja.json` と `en.json` の両方に新しいキーがある。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて実施（本タスクは画面に出ないため目視なし）。
