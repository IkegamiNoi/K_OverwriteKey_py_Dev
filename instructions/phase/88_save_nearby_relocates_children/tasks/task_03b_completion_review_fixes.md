# task_03b_completion_review_fixes

## 目的

フェーズ完了判定前のレビューで採用した C1・C2・D2・D6 を直す（ユーザー 2026-12-02・`.claude_data/state/decisions.md` の phase 88「目視・完了判定前レビュー」）。
根拠は暫定 67 §5（元ファイルの保護で「何も書かない」）・§4（行と確認）・§8-9・§8-15。
**application（`save_plan_execution.py`）と presentation（`keymap_set_io.py`）のみ・JSON スキーマ不変・新しいダイアログ・文言キーは作らない・nearby 以外の保存の挙動は不変**。

## 対象範囲（application の元ファイルの保護 + presentation の計算し直し）

### C1: 元ファイルの保護を実体のパスでも照合する（`keyseq/application/config_service/save_plan_execution.py`）

- `_validate_relocation_sources`（`:546-557` 付近）は `canonical_path`（normpath + normcase。リンクを解決しない）の一致だけを見る。
  移す先のフォルダ（例 `<nearby>/keymaps`）が元のフォルダへのシンボリックリンクだと、写しの書き込みが元ファイルを置き換える。
- 照合を次の**どれか**に当たれば重なりとする形にする（文言キーは既存の `application.save_plan_execution.relocation_source_overwrite`）:
  1. 今の `canonical_path` の一致
  2. `os.path.realpath` した上での `canonical_path` の一致（書き込み先がまだ無いファイルでも、親フォルダのリンクは解決される）
  3. 両方が存在するとき `os.path.samefile`（OSError は無視して次へ）
- **`ConfigService.canonical_path` 自体は変えない**（比較用の正規形として広く使われ、挙動を変えると他の比較が変わる）。照合用の小さな関数を同じファイルに足す。
- 照合の対象（移す子の元ファイル × 書き込む子の保存先・`additional_destination_paths`）は今のまま。

### C2 + D2: 計算し直しの確認を、確定するまで繰り返す（`keyseq/presentation/controllers/config_io/keymap_set_io.py`）

- 今の `_recalculate_for_trigger_target` → `_confirm_recalculated_overwrites` は、計算し直した保存先で確認を**1 回だけ**行い、
  確認で別名を選んだ後に保存先を計算し直さない。返す `targets` も確認前のもの。
  例: 同名の移す子 A・B・C の候補が `x.json`・`x_2.json`・`x_3.json` で `x.json` だけ既存。A を `x_2.json` へ別名 → B が `x.json` へずれて確認 → B を `x_3.json` へ別名 →
  実保存では C が `x.json` へずれ、確認していない既存ファイルを上書きする。
- 直し方:
  - 確認で選択（別名・上書き・保存しない）が変わったら、その選択で `_rebuild_plan_with_targets` をやり直し、
    **新しい保存先で確認が要る行が無くなるまで**繰り返す。返す `plan`・`targets`・`choices` は最後に計算した保存先と一致させる。
  - 既に確認した「行 × 保存先」（比較は `canonical_path`）はもう一度聞かない（同じ確認が 2 回出ないように）。
  - 繰り返しは有限にする（確認するごとに確認済みの組が増える前提。念のため上限〔行の数 + 1 回など〕を置き、超えたら取り消しと同じ扱い〔`None`〕）。
- D2: 依存の確認のループ（`_collect_child_save_plan` の `:307-317` 付近）で `_relocation_targets_changed` が**最初の `rows` の表示上の保存先**と比べるため、
  一度確認済みのずれでも再び True になり、同じ上書き確認がもう一度出る。**比較の基準を直近に確定した `targets`** にする
  （最初の判定〔`:257` 付近〕は今どおり表示上の保存先と比べる）。キーワード引数の追加で行い、既定値で今の挙動。
- 付け替えない保存（`relocation is None`）の計算し直しも同じ関数を通るが、確認が要る行が 1 回で無くなる場合の挙動は今と同じであること。

### D6: テストの不足を足す

`tests/test_save_nearby_relocation.py`（application）:

1. C1: 移す先のフォルダ（`<split_base_dir>/keymaps`）を、移す子の元フォルダへのシンボリックリンクにして nearby で保存すると `SavePlanError`（上の文言キー）で、元ファイルの内容が変わらない。
   シンボリックリンクを作れない環境では `skipTest`（Windows の権限など）。
2. §8-15: 書き込みの途中で失敗させた後（既存の `test_failed_mid_save_does_not_change_original_relocation_sources` に倣う）、**失敗した子の runtime の source_path が元のまま**（移す先へ進んでいない）。

`tests_ui/test_save_nearby_relocation_rows.py`（presentation）:

3. §8-9（共有）: 移す先に同名の既存ファイルがあり、それが他の構成セットから参照されている（SHARE_SHARED）とき、行の既定が別名保存（`SHARE_NEW_COLLIDES`）。既存の `test_single_parent_collision_is_shown_as_new_collides_with_save_as_default` に倣う。
4. C2: 上の A・B・C の例（同名の移す子 3 つ・`x.json` だけ既存）で、1 回目の確認で B を別名にした後、C が `x.json` へずれることを確認が拾う
   （`confirm_recalculated_overwrite` が 2 回目に C の行で呼ばれる）。2 回目で取り消すと何も書かれない。
   同名の 3 つを作りやすい種類（キーマップかトリガーセット）を選んでよい。
5. D2: 依存の確認のループで計算し直しが起きても、確認済みの同じ「行 × 保存先」の上書き確認が 2 回呼ばれない。

### 設計メモ / 制約

- 既存の関数のシグネチャはキーワード引数の追加だけ（既定値で今の挙動）。新しいダイアログ・文言キーは作らない。
- 関数はおおむね 30 行以内。`keymap_set_io.py` は既に大きいので、足すのは最小限（分割は `/refactor_check`）。
- 既存テストの期待値は変えない想定。変える必要が出たら `ファイル:行` で報告する。
- **やらない**: 書き込み先の重複検証の対象を広げる（保存しない子・構成セット本体 = idea_80）/ startup の失敗時の状態（idea_81）/ `canonical_path` の変更。

## 読むファイル

- `keyseq/application/config_service/save_plan_execution.py:500-560`（書き込み前検証と `_validate_relocation_sources`）
- `keyseq/application/config_service/__init__.py:813-823`（`canonical_path`。変えない）
- `keyseq/presentation/controllers/config_io/keymap_set_io.py`（編集対象。`_collect_child_save_plan` `:243-330`・`_recalculate_for_trigger_target` 以降 `:364-540`）
- `tests/test_save_nearby_relocation.py`（既存テストの組み立て方・`:451-472` の失敗の差し込み）
- `tests_ui/test_save_nearby_relocation_rows.py`（`:180-191`・`:261-320` の計算し直しのテスト）
- `instructions/history/67_save_nearby_relocates_children.md` §4・§5

## 含まない

- 正本への反映・既知の制約の追記・D1/D3/D4/D5/D7（task_04）
- idea_79〜81 の内容
- 全体の検証（D8）は本タスクの verifier の実測で兼ねる

## 確認

- `tests/test_save_nearby_relocation.py` と `tests_ui/test_save_nearby_relocation_rows.py` の新規・既存が pass
- `tests` 全体（`unittest discover -s tests`）pass・skip 件数の変化を報告
- tests_ui はモジュール指定で: `test_save_nearby_relocation_rows`・`test_keymap_set_save_abort`・`test_app_ui_flows`・`test_config_io_characterization`・`test_config_io_characterization_keymap_set_startup` と、`test_config_io_characterization*` の残り
- `compileall` clean・`-m tests.smoke_app` pass（D8 を兼ねる）

## 完了条件

- 上記確認 pass・**reviewer 採用**。
- 実機目視は不要（C1・C2 は通常の操作では出にくい経路。テストで担保）。
