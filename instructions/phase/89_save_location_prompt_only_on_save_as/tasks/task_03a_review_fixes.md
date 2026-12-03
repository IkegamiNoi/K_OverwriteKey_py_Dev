# task_03a_review_fixes

## 目的

task_03 の統合レビューの指摘のうち、ユーザーが採用した A〜C を直す（ユーザー判断 2026-12-03「推奨どおり」・暫定 68 v0.4）。
- A（codex-reviewer P2・退行）: 記録 nearby の上書き保存で、新しい子が構成セットのフォルダの下の既存の子のファイル名を先に取る → `split_base_dir` ありの保存では付け替えの有無に関わらず既存の子の source_path を予約する（暫定 68 §4 v0.4・§8-11b）。
- B（codex-reviewer P3 ×2・deep-reviewer #5）: 記録の読み取りで、通常のファイルでないパスを開かない・`RecursionError` も未記録（§3 v0.4・§8-11a）。
- C（deep-reviewer #1〜3）: 受け入れ条件 3・8・11 の直接のテスト。
**application の 2 ファイル + テスト。presentation の本体は変えない。スキーマ不変**。

## 対象範囲

### A: `keyseq/application/config_service/split_payloads.py`

- `_reserve_existing_children`（`:98-114`）: 予約する条件を `relocate_existing and split_base_dir` から **`split_base_dir` だけ**にする（`if not split_base_dir: return set(), set()`）。
  `_reserve_sources` は移す先のフォルダにある source だけを予約する（`is_relocated_source` で外す）ので、付け替えなしでも構成セットのフォルダの下の既存の子だけが予約される。
- `build_keymap_payloads`（`:283`）: `reserved = _reserve_sources(...) if relocate_existing and keymaps_dir else set()` を **`if keymaps_dir`** にする。
  `:285-286` の `_used_save_as_paths` の追加（`if relocate_existing and keymaps_dir`）は**変えない**（付け替えのときだけ）。
- 予約の解放（`_release_reserved_source`・`:227`・`:300`・`:411`）は変えない（予約があれば自分の分を解放する既存の処理がそのまま効く）。
- `relocate_existing` の他の使い方（移す子の判定・移す先の名前）は変えない。

### B: `keyseq/application/config_service/child_save_location.py`

- `read_child_save_location`: `os.path.isfile(keymap_set_path)` が偽なら開かずに `""`。吸収する例外に `RecursionError` を足す（`(OSError, ValueError, RecursionError)`）。それ以外は握りつぶさない。

### テスト

- A（`tests/test_save_nearby_relocation.py` の**末尾**へ追加。手本は同ファイルの保存の準備）:
  `split_base_dir` = 構成セットのフォルダ・`relocate_existing` なしで `save_runtime_data` / `preview_child_payloads` を呼ぶ。
  構成セットのフォルダの `sequences` に既存の出力シーケンスのファイル（source_path がそこを指す・名前 `X.json`）があり、**同じ既定名 `X` になる新しい出力シーケンス**（source_path なし）が既存のものより**先に**処理される並びにする
  （例: 同じトリガーセットで新しいトリガーを先頭に・ラベルを既存と同じにする）→ 既存の出力シーケンスの保存先は `X.json` のまま・新しいものは `X_2.json` 等の別名。キーマップ・トリガーセットも同様に 1 件ずつ。
  さらに `split_base_dir` が空の保存では予約の挙動が変わらない（既存のテストが通ること）を確認する。
- B（`tests/test_child_save_location.py` の末尾へ）: フォルダのパス → `""`・`load_json` が `RecursionError` を出す（`patch.object(self.repository, "load_json", side_effect=RecursionError)`）→ `""`。
  通常のファイルでないパスは開かない（フォルダで `load_json` が呼ばれないことを確かめる）。
- C（`tests_ui/test_save_nearby_relocation_rows.py` の**末尾**へ。手本は同ファイルの task_02 で足した流れのテスト）:
  - 条件 3: 記録 nearby の上書き保存で `config_service.resolve_relocation` が呼ばれず、`resolve_child_save_targets`・`find_dependency_blocked_parents`・`save_runtime_data` のどの呼び出しにも `relocate_existing=True` が渡らない（`wraps=` の spy で全呼び出しを見る）。
  - 条件 8: 記録 default の構成セットで、子の書き込みの `repository.save_json` を子のパスのときだけ失敗させて上書き保存 → 保存は失敗・構成セット JSON の記録は default のまま。
  - 条件 11: `child_save_location` を持つ構成セット JSON を `load_keymap_set_path` で読み込む → `app.data` にキーが無い・dirty でない（`dirty_tracker` の未保存の印が立たない）・Export（`config_service.export_runtime_data` で書いた JSON）にキーが無い。

### 設計メモ / 制約

- A は phase 88 の付け替えの保存と同じ予約を、付け替えなしの nearby にも効かせるだけ。`split_base_dir` が空の保存の同種の問題は直さない（idea_80）。
- 既存テストの期待値を変える想定はない。変わるものがあれば実装せずに報告する。

## 読むファイル

1. `instructions/history/68_save_location_prompt_only_on_save_as.md` §3・§4・§8（v0.4）
2. `keyseq/application/config_service/split_payloads.py:23-130`・`:210-300`・`:390-420`（編集対象と予約・解放の流れ）
3. `keyseq/application/config_service/save_path_resolution.py:1-100`（`is_relocated_source`・シーケンスの保存先）
4. `keyseq/application/config_service/child_save_location.py`（編集対象）
5. 手本: `tests/test_save_nearby_relocation.py` の冒頭と最初の 2 テスト・`tests/test_child_save_location.py`・`tests_ui/test_save_nearby_relocation_rows.py` の末尾 7 テスト（task_02 で追加）

## 含まない

- presentation の本体の変更・正本の改訂（task_04）・目視（task_03 の続き）。
- 指摘 D・E（task_04 / 目視 / `/refactor_check`）・idea_80〜82。

## 確認

- verifier（Mac・`../../../.venv/bin/python`・tests_ui はモジュール指定）:
  - `-m compileall -q keyseq tests tests_ui` clean
  - `-m unittest tests.test_save_nearby_relocation tests.test_child_save_location -v` 全 pass
  - `-m unittest discover -s tests` 全 pass（基準 2351 件・skip 35 + 新規分）
  - `tests_ui.test_save_nearby_relocation_rows`・`tests_ui.test_config_io_characterization`・`tests_ui.test_child_save_dialog` が pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 目視は task_03 の手順で実施（本タスクの後）。
