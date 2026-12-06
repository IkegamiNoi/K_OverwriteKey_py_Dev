# phase.md

## フェーズ名

種類の違う既定のフォルダへ保存するときの確認（default_folder_kind_confirm）

## フェーズの目的

利用者がファイル選択で保存先を選んだとき、**保存する種類と違う種類の既定のフォルダ・アプリの設定フォルダなら、保存の前に確認ダイアログを出す**。
推奨のフォルダへ素直に保存しやすくし、idea_86（種類をまたぐ採番の衝突）の起きる置き方を減らす。
**対象は presentation 層だけ（判定関数 = `ConfigPaths`・確認 = `config_io` の各入口）。application の保存処理は変えない（例外 = task_01 の facade `quarantine_root` の委譲・task_05b の `ensure_split_config_dirs` に `user/exports`）。
JSON スキーマ変更なし。文言キー追加（`ja.json` / `en.json`）**。

- 起票元: ユーザー要望（2026-12-05・idea_86 の解説の中で。idea は起票しない）。
- 主入力（暫定仕様）: [70_default_folder_kind_confirm.md](../../history/70_default_folder_kind_confirm.md)（最終 v0.6・2026-12-06 凍結。v0.5 = 統合レビュー R6〜R8・v0.6 = idea_88 の §10）
- モード: **暫定仕様先行モード**（入口が E1〜E7〔E3 は a〜d の 4 経路〕に跨り、正本 `data_schema`・`features`・`ui_terms` に跨るため）。番号対応: phase 91 / 暫定 70 / decisions 91。

## 確定（ユーザー 2026-12-05）

- 暫定 70 §2: 違う種類の既定のフォルダで確認・任意のフォルダでは出さない・構成セットの横の種類別フォルダとキーレイアウト等も対象。
- 暫定 70 §6 Q1〜Q4 は提案どおり（位置だけで判定・キャンセルはファイル選択のキャンセルと同じ・Export も対象・アプリの設定フォルダはどの種類でも確認）（v0.3）。
- 起票時の deep-reviewer（修正して採用・11 件）を反映（v0.2）。
- Codex 敵対的レビュー（needs-attention・5 件）を推奨どおり反映: R1 `quarantine/` の下のすべて / R2 基準の構成セットはこの保存の構成セット / R3 複数に当たるときの規則 / R4 Export で起動設定を選んだときの文言・旧位置 `settings/` は Export だけ / R5 受け入れ条件の補強（v0.4）。

## スコープ

### 含む

- 暫定 70 §3（判定関数）・§4（確認ダイアログ・入口 E1〜E7・E3a〜E3d への組み込み・文言と表示名）・§5（層）
- tests / tests_ui のテスト（暫定 70 §7 の受け入れ条件）・既存 tests_ui 8 ファイルの差し替えの確認・Windows / macOS の目視（ユーザー）
- 正本 `data_schema`（既定のフォルダとその種類）・`features.md` §4.6・`ui_terms.md`（キーレイアウトの登録・文言）・`codebase_map.md` への昇格と暫定 70 の凍結

### 含まない（後送り）

- 暫定 70 §8（idea_86 本体・読込の選択・推奨フォルダへ選び直すボタン・初期フォルダの変更・`config.json` の上書きの拒否）

## このフェーズで読むファイル

1. `instructions/history/70_default_folder_kind_confirm.md`（主入力）
2. `keyseq/presentation/config_paths.py`（既定のフォルダ・`resolve_startup_path`・`resolve_keylayout_dir`・`normalize_keymap_set_save_path`）
3. `keyseq/application/config_service/__init__.py`（`canonical_path` `:830` 付近・既定のフォルダの定数 `:40-48`）・`application/config_service/quarantine.py`（`quarantine_root`）・`save_plan_execution.py` の `_paths_refer_to_same_file`（同じファイルの判定の手法）
4. `keyseq/presentation/controllers/config_io/choice_dialog.py`・`io_dialogs.py`・`keymap_set_io.py`（`:100-200`・`:355-375`）・`child_save_dialog.py`（`:170-335`）・`keymap_set_child_save_collection.py`（`:30-60`・`:270-300`）・`keymap_file_io.py`・`trigger_set_file_io.py`・`sequence_file_io.py`
5. 正本 `instructions/common/spec_detail/ui_terms.md`（A12・D10）・`data_schema.md` §5.4・§5.7・`data_schema/5_08_03_save_plan.md`
6. テスト: `tests_ui/test_config_io_characterization.py`（`:472-533` の直接呼び出し）と暫定 70 §1 の既存 tests_ui 8 ファイル

## タスク

（タスク定義ファイルは着手するタスクから順に `/task_new` で `tasks/` へ起票する。各タスクの実装エージェントは `agent_selection.md` の「量が多い」目安で選ぶ）

- task_01: 判定関数（暫定 70 §3: 既定のフォルダ・基準の構成セットの横・アプリの設定フォルダ〔`quarantine/` の下のすべて・E2 だけ旧 `settings/`〕・複数に当たるとき・同じフォルダの比較）を `ConfigPaths` に置き、tests/ の単体テスト（§7 の 3〜6・11・13）
- task_02: 確認ダイアログと文言（§4 の文言・表示名・起動設定の文言・`ja.json` / `en.json`）と、構成セットの入口 E1・E2 への組み込み（ファイル選択の直後・保存場所の問いかけより前）とテスト（§7 の 1・2・8・9・14）
- task_03: 個別保存の入口 E4〜E7 への組み込み（E7 の種類の引数・順番・ファイル名とラベルの連動の問いより前）とテスト（§7 の 1・8・16・17）
- task_04: 子の別名保存 E3a〜E3d（`_ask_save_as_path` をインスタンスメソッドへ・基準の構成セットの受け渡し）とテスト（§7 の 1・12・15）・確認を出さない保存の網羅テスト（§7-7。入口が出揃うここで）・既存 tests_ui 8 ファイルの差し替えの確認（§7-10）
- task_05: 統合確認（verifier で tests / tests_ui〔Mac はモジュール指定〕/ smoke）・Windows / macOS の目視（ユーザー）・統合レビュー
- task_05a: 統合レビューの指摘の反映（暫定 70 v0.5 R6〜R8: 起動設定の文言はどの入口でも・起動設定そのものなら必ず確認・選ばれずに消えたら中止〔E3b は依存の確認の中止〕）とテストの補強（§7 の 18〜20）
- task_05b: Export の既定の保存先 `user/exports/`・日時入りの初期のファイル名・exports を判定へ（暫定 70 v0.6 §10・R9〜R12・§7 の 21〜26。task_05 の実機目視の要望 = idea_88）
- task_06_refactor: 提案書 34（`preferred_exports_dir` の直値を定数から・M6）
- task_06: 正本反映（暫定 70 §9）・暫定 70 の凍結と `instructions/history/README.md` の 70 の行の更新・`decisions_archive/91_default_folder_kind_confirm.md`・current.md の完了記載・`/refactor_check`

## レビュー方針

- 確認が「ファイル選択の直後」に出て、キャンセルが各入口の既存のファイル選択のキャンセルと同じ結果になるか（暫定 70 §1 の表・§4）。
- 確認を出さない保存（上書き・初回保存の提案先・採番・付け替え・同じ種類・任意のフォルダ）で出ていないか。
- 判定の規則が 1 つの関数にまとまり、入口ごとに規則を書いていないか（§3）。基準の構成セットを入口が正しく渡しているか（R2）。
- 依存方向: 判定は `ConfigPaths`（UI・I/O に依存しない）、ダイアログは `config_io` の入口。application を変えていないか。
- 文言が ui_terms に合い、ja / en の両方にあるか。
