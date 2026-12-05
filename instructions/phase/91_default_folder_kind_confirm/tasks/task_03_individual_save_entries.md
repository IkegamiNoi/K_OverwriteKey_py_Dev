# task_03_individual_save_entries

## 目的

暫定 70 §4 の確認を、個別保存の入口 E4〜E7 に組み込む（task_02 の `destination_kind_confirm.confirm_save_destination` を使う。規則を入口に書かない）。
基準の構成セット = 開いている構成セット `app.keymap_set_path`（§3・R2）。
**presentation 限定（`config_io` の 4 ファイル）・application / domain 不変・スキーマ不変・文言キーの追加なし**。

## 対象範囲（presentation 限定）

### E4〜E6（名前を付けて保存・ファイル選択の直後・ファイル名とラベルの連動の問いより前）

それぞれ `filedialog.asksaveasfilename` の後の `if not path: return False` の直後に:
`if not destination_kind_confirm.confirm_save_destination(self._app, path, <種類>, base_keymap_set_path=self._app.keymap_set_path): return False`

| 入口 | ファイル・メソッド | 種類 |
|---|---|---|
| E4 | `keymap_file_io.py` の `save_selected_keymap_as`（`:65-95` 付近） | `FOLDER_KIND_KEYMAP` |
| E5 | `trigger_set_file_io.py` の `save_trigger_set_file_as`（`:56-73` 付近） | `FOLDER_KIND_TRIGGER_SET` |
| E6 | `sequence_file_io.py` の `save_selected_sequence_as`（`:31-60` 付近） | `FOLDER_KIND_SEQUENCE` |

E4・E6 は `ask_link_label_to_filename`（ラベルを書き換える）より前に置く。

### E7 `io_dialogs.py` の `IoDialogs.choose_save_path_with_collision`

- シグネチャを `choose_save_path_with_collision(self, *, title: str, suggested_path: str, kind: str) -> str` にする（`kind` は**必須のキーワード引数**）。
- 順番 = 衝突の選択（既存）→ `"save_as"` のときだけファイル選択（既存）→ **ファイル選択が空でなければ本確認**（`confirm_save_destination(self._app, path, kind, base_keymap_set_path=self._app.keymap_set_path)`。False なら `""` を返す）。
  - 「上書き」を選んだとき・既存ファイルが無いとき（提案先をそのまま使う）・ファイル選択を取り消したときは本確認を出さない。
- 呼び出し元 3 か所に種類を渡す: `keymap_file_io.py:58`（`FOLDER_KIND_KEYMAP`）・`trigger_set_file_io.py:52`（`FOLDER_KIND_TRIGGER_SET`）・`sequence_file_io.py:24`（`FOLDER_KIND_SEQUENCE`）。

### 既存テスト（期待値は変えない・引数と差し替えの追加だけ）

- `tests_ui/test_config_io_characterization.py:472-533`（`choose_save_path_with_collision` の直接呼び出し 4 か所）: `kind=FOLDER_KIND_KEYMAP` を渡す（暫定 70 §7-17）。
  「名前を付けて保存」の枝で返すパスが別の種類の既定のフォルダ・アプリの設定フォルダに当たるなら `choice_dialog.ask_choice` を `"save"` で差し替える（当たらなければ足さない）。
- `choose_save_path_with_collision` を `return_value=` で差し替えている既存テスト（`:603`・`:850`・`:861`・`:1159`・`:1760`・`:2319`・`:2338` 付近）は、差し替えなので変更不要の見込み（引数の検査をしているものがあれば `kind` を足す）。
- E4〜E6 の `asksaveasfilename` を差し替えている既存の tests_ui があり、返すパスが別の種類の既定のフォルダ・アプリの設定フォルダ（`config_root` 直下・`config/user` 直下）に当たる場合は、`choice_dialog.ask_choice` を `"save"` で差し替える行だけ足す。Mock の app（`app.paths` が Mock）で E4〜E7 を通るテストは、`app.paths.classify_save_destination.return_value = SaveDestinationKind(False, (), False)` を setUp に足す（task_02 の `tests_ui/test_keymap_set_history_record.py` と同じ手当て）。足した箇所は `ファイル:行` で報告する。

### 新規 `tests_ui/test_individual_save_destination_kind.py`

task_02 の `tests_ui/test_destination_kind_confirm.py` の `KeymapSetIoDestinationKindTest`（SimpleNamespace の app + 実際の `ConfigPaths`）に倣う。対象のコントローラ（`KeymapFileIo` 等。クラス名は各ファイルで確認）を実物で作り、保存本体（`save_keymap_to_path`・`save_trigger_set_to_path`・`save_sequence_to_path`）は `patch.object` で差し替える。項目:

1. E4・E5・E6 のそれぞれ: 別の種類の既定のフォルダ（例 E4 なら `user/sequences/x.json`）→ `ask_choice` が呼ばれ、`"cancel"` なら保存本体が呼ばれず False。`"save"` なら呼ばれる（§7-1）
2. E4・E5・E6 のそれぞれ: 同じ種類の既定のフォルダ・任意のフォルダ → `ask_choice` が呼ばれない（§7-3）
3. E4・E6: 確認をキャンセルすると `ask_link_label_to_filename` が呼ばれない（§7-8）
4. E7（`IoDialogs` を実物で）: 既存ファイルあり → 衝突の選択 `"save_as"` → ファイル選択が別の種類の既定のフォルダ → 本確認が出る。`"cancel"` なら `""`（§7-1・§7-16）
5. E7: 衝突の選択で `"overwrite"` / ファイル選択の取り消し / 既存ファイルなし → 本確認が出ない（§7-16）
6. E7: 呼び出し元 3 か所が正しい種類を渡す（`choose_save_path_with_collision` を差し替えて `kind` を見る）

### 設計メモ / 制約

- 衝突の選択の `ask_choice` と本確認の `ask_choice` は同じ関数なので、テストでは `side_effect` で順に返すか、`ask_choice` の `title` で見分ける。
- 上書き保存（source_path のある保存）・初回保存の提案先（衝突なし）では確認を出さない。
- 画面の文言をソースに書かない。

## 読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（§1 の E4〜E7 の表・§4・§7 の 1・8・16・17）
2. `keyseq/presentation/controllers/config_io/destination_kind_confirm.py`（全体・使う関数）
3. `keyseq/presentation/controllers/config_io/io_dialogs.py:1-45`（編集対象）
4. `keyseq/presentation/controllers/config_io/keymap_file_io.py:40-100`・`trigger_set_file_io.py:40-75`・`sequence_file_io.py:15-65`（編集対象）
5. `tests_ui/test_destination_kind_confirm.py`（`KeymapSetIoDestinationKindTest`・テストの手本）
6. `tests_ui/test_config_io_characterization.py:465-535`（編集対象の直接呼び出し）

## 含まない

- 子の別名保存 E3a〜E3d・`_ask_save_as_path`（task_04）
- 確認を出さない保存の網羅テスト・既存 tests_ui 8 ファイルの通しの確認（task_04）
- 正本・ui_terms・codebase_map（task_06）

## 確認

- verifier（Mac: `../../../.venv/bin/python`。tests_ui はモジュール指定・1 本ずつ・300 秒のタイムアウト）:
  - `python -m compileall -q keyseq tests tests_ui`
  - `python -m unittest tests_ui.test_individual_save_destination_kind -v`
  - `python -m unittest tests_ui.test_destination_kind_confirm`・`tests_ui.test_config_io_characterization`・`tests_ui.test_config_io_characterization_keymap_set_startup`・`tests_ui.test_app_ui_flows`・`tests_ui.test_final_review_presentation_fixes`
  - tests_ui で `save_selected_keymap_as(`・`save_trigger_set_file_as(`・`save_selected_sequence_as(`・`choose_save_path_with_collision`・`save_selected_keymap(`・`save_trigger_set_file(`・`save_selected_sequence(` を呼ぶモジュールを grep し、上で流していないものを 1 本ずつ
  - `python -m unittest discover -s tests`
- 差分の直読み: 変更が上の 4 ファイル + 新規テスト 1 + 既存テストの引数・差し替えの追加だけ

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
