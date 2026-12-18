# phase.md

## フェーズ名

カウンターのアクションを種類「カウンター」にまとめる（counter_action_group）

## フェーズの目的

アクションの編集ダイアログで、カウンターに関わる 4 つの行（増やす / リセット / 値を入力 / ファイルの行）を、種類「カウンター」1 つの中の操作として選べるようにする。
制御の操作からカウンターの 2 つを外す。

**対象レイヤ = presentation のみ（ダイアログ・文言・ヘルプ）。保存の形（`data_schema.md` §5.11）・domain / application・実行時の意味・一覧の行の文字列は変えない。OS 差なし。**

- 起票元: [idea_94](../../backlog/idea_94_counter_action_group.md)（ユーザー要望・2026-12-18）。
- 主入力（暫定仕様）: [78_counter_action_group.md](../../history/78_counter_action_group.md)（v0.4・ユーザー確定済 2026-12-18）。
- モード: **暫定仕様先行モード**（探索的に詰めたため）。番号対応: phase 109 / 暫定 78 / decisions 109。

## 確定（ユーザー 2026-12-18）

暫定 78 §2 が正。要点:

- 種類の候補 = …/ 押下・解放 / 制御 / **カウンター**。ファイルの行・カウンターの値を入力は種類から消える。
- カウンターの操作 = 増やす / リセット / 値を入力 / ファイルの行（英 Increase / Reset / Type value / File line）。保存の形は今のまま。
- 枠 1 つ（カウンター設定）・カウンター名は 4 つの操作で共有。開始値は名前に属し、名前を変えたら入れ直す。
- 制御の操作は候補にある操作が入っていれば残し、無いときだけ候補の先頭。未知の op も候補の先頭。
- 隠れた欄からのフォーカスは移す（正本を実装に合わせる）。カウンターの中の操作の切替では操作のドロップダウンへ。

## スコープ

### 含む

- アクションの編集ダイアログ（`action_dialog.py`・`action_control_fields.py`・カウンターの欄の新しい補助ファイル）
- 文言 `keyseq/shared/i18n/locales/{ja,en,de}.json`
- ヘルプ `keyseq/presentation/help/content/help_{ja,en,de}.json` の `sequence.actions` / `sequence.system`
- 正本 `features.md` §4.6・`ui_terms.md`・`codebase_map.md` の改訂（フェーズ末）

### 含まない（後送り）

- 保存の形の変更・移行、未知の op の元の値を守る扱い（暫定 78 §10）
- カウンターの値による条件分岐（[idea_37](../../backlog/idea_37_counter_conditional_branch.md)）
- 一覧・簡易表示の行の文字列

## このフェーズで読むファイル

1. 暫定仕様 [78_counter_action_group.md](../../history/78_counter_action_group.md)（全体）
2. `instructions/common/spec_detail/features.md` §4.6「出力シーケンスの編集」（905 行〜）・`ui_terms.md`「アクションの種類の表示名」
3. `keyseq/presentation/dialogs/action_dialog.py`・`action_control_fields.py`（手本: `action_key_hold_fields.py` / `action_mouse_scroll_fields.py`）
4. `keyseq/shared/i18n/locales/{ja,en,de}.json`・`keyseq/presentation/help/content/help_{ja,en,de}.json`
5. テスト: `tests_ui/test_action_dialog_control.py`・`test_action_dialog_labels.py`・`test_internal_value_codes.py`・`test_fixed_hint.py`・`test_dialog_initial_focus.py`

## タスク

- task_01: ダイアログに種類「カウンター」と操作を置き、制御の操作からカウンターを外す（暫定 78 §3〜§6 の文言・§5 の復元・フォーカス・既存テストの期待値。ヘルプは含まない。Mac の実機目視〔ja / en / de でダイアログの高さ・欄の幅〕はユーザー）
- task_02: ヘルプ 3 言語の `sequence.actions` / `sequence.system` を直す（暫定 78 §6）
- task_03: 正本反映・フェーズの締め（暫定 78 §11 を正本へ昇格〔`features.md` §4.6・`ui_terms.md`・`codebase_map.md`〕・暫定 78 の凍結・`decisions_archive/109_counter_action_group.md`・`current.md`・idea_94 を `INDEX_done.md` へ・`/refactor_check`・`/save_state` → `/save_handoff`。Windows の目視と全体テストは残件に書く）
- task_03b_refactor_counter_action_group: 提案書 37（`ActionCounterFields.__init__` の分割・`_show` の集約・保存値の種類の判定の集約・挙動不変。task_03 の /refactor_check の推奨をユーザーが承認 2026-12-18。task_03 の締めの前に行う）

## レビュー方針

- 4 つの操作で OK したときの dict が、今の同じ行の dict と同じであること（保存の形を変えない）
- 既存の行の復元・未知の種類（保存値 `counter` を含む）・未知の op の扱いが暫定 78 §3・§5 のとおりであること
- 切替の往復（カウンター名の引き継ぎ・開始値の入れ直し・制御の操作の保持）とフォーカスの移しが暫定 78 §3・§4 のとおりであること
- 使わなくなる文言キーを、動的参照（`f"action.type.{code}"`）を確かめたうえで消していること
