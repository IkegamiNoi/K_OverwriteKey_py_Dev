# task_03_spec_and_close

## 目的

phase 108 の正本反映とフェーズの締め。正本 `features.md` §4.3・§4.7「ダイアログ」「OK の検査」「他機能との関係」は task_02 の前に改訂済み（ユーザー確定 2026-12-18）。
ここでは残りの §4.7「編集の窓」（Mac のキーのボタンの選択の表示）とヘルプ・codebase_map を直し、`.claude/rules/task_execution.md`「フェーズ完了時」を行う。

**文書とヘルプの文言のみ。本体のコード・JSON スキーマ・画面の文言（locales）は変えない。**

## 対象範囲（文書・ヘルプ限定）

### 正本 `instructions/common/spec_detail/features.md` §4.7「編集の窓」

- 「細分化のキー」の項の後に、macOS のキーのボタンの項を足す: aqua の Tk のボタンは背景色と凹みを描かないため、細分化のキー・操作キーのボタンは macOS では Label で作り、選んでいるボタンを凹ませて橙色にする（文字は黒に固定・押した Label の上で離したときだけ押したことにする）。Windows は今のまま。

### ヘルプ `keyseq/presentation/help/content/help_{ja,en,de}.json`

- カーソルグリッドを編集する節（ja 606 行・en / de 339 行）に、キーマップの追加のダイアログの新しいキーマップの行にも同じチェックとボタンがあることを 1 文足す。語は既存の画面の文言（`keymap_edit.grid_edit`・`keymap_switch_batch.grid_enabled`・`keymap_panel.add.title`）に揃える。

### `instructions/common/codebase_map.md`（カーソルグリッドの節・1096〜1100 行）

- `KeymapSwitchBatchDialog`: `grid_editor_context`・`key_name_from_event`・行ごとの下書き `_grid_drafts`・`_edit_grid`
- `grid_editor_panel.py`: aqua だけ `_AquaKeyButton`（Label）・`_make_key_button`
- `keymap_add_flow.py`: 新規の追加でだけグリッド編集を渡す・`_grid_from_shapes`

### フェーズ完了時

- `.claude_data/state/decisions_archive/108_grid_editor_add_and_mac_select.md` を作り、`decisions.md` の phase 108 の節を移して「アーカイブ索引」へ 1 行
- `instructions/phase/current.md`: 完了の記載・直近の領域・残件（Windows での目視とテスト）・完了フェーズのリンクは直近 3 件
- `/refactor_check` の実行と判定の記録
- `/save_state` → `/save_handoff`

## 読むファイル

- `features.md` §4.7「編集の窓」（1436〜1475 行）
- ヘルプ 3 言語の該当の行
- `codebase_map.md:1090-1101`
- `.claude_data/state/decisions_archive/107_mac_command_key_in_capture.md`（書式の手本）

## 含まない

- 本体のコードの変更
- Windows での目視と全体テスト（ユーザーが取り込んだ後に行う残件）

## 確認

- `tests.test_help_content`（ある場合）など、ヘルプの JSON を読むテストが通る（ヘルプのテストのモジュールを `grep` で特定して流す）
- 3 言語のヘルプの JSON が読める（`json.load`）
- reviewer が採用と判定する（観点: 正本・ヘルプ・codebase_map が実装と合っているか）

## 完了条件

- 上記の確認が通り、**reviewer が採用**と判定する。
- `/refactor_check` の判定を完了報告に含める。実機目視はなし（文書のみ）。
