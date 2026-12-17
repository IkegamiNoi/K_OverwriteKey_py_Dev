# Current Phase

このファイルは、現在どのフェーズ定義を読むべきかを示すためのルーティングファイルです。
**完了フェーズの要約はここに蓄積しない**（`.claude_data/state/decisions.md`「アーカイブ索引」+
`decisions_archive/<phase>.md` が正）。**例外は「直近の一連の作業が扱っている領域」の数行のみ**
（「フェーズ完了時の指示」節を参照）。

## 現在の参照先

- **アクティブなフェーズ = [phase 106](106_mac_input_source_switch/phase.md)**（macOS の記録中の入力ソースの切替で落ちないようにする・2026-12-14 起票）。主入力 = [暫定 76](../history/76_mac_input_source_switch.md)（v0.2・ユーザー確定済）・起票元 = [idea_92](../backlog/idea_92_mac_native_crashes_on_capture_and_grid_editor.md)・番号対応 phase 106 / 暫定 76 / decisions 106。確定事項は暫定 76 §2。進捗: task_01・task_02 完了（2026-12-14）・task_03 は実測・目視とも M4 の 1 を除き合格（Cmd+Q の扱いの判断と Dock での確認の待ち）。
- 直近の一連の作業の領域（phase 104〜105）= macOS の終了の入口と OS のファイル選択の入口（104）・記録した記号キーの名前（105）。残件 = Windows での全体テストと記号キーの記録の目視・再起動 / システム終了の実機・Mac の異常終了（idea_92）（[decisions_archive/104](../../.claude_data/state/decisions_archive/104_mac_quit_entry.md)・[105](../../.claude_data/state/decisions_archive/105_input_key_symbol_names.md)「残件」）。
  **次採番 = phase 107 / 暫定 77 / decisions 107 / 提案書 36 / idea 93**（暫定 47 は idea_53 で保留中の番号）。
  それ以前の領域の残件 = [residuals.md](residuals.md)（その領域に触るときだけ読む）。
- 直前の完了フェーズ = [phase 105](105_input_key_symbol_names/phase.md)（2026-12-13・判断は [decisions_archive/105](../../.claude_data/state/decisions_archive/105_input_key_symbol_names.md)・refactor_check = 提案書 35 を実施）。
- その前の完了フェーズ = [phase 104](104_mac_quit_entry/phase.md)（2026-12-13・判断は [decisions_archive/104](../../.claude_data/state/decisions_archive/104_mac_quit_entry.md)・refactor_check 不要）。
- その前の完了フェーズ = [phase 103](103_german_ui/phase.md)（2026-12-11・2026-12-12 に窓の大きさの修正 task_03 を追加・判断は [decisions_archive/103](../../.claude_data/state/decisions_archive/103_german_ui.md)・refactor_check 不要）。
- **それ以前の完了フェーズ**は `.claude_data/state/decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md` が正（要約はここに積まない）。2026-11-26 より前にここへ溜めていた要約と過去の「直近の領域」は [past_areas.md](past_areas.md)（凍結）。
- 台帳の置き場: 暫定仕様の一覧と状態 = [history/README.md](../history/README.md) / リファクタ提案書の一覧と実施状況 = [modified_proposal/INDEX.md](../modified_proposal/INDEX.md) / 別タスク化候補 = [backlog/deferred_tasks.md](../backlog/deferred_tasks.md) / idea = [backlog/INDEX.md](../backlog/INDEX.md)。
- テンプレート導入前の経緯・過去仕様は `instructions/history/archive/` を参照（凍結済み）。

## 次採番

- **phase**: 次は **`107_<topic>`**・decisions も **107**（欠番が出た場合はここに明記し、再利用しない）。
- **暫定仕様**（`instructions/history/NN_<topic>.md`・フェーズと独立採番）: 次は **`77_<topic>`**（76 = macOS の記録中の入力ソースの切替で落ちないようにする・idea_92）。**47 は idea_53 で保留中の番号**（再利用しない）。一覧と状態は [history/README.md](../history/README.md)。
- **リファクタ提案書**（`instructions/modified_proposal/NN_*.md`・独立採番）: 次は **`36_<topic>`**。**「計画09」は提案書を持たない**（`/spec_split` による正本の分割・規範は `.claude/skills/spec_split/SKILL.md`。提案書 09 とは別物）。提案書由来の計画はフェーズ番号を消費しない。一覧は [modified_proposal/INDEX.md](../modified_proposal/INDEX.md)。
- **idea**: 次は **`idea_93`**（`instructions/backlog/` のフォルダ実体が正・`/idea`）。

## 次フェーズ候補（参考）

（`instructions/backlog/INDEX.md` の idea から着手候補を 1〜3 件リンクする。
**完了した候補の履歴はここに残さない**〔完了 idea は `backlog/INDEX_done.md` が正〕）

- [idea_56](../backlog/idea_56_more_ui_languages.md)（ほかの言語の追加・ドイツ語の配列。手順書あり・Codex に任せられる）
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
- **完了フェーズのリンクは直近 3 件だけ**残し、4 件目は消す（索引が正のため移さない）。「直近の領域」は新しいフェーズの分に差し替え、前の領域の残件は [residuals.md](residuals.md) の先頭へ 1 行（idea 等のリンクだけ）で移す。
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
