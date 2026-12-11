# decisions_archive: phase 100 別タスク化候補のデッドコードの整理

直接改訂モード・挙動不変・JSON スキーマ不変・起票元 = ユーザー要望（2026-12-11「deferred_tasks.md にあるデッドコードを片付ける」）。

要点: トリガーセットの「読み込んだもの」の印（`trigger_set_imported` / `_trigger_set_imported`）・`sequence_editing.can_move`・`KeymapEditDialog` の `validate`・`should_debug_special_key_event` の `resolved_key` を削除。一覧の幅の直値 26 を `DEFAULT_LIST_CHARS` に統一。`App.keymap_set_path` の初期値を空文字に。

## 判断の経緯

- 候補ごとの扱いは phase.md の表。**採用** = 上の 6 点。**除外** = `resolve_keymap_set_path()` の引数なしの分岐（phase 91 から `_base_set_kinds` が使う。候補の記述が古かった）・`full_view.action_list` の別名（本番の参照経路）。**保留** = `keep_legacy_copy` / `legacy_path`（正本 §5.2 に記述があり、消すなら改訂が要る）。
- キーマップ・シーケンスの `_imported` は保存の確認で値を読むので残す。
- 正本: 起票時は「改訂なし」と見込んだが、消した印の名前が §5.8.2・§5.13.1・§5.13.6 にあった（deep-reviewer と Codex の両方が指摘）。**名前を外すことをユーザーが承認**（2026-12-11「消す」）。
- 実装: task_01 = codex-delegating-implementer（量の目安に該当・Sol のみで子の起動なし）。task_02 = 同（Luna high の子がテスト側を担当・rollout のログで起動を確認）。
- レビュー: 起票の整合チェック = 修正して採用（テスト 2 ファイルの列挙漏れ）/ task_01（reviewer）= 採用 / 完了判定前 deep-reviewer = **修正して採用**・codex-adversarial = 正本との食い違い 1 件のみ。
- **deep-reviewer が起動不能の直し漏れを発見**: `domain/config.py` で内部キーの組を 3 つにしたのに、ほどく側（`_normalize_keymap_compat_fields`）が 4 つのままだった。タスク定義の列挙漏れが原因（ほどく側は変数名が `imported_key` で、印の名前の検索に出ない）。メインが 4 行で修正し、全体のテストを流し直した。
- 検証（修正後）: compileall clean / tests 2658（−4 = `CanMoveTest`）・失敗は既知の 39 件のみ / tests_ui 1665・失敗は既知の 2 件のみ / smoke OK。実機目視なし（挙動不変）。
- `/refactor_check` = スキップ（挙動不変のデッドコード整理）。
