# Current Phase

このファイルは、現在どのフェーズ定義を読むべきかを示すためのルーティングファイルです。
**完了フェーズの要約はここに蓄積しない**（`.claude_data/state/decisions.md`「アーカイブ索引」+
`decisions_archive/<phase>.md` が正）。**例外は「直近の一連の作業が扱っている領域」の数行のみ**
（「フェーズ完了時の指示」節を参照）。

## 現在の参照先

- **アクティブなフェーズ = [phase 110](110_split_license_window/phase.md)**（ライセンスの窓を「このアプリ」と「サードパーティ」に分ける・2026-12-18 起票）。主入力 = 暫定 [79](../history/79_split_license_window.md)（v0.4・ユーザー確定済）・起票元 [idea_96](../backlog/idea_96_split_license_window.md)。確定 = ヘルプの「ライセンス」をサブメニュー「このアプリ」「サードパーティ」に・窓は 2 つ・サードパーティは一覧（名前・版）と全文の 2 ペイン・英独の親は複数形。番号対応: phase 110 / 暫定 79 / decisions 110。進捗 = task_01・task_02 完了・次は task_03。
- 直近の一連の作業の領域（phase 109）= アクションの編集ダイアログの種類「カウンター」（画面の上だけ・増やす / リセット / 値を入力 / ファイルの行）・制御の操作・ヘルプの「カウンターのアクション」。残件 = Mac の実機目視（3 言語）・Windows での目視と全体テスト（[decisions_archive/109](../../.claude_data/state/decisions_archive/109_counter_action_group.md)「残件」）。
  **次採番 = phase 111 / 暫定 80 / decisions 111 / 提案書 38 / idea 97**（暫定 47 は idea_53 で保留中の番号）。
  それ以前の領域の残件 = [residuals.md](residuals.md)（その領域に触るときだけ読む。phase 104〜108 の Windows の残件もここ）。
- 直前の完了フェーズ = [phase 109](109_counter_action_group/phase.md)（2026-12-18・暫定 [78](../history/78_counter_action_group.md)・判断は [decisions_archive/109](../../.claude_data/state/decisions_archive/109_counter_action_group.md)・refactor_check = 提案書 37 を実施）。
- その前の完了フェーズ = [phase 108](108_grid_editor_add_and_mac_select/phase.md)（2026-12-18・判断は [decisions_archive/108](../../.claude_data/state/decisions_archive/108_grid_editor_add_and_mac_select.md)・refactor_check = 提案書 36 を実施）。
- その前の完了フェーズ = [phase 107](107_mac_command_key_in_capture/phase.md)（2026-12-18・判断は [decisions_archive/107](../../.claude_data/state/decisions_archive/107_mac_command_key_in_capture.md)・refactor_check 不要）。
- **それ以前の完了フェーズ**は `.claude_data/state/decisions.md`「アーカイブ索引」→ `decisions_archive/<phase>.md` が正（要約はここに積まない）。2026-11-26 より前にここへ溜めていた要約と過去の「直近の領域」は [past_areas.md](past_areas.md)（凍結）。
- 台帳の置き場: 暫定仕様の一覧と状態 = [history/README.md](../history/README.md) / リファクタ提案書の一覧と実施状況 = [modified_proposal/INDEX.md](../modified_proposal/INDEX.md) / 別タスク化候補 = [backlog/deferred_tasks.md](../backlog/deferred_tasks.md) / idea = [backlog/INDEX.md](../backlog/INDEX.md)。
- テンプレート導入前の経緯・過去仕様は `instructions/history/archive/` を参照（凍結済み）。

## 次採番

- **phase**: 次は **`111_<topic>`**・decisions も **111**（欠番が出た場合はここに明記し、再利用しない）。
- **暫定仕様**（`instructions/history/NN_<topic>.md`・フェーズと独立採番）: 次は **`80_<topic>`**（79 = ライセンスの窓を「このアプリ」と「サードパーティ」に分ける・idea_96）。**47 は idea_53 で保留中の番号**（再利用しない）。一覧と状態は [history/README.md](../history/README.md)。
- **リファクタ提案書**（`instructions/modified_proposal/NN_*.md`・独立採番）: 次は **`38_<topic>`**。**「計画09」は提案書を持たない**（`/spec_split` による正本の分割・規範は `.claude/skills/spec_split/SKILL.md`。提案書 09 とは別物）。提案書由来の計画はフェーズ番号を消費しない。一覧は [modified_proposal/INDEX.md](../modified_proposal/INDEX.md)。
- **idea**: 次は **`idea_97`**（`instructions/backlog/` のフォルダ実体が正・`/idea`）。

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
