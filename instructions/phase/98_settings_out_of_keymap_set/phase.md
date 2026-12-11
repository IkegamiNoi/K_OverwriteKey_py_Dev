# phase.md

## フェーズ名

構成セットの設定値を config.json へ移す（settings_out_of_keymap_set）

## フェーズの目的

手元の環境・好みに依る 5 つの設定（配列・外部配列・物理キー名の表示・JIS のデバッグ・全トリガーを選んでから実行）を構成セットから全体の設定 `config/config.json` へ移し、構成セットの切替・Import・サンプル設定に戻すで変わらないようにする。
**JSON スキーマ = config.json に 5 つのキーを足し、構成セット・Export（単一 JSON）・旧形式の写しから外す（構成セットの既存の値は読まない・意図的な意味の変更）。application が値の正規化・runtime への適用・保存 / Export / Import からの除外を持ち、presentation は `App.data` に入れるときの適用と、操作の書き込み先を config.json へ替える（書いてから当てる）。domain の runtime の正規化は変えない。**

- 起票元: [idea_91](../../backlog/idea_91_settings_out_of_keymap_set.md)（ユーザー要望 2026-12-10）。
- 主入力（暫定仕様）: [74_settings_out_of_keymap_set.md](../../history/74_settings_out_of_keymap_set.md)（v0.4・ユーザー確定済 2026-12-10）。
- モード: **暫定仕様先行モード**（`data_schema.md` §5.1・§5.3・§5.4・§5.5・§5.14・§5.8.8 / `features.md` §4.2.11・§4.6・§4.8 / `key_input.md` §7.10 に跨り、ユーザーと反復して詰めたため）。番号対応: phase 98 / 暫定 74 / decisions 98。

## 確定（ユーザー 2026-12-10）

確定事項の正は暫定仕様 74 §2。要点:

- 移す 5 キー = `keyboard_layout`・`external_keyboard_layouts`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events`・`select_before_run`（構成セット全体の分）。config.json へ完全に移す（2 段にしない）・同じキー名。
- 構成セット・Export の既存の値は常に無視（引き継がない）。更新直後は既定に戻る（受容）。
- 正は `_startup_settings`。`App.data` に新しい runtime を入れるときに 5 つの値を当てる（保存が返す runtime・起動時に読む構成セットの指定も）。
- 操作は config.json に書いてから当てる（失敗したら当てず画面の部品だけ戻す）。物理キー名の表示は切り替えた時点の値を遅らせて書く。構成セットは保存も未保存化もしない。
- Welcome で選んだ配列を config.json に書く。Import の OS への読み替えから外部配列を外す（Import の読込で 5 キーを落とす）。未使用ファイルの整理の参照は今のまま。

## スコープ

### 含む

- 暫定仕様 74 §3〜§7 の実装とテスト（既存のテストの期待値の変更を含む）。
- フェーズ末の正本反映（§11）・暫定仕様 74 の凍結。

### 含まない（後送り）

- 暫定仕様 74 §10 のすべて（停止 / トグルキー・プリセットの 2 段の見直し・既存の値の移行・外部配列の置き場の変更・整理の参照集合の変更・idea_70・idea_72）。
- 起動時に読む構成セットの指定の、5 キー以外の値（停止 / トグルキー等）の順序の見直し（§4）。

## このフェーズで読むファイル

1. `instructions/history/74_settings_out_of_keymap_set.md`（主入力・全体）
2. `instructions/common/spec_detail/data_schema.md` §5.4（config.json のキーの書き方の手本 = `scroll_invert`）・`data_schema/5_08_08_runtime_entry_points.md`（入口台帳）
3. `keyseq/domain/config.py`（runtime の既定と正規化・43-49・304-322・465 行付近）
4. `keyseq/application/config_service/__init__.py`（`apply_global_defaults`・`_sanitize_runtime_for_storage`）・`split_loading.py:112-154`・`split_payloads.py:500-565`・`sample_install.py`・`import_adaptation.py`
5. `keyseq/presentation/app.py`（初期化 160-190・Welcome 428-462・`_sync_control_vars_from_data` 875-890・`toggle_select_before_run` 957）
6. `keyseq/presentation/controllers/layout_controller.py`（273-455）・`views/menu_bar.py:120-131`・`controllers/config_io/startup_io.py:43-77`・`controllers/config_io/keymap_set_io.py`（82-97・199-215・425-445・452-505）

## タスク

- task_01: application（config.json の 5 つの値の正規化・runtime への適用の API・split 読込と Import の読込で 5 キーを読まない・構成セットの payload / `_sanitize_runtime_for_storage`〔Export・旧形式の写し〕から外す・サンプルの中身から配列を外す）+ テスト（暫定 74 §3・§4 の読む側・§6）
- task_02: presentation の適用（`App.data` に入れるときの適用の 1 か所・起動〔UiVars より前〕・保存の戻り値・起動時に読む構成セットの指定・サンプル設定に戻すの特別扱いの削除・Welcome の配列を `_startup_settings` へ）+ テスト（§4）
- task_03: presentation の書き込み（配列の選択・外部配列の追加 / 削除・物理キー名の表示〔切り替えた時点の値・メニューの遅延〕・全トリガーを選んでから実行 → config.json に書いてから当てる・失敗の戻し・構成セットを保存 / 未保存にしない）+ テスト（§5）
- task_04: 統合の確認（deep-reviewer + codex-reviewer）・正本反映（§11）・暫定 74 の凍結・codebase_map・decisions_archive/98・current.md・`instructions/history/README.md` の 74 を凍結に・idea_91 の INDEX_done・refactor_check・実機目視・`/save_state` → `/save_handoff`
- task_05（完了後の追加・2026-12-11）: 本番の呼び出し元が無くなった `LayoutController.set_keyboard_layout_selection` の削除 + テストを本番の経路へ（統合レビュー Q6・挙動不変）
- 受け入れ条件（暫定 74 §9）の対応: 1・5・7 = task_01 / 4・6・8・9 = task_02（8 の保存の payload は task_01）/ 2・3・10・11 = task_03 / 12 = task_04。task_01 の起票時に `adapt.py:141-142`（外部配列の読み替え）の削除の要否を決める。

## レビュー方針

- 各タスク = `reviewer`。統合とフェーズ完了 = `deep-reviewer` + Codex（使えなければ報告して Claude 側のみ）。
- 固有の観点: 5 つの値が構成セット・Import した JSON から読まれる経路が残っていないか / `App.data` を差し替える全経路で適用が先に効くか（受け入れ条件 4・8・9）/
  runtime だけを変えて `_startup_settings` に書かない経路が無いか / 書いてから当てる順序（失敗時に runtime・レイアウトが変わらない）/ 構成セットの保存・Export・旧形式の写しに 5 キーが出ず、トリガーごとの `select_before_run` は残るか。
- 実装の委任は量の目安で選ぶ（task_01〜03 とも本体のファイル数・テストの期待値の変更から `codex-delegating-implementer` の見込み・各タスクの起票時に判断）。
