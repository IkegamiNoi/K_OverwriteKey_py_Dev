# decisions_archive: phase 91 種類の違う既定のフォルダへ保存するときの確認

暫定仕様先行モード（暫定 70 v0.6・凍結）・JSON スキーマ不変・起票元 = ユーザー要望（idea_86 の解説から・idea は起票しない）・途中で [idea_88](../../../instructions/backlog/idea_88_export_dedicated_folder_and_filename.md)（task_05 の実機目視の要望）を task_05b として取り込み。

要点: 利用者がファイル選択で選んだ保存先（全 7 入口・E3 は 4 経路）が、保存する種類と違う種類の既定のフォルダ・アプリの設定フォルダ（`config/` 直下・`config/user/` 直下・`quarantine/` の下すべて・Export だけ旧 `settings/`）・起動設定のファイルそのものなら、保存の前に確認（保存する / キャンセル・既定はキャンセル）。キャンセルはその入口のファイル選択のキャンセルと同じ・選ばずに消えたら中止。判定は `ConfigPaths.classify_save_destination` + `needs_kind_confirmation` の 1 か所。Export の既定の保存先 `config/user/exports/`（起動時に作る・作れなくても続ける）と初期のファイル名 `<stem>_export_<YYYYMMDD_HHMM>.json`。正本 = `data_schema/5_08_11_default_folder_kind_confirm.md`・`data_schema.md` §5.4・`5_08_09_orphan_sweep.md`・`features.md` §4.4・§4.6・`ui_terms.md` A23・`codebase_map.md`。残件 = idea_86（種類をまたぐ予約・未着手のまま）。

## 判断の経緯

### 起票と暫定 70 の確定（2026-12-05・ユーザー）
- idea_86 の解説から、ユーザー要望で「違う種類の既定のフォルダへ保存するときの確認」を先に行う。idea は起票せず暫定仕様 → フェーズ（ユーザー判断）。idea_86 は未着手のまま残す。
- 起票時 deep-reviewer = **修正して採用**（11 件。E3 は 4 経路・E7 に種類の引数・確認の順序・ui_terms の呼び名ほか）→ v0.2 で反映。
- §6 Q1〜Q4 = **提案どおり採用**（位置だけで判定 / キャンセル = ファイル選択のキャンセル / Export も対象 / アプリの設定フォルダはどの種類でも確認）→ v0.3。
- Codex 敵対的レビュー（needs-attention・5 件）= **推奨どおり採用** R1〜R5（quarantine の下すべて / 基準はこの保存の構成セット / 複数一致の規則 / Export で起動設定の文言・旧 settings は Export だけ / 受け入れ条件の補強）→ v0.4 ユーザー確定。
- phase.md 整合チェック（reviewer）= **修正して採用**（受け入れ条件 7 を task_04 へ割当）。

### task の連続実行（2026-12-05・ユーザー）
- task_01 以降の連続実行を許可。止まるのは目視（task_05）・仕様変更・設計に及ぶ指摘・Codex 不可のとき。

### task_01（2026-12-05）
- 実装 = codex-implementer（量の目安に当たらない）。reviewer = **採用**（軽微 2 点を反映）。
- **修正して採用（メイン判断）**: presentation が `config_service.quarantine` を直接 import して契約テスト R2 に違反 → facade `ConfigService.quarantine_root` の委譲を 1 つ追加（application の変更はこの 1 つだけ・task 定義に追補）。

### task_02（2026-12-06）
- 実装 = codex-implementer。1 回目の差分で E2 の確認が読込 `import_config` に入っていた → 差し戻しで `export_config` へ。統合テストは骨組みを渡して追加。reviewer = **採用**（軽微: i18n のキーの並び → メインで整列）。
- **修正して採用（メイン）**: 既存 `tests_ui/test_keymap_set_history_record.py` は Mock の app のため新しい確認が本物の Toplevel を作って落ちた → setUp で判定を「既定のフォルダでない」に差し替え（期待値不変）。

### task_03（2026-12-06）
- 実装 = codex-delegating-implementer（テストのファイル数で目安に当たりうるため・task_02 で Luna がテストを書き切れなかった）。サブエージェント = 使用ありと自己申告（新規テストの作成を分担。rollout の実測はしていない）。結果 = 1 回で完了・修正なし。
- reviewer = **採用**。任意 2 点（E7 の save 側の正常系・同じ種類の E7）は判定が E4〜E6 と共通関数で押さえてあるため採らない。

### task_04（2026-12-06）
- 実装 = codex-delegating-implementer（サブエージェント = 使用ありと自己申告・新規テストを分担・1 回で完了）。reviewer = **採用**。
- **修正して採用（メイン）**: `_collect_child_save_plan` の本体の丸ごと字下げ（差分が大きい）→ 薄い包み + `_collect_child_save_plan_with_base` に直した（挙動不変）。基準をダイアログのインスタンスに持たせる持ち方は既存の `trigger_set_save_as_path` に合わせた（再入は無い）。

### task_05 統合確認（2026-12-06・ユーザー = 推奨どおり）
- 統合テスト: tests 2415 pass・smoke OK・tests_ui の失敗 4 モジュールは phase 91 前（f38114f7）でも同じ（無関係）。
- deep-reviewer = 修正して採用 / codex-reviewer = P2・P3。採否: テスト不足 1〜3 = **採用**（task_05a）/ 起動設定の文言はどの入口でも = **採用**（R6・仕様側を改める）/ P2 起動設定そのものなら必ず確認 = **採用**（R7）/ P3 選ばずに消えたら中止 = **採用**（R8）/ E2 の基準の明記 = **採用**（task_06）/ 同じパスの判定の共用 = **保留**（refactor_check）/ 基準をインスタンスに持つ・パスの組み立ての混在 = **除外**。

### task_05a（2026-12-06）
- 実装 = codex-delegating-implementer（サブエージェント = Luna high で新規テストと自己申告・1 回で完了）。reviewer = **採用**。
- 実機目視（2026-12-06・ユーザー）= 目視 1〜7 と起動設定の文言とも問題なし → **task_05 完了**。目視中の要望（Export の専用フォルダ・既定のファイル名 = 構成セット名 + export）は phase 91 の範囲外として [idea_88](../../instructions/backlog/idea_88_export_dedicated_folder_and_filename.md) へ分けた。

### task_05b 起票（2026-12-06・idea_88 を phase 91 へ）
- ユーザー判断: フォルダ = `user/exports/` を起動時に作る / 初期のファイル名 = `<stem>_export_<YYYYMMDD_HHMM>.json`（推奨の日時なしではなく日時入り）/ exports を §3 の判定に加える / phase 91 の task_05b で行い task_06 でまとめて正本へ反映。→ 暫定 70 v0.6 §10。
- Codex 敵対的レビュー（needs-attention・4 件）→ ユーザー = 推奨どおり: R9 フォルダ作成の失敗を局所化 = **採用** / R10 E2 の分岐を作らず共通の判定 = **採用** / R11 exports の構成セットが整理で走査されない = **修正して採用**（既知の制約として明記・文言は変えない）/ R12 stem を 100 文字で切る = **採用（簡略化）**。事実の主張（`app.py:131`・`save_plan_execution.py:183`・`needs_kind_confirmation` の順・`orphan_scan.py:104-115`・`json_repository.py:17` の `.tmp`）はメインで裏取り済。
- ユーザーが暫定 70 v0.6 を確定（2026-12-06）→ task_05b 実装へ。

### task_05b（2026-12-06）
- 実装 = codex-delegating-implementer（Sol medium・サブエージェント = 使用なし〔自己申告〕・1 回で完了）。差分直読み = タスク定義どおり。verifier: tests 2424 pass（+9）・関連 tests_ui 7 モジュール pass・smoke OK。reviewer = **採用**（必須の指摘なし）。
- 実機目視（2026-12-06・ユーザー）= task_05b の目視 1〜5 とも問題なし。

### task_06 正本反映（2026-12-06）
- メインが直接反映（新節 `data_schema/5_08_11`・§5.4・`5_08_09`・`features.md` §4.4・§4.6・`ui_terms.md` A23・`codebase_map.md`）。reviewer = 修正要 → 内容は**採用**。必須 2 点（current.md の完了記載・refactor_check の記入）は手順の残りで対応、任意 2 点（A23 の行順・`needs_kind_confirmation` はモジュール関数）を反映。
- refactor_check: 推奨 → 提案書 34（M6・`preferred_exports_dir` の直値・ユーザー判断待ち）。M4 は境界で非該当・同じパスの判定の共用（task_05 で保留）は M3 非該当 → `deferred_tasks.md`。

### task_06_refactor（2026-12-06・ユーザー「phase 91 で実施」）
- 提案書 34 を実施: `config_paths.preferred_exports_dir` を `ConfigService.EXPORTS_RELATIVE_DIR` から組む（クラスの定数を import。インスタンス経由にしないのは `tests/test_first_launch.py:24` が `config_service=None` を渡すため・実施前にメインが確認して提案書を修正）。
- 実装 = codex-implementer。verifier: tests 2424 pass・関連 tests_ui・smoke OK。reviewer = **採用**。
