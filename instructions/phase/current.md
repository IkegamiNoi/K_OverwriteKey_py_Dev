# Current Phase

このファイルは、現在どのフェーズ定義を読むべきかを示すためのルーティングファイルです。
**完了フェーズの要約はここに蓄積しない**（`.claude_data/state/decisions.md`「アーカイブ索引」+
`decisions_archive/<phase>.md` が正）。**例外は「直近の一連の作業が扱っている領域」の数行のみ**
（「フェーズ完了時の指示」節を参照）。

## 現在の参照先

- **アクティブなフェーズ = [phase 90](90_save_destination_check_covers_all_writes/phase.md)（保存の書き込み前検証の照合範囲と既存の子の予約の範囲・2026-12-05 起票）**。
  構成セットの保存と個別保存で、書く先が他の書く先・書かない子の参照先と重なったら書き込み前に中止し、既存の子のファイル名を領域に関わらず子ごとに予約し、確認後のずれを付け替えの無い保存・個別保存でも再確認する。
  確定 = 暫定 69 §2（§7 の 6 点は推奨案・Codex 敵対的レビューの 1・2・5 を採用・3・4 は [idea_84](../backlog/idea_84_individual_save_as_old_parent_path_protection.md)・[idea_85](../backlog/idea_85_json_write_unique_temp_file.md) へ分離）。
  主入力 = [暫定 69](../history/69_save_destination_check_covers_all_writes.md)（v0.5・ユーザー確定済）/ 起票元 = [idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md) / 判断 = `.claude_data/state/decisions.md` の phase 90 節。番号対応: phase 90 / 暫定 69 / decisions 90。
  進捗: task_01・01b（v0.5 の追補）・02・03・04・04b 完了（2026-12-05）→ 次は task_05（統合確認・実機目視）。
  **次採番 = phase 91 / 暫定 70 / decisions 91 / 提案書 33 / idea 88**（暫定 47 は idea_53 で保留中の番号）。
- 直近の一連の作業の領域（phase 89）= 構成フォルダの外の保存場所の選択を名前を付けて保存と記録の無い上書き保存だけにし、構成セット JSON の `child_save_location` の記録に従う（`config_service/child_save_location.py` の `read_child_save_location`・`split_payloads.py` の `build_keymap_set_payload` の書き出しと `_reserve_existing_children` の予約・`config_io/save_location_decision.py` の `decide_save_location`・`keymap_set_io.py` の `save_keymap_set_to(save_as=)` / `ask_save_location`・`keymap_set_child_save_collection.py` の付け替えの値・正本 `data_schema` §5.3・§5.4・§5.8.3・§5.8.10）。残件 = [idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md)（予約の範囲・ずれの再確認）・[idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md)・[idea_82](../backlog/idea_82_implicit_save_deferred_parent_refs.md)・[idea_83](../backlog/idea_83_case_insensitive_child_path_collision.md)・保留は [deferred_tasks](../backlog/deferred_tasks.md)・判断は [decisions_archive/89](../../.claude_data/state/decisions_archive/89_save_location_prompt_only_on_save_as.md)。
- 直近の一連の作業の領域（phase 88）= nearby の保存で既存の子も構成セットのフォルダへ写して付け替える（`config_service/save_path_resolution.py` の `is_relocated_source` / `relocated_save_path`・`split_payloads.py` の移す子の予約と採番・`save_plan_execution.py` の `_validate_relocation_sources`〔realpath・samefile〕・`application/save_plan.py` の `RelocationPlan`・`config_io/keymap_set_io.py` の計算し直しの繰り返し・`child_save_rows.py` の `allow_skip`・正本 `data_schema` §5.8.10）。残件 = [idea_80](../backlog/idea_80_save_destination_check_covers_all_writes.md)・[idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md)・§5.8.10 の既知の制約
- 直近の一連の作業の領域（phase 87）= macOS の付属の窓のメニュー（`presentation/window_menubar.py`〔`register` / `attach` / `after(0)` の付け直し〕・`views/menu_item_state.py`〔制限の間の項目・ガイド / FAQ の即時〕・`views/menu_bar.py` の `menu_exempt_items` / `_help_command`・`QuitFlowController.in_progress` / `on_state_changed`・`help_button.run_before_open`・正本 `features.md` §4.8「付属の窓のメニュー」「制限の間の項目」）。残件 = [idea_78](../backlog/idea_78_entry_undo_shortcut.md)（入力欄の取り消し）・保留 5 点は [deferred_tasks](../backlog/deferred_tasks.md)「付属の窓のメニュー」・判断は [decisions_archive/87](../../.claude_data/state/decisions_archive/87_mac_dialog_menubar.md)。
  それ以前の領域の残件は各 `decisions_archive/<phase>.md`（phase 86 = 残る挙動〔50ms の見張りより先の押下・パネルに入ってからボタンまでのキー〕 / phase 85 = [idea_75](../backlog/idea_75_mac_cmd_q_dock_quit_skips_confirm.md)・[idea_76](../backlog/idea_76_mac_grid_editor_panel_buttons_focus.md)・残る挙動〔L7・X1・復元の待ちの打ち切り〕 / phase 84 = [idea_72](../backlog/idea_72_layout_physical_type_field.md)・[idea_73](../backlog/idea_73_key_symbols_minor_cleanups.md)・残存リスク〔macOS の目視なし・既存の利用者のフォルダに見本が入らない〕/ phase 83 = 残存リスク〔Tk 9.1 の deiconify の回避・開いた順と違う順で閉じると grab が戻らない〕/ phase 82 = [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)・[idea_71](../backlog/idea_71_unreadable_config_overwritten_on_save.md) / phase 81 = [idea_68](../backlog/idea_68_shift_layer_replacement_source.md)・[idea_69](../backlog/idea_69_mac_premod_lost_on_mapped_send.md) / phase 80 = [idea_67](../backlog/idea_67_win_d_with_os_file_dialog.md) / phase 75 = 検討段階の idea〔idea_45・59・63〜66〕ほか）。
- 直前の完了フェーズ = [phase 89](89_save_location_prompt_only_on_save_as/phase.md)（2026-12-04・判断は [decisions_archive/89](../../.claude_data/state/decisions_archive/89_save_location_prompt_only_on_save_as.md)・refactor_check 不要）。
- その前の完了フェーズ = [phase 88](88_save_nearby_relocates_children/phase.md)（2026-12-02・判断は [decisions_archive/88](../../.claude_data/state/decisions_archive/88_save_nearby_relocates_children.md)・refactor_check 推奨 → 提案書 32 を task_05_refactor で実施済）。
- その前の完了フェーズ = [phase 87](87_mac_dialog_menubar/phase.md)（2026-11-30・判断は [decisions_archive/87](../../.claude_data/state/decisions_archive/87_mac_dialog_menubar.md)・refactor_check 不要）。
- **それ以前の完了フェーズ**は `.claude_data/state/decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md` が正（要約はここに積まない）。2026-11-26 より前にここへ溜めていた要約と過去の「直近の領域」は [past_areas.md](past_areas.md)（凍結）。
- 台帳の置き場: 暫定仕様の一覧と状態 = [history/README.md](../history/README.md) / リファクタ提案書の一覧と実施状況 = [modified_proposal/INDEX.md](../modified_proposal/INDEX.md) / 別タスク化候補 = [backlog/deferred_tasks.md](../backlog/deferred_tasks.md) / idea = [backlog/INDEX.md](../backlog/INDEX.md)。
- テンプレート導入前の経緯・過去仕様は `instructions/history/archive/` を参照（凍結済み）。

## 次採番

- **phase**: 次は **`91_<topic>`**・decisions も **91**（欠番が出た場合はここに明記し、再利用しない）。
- **暫定仕様**（`instructions/history/NN_<topic>.md`・フェーズと独立採番）: 次は **`70_<topic>`**（69 = idea_80・phase 90 の主入力）。**47 は idea_53 で保留中の番号**（再利用しない）。一覧と状態は [history/README.md](../history/README.md)。
- **リファクタ提案書**（`instructions/modified_proposal/NN_*.md`・独立採番）: 次は **`33_<topic>`**。**「計画09」は提案書を持たない**（`/spec_split` による正本の分割・規範は `.claude/skills/spec_split/SKILL.md`。提案書 09 とは別物）。提案書由来の計画はフェーズ番号を消費しない。一覧は [modified_proposal/INDEX.md](../modified_proposal/INDEX.md)。
- **idea**: 次は **`idea_88`**（`instructions/backlog/` のフォルダ実体が正・`/idea`）。

## 次フェーズ候補（参考）

（`instructions/backlog/INDEX.md` の idea から着手候補を 1〜3 件リンクする。
**完了した候補の履歴はここに残さない**〔完了 idea は `backlog/INDEX_done.md` が正〕）

- [idea_39](../backlog/idea_39_back_rewind_visible_trigger.md)（直前のトリガーの廃止ほか・phase 50 で一部取り込み済みの残り）

**保留中**（着手条件つき・トリガーが発生するまで着手しない）: [idea_04](../backlog/idea_04_font_settings_controller.md) /
[idea_06](../backlog/idea_06_individual_json_io_unification.md)。条件は `backlog/INDEX.md` の状態列が正。

## 別タスク化候補

[backlog/deferred_tasks.md](../backlog/deferred_tasks.md) に置く（`/refactor_check` の追記先もそちら・2026-11-26 に分離）。

## 作業開始時の指示

Claude は作業開始時に、このファイルで指定された参照先の `phase.md` を必ず読んでください。
次フェーズ未確定時はユーザーに方針確認すること。

## フェーズ完了時の指示

- 正本反映タスクの完了後、フェーズを完了扱いにする前に `/refactor_check`
  （`.claude/skills/refactor_check/SKILL.md`）を実行し、リファクタ要否の判定結果を完了報告に含めること。
- フェーズ完了時は本ファイルの「現在の参照先」を差し替える。**完了フェーズはリンクのみを残し、
  要約は書かない**（要約は `decisions.md`「アーカイブ索引」+ `decisions_archive/<phase>.md` が正）。
  代わりに「**直近の一連の作業が扱っている領域**」を数行で置き、**いま何の続きを見ているのか**と
  **その領域の残件**が分かるようにする（2026-09-08 のユーザー判断。過去フェーズの要約を並べない）。
- **完了フェーズのリンクは直近 3 件だけ**残し、4 件目は消す（索引が正のため移さない）。「直近の領域」は新しいフェーズの分に差し替え、前の領域の残件は「それ以前の領域の残件」の 1 行に idea 等のリンクだけ足す。
- **台帳は持ち主のファイルを更新する**（ここへ書き写さない・2026-11-26 ユーザー判断）: 暫定仕様の状態 = `instructions/history/README.md` / 提案書の状態 = `instructions/modified_proposal/INDEX.md` / 別タスク化候補 = `instructions/backlog/deferred_tasks.md` / idea = `instructions/backlog/INDEX.md`・`INDEX_done.md`。本ファイルは「次採番」節の番号だけ進める。

起票元 idea があるフェーズは、`instructions/backlog/INDEX.md` の該当行を完了 / クローズ状態に
更新して `instructions/backlog/INDEX_done.md` へ移動すること
（チェックリストは `.claude/rules/task_execution.md`「フェーズ完了時」）。

## 新フェーズ作成時の更新ルール

新しいフェーズ用フォルダを作成した場合は、`## 現在の参照先` を新フェーズの `phase.md` に更新してください。
フォルダ名は `instructions/phase/` 直下で**連番プレフィックス付き**（`NN_<topic>`）にしてください。
起票手順は `/phase_start`（`.claude/skills/phase_start/SKILL.md`）に従うこと。

## 注意

このファイルには、実装順序・タスク詳細・チェック内容・完了フェーズの経緯を書かないでください
（**「直近の一連の作業が扱っている領域」の数行だけは例外**。「フェーズ完了時の指示」節を参照）。
それらは各フェーズフォルダ内の `phase.md` および `decisions_archive/<phase>.md` に記載してください。
台帳（暫定仕様・提案書の一覧・別タスク化候補）も書かない（置き場は「現在の参照先」の「台帳の置き場」）。
