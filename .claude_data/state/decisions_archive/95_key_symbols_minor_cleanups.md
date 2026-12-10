# decisions_archive: phase 95 レイアウトの key_symbols まわりの小さな整理

直接改訂モード（正本 `features.md` §4.6 の警告の 1 文）・JSON スキーマ不変・presentation 限定・起票元 = [idea_73](../../../instructions/backlog/idea_73_key_symbols_minor_cleanups.md)（phase 84 の統合レビューの低の指摘 L1〜L4）。

要点: L2 = キーボードUIの枠の描画で `key_symbol_map` の dict をループの前に 1 回だけ作る / L3 = 表を取る公開の入口 `LayoutController.current_key_symbols()`（例外は `_LOG.exception` で記録して None）・`TriggerPanelController` と `CallViewController` は `app.layout` が無ければ None / L4 = 下敷きの警告と追加の一時メッセージのレイアウトの名前をドロップダウンの表示（空なら id・重なれば `表示名 [id]`）に揃える（`_layout_display_label`）/ L1 = レイアウトの変更の後の描き直しの入口を `_refresh_lists_after_layout_change` 1 つにし、切替・追加・削除で 1 操作 1 回（`reload_keyboard_layouts` / `sync_keyboard_layout_controls` の `refresh_window`・`set_keyboard_layout_selection` の `refresh`）。

## 判断の経緯

- 起票（ユーザー判断「この案で起票して」）: 2 タスク（task_01 = L2〜L4 / task_02 = L1 + 締め）。L4 の警告の名前はドロップダウンの表示と同じ作り方（空なら id・重なれば `表示名 [id]`）。
- 起票の整合チェック（reviewer）で `tests_ui/test_key_hold_presentation.py` の破損の漏れを検出 → `_render_rows` も `layout` が無ければ `None` に落とす案 (b) を採用し、task_01 にテストの直しを追加。既存の期待値の変更があるため codex-delegating-implementer。
- task_01 完了（2026-12-10）: 正本 features.md §4.6 の警告の 1 文をメインが改訂。実装 = codex-delegating-implementer（**サブエージェント未使用**・自己申告）。verifier: 対象のテスト pass（registration 18・tests_ui 3 モジュール 48）。tests 全体の 39 failures は変更前の HEAD でも同じ 9 モジュールで 39 件（Windows のパス区切りの期待値・既存の失敗・今回と無関係）。reviewer = 採用（参考 2 件・対応不要: 長い 1 行 / 表に無いときの fallback は `[id]` を付けないが到達しない）。

- task_02（2026-12-10）: L1 の今の回数をメインが実測（切替・追加・選んでいない削除 = キーボードUI 2 / 一覧 1、選んでいる削除 = 4 / 2）。実装 = codex-delegating-implementer（**サブエージェント未使用**・既存の期待値の変更のため delegating）。タスク定義に書き漏らした既存のテストの期待値（`reload_keyboard_layouts.assert_called_once_with()` → `refresh_window=False` の 7 箇所・`sync_spy` の 1 箇所・scan_code のモックの lambda）で Codex が 2 回止まり、メインが規則としてまとめて承認。verifier: 関連 46 OK・tests_ui 2 モジュール OK・smoke OK・tests 全体の失敗は既存の 39 件のみ。

### 【フェーズ完了判定前のレビュー】（2026-12-10・ユーザー判断「推奨どおりで進めて」）
- deep-reviewer = task_02 は**修正して採用**（全経路で描き直しの漏れなし）/ codex-adversarial-reviewer = **needs-attention**（2 件）。
- 選んでいるレイアウトの削除で、保存（保存先の選択・エラーのダイアログ）の後に描き直す順序になっていた（Codex 1・deep 2）→ **採用（修正）**: `set_keyboard_layout_selection(persist=True)` の中で描き直してから保存 → 成功なら `reload_keyboard_layouts(refresh_window=False)` だけ。実装 = codex-implementer。順序を確かめるテストを Codex が落としていた（reviewer 指摘）→ メインが 2 件に `["refresh", "persist"(, "reload")]` の確かめを追加。
- `refresh_triggers` の中のキーボードUIの描き直しに頼るのにテストが無い（deep 3）→ **採用**: tests_ui に 1 件（感度の確認 = その呼び出しを外すと fail）。
- codebase_map の key_symbols の説明が task_01 に未追従（deep 1）→ **採用**（945〜947 行付近）。
- 追加のときの警告の名前が別のファイルのドロップダウンの名前になりうる（Codex 2）→ **受容**: 起動中に登録済みのレイアウトの id を書き換え、同じ id の別のファイルを追加したときだけ。同じ id のファイルが候補に出ないのは以前から。
- 受容: `refresh_triggers` が例外を出すとキーボードUIも描き直されない（deep 4・どちらにしても例外は外へ出る）/ 選んでいないレイアウトの削除で保存に失敗するとドロップダウンに消したレイアウトが残る（deep 7・以前から）。
- 再実測（verifier）: compileall clean・layout_controller 3 モジュール OK・tests_ui key_hold_presentation 17 / config_io_characterization 62 OK・smoke OK・tests 全体は既存の 39 件のみ。

### 【refactor_check】
- **不要**（測定 = verifier・判定 = メイン。対象 4 ファイル・+39 / -20。M1 trigger_panel_controller.py 688 行〔-2〕・keyboard_window.py 667 行〔+1〕で +100 行に当たらない / M2 追加の関数は 6 行と 4 行 / M3 `getattr(app, "layout", None)` → `current_key_symbols()` の形は 2 箇所〔閾値 3〕/ M4・M5・M6 なし）。

## 残件

- 実機目視: **Windows で OK**（ユーザー 2026-12-10・ドロップダウンの切替・外部レイアウトの追加・選んでいる外部レイアウトの削除）。macOS は未確認（変更は描き直しの呼び出しの順と回数だけで OS 差の無い presentation のロジックのため不要とメインが判断）。
- 受容した挙動（上記）。Windows の tests 全体の既存の失敗 39 件（パス区切りの期待値・9 モジュール）は phase 95 と無関係。
