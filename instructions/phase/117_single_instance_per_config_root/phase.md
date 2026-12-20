# phase.md

## フェーズ名

同じ設定のルートでの多重起動を止める（single_instance_per_config_root）

## フェーズの目的

同じ設定のルートで 2 つ目を起動したら「すでに起動しています」と知らせて終了し、config.json の上書きで保存済みの値が消えるのを防ぐ（idea_70 の案 A）。

**対象レイヤ = infrastructure の `os_backend`（`AppIdentity` にロックの口・`windows/` と `macos/` に実装）と presentation（設定のルートを求める関数・2 つ目の知らせ）と `main.py`（起動の流れ）。config.json のスキーマ・domain / application は変えない。**

- 起票元: [idea_70](../../backlog/idea_70_config_overwrite_on_multiple_instances.md)（2026-11-26・phase 82 の Codex 敵対的レビュー）。ユーザー判断 2026-12-20。
- 主入力（暫定仕様）: [82_single_instance_per_config_root.md](../../history/82_single_instance_per_config_root.md)（v0.3・ユーザー確定済 2026-12-20）。
- モード: **暫定仕様先行モード**。番号対応: phase 117 / 暫定 82 / decisions 117。

## 確定（ユーザー 2026-12-20）

暫定 82 の §2 が正。要点:

- 案 A のみ（書く直前の読み直し = 案 B はしない）。2 つ目は知らせて終了（前面へ出す処理は作らない）。
- ロックが取れなかったときはロックなしで起動し、残る上書きは受容として書く。
- 言語切替の再起動の直後に別の起動が割り込む場合は受容（ロックの引き継ぎは作らない）。
- 知らせの文言は暫定 82 §3.4 の案。macOS のビルド版で知らせがほとんど出ない見込みでよい。

## スコープ

### 含む

- `keyseq/infrastructure/os_backend/contracts.py`（`InstanceLockStatus`・結果の型・`AppIdentity.acquire_instance_lock`）と `windows/`・`macos/` の実装
- 設定のルートを求める関数（presentation・`App` と `main.py` で共用）と、2 つ目の知らせ（言語の解決を含む）
- `main.py` の起動の流れ（取得・3 通りの分岐・再起動の前の解放）
- `keyseq/shared/i18n/locales/{ja,en,de}.json` の `app.already_running.title` / `.body`
- テスト（`tests/test_main_restart.py` の手直し・ロックの単体テスト）
- 正本への昇格（`architecture.md` §3.6・`ui_terms.md`・`data_schema.md:175`・`features.md:1065`）と暫定 82 の凍結（最終タスク）

### 含まない（後送り）

暫定 82 §5 が正（案 B / 前面へ出す処理 / 設定のルートを切り替える仕組み / 受容した 3 つの場面）。

## このフェーズで読むファイル

1. `instructions/history/82_single_instance_per_config_root.md`（主入力・全体）
2. `instructions/common/spec_detail/architecture.md:65-82`（§3.6 OS 境界）
3. `main.py`（全体）・`keyseq/presentation/app.py:125-170`
4. `keyseq/infrastructure/os_backend/contracts.py:120-145`・`windows/backend.py:115-135`・`macos/app_identity.py`
5. `keyseq/presentation/config_paths.py:50-62`・`140-147`・`keyseq/presentation/startup_settings.py`・`keyseq/shared/i18n/catalog.py:55-65`
6. `tests/test_main_restart.py`
7. `instructions/common/rules_detail/pitfalls/ui_text.md`・`pitfalls/testing.md`

## タスク

- task_01: 実装とテスト（暫定 82 §3・§4）。両 OS の backend にまたがるため `codex-delegating-implementer`（`agent_selection.md` の量の目安）
- task_01b: 完了判定のレビューでユーザーが直すと決めた 3 点（B = `app.py` の直接起動の入口を消す・L3 = 例外時の解放のテスト・C = 知らせの言語の解決を `App` と共通の関数にする）。`codex-implementer`
- task_03（完了後の追加・2026-12-20）: Windows の全体テストで見つかった退行 2 件（`fcntl` の読み込み・tests_ui の差し替え先）を直す。テスト 17 ファイルのため `codex-delegating-implementer`
- task_02: 締め（正本反映: 暫定 82 を `architecture.md` §3.6・`ui_terms.md` へ昇格し、`data_schema.md:175`・`features.md:1065` の受容の行を書き換えて凍結・全体テスト・deep-reviewer と Codex 敵対的レビュー・`decisions_archive/117_single_instance_per_config_root.md`・`decisions.md`「アーカイブ索引」・`current.md`・`history/README.md`・idea_70 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。実機目視〔Windows / macOS で 2 つ目の知らせ・閉じた後の再起動・言語切替の再起動〕はユーザーへ依頼する）

## レビュー方針

- 3 通りの結果（取れた / 他が持っている / 取れなかった）の分岐と、Windows の `EACCES` だけを競合とする見分けが暫定 82 §3.2 どおりか
- 2 つ目が `config/` とロックファイルの作成のほかに何も書かないこと（`App` を作らない・見本をコピーしない）
- 再起動の前に解放する順序（`finish_own_open_switch()` → 解放 → `relaunch()`）
- `sys.platform` の分岐が増えず、`msvcrt` は `windows/`・`fcntl` は `macos/` に閉じていること
- 設定のルートを求める式・言語の解決が `App` と重複していないこと。新しい文言が 3 言語で揃っていること
