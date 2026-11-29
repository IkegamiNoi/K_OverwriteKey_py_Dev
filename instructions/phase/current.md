# Current Phase

このファイルは、現在どのフェーズ定義を読むべきかを示すためのルーティングファイルです。
**完了フェーズの要約はここに蓄積しない**（`.claude_data/state/decisions.md`「アーカイブ索引」+
`decisions_archive/<phase>.md` が正）。**例外は「直近の一連の作業が扱っている領域」の数行のみ**
（「フェーズ完了時の指示」節を参照）。

## 現在の参照先

- **アクティブなフェーズ = [phase 87](87_mac_dialog_menubar/phase.md)**（macOS でダイアログが前にあるときも App のメニューを出す・2026-11-30 起票）。
  - 概要: macOS で付属の窓（モーダルのダイアログ・グリッド編集のパネル・ヘルプ・ライセンス・キーボードUI）にも App と同じメニューを付け、モーダル・終了の流れの間は「終了」「ガイド」「FAQ」以外を無効にする。presentation のみ・Windows 不変・スキーマ不変。
  - 確定（ユーザー 2026-11-30）: 案 A・Q1〜Q5・確定前の Codex 敵対的レビューの指摘 1〜5 を反映（暫定 66 v0.5）。実測（暫定 66 §4）で前提が崩れたら止めて相談。
  - リンク: 主入力 = [暫定 66](../history/66_mac_dialog_menubar.md) / 起票元 = [idea_77](../backlog/idea_77_mac_menubar_while_dialog_front.md)。番号対応: phase 87 / 暫定 66 / decisions 87。
  **次採番 = phase 88 / 暫定 67 / decisions 88 / 提案書 32 / idea 78**（暫定 47 は idea_53 で保留中の番号）。
- 直近の一連の作業の領域（phase 86）= macOS のグリッド編集の操作パネルの入力（`presentation/modal/` の `grab_modal(..., global_grab=)`・`_regrab`・`state._global_grab_windows` / `screen_grid/grid_editor_pointer_focus.py` / `dialogs/grid_editor_window.py` の `<Map>` での重なり順・`WindowBackend.hands_grab_to_active_child_window` の流用・正本 `features.md` §4.6「編集の窓」の「macOS の操作パネルの入力」）。残件 = 残る挙動（50ms の見張りより先の押下・パネルに入ってからボタンまでのキー）は [decisions_archive/86](../../.claude_data/state/decisions_archive/86_mac_grid_editor_panel_buttons.md)。
- 直近の一連の作業の領域（phase 85）= モーダルの間の閉じる操作と App の終了（`presentation/modal/` パッケージ〔`modal.py` の閉じる操作の保護・`grab_modal` / `minimize_custody.py` / `state.py`〕・`controllers/quit_flow_controller.py`・`views/menu_command_queue.py` の `defer_quit` / `hold` / `resume` / `discard_quit`・`HookController.hold_for_quit` / `release_for_quit`・`ask_choice` の `abort` / `DEPENDENCY_ABORTED`・正本 `features.md` §4.6「モーダルダイアログの作法」・§4.8・`key_input.md` §7.2）。残件 = [idea_74](../backlog/idea_74_save_nearby_keeps_child_paths.md)〜[idea_77](../backlog/idea_77_mac_menubar_while_dialog_front.md)・残る挙動（L7・X1・復元の待ちの打ち切り）は decisions_archive/85。
- 直近の一連の作業の領域（phase 84）= キー名の記号の表示とレイアウトの JSON（`domain/key_symbols.display_key_name` の上書きの表・`keyboard_layouts._read_key_symbols` / `KeyboardLayout.key_symbols`・`TriggerPanelController._current_key_symbols`・`LayoutController._refresh_lists_after_layout_change`・`App.set_flash_underlay` / `App._show_flash_area`〔一時メッセージ欄の下敷き〕・見本 `config/user/keylayout/jis.json`・正本 `features.md` §4.5・§4.6）。残件 = [idea_72](../backlog/idea_72_layout_physical_type_field.md)（配列の種類の項目・macOS の JIS 判別）・[idea_73](../backlog/idea_73_key_symbols_minor_cleanups.md)（軽い気づき 4 点・優先度 低）・残存リスク（macOS の目視なし・既存の利用者のフォルダに見本が入らない）は decisions_archive/84。
  それ以前の領域の残件は各 `decisions_archive/<phase>.md`（phase 83 = 残存リスク〔Tk 9.1 の deiconify の回避・開いた順と違う順で閉じると grab が戻らない〕/ phase 82 = [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)・[idea_71](../backlog/idea_71_unreadable_config_overwritten_on_save.md) / phase 81 = [idea_68](../backlog/idea_68_shift_layer_replacement_source.md)・[idea_69](../backlog/idea_69_mac_premod_lost_on_mapped_send.md) / phase 80 = [idea_67](../backlog/idea_67_win_d_with_os_file_dialog.md) / phase 75 = 検討段階の idea〔idea_45・59・63〜66〕ほか）。
- 直前の完了フェーズ = [phase 86](86_mac_grid_editor_panel_buttons/phase.md)（2026-11-29・判断は [decisions_archive/86](../../.claude_data/state/decisions_archive/86_mac_grid_editor_panel_buttons.md)・refactor_check 不要）。
- その前の完了フェーズ = [phase 85](85_close_only_innermost_modal/phase.md)（2026-11-29・判断は [decisions_archive/85](../../.claude_data/state/decisions_archive/85_close_only_innermost_modal.md)・refactor_check 推奨 → 提案書 31 を task_05_refactor で実施済）。
- その前の完了フェーズ = [phase 84](84_layout_key_symbols/phase.md)（2026-11-26・判断は [decisions_archive/84](../../.claude_data/state/decisions_archive/84_layout_key_symbols.md)・refactor_check 推奨 → 提案書 30 を task_05_refactor で実施済）。
- **それ以前の完了フェーズ**は `.claude_data/state/decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md` が正（要約はここに積まない）。2026-11-26 より前にここへ溜めていた要約と過去の「直近の領域」は [past_areas.md](past_areas.md)（凍結）。
- 台帳の置き場: 暫定仕様の一覧と状態 = [history/README.md](../history/README.md) / リファクタ提案書の一覧と実施状況 = [modified_proposal/INDEX.md](../modified_proposal/INDEX.md) / 別タスク化候補 = [backlog/deferred_tasks.md](../backlog/deferred_tasks.md) / idea = [backlog/INDEX.md](../backlog/INDEX.md)。
- テンプレート導入前の経緯・過去仕様は `instructions/history/archive/` を参照（凍結済み）。

## 次採番

- **phase**: 次は **`88_<topic>`**・decisions も **88**（欠番が出た場合はここに明記し、再利用しない）。
- **暫定仕様**（`instructions/history/NN_<topic>.md`・フェーズと独立採番）: 次は **`67_<topic>`**。**47 は idea_53 で保留中の番号**（再利用しない）。一覧と状態は [history/README.md](../history/README.md)。
- **リファクタ提案書**（`instructions/modified_proposal/NN_*.md`・独立採番）: 次は **`32_<topic>`**。**「計画09」は提案書を持たない**（`/spec_split` による正本の分割・規範は `.claude/skills/spec_split/SKILL.md`。提案書 09 とは別物）。提案書由来の計画はフェーズ番号を消費しない。一覧は [modified_proposal/INDEX.md](../modified_proposal/INDEX.md)。
- **idea**: 次は **`idea_78`**（`instructions/backlog/` のフォルダ実体が正・`/idea`）。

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
