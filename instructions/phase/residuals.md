# 過去フェーズの残件

> その領域に触るとき・次フェーズの候補を探すときだけ読む。詳細は各 `decisions_archive/<phase>.md`。
> 新しいものを上に足し、解消したら行を消す。

- phase 115〜116 = 実機目視（Windows / macOS: トリガー一覧を別名保存 → 保存確認で「はい」→ 一覧でキーマップを「保存しない」で確認が出る・新しい文言・既定 / Enter / × / Esc が「やめる」）・Windows での全体テスト・`test_minimize_grab_custody` の 2 件を画面のロックを解いて再確認・保留したレビューの指摘（[decisions_archive/115](../../.claude_data/state/decisions_archive/115_implicit_save_deferred_parent_confirm.md)・[116](../../.claude_data/state/decisions_archive/116_unrecorded_child_ref_on_skip.md)「残件」）
- phase 114 = Windows での全体テスト（[decisions_archive/114](../../.claude_data/state/decisions_archive/114_partial_dialog_on_suspend_failure.md)「残件」）
- phase 113 = Windows での全体テスト（[decisions_archive/113](../../.claude_data/state/decisions_archive/113_suspend_rollback_on_stop_failure.md)「残件」・途中の窓の件は phase 114 で解消）
- phase 112 = Windows での全体テスト・実機目視（Windows / Mac: 停止 / トグルキーの取得中・キーボードUI の編集中に開始ボタンが灰色で押せず終われば戻る / ヘルプの絞り込み欄からの 1 回目のクリック・[decisions_archive/112](../../.claude_data/state/decisions_archive/112_hook_start_during_capture.md)「残件」）
- phase 111 = Windows での全体テスト（tests_ui の `test_action_dialog_labels` を含む）・Mac の `test_compact_keymap_height` 2 件の既存の失敗（原因未調査・[decisions_archive/111](../../.claude_data/state/decisions_archive/111_unknown_action_round_trip.md)「残件」）
- phase 110 = Windows での目視と全体テスト（Mac の実機目視は OK・[decisions_archive/110](../../.claude_data/state/decisions_archive/110_split_license_window.md)「残件」）
- phase 109 = Mac の実機目視（3 言語でダイアログの種類「カウンター」とヘルプ）・Windows の目視と全体テスト（[decisions_archive/109](../../.claude_data/state/decisions_archive/109_counter_action_group.md)「残件」）・[idea_95](../backlog/idea_95_unknown_action_type_round_trip.md)
- phase 104〜108 = Windows での全体テストと記号キーの記録の目視・再起動 / システム終了の実機・操作パネルの見た目と追加の画面のボタンの位置（`decisions_archive/104`〜`108`「残件」）
- phase 103 = 訳の質（読める人の確認）・QWERTZ 配列（[idea_56](../backlog/idea_56_more_ui_languages.md)）
- phase 102 = 言語の追加（idea_56）
- phase 101 = 残件なし
- phase 100 = 残件なし（残した `keep_legacy_copy` は phase 101 で削除済み）
- phase 99 = 残件なし
- phase 98 = 受容した挙動〔登録の無い配列 id のとき runtime の `keyboard_layout` だけ古い id に戻る・整理の走査は古い構成セットの外部配列も数える〕・macOS の目視なし
- phase 97 = 保留 P2〔target の走査の重さ〕・L4〔共有リストの二重収集〕・macOS の目視なし
- phase 96 = 保留した 4 点〔開閉コントローラが欄の名前を知る・ドラッグ中の押した位置・`activate_keymap_by_id` の早期 return・`#E8E8E8` のリテラル〕・macOS の目視なし
- phase 95 = 受容した挙動〔同じ id の外部レイアウトを追加したときの警告の名前ほか〕
- phase 94 = 残件なし
- phase 93 = §5.8.3 の既知の制約・[deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」の phase 93 の行
- phase 92 = [deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」・§5.8.7 の既知の制約〔旧形式から移行した直後の持ち主のキーマップ〕・[idea_83](../backlog/idea_83_case_insensitive_child_path_collision.md)
- phase 91 = [deferred_tasks](../backlog/deferred_tasks.md)「保存先のフォルダの種類の確認」
- phase 90 = [idea_85](../backlog/idea_85_json_write_unique_temp_file.md)・[deferred_tasks](../backlog/deferred_tasks.md)「保存先の照合・予約」
- phase 89 = [idea_81](../backlog/idea_81_startup_write_failure_runtime_paths.md)・[idea_82](../backlog/idea_82_implicit_save_deferred_parent_refs.md)・[idea_83](../backlog/idea_83_case_insensitive_child_path_collision.md)
- phase 88 = §5.8.10 の既知の制約
- phase 87 = [idea_78](../backlog/idea_78_entry_undo_shortcut.md)・保留 5 点は [deferred_tasks](../backlog/deferred_tasks.md)「付属の窓のメニュー」
- phase 86 = 残る挙動〔50ms の見張りより先の押下・パネルに入ってからボタンまでのキー〕
- phase 85 = [idea_76](../backlog/idea_76_mac_grid_editor_panel_buttons_focus.md)・残る挙動〔L7・X1・復元の待ちの打ち切り〕
- phase 84 = [idea_72](../backlog/idea_72_layout_physical_type_field.md)・[idea_73](../backlog/idea_73_key_symbols_minor_cleanups.md)・残存リスク〔macOS の目視なし・既存の利用者のフォルダに見本が入らない〕
- phase 83 = 残存リスク〔Tk 9.1 の deiconify の回避・開いた順と違う順で閉じると grab が戻らない〕
- phase 82 = [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)・[idea_71](../backlog/idea_71_unreadable_config_overwritten_on_save.md)
- phase 81 = [idea_68](../backlog/idea_68_shift_layer_replacement_source.md)・[idea_69](../backlog/idea_69_mac_premod_lost_on_mapped_send.md)
- phase 80 = [idea_67](../backlog/idea_67_win_d_with_os_file_dialog.md)
- phase 75 = 検討段階の idea〔idea_45・59・63〜66〕ほか
