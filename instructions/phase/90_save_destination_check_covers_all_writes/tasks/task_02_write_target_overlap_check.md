# task_02_write_target_overlap_check

## 目的

構成セットの保存の書き込み前検証で、**この保存で書く先（W）どうしの重なり**と、**W と残す参照先（K = 書かない子の source_path・移す子の元ファイル）の重なり**を照合し、
重なれば最初の書き込みの前に中止する（暫定 69 §3.1〜§3.5・受け入れ条件 §8 の 1〜5・8）。
書かない子との重なりには新しい文言キーを足す（§3.4 案 A・確定 §2-5）。
**application 限定（`save_plan_execution.py` の検証）+ 文言 2 ファイル。予約（task_01 で済）・presentation・個別保存の経路は不変。JSON スキーマ不変。**

## 対象範囲（application 限定・`save_plan_execution.py` / `ja.json` / `en.json`）

### `keyseq/application/config_service/save_plan_execution.py`

- `validate_save_plan`（`:484-547`）の `destinations` の照合（`:530-537`）と `_validate_relocation_sources`（`:550-561`）を、次の 1 つの順序の検証へ広げる（新しい照合の関数を別に増やさず、既存の 2 か所を広げる・§3.2-6。関数名は内容を表すなら変えてよい）:
  - **W** = `skip` でない子（キーマップ・トリガーセット・出力シーケンス）の `resolved_path` + `additional_destination_paths`（構成セット本体・startup〔書く場合〕・複製するプリセット。呼び出し側の `:109-111`・`__init__.py:374` は変えない）
  - **K** = 移す子（`relocated`）の `source_path`（種類 = 移す子の元ファイル）+ `skip` の子の `source_path`（種類 = 書かない子のファイル）。`source_path` が空の子は入れない。実体が無い source_path も入れる。
  - 判定の順序と理由（§3.2-5）: ① W のどれかが移す子の元ファイルと同じ → `relocation_source_overwrite`（既存）/ ② W のどれかが書かない子のファイルと同じ → 新しいキー（下記）/ ③ W の 2 要素が同じ → `destination_duplicate`（既存）。いずれも `path` には W 側のパスを入れる。
  - 「同じ」の判定はすべて既存の `_paths_refer_to_same_file`（`:564-574`・比較用表記・realpath・samefile）を使う（③ の W どうしも同じ判定にする。現状の比較用表記の set だけの照合を置き換える）。
  - 例外（§3.3）: K の中どうしの重なり（書かない子どうしの共有）は照合しない。共有トリガーセットは 1 エントリなので自分との重複にならない。上書き保存の子は K に入らない。
- 中止は `SavePlanError`（既存と同じ）。書き込みの前・プレビュー（`preview_child_payloads`）でも同じ関数を通る（現状の呼び出しの流れのまま。`:112-119`）。
- 個別のキーマップを保存（`keymap_save_plan.py:102`）も同じ `validate_save_plan` を通るので、絞った runtime の範囲で同じ照合がかかる（絞り込み前の runtime を使う変更は task_04）。

### `keyseq/shared/i18n/locales/ja.json` / `en.json`

- `application.save_plan_execution.destination_duplicate`（`:857`）の次の行に 1 キー追加（`instructions/common/spec_detail/ui_terms.md` に従う。両方に必ず足す）:
  - キー: `application.save_plan_execution.destination_overlaps_unsaved_child`
  - ja: `この保存で書かない子が使っているファイルには保存できません: {path}`
  - en: `Cannot save over a file used by a child that is not saved this time: {path}.`

### テスト（新規 `tests/test_save_destination_overlap.py`）

`tests/test_child_path_reservation.py` の setUp・ヘルパー（`core_actions` / `assert_fields` を含む）を手本にしてよい（既存ファイルには追加しない。import して使うのは可）。中止の確認は `assertRaises(SavePlanError)` + 理由の文言キーで判定し、**中止のときはディスクに何も書かれていないこと**（構成セット本体・子ファイルのどれも作られない / 既存の中身が変わらない）も確かめる。

1. 子 A の別名保存先に、書かない子 B（`ACTION_SKIP`）の source_path を選ぶ → 新しいキーで中止。B のファイルの中身が変わらない（§8-1）。
2. 子の別名保存先に構成セット本体のパスを選ぶ → `destination_duplicate` で中止（§8-2）。startup のパス（`write_startup_entry=True`）でも同じ。
3. `preview_child_payloads(..., additional_destination_paths=(preset,))` で、子の別名保存先を `preset` にすると中止する（複製するプリセット・§8-2・§8-3。presentation の複製の順序は既存の `tests_ui/test_save_nearby_relocation_rows.py:444` の範囲で変えない）。
4. 中止しない（§8-4）: 上書き保存（子の保存先 = 自分の source_path）/ 複数のキーマップが共有するトリガーセット / 書かない子どうしが同じ source_path を共有 / B が別名保存で別のパスへ移り、空いた B の元のパスを A の別名保存先に選ぶ（§5 の帰結）。
5. 書く出力シーケンスと書かない出力シーケンスが同じ source_path を共有するとき、**行の順序を入れ替えた 2 通り**で中止しない（書く行が `_2` へずれる・task_01 の結果と合わせて §8-5）。
6. 既存の子 B の source_path を A の別名保存先に選ぶ: B が上書き保存なら `destination_duplicate`、B が書かない子なら新しいキーで中止（§8-8。B が別名保存で移る場合は 4 の最後のケース）。
7. 優先順位（§3.2-5）: 移す子の元ファイルと書かない子のファイルが同じパスのとき、そこへの別名保存は `relocation_source_overwrite` になる。書かない子のファイルと W の重複が両方当たるときは新しいキーになる。
8. 実体のパスでの判定: 書かない子の source_path へのシンボリックリンクを別名保存先に選ぶと中止する（symlink を作れない環境では `skipTest`。既存の `tests/test_save_nearby_relocation.py:522` と同じ扱い）。

### 設計メモ / 制約

- K に入れる「書かない子」は payload の `skip` で決まる。一覧外の行が `skip` になるかの判定（presentation）は task_03 で変わるが、本タスクは渡された計画に従うだけ。
- 既存テストの期待値を変える見込みは無い（現状 `destination_duplicate` を assert するテストは無い・`relocation_source_overwrite` を assert する `tests/test_save_nearby_relocation.py:275`・`:349`・`:529`・`tests_ui/test_save_nearby_relocation_rows.py:444` は ① の優先が保たれれば同じ結果）。もし既存テストが落ちる設計になると判断したら、期待値を変えずに `ファイル:行` と理由を報告する。
- 関数はおおむね 30 行以内。互換の工夫・使われない旧関数を残さない。ソースに日本語の文言を直接書かない（`tr` のキーで出す）。

## 読むファイル

1. `instructions/history/69_save_destination_check_covers_all_writes.md` §3.1〜§3.5（全体は不要）
2. `keyseq/application/config_service/save_plan_execution.py`（編集対象・`:80-160`・`:480-575`）
3. `keyseq/shared/i18n/locales/ja.json:850-860` / `en.json:850-860`（編集対象の周辺）
4. `tests/test_child_path_reservation.py:1-120`（setUp・ヘルパーの手本）
5. `tests/test_save_nearby_relocation.py:260-290`・`:510-535`（中止のテスト・symlink の skip の手本）

## 含まない

- 予約の変更（task_01 で済）
- 一覧外の行の保存しないの判定・付け替えの無い保存の再確認・通知（task_03）
- 個別保存の絞り込み前の runtime での照合・トリガーセットを保存への照合・個別保存の再確認（task_04）
- 構成セットの子でないファイル（既存の個別プリセット・外部レイアウト）を K に入れること（暫定 69 §6・スコープ外）
- 正本 `data_schema` の改訂（task_06）

## 確認

- `../../../.venv/bin/python -m compileall -q keyseq` が clean
- `../../../.venv/bin/python -m unittest tests.test_save_destination_overlap -v` が全件 pass（上の 1〜8）
- `../../../.venv/bin/python -m unittest tests.test_child_path_reservation tests.test_save_nearby_relocation tests.test_per_keymap_bulk_save tests.test_sample_install -v` が全件 pass（9 / 22 / 42 / 17 件）
- `../../../.venv/bin/python -m unittest tests_ui.test_save_nearby_relocation_rows -v` が全件 pass（26 件・Mac はモジュール指定）
- 文言の静的テスト（`ja.json` と `en.json` のキーの一致・ソースに日本語が無い）を含む `../../../.venv/bin/python -m unittest discover -s tests -q` が全件 pass（task_01 後 = 2365 件）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は task_05 でまとめて実施（本タスクでは行わない）。
