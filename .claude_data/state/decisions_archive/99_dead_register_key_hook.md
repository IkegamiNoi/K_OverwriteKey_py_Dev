# decisions_archive: phase 99 使われていないキー別フックの削除

直接改訂モード（正本の改訂なし）・挙動不変・infrastructure とテスト限定・JSON スキーマ不変・起票元 = [idea_31](../../../instructions/backlog/idea_31_input_gateway_dead_register_key_hook.md)。

要点: 本番の呼び出し元が無い `register_key_hook` を `InputGateway`・`KeyboardBackend`（契約）・両 OS の backend から削除。macOS はキー別フック専用だった `_Hook.vk` と `_dispatch` の vk による分岐も外し、`_register` を `register_global_hook` へまとめた（`_dispatch(_vk, event)` の形は `EventTap` から呼ばれるため維持）。

## 判断の経緯

- 案 A（削除）を **採用**（ユーザー 2026-12-11「先にコード整理をする。idea_31 を行なって」）。案 B（残して「未使用」と書く）は除外。
- 「押下だけ渡す」包みは残さない: 停止 / トグルキーの判定と抑止は `InputRouter` とグローバルフックで行っている。
- 実装 = codex-delegating-implementer（両 OS の backend と既存テストの変更のため・**サブエージェント未使用**〔自己申告〕）。1 回で完了。
- テスト: キー別フック固有の 4 件を削除・3 件を追従。verifier = compileall clean / 対象 4 モジュール 122 件 pass / tests 全体 2662 件（2666 − 4）・失敗は既知の 39 件のみ。tests_ui は流していない（presentation の変更なし）。
- レビュー: 起票の整合チェック（reviewer）= 採用 / task_01（reviewer）= 採用 / 完了判定前（codex-adversarial-reviewer）= approve・指摘なし。deep-reviewer は省略（1 タスクで reviewer と同じ差分になるため）。
- `/refactor_check` = スキップ（挙動不変のデッドコード整理）。実機目視なし（呼ばれない経路の削除）。

## 残件

- 正本 `key_input.md` §7.1 の「対象外: 「キーを個別にフックする」設定（keyboard の `hook_key` …）」が古い記述として残る（直すかはユーザー判断）。
