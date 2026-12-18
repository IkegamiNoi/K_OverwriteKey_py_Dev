# decisions_archive: phase 109 カウンターのアクションを種類「カウンター」にまとめる

暫定仕様先行モード（暫定 [78](../../../instructions/history/78_counter_action_group.md)・凍結）・presentation のみ（ダイアログ・文言・ヘルプ）・保存の形は不変・OS 差なし・起票元 = [idea_94](../../../instructions/backlog/idea_94_counter_action_group.md)（ユーザー要望 2026-12-18）。
正本 = `features.md` §4.6「出力シーケンスの編集」（と一覧の表示形式の行の呼び名）・`ui_terms.md`「アクションの種類の表示名」・`data_schema.md` §5.11 の表示名の記述。

要点: アクションの編集ダイアログの種類に画面の上だけの「カウンター」（識別子 `counter_group`）を置き、その中で 増やす / リセット / 値を入力 / ファイルの行 を選ぶ。制御の操作からカウンターの 2 つを外す。カウンター名は 4 つの操作で共有し、開始値は名前に属す。保存する dict は今のまま。

## 判断と経緯

- 【起票】idea の時点で「表示」とした操作名は、値を文字で入力する動作なので「値を入力」に戻した（英 Type value / 独 Wert eingeben）。探索的に詰めたため暫定仕様先行。
- 【暫定 78】v0.1 → deep-reviewer「修正して採用」→ v0.2（§8 の 5 点をユーザー確定: 訳・枠 1 つでカウンター名共有・未知の op は候補の先頭・隠れた欄からのフォーカスは**正本を実装に合わせて「移す」**）→ v0.3 → Codex 敵対的レビュー needs-attention 2 件（開始値は名前に属し名前を変えたら入れ直す / 制御の操作は候補にあれば往復でも残す・どちらも推奨案）→ v0.4 確定。起票時の整合確認（reviewer）= 採用。
- 【task_01】ダイアログ・locales 3 言語・テスト。codex-delegating-implementer（**子 2 体が起動**・rollout の `model` は gpt-6.1-sol と記録され自己申告の Luna と食い違う）。カウンターの欄を `action_counter_fields.py` へ移し `action_control_fields.py` は 447 → 284 行。reviewer = **採用**（参考 3 点は採らず）。
- 【task_02】ヘルプ 3 言語。**新しい項目 `sequence.counter` を main の判断で追加**（暫定 78 §6 は 2 項目を直すまで）。`sequence.actions` のカウンターの行だけ内部名でなく表示名で始まる（保存値を持たない種類のため・受容）。codex-implementer。reviewer = **採用**。
- 【task_03】正本反映。完了判定の deep-reviewer = 修正して採用 → `data_schema.md` の表示名の記述（暫定 78 §11 が「変えない」として反映先から漏らしていた）・`features.md` の一覧の表の行の呼び名と `(=値)` の項・制御の操作の並び・`ui_terms.md` の `counter_group` は保存しない旨を直した。実行時の意味の記述（`features.md` 4.2 系の「カウンター / カウンターリセット」）は op の分類として残した。
- 【Codex 敵対的レビュー（完了時）】high = 未知の種類の行を開いて OK すると値・ラベルの欄の内容が写る（ラベルの trim・value の型）→ **phase 72 からの既存の動き**。正本の書き方を実際の動きに直し、修正はユーザー判断で [idea_95](../../../instructions/backlog/idea_95_unknown_action_type_round_trip.md) へ。medium = 正本の改訂が未コミット → task_03 のコミットで解消。
- 【/refactor_check】**推奨**（M2・M3・M4）→ 提案書 [37](../../../instructions/modified_proposal/37_refactor_counter_action_group.md)。ユーザー「このフェーズで行う」。
- 【task_03b】`__init__` の分割・`grid_visibility.show_in_grid`・`SAVED_ACTION_TYPES` / `is_counter_action`。挙動不変。codex-implementer。reviewer = **採用**。verifier（Mac）= compileall OK・tests_ui 5 モジュール 84 OK・tests 2665（skip 36）。

## 残件

- Mac の実機目視（ja / en / de でダイアログの高さ・欄の幅・操作の切替・ヘルプの「カウンターのアクション」）。
- Windows での目視と全体テスト（tests_ui は関係する 5 モジュールのみ実行）。phase 104〜108 の Windows の残件と一緒に行う。
- 参考（idea にしていない）: 制御の枠の題「system設定」が内部名のまま（「カウンター設定」と並ぶ）・操作のドロップダウンの見出しが別画面の文言キー `config_io.child_save.column.action` の流用。
