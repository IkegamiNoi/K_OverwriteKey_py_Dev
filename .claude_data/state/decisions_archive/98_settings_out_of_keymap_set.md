# decisions_archive: phase 98 構成セットの設定値を config.json へ移す

暫定仕様先行モード（主入力 = [暫定 74](../../../instructions/history/74_settings_out_of_keymap_set.md) v0.4・2026-12-11 凍結）・起票元 = [idea_91](../../../instructions/backlog/idea_91_settings_out_of_keymap_set.md)。正本 = `data_schema.md` §5.4（規則の本体）・§5.1〜§5.3・§5.5・§5.9.1・§5.14・§5.8.8 / §5.8.9・`features.md` §4.2.11・§4.4・§4.6「キーボード配列などの設定の保存」・§4.8・`key_input.md` §7.10・`codebase_map.md`「キーボード配列などの 5 つの設定（phase 98）」。

要点: 5 つの値（`keyboard_layout`・`external_keyboard_layouts`・`keyboard_show_physical_key_labels`・`debug_jis_special_key_events`・`select_before_run`）の正は `App._startup_settings`（config.json）。構成セット・Export・旧形式の写し・Import はこれらを書かず、読んでも無視する。`App.data` に新しい runtime を入れるときは `App.replace_runtime_data` を通して当てる。操作は `StartupIo.write_environment_settings` で書いてから当て、失敗したら画面の部品だけ戻す。

## 判断の経緯

- ユーザー確定（2026-12-10）: 移すキー = keyboard_layout・external_keyboard_layouts・keyboard_show_physical_key_labels・debug_jis_special_key_events・select_before_run（全体）/ config.json へ完全に移す / 構成セットの既存の値は常に無視。scroll_invert はすでに config.json（対象外）。モード = 暫定仕様先行（複数の正本・探索的）。
- 起票時 deep-reviewer = 修正して採用（中 7・低 9）→ v0.2。主な修正: 適用点を `_sync_control_vars_from_data` の 1 点に（`apply_global_defaults` は読込の 3 経路を通らない・実測）/ 正は `_startup_settings`（構成セットの保存も config.json を書き直すため）/ 入口台帳 §5.8.8 / キーボードUIに配列の選択は無い / 物理キー名はメニューの遅延 / bool は厳密に / Export は `_sanitize_runtime_for_storage` で外す（旧形式の写しにも）/ Import の読み替えは `load_import_candidate` で落とす / 整理の参照は今のまま。
- §8 Q1〜Q3 ユーザー確定（推奨どおり）→ v0.3。敵対的レビュー（codex-adversarial-reviewer = needs-attention・high 3 / medium 3）。実測で high ①（保存の戻り値が `App.data` へ直接入り同期を通らない・`keymap_set_io.py:199`）・②（起動時に読む構成セットの指定は差し替え → write_startup → 同期の順・`UiVars` は最初の同期より前・`app.py:179`）を確認。
  ユーザー判断: ①〜④ を反映（runtime の正規化は変えずファイルを読む側だけ止める / 適用は `App.data` に入れるとき / 書いてから当てる / 物理キー名は切り替えた時点の値）・⑤（Welcome の失敗後の別の保存で配列も保存）= 受容・⑥（候補フォルダに置いた配列 JSON の退避）= 受容（Q3 は今のまま）→ v0.4。
  メインの誤り: Q3 の確認で「どちらでも結果は同じ」と伝えたが厳密には違った（⑥）。訂正してユーザーが受容を選択。
- 暫定 74 v0.4 をユーザー確定（2026-12-10）→ phase 98 起票（4 タスク: application / presentation の適用 / presentation の書き込み / 統合と正本反映）。
- task_01（2026-12-11）: `codex-delegating-implementer`（Sol medium）・サブエージェント 2 体にテストを分担と自己申告。新規 `config_service/environment_settings.py`（正規化・適用）・5 キーを split 読込 / payload / `_sanitize_runtime_for_storage`（Export・旧形式の写し）/ `load_import_candidate` から外す・`adapt.py` の外部配列の収集と i18n キーを削除・`install_sample` の配列の引数を削除。列挙外のテスト 4 件（import_os の 2・orphan_scan・tests_ui/first_launch_flow）= 採用。verifier: tests 2664・失敗は既知 39 / 関係 tests_ui 15 モジュール 360 pass。reviewer = 採用（参考: Welcome の配列が config.json に入る検証を task_02 で必ず足す）。
- task_02（2026-12-11）: `codex-delegating-implementer`（Sol medium）・サブエージェント 2 体（新規テスト / 偽の app の修正）と自己申告。`App.replace_runtime_data` を新設し本番の 9 か所を通す（`data` は property にしない＝テストの直接代入を上書きしないため）・保存は `_startup_settings` 更新の後に当てる・Welcome の配列を `_startup_settings` と `write_startup` へ・`start_empty` の配列の引数とサンプル設定に戻すの退避を削除。verifier: tests 2664・失敗は既知 39 / tests_ui 1656・失敗は既知 2。reviewer = 採用。任意の指摘 3 件は不採用で記録のみ（①`test_environment_settings_apply.py:246-249` が保存後に Var を同期しない挙動を固定 → task_03 で Var と値の関係を見直す時に再確認 ②偽の app の補助関数が 4 か所に重複 ③入れ子の長い行）。
- task_03（2026-12-11）: `codex-delegating-implementer`（Sol medium）・サブエージェント 2 体（既存テストの修正 / 静的レビュー）と自己申告。`StartupIo.write_environment_settings`（正規化済みの `_startup_settings` と比べ違うキーだけ 1 回で書く・成功で runtime に当てる）を新設し、配列の選択 / 外部配列の追加・削除 / 物理キー名（切り替えた時点の値を defer に渡す・パスのガードを外す）/ 選んでから実行を通す。`persist_keyboard_layout_selection` を削除（構成セットの保存・dirty をやめる）。verifier: tests 2669・失敗は既知 39 / tests_ui 1665・失敗は既知 2。reviewer = 修正して採用: ①本番の呼び出し元の無い `apply_keyboard_show_physical_key_labels`（runtime だけを書く経路）を削除 = 採用（メインで削除・テストの自己呼び出しを整理・関係 4 モジュール 54 件 OK）②`write_environment_settings` に 5 キー以外が来ると KeyError（呼び出し元は 5 キーのみ・不採用で記録）③他のテストファイルのモックの自己呼び出し（埋め草・期待は弱めていない）= 不採用で記録。
- task_04 統合レビュー（2026-12-11）: deep-reviewer = 採用（受け入れ条件 1〜7・9〜12 〇 / 8 △）・codex-reviewer = 指摘 3 件（P2 1・P3 2）。確認事項 Q1〜Q6 は下記。メインの裏取り: キーボードUIは runtime でなく Var を読む（`layout_controller.py:217`）= 確認済 / 新規テストの fixture が `install_bundled_layouts` を差し替えていない（`tests_ui/test_environment_settings_write.py:28-39`）= 確認済・手本の `test_keymap_set_history_flow.py:17-30` も同じ。
  - Q1（Codex P2 = deep L3）物理キー名の保存に失敗すると、キーボードUIが却下した値で描かれたまま残りうる（Var を読むため）。推奨 = 採用: `refresh_keyboard_window` が `App.data["keyboard_show_physical_key_labels"]` を読む（§5「保存までは前の値のまま」も厳密に成り立つ）。
  - Q2（Codex P3 = deep L2）登録の無い id から既定へ落ちている状態で、保存・物理キー名・選んでから実行の書き込みをすると runtime の `keyboard_layout` が古い id に戻る（`keyboard_layout_id` は既定のまま・今は sync と UiVars の初期化しか読まない）。推奨 = 受容（記録のみ）。
  - Q3（Codex P3）新規 tests_ui 2 本（`test_environment_settings_write.py`・`_apply.py`）が `install_bundled_layouts` を差し替えず、実の `config/user/keylayout` を作りうる。推奨 = 採用（2 ファイルで差し替える）。
  - Q4（deep L1）受け入れ条件 8 の前半（実際の保存で config.json に 5 キー・手書きの `debug_jis_special_key_events` が残る）の専用テストを 1 件足す。推奨 = 採用。
  - Q5（deep L4）`tests_ui/test_environment_settings_apply.py:239-259` が起きない入力で「Var と runtime がずれる」を期待値に固定。推奨 = 採用（Var の assert を消す）。
  - Q6（deep L5）`set_keyboard_layout_selection` に本番の呼び出し元が無い（テストのみ）。推奨 = 保留（`/refactor_check` で判断）。
  - **ユーザー判断（2026-12-11）: 推奨どおり**（Q1・Q3・Q4・Q5 採用 / Q2 受容 / Q6 保留 = refactor_check で判断）。
  - 反映（2026-12-11）: codex-delegating-implementer（Sol medium・サブエージェント不使用）→ verifier（4 モジュール 33 OK・tests 2670 失敗 39 = 既知・tests_ui 1665 失敗 2 = 既知・config/ 変化なし）→ reviewer = 採用。Q3 は apply 側が差し替え済みだったため write 側の 1 ファイルのみ（Codex の「2 本」は 1 本が該当）。正本反映（data_schema §5.1・§5.2・§5.3・§5.4・§5.5・§5.9.1・§5.14・5_08_08 A1・5_08_09 / features §4.2.11・§4.4・§4.6 新節「キーボード配列などの設定の保存」・Welcome・§4.8 / key_input §7.10 / codebase_map）はメイン。
  - 確認不要で task_04 に入れる: M1（正本の改訂箇所の追加・`data_schema.md:64・83-90・275・408`・`features.md:359-361・525・1080・1083`・`key_input.md:396`・codebase_map）・L6（codebase_map に「代入は `replace_runtime_data` を通す」）。除外: L7（KeyError は呼び出し元が 5 キーのみ・外部配列の書き直しは §3 違反でない）。
- 実機目視（2026-12-11・Windows）: 配列の選択・外部配列の追加 / 削除・物理キー名の表示・全トリガーを選んでから実行で構成セットが未保存にならない / 再起動で残る / 読込・新規作成・Import で変わらない / Welcome の JIS が config.json に入る、のいずれも問題なし（ユーザー「目視OK」）。
- task_05（完了後の追加・2026-12-11）: Q6 の `set_keyboard_layout_selection` をユーザーが「修正したい」と判断 → 削除し、テスト 3 ファイルを本番の経路（`sync_keyboard_layout_controls` / `on_keyboard_layout_selected`）へ。関数そのものの契約と重複の 4 件は削除。`codex-delegating-implementer`（Sol medium・サブエージェント不使用・量の目安 = テスト 3 ファイル）→ verifier（tests 2666・失敗 39 = 既知・対象 tests_ui 59 件 OK）→ reviewer = 採用。実機目視なし（挙動不変）。

## 受容・残件

- 登録の無い配列 id から既定へ落ちている状態で別の値を書くと、runtime の `keyboard_layout` が古い id に戻る（表示は既定のまま・実害なし・Q2）。
- 未使用ファイルの整理の走査は、古い構成セットに残る外部配列の参照も数える（§5.8.9 の既知の制約）。
- 複数起動時の config.json の上書きは idea_70 の範囲。macOS の目視なし。

## refactor_check

リファクタ判定: 不要（対象: 14 ファイル・PHASE_BASE 0753c5a7・M1 / M2 / M4 / M5 / M6 該当なし・M3 は境界で不要に倒した）。
- M3（境界）: 「保存に失敗したら保存済みの値を読み直して画面の Var を戻す」の形は 2 か所（`app.py` の `toggle_select_before_run`・`layout_controller.py` の `persist_keyboard_show_physical_key_labels`）で 3 か所に届かない（配列の選択は現在の id から戻す別の形）。`normalize_environment_settings(self._startup_settings, config_root=…)` の呼び出しは 5 か所あるが 1 つの呼び出し式で、定性材料（責務の混在・説明しにくさ）にも当たらない → `deferred_tasks.md`「キーボード表示」へ 1 行。
- Q6 `set_keyboard_layout_selection`: 本番の呼び出し元は 0。判定時は保留としたが、ユーザー判断で task_05 として削除した。
