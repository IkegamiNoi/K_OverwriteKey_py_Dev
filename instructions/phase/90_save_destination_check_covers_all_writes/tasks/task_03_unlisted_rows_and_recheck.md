# task_03_unlisted_rows_and_recheck

## 目的

構成セットの保存（presentation の子の保存計画の収集）で次の 2 点を直す（暫定 69 v0.5 §3.6・§4・受け入れ条件 §8 の 7・8a）。
- 一覧外の既存の行の「保存しない / 保存」を、仮の採番の保存先ではなく**元の source_path の実在**で決める（§3.6）。
- 付け替えの無い保存でも、確認後に保存先がずれた「保存」の行を §5.8.5 の再計算後の上書き確認へ回す。照合は同じ `relocate_existing` で計算し、付け替えの無い保存では再計算の通知を出さない（§4）。

**presentation 限定（`child_save_plan.py` / `keymap_set_child_save_collection.py`）。application・個別保存の経路（`keymap_file_io.py`）・JSON スキーマは不変。文言の追加なし。**

## 対象範囲（presentation 限定）

### `keyseq/presentation/controllers/config_io/child_save_plan.py`

- `build_save_plan` に、一覧外の行の判定に使う「移す子でない、source_path を持つ子の元パス」（子の識別子 → 解決済みのパス）を受け取る引数を足す（既定値つき。渡さない呼び出し〔個別のキーマップを保存 `keymap_file_io.py:155`〕は現状どおり）。
- `_entry_for`（`:81-96`）: 選択も確定も無い行は、その子に元パスが渡されていれば**元パスの実在**で決める（実在 = `ACTION_SKIP` / 無い = `ACTION_SAVE`）。元パスが無い子（source_path を持たない新しい子・移す子）は従来どおり `targets` の実在で決める。
- 旧形式の移行（`_legacy_trigger_set`・`:51-59`）の扱いは変えない。

### `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`

- `_build_plan`（`:125-`）: 上の元パスを作って `build_save_plan` へ渡す。元パスは runtime（`self._app.data`）の子の source_path を config_root で解決したもの。移す子（`relocation` があるときの `relocation.moved`）は含めない。source_path の取り出しは `_has_source_path`（`:398-`）と同じ内部キーを使う。
- `_relocation_targets_changed`（`:334-`）: `relocation is None` で `False` を返す早期の分岐をやめ、付け替えの無い保存でも照合する。保存先は `relocate_existing=relocation is not None` で計算する（`_trigger_target_changed`・`_rebuild_plan_with_targets` と同じ扱い）。名前は内容を表すものなら変えてよい。
- 再計算の通知（`_recalculate_for_trigger_target` の `:184`・`_recalculation_notice`）: **付け替えの無い保存（`relocation is None`）では通知を空にする**。付け替えの保存は現状どおり。`trigger_set_saved_notice`（依存の親を保存したときの通知・`:91`）は変えない。
- 再計算後の上書き確認の対象条件（ずれ先が既存ファイルのときだけ・`_recalculated_existing_rows`）は変えない。

### テスト（新規 `tests_ui/test_save_unlisted_rows_and_recheck.py`）

`tests_ui/test_save_nearby_relocation_rows.py` の setUp・ダイアログの差し替えを手本にしてよい（既存ファイルには追加しない）。
1. §8-8a: 書く出力シーケンスと、変更の無い一覧外の出力シーケンス（共有相手）が同じ source_path を共有する。共有相手を**先頭に置いても末尾に置いても**、計画で共有相手は `ACTION_SKIP`・書く行は `_2` 等へずれ、保存後に共有する元ファイルの中身が変わらず、共有相手の参照（source_path）も元のまま。
2. §8-7: 付け替えの無い保存（既定の保存先）で、別名保存の指定により source の無い新しい子の保存先が、runtime の子ではない既存ファイルへずれたら、再計算後の上書き確認（`_confirm_recalculated_overwrites` が呼ぶダイアログ）が出る。確認を取り消すと何も書かない。
3. 2 の場面で、再計算の通知（`recalculated_sequences_notice`）が出ない（戻り値の通知が空）。付け替えの保存では従来どおり出ることは既存テストで確かめる。
4. 元パスの判定: 一覧外の既存の行で、仮の保存先が実在しなくても元の source_path が実在すれば `ACTION_SKIP`（`build_save_plan` の単体で確かめてよい）。

### 設計メモ / 制約

- 既存のテストの期待値が変わる見込みは低い（現状 `_relocation_targets_changed` は付け替えの保存でしか効かず、通知を assert するテストは無い〔`grep recalculated_sequences_notice` は本体の 1 か所だけ〕）。**期待値を変える必要が出たら変えずに `ファイル:行` と理由を報告する**。
- 個別保存（`keymap_file_io.py`）の確認後のずれの再確認・元パスの判定は task_04。
- 関数はおおむね 30 行以内。互換の工夫・使われない旧関数を残さない。ソースに日本語の文言を書かない（既存の日本語のコメントは書き換えない）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §3.6・§4（`:90-112`）
2. `keyseq/presentation/controllers/config_io/child_save_plan.py`（全体・編集対象）
3. `keyseq/presentation/controllers/config_io/keymap_set_child_save_collection.py`（全体・編集対象）
4. `tests_ui/test_save_nearby_relocation_rows.py:1-140`（setUp・ダイアログの差し替えの手本）

## 含まない

- 個別のキーマップを保存・トリガーセットを保存の照合・予約・再確認（task_04）
- application の予約・照合（task_01・01b・02 で済）
- 実機目視・統合確認（task_05）・正本反映（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests_ui.test_save_unlisted_rows_and_recheck -v` が全件 pass（上の 1〜4）
- `../../../.venv/bin/python -m unittest tests_ui.test_save_nearby_relocation_rows -v` が全件 pass（26 件）
- `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_02 後 = 2379 件）
- 子の保存の収集を使う既存の tests_ui（`grep -l "child_save_dialog\|_collect_child_save_plan" tests_ui/*.py` で選んだモジュール）を Mac はモジュール指定で流し、全件 pass

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施。
