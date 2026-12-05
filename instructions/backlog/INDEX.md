# instructions/backlog/

実装予定（または検討中）の改善ネタを蓄積する場所。

このフォルダのファイルは **正式なフェーズ／タスクではない**。
着手時は `instructions/phase/<phase>/tasks/` へ正式タスクとして起票し直すこと。
起票手順は `/idea`（`.claude/skills/idea/SKILL.md`）。

---

## 運用ルール

- 1 ネタ 1 ファイル
- ファイル名: `idea_<連番>_<topic_snake_case>.md`
- 各ファイルは「概要 / 起票経緯 / 現状 / 提案 / 想定スコープ」を含む
- 着手時は状態列を「**着手**（→ 暫定仕様 / phase へのリンク）」へ更新し、行は本 INDEX に残す
- 完了・クローズ（対応不要 / 除外）が確定したものは、判定理由と対応フェーズへのリンクを
  状態列に残した上で、行を [INDEX_done.md](INDEX_done.md) へ移動する
  （フェーズ完了時の更新は `.claude/rules/task_execution.md`「フェーズ完了時」に従う）
- 「保留」は判定理由を状態列に残して本 INDEX に残す
- 仕様変更を伴うネタは `.claude/rules/spec_change_workflow.md` に従う
- 採番はフォルダ実体（`idea_*.md` の最大番号 + 1）が正。本表を基準にしない

---

## ネタ一覧

| ID | ファイル | 概要 | 状態 |
|---|---|---|---|
| idea_04 | [idea_04_font_settings_controller.md](idea_04_font_settings_controller.md) | フォント設定（状態/正規化/適用/UI反映/永続化）が App に散在する点を `FontSettingsController` へ集約。phase 03 で案 B として比較検討し、初期化順序が未解決のため見送られたもの。 | **保留（着手条件付き）**: 対象が実質 int 1 個で controller 新設が過剰なため。フォント設定項目の追加・設定ダイアログ化等の**着手トリガー**（ファイル内に 5 件明記）が発生するまで着手しない。着手時は初期化順序設計の暫定仕様が先に必要（1 フェーズ規模）。phase 03 §6 案 B から分離 |
| idea_06 | [idea_06_individual_json_io_unification.md](idea_06_individual_json_io_unification.md) | 個別 JSON（keymap / trigger_set / sequence）の save/save_as/to_path/load 4点セットが同じ骨格で3回反復している点を共通テンプレートへ集約。 | **保留（前提条件付き）**: 骨格は同型だが細部が9点食い違い、うち2点は既存の不整合。①phase 04 完了（**充足・2026-07-26**）②[idea_05](idea_05_trigger_set_source_path_inconsistency.md) の解消（**充足・2026-08-02 / Phase β**）③共通化の実需（4種目の追加等）の**3条件すべて**を満たすまで着手しない。**残るは③のみ**（Phase β で個別保存 3 経路のパス解決・上位 dirty 化を揃えたため、共通化の対象は着手当時より整理されている）。暫定仕様 03 §5 案2 から分離 |
| idea_09 | [idea_09_legacy_settings_save_path_fallback.md](idea_09_legacy_settings_save_path_fallback.md) | 別名保存でレガシー `settings/` 配下を選ぶと選択パスが捨てられ無言で `default.json` へ保存される残存経路（`config_paths.normalize_keymap_set_save_path:72-73`）。Phase α の「`default.json` フォールバック廃止」の取りこぼし。 | 未着手（検討段階・優先度低・phase 05 task_05 の deep-reviewer 指摘2 から分離。**正本 `data_schema.md` §5.4 に「実装未追従」として明記済 → 実装修正が既定**。判断が要るのは案 A〜C の選択のみ）|
| idea_11 | [idea_11_save_as_preset_copy_rollback.md](idea_11_save_as_preset_copy_rollback.md) | 別名保存で個別プリセットの複製に成功した後、keymap_set 本体の保存が失敗しても巻き戻らない。孤児の複製とメモリ上だけ新パスを指す `hotkey_presets_path` が残り dirty も立たない。補償削除・参照復元、または最低限 dirty を立てる。 | 未着手（検討段階・**優先度低**・phase 09 task_08 の敵対的レビュー High 3 から分離。**現状は正本 `data_schema.md` §5.10.4 に既知の制約として明記済**。例外系が前提でデータは失われないため後送りとユーザー判断）|
| idea_29 | [idea_29_action_dialog_listener_after_destroy.md](idea_29_action_dialog_listener_after_destroy.md) | `ActionDialog` の座標取得リスナー（`pynput` のデーモンスレッド）が、ダイアログ破棄後に `after(0, ...)` を呼ぶと `TclError` になり得る（`action_dialog.py:247-251`）。 | 未着手（検討段階・**優先度低**・phase 22 task_02 の `reviewer` 参考指摘から分離〔task_02 以前からの既存挙動〕。2026-09-22 に current.md「別タスク化候補」から昇格。**未再現・理屈上の経路**）|
| idea_30 | [idea_30_keymap_set_slug_collision.md](idea_30_keymap_set_slug_collision.md) | `slugify_file_stem` で別々の keymap_set 名が同一 stem へ丸まり、子ファイルの既定保存先が重なり得る。同一保存計画内の連番回避は効くが、別の keymap_set 由来の衝突は互いを知らない。 | 未着手（検討段階・**優先度低**・Phase β の `/refactor_check` 候補送りから分離〔受入条件 8 の範囲外〕。2026-09-22 に current.md「別タスク化候補」から昇格。**着手時はまず共有判定・確認ダイアログでどこまで防げているかの実測が先**〔防げていればクローズ〕）|
| idea_31 | [idea_31_input_gateway_dead_register_key_hook.md](idea_31_input_gateway_dead_register_key_hook.md) | `InputGateway.register_key_hook`（`input_gateway.py:58-75`）に呼び出し元が無い。フック登録の実経路は `register_global_hook` のみで、押下だけ上位へ渡す包み（18 行）が残っている。 | 未着手（検討段階・**優先度低**・phase 21 完了判定前の `deep-reviewer` 指摘 8 から分離〔当時は「phase 21 の差分外」として据え置き・ユーザー判断 2026-09-19〕。2026-09-22 に current.md「別タスク化候補」から昇格。**挙動不変**・削除前に `_wrapped` の挙動が他所で再実装されていないかの確認が要る）|
| idea_36 | [idea_36_common_trigger_layer.md](idea_36_common_trigger_layer.md) | トリガー一覧のキーマップ従属化（phase 34 予定）の後、全キーマップで有効な共通トリガー層を追加する（共通 + キーマップ別の 2 層）。 | 未着手（検討段階・2026-09-24 設計議論から分離・現時点では不要とユーザー判断）|
| idea_37 | [idea_37_counter_conditional_branch.md](idea_37_counter_conditional_branch.md) | 出力シーケンスの system 種別にカウンター値による条件分岐（N 以上でループを抜ける / 停止 等）を加える。file_line の終端で止める用途。 | 未着手（検討段階・2026-09-26 暫定 26 の設計対話から分離・第 2 弾の完了後に要否判断）|
| idea_39 | [idea_39_back_rewind_visible_trigger.md](idea_39_back_rewind_visible_trigger.md) | 対象を指定しない戻す・先頭への対象を「直前のトリガー」から「押した時点で一覧に表示されているトリガー」へ変える。 | 一部取り込み（phase 50 暫定 34 v0.6 §3a）・残り = 直前のトリガーの廃止ほか（2026-10-09 追記）|
| idea_44 | [idea_44_screen_grid_colors.md](idea_44_screen_grid_colors.md) | 画面の枠（phase 56）の線・文字・選択の強調・左上の文字の下地の色の組み合わせを、明るい / 暗い画面の上で見分けやすく見直す。 | 未着手（検討段階・2026-10-13 phase 56 task_06b の実機目視）|
| idea_45 | [idea_45_tk_key_capture_symbol_names.md](idea_45_tk_key_capture_symbol_names.md) | 既存のキー取得で記号キーが `period` 等の Tk の名前になり、フックの名前（`.` 等）と一致しない可能性を調べて直す（phase 56 では編集の窓だけ対応）。 **2026-11-22 追記**: キー名の入力用（物理キー）/ 出力用（出す文字）の整理を含める（Mac で記号キーの名前が送れなかった件から）。 | 未着手（検討段階・2026-10-13 phase 56 task_06 の実機目視から分離）|
| idea_48 | [idea_48_hook_resume_during_key_capture.md](idea_48_hook_resume_during_key_capture.md) | キーの取得中（停止 / トグルキーの取得・キーボードUI の編集）にフック開始ボタンでフックを再開できてしまい、取得の打鍵がフックに流れ得るのを防ぐ。 | 未着手（検討段階・2026-10-16 暫定 44 の Codex 敵対的レビューから分離）|
| idea_53 | [idea_53_send_without_dropping_physical_input.md](idea_53_send_without_dropping_physical_input.md) | アプリの送信の最中に届いた物理の入力が、フックに届かず OS へ素通りする（keyboard の `is_replaying`・送信ガードの素通し）のを直し、自分の送信だけを見分けて除く。直れば押下だけのキーのリピートを戻せる。 | **保留・優先度 低**（2026-10-21 ユーザー判断: keyboard の内部 3 か所の差し替えと版の固定に頼り維持の負担が大きい・実害は送信の最中に押したときだけでまれ〔無変換・変換は phase 63 で抑え済み〕。設計案は暫定仕様 [47](../history/47_send_without_dropping_physical_input.md) v0.2〔保留・未確定〕。長い送信の途中で停止キーが効かない等で困ったら再開）。経緯（検討段階・2026-10-20 phase 63 task_03 の実機目視の NG の計測から分離）|
| idea_54 | [idea_54_ime_switch_on_make_only_keys.md](idea_54_ime_switch_on_make_only_keys.md) | 押下だけのキー（無変換・変換）を直接置換で使っている最中に IME が切り替わった件（計測では 241 / 242 は全て抑止・原因未特定）を、再発時に切り分けて直す。 | 未着手（検討段階・2026-10-20 phase 63 task_03d・03e の実機目視から分離・task_03f の後は再発せず）|
| idea_56 | [idea_56_more_ui_languages.md](idea_56_more_ui_languages.md) | 画面の言語を日本語・英語以外にも増やす（3 言語目以降）。phase 72 の仕組みで言語ファイルとヘルプ本文を足し、見え方を確かめる。 | 未着手（検討段階・2026-11-01 phase 72 の範囲決めで分離〔暫定 55 §10〕）|
| idea_57 | [idea_57_modifier_as_replacement_target.md](idea_57_modifier_as_replacement_target.md) | キーボードUI・キーマップ編集で置換先に修飾キー（Control / Shift / Option / Command）を記録できるようにする。今は記録で読み飛ばす（Windows も同じ・当初から）。 | 未着手（検討段階・2026-11-14 phase 75 task_09a の Mac 目視から分離）|
| idea_64 | [idea_64_mac_save_panel_expanded.md](idea_64_mac_save_panel_expanded.md) | Mac の保存パネルを最初から広げた形（一覧で保存場所が見える形）で出す。今はたたんだ形（Where のポップアップ）で出る。 | 未着手（検討段階・2026-11-22 phase 75 task_11g の Mac 目視の際の要望）|
| idea_66 | [idea_66_mac_input_failure_paths.md](idea_66_mac_input_failure_paths.md) | macOS の入力の失敗経路の弱点 5 件（修飾キーの離しの送信失敗で記録が残る・tap の再有効化で上位の押下状態が残る・キュー版の排出がモーダルで止まる間の期限切れ・2 つ目のマウスボタンで保持の変換が止まる・配布ビルドの版の照合）。 | 未着手（検討段階・2026-11-22 phase 75 完了判定の Codex 敵対的レビュー）|
| idea_67 | [idea_67_win_d_with_os_file_dialog.md](idea_67_win_d_with_os_file_dialog.md) | Windows で OS 標準のファイルの選択（プリセット管理の保存・上書き確認の前）が前面のとき Win+D で最小化されない。正本の保証の範囲外で修正の必要は低く、確認として残す。 | 未着手（検討段階・低優先・2026-11-25 phase 80 task_02 の Windows 目視）|
| idea_68 | [idea_68_shift_layer_replacement_source.md](idea_68_shift_layer_replacement_source.md) | キー置換の置換元に `Shift+キー` を指定し、同じキーマップに Shift を押している間の面を持たせる（例: `Shift+2` だけ `@`）。Shift 以外の修飾キーの面も検討。 | 未着手（検討段階・2026-11-25 idea_62 の意図確認からの分離）|
| idea_69 | [idea_69_mac_premod_lost_on_mapped_send.md](idea_69_mac_premod_lost_on_mapped_send.md) | macOS でフックの開始より前から押している Command 等が、キー置換の送信イベントに付かないことがある（静的推論・未実測）。 | 未着手（検討段階・2026-11-25 phase 81 の Codex 敵対的レビュー）|
| idea_70 | [idea_70_config_overwrite_on_multiple_instances.md](idea_70_config_overwrite_on_multiple_instances.md) | 同じ設定フォルダでアプリを 2 つ起動すると、片方の config.json の保存がもう片方の起動時点の内容で全体を書き直し、保存済みの値が消える（全設定に共通）。 | 未着手（検討段階・2026-11-26 phase 82 の Codex 敵対的レビュー）|
| idea_71 | [idea_71_unreadable_config_overwritten_on_save.md](idea_71_unreadable_config_overwritten_on_save.md) | 起動時に config.json が読めなかったとき、空の設定で起動し、次の設定の保存で元のファイルを置き換えて値がまとめて失われる（全設定に共通）。 | 未着手（検討段階・2026-11-26 phase 82 の完了判定前の Codex 敵対的レビュー）|
| idea_72 | [idea_72_layout_physical_type_field.md](idea_72_layout_physical_type_field.md) | キーレイアウトの JSON に「どの配列として作ったか」（jis / ansi / iso 等）を書く任意の項目を設け、macOS の JIS の判別（今は `yen`・`ro` のキーの有無で推測）をその項目で行う。 | 未着手（検討段階・2026-11-25 idea_63 の相談からの分離）|
| idea_73 | [idea_73_key_symbols_minor_cleanups.md](idea_73_key_symbols_minor_cleanups.md) | phase 84 の統合レビューの軽い気づき 4 点（キーボードUI・一覧の二重の描き直し / 枠ごとの dict の生成 / 表を取る補助の書き方と例外の記録 / 警告の名前の `[id]`）をまとめて整える。 | 未着手（検討段階・**優先度 低**・2026-11-26 phase 84 task_04 の統合レビュー）|
| idea_75 | [idea_75_mac_cmd_q_dock_quit_skips_confirm.md](idea_75_mac_cmd_q_dock_quit_skips_confirm.md) | macOS の Cmd+Q と Dock の「終了」が終了の要求も `on_close` も通らず、未保存があっても確認を出さずに終わる。✕・メニューの「終了」と同じ終了の流れに乗せる。 | 未着手（検討段階・2026-11-29 phase 85 の暫定 65 §7 のスコープ外と task_04 の Mac 目視）|
| idea_78 | [idea_78_entry_undo_shortcut.md](idea_78_entry_undo_shortcut.md) | 入力欄に取り消し（Cmd+Z / Ctrl+Z）の仕組みが無く、押しても何も起きない。使えるようにするか、無いことを仕様にするか決める。 | 未着手（検討段階・2026-11-30 phase 87 task_04 の Mac 目視）|
| idea_80 | [idea_80_save_destination_check_covers_all_writes.md](idea_80_save_destination_check_covers_all_writes.md) | 保存の書き込み前検証が書き込む子どうししか照合せず、「保存しない」子のファイルや構成セット本体へ子の別名保存先が重なっても止まらない。実際に書く先すべてと維持する参照先をまとめて照合する。 | **着手**（→ 暫定仕様 [69](../history/69_save_destination_check_covers_all_writes.md) / phase [90_save_destination_check_covers_all_writes](../phase/90_save_destination_check_covers_all_writes/phase.md)・2026-12-05）|
| idea_81 | [idea_81_startup_write_failure_runtime_paths.md](idea_81_startup_write_failure_runtime_paths.md) | 構成セットの保存で startup の書き込みだけが失敗すると、画面の子の保存先がディスクとずれ、個別保存が共有の元ファイルを書き換えうる。構成セット本体の書き込みを確定点にして合わせる。 | 未着手（検討段階・2026-12-02 phase 88 の Codex 敵対的レビューの指摘 5）|
| idea_82 | [idea_82_implicit_save_deferred_parent_refs.md](idea_82_implicit_save_deferred_parent_refs.md) | 読み込み等の前の暗黙の保存で親を「保存しない」にすると、書いた子を指す親の参照の更新が画面から失われる。保存確認の流れで止めるか確認するかを決める。 | 未着手（検討段階・2026-12-03 暫定 68 の Codex 敵対的レビュー 5 から分離）|
| idea_83 | [idea_83_case_insensitive_child_path_collision.md](idea_83_case_insensitive_child_path_collision.md) | 大文字小文字を区別しないファイルシステムで、大文字小文字だけが違う 2 つの子が同じ実ファイルへ書かれうる（保存先の比較が `normcase` 頼み）。予約・採番・書き込み前検証で実ファイルの同一性を見る。 | 未着手（検討段階・2026-12-04 phase 89 の Codex 敵対的レビュー high）|
| idea_84 | [idea_84_individual_save_as_old_parent_path_protection.md](idea_84_individual_save_as_old_parent_path_protection.md) | 子を個別に別名保存した後、親を保存するまでディスク上の親が指す旧パスが照合に入らず、別の子が旧パスを上書きできる。親の保存が成功するまで旧パスを照合と予約に含める。 | 未着手（検討段階・2026-12-05 暫定 69 の Codex 敵対的レビューの指摘 3）|
| idea_85 | [idea_85_json_write_unique_temp_file.md](idea_85_json_write_unique_temp_file.md) | JSON の書き込みが固定名の一時ファイル `<path>.tmp` を切り詰めるため、それを参照する子の中身が消える。一時ファイルを一意名で排他的に作る。 | 未着手（検討段階・2026-12-05 暫定 69 の Codex 敵対的レビューの指摘 4）|
| idea_86 | [idea_86_cross_kind_child_path_reservation.md](idea_86_cross_kind_child_path_reservation.md) | 子の保存先の予約が種類ごとのため、新しい子が別の種類の既存の子と同じパスを採番で取りうる（照合で中止になり、データは壊れない）。予約を種類をまたいで持つ。 | 未着手（検討段階・2026-12-05 phase 90 task_05 の codex-reviewer P2）|
| idea_87 | [idea_87_individual_sequence_save_destination_check.md](idea_87_individual_sequence_save_destination_check.md) | 個別の「出力シーケンスを保存」が照合をせずに書くため、保存先に構成セット本体・startup・他の子のファイルを選ぶと上書きできてしまう。キーマップ・トリガーセットの個別保存と同じ照合を通す。 | **着手**（→ 暫定仕様 [69](../history/69_save_destination_check_covers_all_writes.md) v0.8 / phase [90_save_destination_check_covers_all_writes](../phase/90_save_destination_check_covers_all_writes/phase.md) task_05c）|
