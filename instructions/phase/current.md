# Current Phase

このファイルは、現在どのフェーズ定義を読むべきかを示すためのルーティングファイルです。
**完了フェーズの要約はここに蓄積しない**（`.claude_data/state/decisions.md`「アーカイブ索引」+
`decisions_archive/<phase>.md` が正）。**例外は「直近の一連の作業が扱っている領域」の数行のみ**
（「フェーズ完了時の指示」節を参照）。

## 現在の参照先

- **アクティブなフェーズ = [phase 95](95_key_symbols_minor_cleanups/phase.md)（key_symbols_minor_cleanups・2026-12-10 起票）**: phase 84 の統合レビューの軽い気づき 4 点（L1 描き直しの二重 / L2 枠ごとの dict / L3 表を取る補助の置き場と例外の記録 / L4 警告の名前を `[id]` 付きのドロップダウンの表示に揃える）を整える。presentation のみ・スキーマ不変。**直接改訂モード**（正本 `features.md` §4.6 の警告の 1 文）。起票元 [idea_73](../backlog/idea_73_key_symbols_minor_cleanups.md)。番号対応: phase 95 / 暫定なし / decisions 95。**進捗: task_01・task_02 完了（2026-12-10・正本反映・[decisions_archive/95](../../.claude_data/state/decisions_archive/95_key_symbols_minor_cleanups.md)・refactor_check 不要）。残り = 実機目視（ユーザー）。OK ならフェーズ完了の記載へ切り替える。**
- 直近の一連の作業の領域（phase 94）= キーの記録中の記録欄のクリップボード（`presentation/capture_field_clipboard.py`・正本 `key_input.md` §7.4「記録中の記録欄のクリップボード」）。残件なし（対象外 = #3・#4・#7・#8 の入口・記録欄以外の入力欄）・判断は [decisions_archive/94](../../.claude_data/state/decisions_archive/94_capture_field_clipboard_guard.md)。
  **次採番 = phase 96 / 暫定 73 / decisions 96 / 提案書 35 / idea 89**（暫定 47 は idea_53 で保留中の番号）。
  それ以前の領域の残件は各 `decisions_archive/<phase>.md`（phase 93 = §5.8.3 の既知の制約・[deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」の phase 93 の行 / phase 92 = [deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」・§5.8.7 の既知の制約〔旧形式から移行した直後の持ち主のキーマップ〕・[idea_83](../backlog/idea_83_case_insensitive_child_path_collision.md) / phase 91 = [deferred_tasks](../backlog/deferred_tasks.md)「保存先のフォルダの種類の確認」 / phase 90 = [idea_85](../backlog/idea_85_json_write_unique_temp_file.md)・[deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」 / phase 89 = [idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md)・[idea_82](../backlog/idea_82_implicit_save_deferred_parent_refs.md)・[idea_83](../backlog/idea_83_case_insensitive_child_path_collision.md) / phase 88 = §5.8.10 の既知の制約 / phase 87 = [idea_78](../backlog/idea_78_entry_undo_shortcut.md)・保留 5 点は [deferred_tasks](../backlog/deferred_tasks.md)「付属の窓のメニュー」/ phase 86 = 残る挙動〔50ms の見張りより先の押下・パネルに入ってからボタンまでのキー〕 / phase 85 = [idea_75](../backlog/idea_75_mac_cmd_q_dock_quit_skips_confirm.md)・[idea_76](../backlog/idea_76_mac_grid_editor_panel_buttons_focus.md)・残る挙動〔L7・X1・復元の待ちの打ち切り〕 / phase 84 = [idea_72](../backlog/idea_72_layout_physical_type_field.md)・[idea_73](../backlog/idea_73_key_symbols_minor_cleanups.md)・残存リスク〔macOS の目視なし・既存の利用者のフォルダに見本が入らない〕/ phase 83 = 残存リスク〔Tk 9.1 の deiconify の回避・開いた順と違う順で閉じると grab が戻らない〕/ phase 82 = [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)・[idea_71](../backlog/idea_71_unreadable_config_overwritten_on_save.md) / phase 81 = [idea_68](../backlog/idea_68_shift_layer_replacement_source.md)・[idea_69](../backlog/idea_69_mac_premod_lost_on_mapped_send.md) / phase 80 = [idea_67](../backlog/idea_67_win_d_with_os_file_dialog.md) / phase 75 = 検討段階の idea〔idea_45・59・63〜66〕ほか）。
- 直前の完了フェーズ = [phase 94](94_capture_field_clipboard_guard/phase.md)（2026-12-09・判断は [decisions_archive/94](../../.claude_data/state/decisions_archive/94_capture_field_clipboard_guard.md)・refactor_check 不要）。
- その前の完了フェーズ = [phase 93](93_disk_reference_chain_protection/phase.md)（2026-12-09・判断は [decisions_archive/93](../../.claude_data/state/decisions_archive/93_disk_reference_chain_protection.md)・refactor_check は decisions_archive/93 を参照）。
- その前の完了フェーズ = [phase 92](92_cross_kind_child_path_reservation/phase.md)（2026-12-06・判断は [decisions_archive/92](../../.claude_data/state/decisions_archive/92_cross_kind_child_path_reservation.md)・refactor_check 不要）。
- **それ以前の完了フェーズ**は `.claude_data/state/decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md` が正（要約はここに積まない）。2026-11-26 より前にここへ溜めていた要約と過去の「直近の領域」は [past_areas.md](past_areas.md)（凍結）。
- 台帳の置き場: 暫定仕様の一覧と状態 = [history/README.md](../history/README.md) / リファクタ提案書の一覧と実施状況 = [modified_proposal/INDEX.md](../modified_proposal/INDEX.md) / 別タスク化候補 = [backlog/deferred_tasks.md](../backlog/deferred_tasks.md) / idea = [backlog/INDEX.md](../backlog/INDEX.md)。
- テンプレート導入前の経緯・過去仕様は `instructions/history/archive/` を参照（凍結済み）。

## 次採番

- **phase**: 次は **`96_<topic>`**・decisions も **96**（欠番が出た場合はここに明記し、再利用しない）。
- **暫定仕様**（`instructions/history/NN_<topic>.md`・フェーズと独立採番）: 次は **`73_<topic>`**（72 = 保存後も読まれるディスク上の参照を照合で守る・phase 93 で凍結）。**47 は idea_53 で保留中の番号**（再利用しない）。一覧と状態は [history/README.md](../history/README.md)。
- **リファクタ提案書**（`instructions/modified_proposal/NN_*.md`・独立採番）: 次は **`35_<topic>`**。**「計画09」は提案書を持たない**（`/spec_split` による正本の分割・規範は `.claude/skills/spec_split/SKILL.md`。提案書 09 とは別物）。提案書由来の計画はフェーズ番号を消費しない。一覧は [modified_proposal/INDEX.md](../modified_proposal/INDEX.md)。
- **idea**: 次は **`idea_89`**（`instructions/backlog/` のフォルダ実体が正・`/idea`）。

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
