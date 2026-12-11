# decisions_archive: phase 101 旧形式の写しを残す引数の削除

直接改訂モード・挙動不変・JSON スキーマ不変・起票元 = phase 100 の残件（ユーザー判断 2026-12-11「消す」）。

要点: 構成セットの保存で旧形式の単一 JSON の写しも書き出す経路を削除（`save_runtime_data` の `keep_legacy_copy` / `legacy_path` と受け渡し・`_default_legacy_config_path`・`LEGACY_CONFIG_RELATIVE_PATH`・`resolve_startup_relative_path`・`build_startup_payload` の `config_path` を書く分岐）。本番は常に「書かない」だった。

## 判断の経緯

- 正本: `data_schema.md` §5.1・§5.2 から写しへの言及だけを外した（ユーザー承認・実装の前に反映）。
- **残したもの**: 旧形式の読込と移行（`INTERNAL_LEGACY_TRIGGER_SET`・同名の変数 `legacy_path`）/ Export が使う `_sanitize_runtime_for_storage` / `config.json` に残った古い `config_path` を保存時に外す処理。
- 実装 = codex-delegating-implementer（本体 5 ファイル・テスト 3 ファイルで量の目安に該当・**サブエージェント未使用**〔自己申告〕）。1 回で完了。
- レビュー: 起票の整合チェック = 文書 1 か所の漏れだけ（`pitfalls/app_design.md`・反映済み）/ task_01（reviewer）= 採用 / 完了判定前（codex-adversarial-reviewer）= approve・指摘なし。deep-reviewer は省略（1 タスクで reviewer と同じ差分になるため）。
- 検証: compileall clean / tests 2658・失敗は既知の 39 件のみ / tests_ui 1665・失敗は既知の 2 件のみ / smoke OK。実機目視なし（挙動不変）。
- `/refactor_check` = スキップ（挙動不変のデッドコード整理）。残件なし。
