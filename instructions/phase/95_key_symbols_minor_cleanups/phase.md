# phase.md

## フェーズ名

レイアウトの key_symbols まわりの小さな整理（key_symbols_minor_cleanups）

## フェーズの目的

phase 84（レイアウトの `key_symbols`）の統合レビューで挙がった軽い気づき 4 点（L1〜L4）を整える。
**対象は presentation 層とテストのみ・domain / application 不変・JSON スキーマ変更なし。
画面の表示が変わるのは L4（警告の中のレイアウトの名前）だけで、L1〜L3 は挙動を変えない。**

- 起票元: [idea_73](../../backlog/idea_73_key_symbols_minor_cleanups.md)（phase 84 task_04 の統合レビュー・優先度 低）。
- 主入力（暫定仕様）: なし（直接改訂モード）。
- モード: **直接改訂モード**（正本 `features.md` §4.6「レイアウトの JSON の `key_symbols`」の警告の 1 文のみ・タスク 2・探索的でないため）。番号対応: phase 95 / 暫定なし / decisions 95。

## 確定（ユーザー 2026-12-10）

- 進め方 = 直接改訂モード・2 タスク（task_01 = L2〜L4 / task_02 = L1 + フェーズの締め）。
- L4: 警告の中のレイアウトの名前は**ドロップダウンの表示と同じ作り方**にする
  （表示名が空なら id・表示名が他のレイアウトと重なれば `表示名 [id]`。`LayoutController.rebuild_keyboard_layout_display_maps` の結果を使う）。
  対象は下敷きの警告（`keyboard.layout.key_symbols.ignored`）と、追加のときの一時メッセージ（`keyboard.layout.added_key_symbols_ignored`）の両方。

## スコープ

### 含む

- L1: レイアウトの切替 / 削除で、キーボードUI・両一覧が二重に描き直される箇所を 1 回にする（task_02）
- L2: `keyboard_window.py` の枠の描画で、`key_symbol_map` の dict を描く前に 1 回だけ作る（task_01）
- L3: 表を取る補助を `LayoutController` の公開メソッドへ移し、例外は `_LOG.exception` で記録してから `None`（task_01）
- L4: 警告の名前をドロップダウンの表示と同じにする・正本 §4.6 の改訂（task_01）
- 正本反映（`features.md` §4.6・`codebase_map.md`）と記録（task_01 / task_02）

### 含まない（後送り）

- 警告の文言そのもの（`ja.json` / `en.json` の文）の変更（名前の作り方だけ変える）
- `refresh_triggers` の他の呼び出し元（トリガー / キーマップの編集など）での描き直しの回数の見直し（L1 はレイアウトの切替 / 削除の経路だけ）
- `KeyboardLayout`（frozen dataclass）に dict をキャッシュとして持たせる案（L2 はループの外で 1 回作るだけにする）
- idea_72（レイアウトの物理の種類の欄）ほか、phase 84 の他の残件

## このフェーズで読むファイル

1. 正本 `instructions/common/spec_detail/features.md` §4.6「レイアウトの JSON の `key_symbols`」（警告の項 = 775 行付近）
2. `keyseq/presentation/controllers/layout_controller.py`（`refresh_keyboard_window` / `_refresh_lists_after_layout_change` / `_refresh_active_layout` / `sync_keyboard_layout_controls` / `set_keyboard_layout_selection` / `on_keyboard_layout_selected` / `add_external_keyboard_layout` / `delete_keyboard_layout` / `rebuild_keyboard_layout_display_maps`）
3. `keyseq/presentation/controllers/trigger_panel/trigger_panel_controller.py`（`_current_key_symbols` と呼び出し 3 箇所・`refresh_triggers`）
4. `keyseq/presentation/controllers/call_view_controller.py`（`_render_rows`）
5. `keyseq/presentation/keyboard_window.py`（枠の描画のループ・480 行付近）
6. `keyseq/presentation/keyboard_layouts.py`（`KeyboardLayout.key_symbol_map`）
7. 既存テスト: `tests/test_layout_controller_registration.py`（警告と追加のメッセージ・描き直しの Mock）・`tests_ui/test_key_hold_presentation.py`（L3 のフェイクと落ち方）
8. `instructions/common/codebase_map.md`（`LayoutController` / `TriggerPanelController` の行）

## タスク

1. task_01: L2〜L4（正本 §4.6 の警告の 1 文を先に改訂 → 実装とテスト）。実装は `codex-delegating-implementer`（既存のテストの期待値を変えるため）
2. task_02: L1（二重の描き直しを 1 回にする）とフェーズの締め（`codebase_map.md` の追従・`decisions_archive/95_key_symbols_minor_cleanups.md`・current.md の完了記載・idea_73 を `INDEX_done.md` へ移動・`/refactor_check`）

## レビュー方針

- L1: 描き直しを減らした後も、レイアウトの切替 / 追加 / 削除（選んでいる / いないの両方）の直後にキーボードUIと両一覧が新しいレイアウトの表示になっていること。
  `refresh_triggers` の他の呼び出し元の描き直しを減らしていないこと
- L3: 公開の名前で呼ぶようにした後、`LayoutController` が無い / 未初期化の場面（起動の途中・テストのフェイク）で従来どおり `None` に落ちること
- L4: 表示名が空でなく他と重ならないときは文言が今と変わらないこと（変わるのは、重なるとき = `[id]` が付く / 空のとき = id になる、の 2 つだけ）
- 依存方向: presentation 内に閉じること（domain / application を触らない）
