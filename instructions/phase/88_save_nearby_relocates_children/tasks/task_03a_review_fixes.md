# task_03a_review_fixes

## 目的

task_03 の統合レビューで採用した指摘 F1〜F5（`../task_03_review_findings.md`・ユーザー 2026-12-01 全部採用）を直す。
根拠は暫定 67 §4（行と確認）・§5（予約・採番・元ファイルの保護で「何も書かない」）・§3（移す先の名前 = source の stem）。
**application（`keyseq/application/config_service/`）と presentation（`keyseq/presentation/controllers/config_io/`）・JSON スキーマ不変・nearby 以外の保存の挙動は不変**。

## 対象範囲（application + presentation の config_io・既定の保存は不変）

### F1: 別名保存でずれた行を上書き確認に回す（`keymap_set_io.py`）

- 今は計算し直し（`_recalculate_for_trigger_target`）がトリガーセットの保存先の変更でしか起きない（`_collect_child_save_plan` の `_trigger_target_changed`）。
  このため移す子 A の別名保存先に別の子 B の表示上の保存先を選ぶと、B が `B_2.json` 等へずれ、表示も確認もしていない既存のファイルを上書きしうる。
- **付け替える保存（`relocation is not None`）に限り**、計画を組んだ後に `resolve_child_save_targets(..., save_plan=plan)` の保存先と各行の表示上の保存先（`row.target_path`）を
  比較用表記で比べ、**ずれた行が 1 つでもあれば**既存の計算し直しの流れ（`_recalculate_for_trigger_target` → `_confirm_recalculated_overwrites`）に乗せる。
  依存の確認のループ内の計算し直しも同じ条件にする。既定の保存では今の条件のまま。
- 既存の計算し直しの流れは「ずれた先にファイルがある行」だけを確認に出す（`_recalculated_existing_rows`）。それを使い、新しい確認ダイアログは作らない。

### F2: 計算し直しの行でも移す子を「source_path なし」扱いにする（`keymap_set_io.py`）

- `_recalculated_existing_rows` の `build_row(..., has_source_path=self._has_source_path(...))` が RelocationPlan を見ないため、
  移す子が既存の別のファイルへずれても `SHARE_SOLE` → 上書き確認が飛ぶ。
- `relocation` を `_recalculate_for_trigger_target` → `_confirm_recalculated_overwrites` → `_recalculated_existing_rows` へキーワード引数（既定 `None`）で渡し、
  `_dependency_parent_row` と同じく `child_id in relocation.moved` なら `has_source_path=False`（暫定 67 §4 の `SHARE_NEW_COLLIDES` の規則）。

### F3: 元ファイルの保護に構成セットの保存先を加える（`save_plan_execution.py`）

- `_validate_relocation_sources` は子どうしだけを照合している（`:533-541`）。構成セットの保存先（`resolved_keymap_set_path`）が移す子の元ファイルと同じなら
  同じ文言キー `application.save_plan_execution.relocation_source_overwrite` で `SavePlanError`（何も書かない）。
- この保存で書く startup のファイル・個別プリセットの保存先が検証の時点で分かるなら、それも照合に加える（分からなければ構成セットの保存先だけでよい。どちらにしたかを報告する）。

### F4: 中止のときに個別プリセットの複製と `hotkey_presets_path` の書き換えを残さない（`keymap_set_io.py`・必要なら `__init__.py`）

- 今は `save_keymap_set_to` が `relocate_individual_hotkey_presets`（`shutil.copyfile`）と `data["hotkey_presets_path"]` の書き換えを `save_runtime_data` の検証より前に行う（`keymap_set_io.py:164-171`）。
- その前に、**書かずに検証する**口（既存の `ConfigService.preview_child_payloads`〔`_build_and_validate_runtime_payloads` を通る〕を同じ引数・`relocate_existing` つきで呼ぶか、同じ検証だけを行う薄い公開メソッドを足す）を通し、
  `SavePlanError` ならプリセットの複製も `hotkey_presets_path` の書き換えもせずに、今の中止と同じ扱い（文言の表示・False を返す）にする。
- 対象は `save_path != self._app.keymap_set_path` で複製が起きる場合だけでよい（複製しない保存の流れは変えない）。

### F5: 移す先の名前を元の stem のまま試す（`save_path_resolution.py`）

- `relocated_save_path` は `allocate_unique_absolute_path` を通すため `slugify_file_stem` で整形される（`my__map` → `my_map`）。
- まず `<移す先のフォルダ>/<source のファイル名そのまま>` を試し、使用済みでなければそれを使う（`used_paths` へ追加）。使用済みのときだけ `<元の stem>_2.json`・`_3` … と連番にする
  （整形しない。比較は今どおり `canonical_path`）。

### H2（F1 と一緒に直せる場合だけ）

- 移す子に `ACTION_SAVE_AS` が選ばれているときは、移す先の名前を割り当てない（連番を 1 つ消費しない）。キーマップ・トリガーセット・シーケンスの 3 か所で、
  小さく直せるなら直す。直せなければ触らず、報告に「H2 は未対応」と書く。

### テスト

`tests/test_save_nearby_relocation.py`（application）に足す:

1. F3: 構成フォルダの外にある既存の子 JSON（移す子の元ファイル）と同じパスへ構成セットを保存すると `SavePlanError`（文言キーは上）で、元ファイルの内容が変わらない。
2. F5: source のファイル名が `my__map.json` の移す子が `<split_base_dir>/keymaps/my__map.json` に書かれる。同名が使用済みなら `my__map_2.json`。
3. §8-2: 構成フォルダの外にある構成セットを上書き保存（同じパス）で `relocate_existing=True` にしたとき、子が既に移す先にあれば移さない・外にあれば移す。
4. §8-4: 他の構成セットと共有するトリガーセット・シーケンスも写しが書かれ、元ファイルと元の `_parent_refs` が変わらない。
5. §8-15: 書き込みの途中で失敗させた（既存テストの失敗の差し込み方に倣う）後、元ファイルが変わっていない。
6. H2 を直した場合: 移す子の `ACTION_SAVE_AS` が、別の移す子の移す先の名前をずらさない。

`tests_ui/test_save_nearby_relocation_rows.py`（presentation）に足す:

7. F1: 移す子 A の別名保存先に、別の移す子 B の表示上の保存先を選び、B のずれた先（`B_2.json` 等）に既存のファイルを置いておくと、計算し直しの上書き確認が呼ばれる
   （確認の差し替えは既存テストの `confirm_recalculated_overwrite` の差し替え方に倣う）。確認で取り消すと何も書かれない。
8. F2: 同じ stem のトリガーセットが 2 つある構成で 1 つ目を別名保存し、2 つ目が既存の `set.json` へずれるとき、計算し直しの行が `SHARE_NEW_COLLIDES` 扱いになり上書き確認なしで書かれない。
9. F4: 個別プリセットのある構成セットを別名保存（nearby）し、元ファイルの保護で中止させると、プリセットの複製先のファイルができず `data["hotkey_presets_path"]` が変わらない。
10. §8-8: 確認ダイアログで選び直し・計算し直しが起きても、行の組み立てに渡る RelocationPlan が保存の開始時の 1 つのまま（`resolve_relocation` の呼び出しが 1 回）。
11. §8-14: 実体のある 0 件のトリガーセットが移す子のとき行に出て `allow_skip` が False。
12. 配線: 既存のテスト 6（`save_keymap_set_to` を nearby で通す）で、シーケンスも `<split_base_dir>/sequences` の下へ書かれることを確かめる。default を選んだときは `resolve_relocation` が呼ばれない。

### 設計メモ / 制約

- 既存の関数のシグネチャはキーワード引数の追加だけ（既定値で今の挙動）。新しいダイアログ・文言キーは作らない（F3 は既存のキーを使う）。
- F1 の比較は**付け替える保存の中だけ**で行う。既定の保存・構成フォルダ内の保存の計算し直しの条件は変えない。
- 関数はおおむね 30 行以内。`split_payloads.py` は既に大きいので、足すのは最小限にする（分割は `/refactor_check` で扱う。このタスクではしない）。
- 既存テストの期待値は変えない想定。変える必要が出たら、変えたテストを `ファイル:行` で報告する。

## 読むファイル

1. `instructions/phase/88_save_nearby_relocates_children/task_03_review_findings.md`（指摘の一覧）
2. `instructions/history/67_save_nearby_relocates_children.md` §3・§4・§5（根拠）
3. `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象。`:131-200`・`:236-300`・`:328-520`）
4. `keyseq/application/config_service/save_plan_execution.py`（編集対象。`:81-153`・`:202-262`・`:469-545`）
5. `keyseq/application/config_service/save_path_resolution.py`（編集対象。`:1-60`・`:132-151`）
6. `keyseq/application/config_service/split_payloads.py`（H2 を直す場合だけ。`build_keymap_payloads` と `_used_save_as_paths`）
7. `keyseq/application/config_service/__init__.py:330-395`・`:620-665`（公開面の包み方と `relocate_individual_hotkey_presets`）
8. `tests/test_save_nearby_relocation.py`・`tests_ui/test_save_nearby_relocation_rows.py`（追加先。準備の仕方を流用する）

## 含まない

- H1・H3（正本の既知の制約へ 1 行・task_04）/ H4（目視 3 で確かめる・task_03）/ H5（除外。触る箇所だけ直すのは可）。
- 実機目視・フェーズ完了判定前のレビュー（task_03）。正本 `spec_detail/`・`codebase_map.md`（task_04）。
- `split_payloads.py` の分割（`/refactor_check`）。暫定 67 §9 のスコープ外の事項すべて。

## 確認

- 新規テスト 1〜12（H2 を直さない場合は 6 を除く）が pass（verifier: `../../../.venv/bin/python -m unittest tests.test_save_nearby_relocation tests_ui.test_save_nearby_relocation_rows -v`）。
- 保存まわりの tests_ui のモジュールが pass（Mac はモジュールごとに別プロセス）: `tests_ui.test_config_io_characterization`・
  `tests_ui.test_config_io_characterization_keymap_set_startup`・`tests_ui.test_keymap_set_save_abort`。
- `../../../.venv/bin/python -m unittest discover -s tests` が全 pass・`../../../.venv/bin/python -m compileall -q keyseq` が clean。

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_03 でまとめて実施（task_03a の後）。
