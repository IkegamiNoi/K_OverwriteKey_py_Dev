# phase.md

## フェーズ名

別タスク化候補のデッドコードの整理（deferred_dead_code）

## フェーズの目的

`instructions/backlog/deferred_tasks.md` に残っているデッドコードのうち、今のコードでも不要と確かめたものを片付ける。
**挙動不変・JSON スキーマ変更なし。** 正本は、消した runtime の印の名前を 3 か所から外すだけ（`data_schema.md` §5.13.1・§5.13.6 と §5.8.2・ユーザー承認 2026-12-11。起票時は「改訂なし」と見込んでいた）。

- 起票元: ユーザー要望（2026-12-11「deferred_tasks.md にあるデッドコードを片付ける」）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（挙動不変）。番号対応: phase 100 / 暫定なし / decisions 100。

## 起票時に確かめたこと（2026-12-11）

| 候補 | 今のコード | 扱い |
|---|---|---|
| トリガーセットの「読み込んだもの」の印（`trigger_set_imported` / `_trigger_set_imported`） | 書く・運ぶ・消すだけで、値で動作を変える所が無い（キーマップ・シーケンスの `_imported` は `keymap_file_io.py:50`・`sequence_file_io.py:21` で読むので残す） | 内部キーごと削除（task_02） |
| `sequence_editing.can_move` | 呼び出しはテストだけ（`can_move_block` に置き換え済み） | 削除（task_01） |
| `KeymapEditDialog` の `validate` 引数 | 本番の呼び出しは渡さない（テスト 1 件だけ） | 削除（task_01） |
| `LayoutController.should_debug_special_key_event` の `resolved_key` 引数 | 関数の中で使っていない | 引数を削除（task_01） |
| `pane_width_rules.DEFAULT_LIST_CHARS` | 未使用で、一覧 3 か所が同じ値の直値 `26` | 3 か所で定数を使う（task_01） |
| `app.py:156` の `keymap_set_path` の初期値 | `startup_io.load_startup_and_config` が必ず上書きする | 空文字で始める（task_01） |
| `resolve_keymap_set_path()` の引数なし（空）の分岐 | **今は使われている**: `_base_set_kinds`（phase 91）が構成セット未保存のとき空文字で呼ぶ | 残す・候補から消す |
| `full_view.action_list` の別名 | 本番が使う参照経路 | 残す（デッドコードではない） |
| `startup_io` の空白の扱い / `to_x` 欠落の表示 / file_line の防御文言 | デッドコードではない（表記のずれ・表示） | 対象外 |
| `save_runtime_data` の `keep_legacy_copy` / `legacy_path` | 本番は常に False。正本 `data_schema.md` §5.2 に記述がある | 対象外（消すなら正本の改訂が要る・ユーザー判断） |

## スコープ

### 含む

- 上の表で task_01 / task_02 としたもの・テストの追従・`deferred_tasks.md` と `codebase_map.md` の更新

### 含まない（後送り）

- 上の表で「残す」「対象外」としたもの
- `deferred_tasks.md` の他の負債（重複・境界・テスト負債）

## このフェーズで読むファイル

各タスク定義の「読むファイル」のとおり。

## タスク

1. task_01: 使われていない関数・引数・定数・初期値の整理
2. task_02: トリガーセットの「読み込んだもの」の印の削除・フェーズの締め（記録）

## レビュー方針

- 消したものに、値で動作を変える利用（動的な参照・内部キーの文字列での参照を含む）が残っていないこと
- 消した・直したテストが、残る挙動（未保存の印・保存先・共有メンバーへの反映・閉じ方）の確認まで落としていないこと
