# task_02_l1_single_refresh

## 目的

idea_73 の L1 を直す。レイアウトの切替・追加・削除で、キーボードUIと両一覧が 2 回以上描き直されているのを、操作ごとに 1 回にする。
あわせてフェーズを締める（phase.md「タスク」2）。
**presentation 限定（`layout_controller.py` のみ）・挙動不変（描き直しの回数だけ減らす）・正本の改訂なし。**

### 今の回数（2026-12-10 にメインが実測した経路）

一覧の描き直し = `_refresh_lists_after_layout_change`（`refresh_triggers` + `refresh_actions`）。
`refresh_triggers` は末尾（`trigger_panel_controller.py:258` 付近）でキーボードUIも描き直す。

| 操作 | キーボードUI | 一覧 |
|---|---|---|
| ドロップダウンの選択（`on_keyboard_layout_selected`） | 2（`reload` → `sync` の中 + 一覧の中） | 1 |
| 追加（`add_external_keyboard_layout`） | 2（同上） | 1 |
| 選んでいないレイアウトの削除 | 2（同上） | 1 |
| 選んでいるレイアウトの削除 | 4（`set_keyboard_layout_selection` の中で 2 + 末尾の `reload` と一覧で 2） | 2 |

## 対象範囲（presentation 限定・`keyseq/presentation/controllers/layout_controller.py` のみ）

### 描き直しの入口を 1 つにする

- `_refresh_lists_after_layout_change` を、レイアウトの変更の後の描き直しの唯一の入口にする（名前は変えてよい。例: `_refresh_after_layout_change`）:
  `app.trigger_panel` があれば今どおり `refresh_triggers()` + `refresh_actions()`（キーボードUIは `refresh_triggers` の中で描き直される旨をコメントに書く）、
  無ければ `self.refresh_keyboard_window()` だけ。
- `sync_keyboard_layout_controls` と `reload_keyboard_layouts` にキーワード引数 `refresh_window: bool = True` を足す。
  `False` のとき `sync_keyboard_layout_controls` の末尾の `self.refresh_keyboard_window()` を呼ばない。`reload_keyboard_layouts` は受けた値を `sync_keyboard_layout_controls` へ渡す。
  **既定は `True`**（`app.py:394`・`app.py:876` ほか、外からの呼び出しは今どおり）。
- `set_keyboard_layout_selection` にキーワード引数 `refresh: bool = True` を足す。
  `True` のときは、今の `self.refresh_keyboard_window()` + `self._refresh_lists_after_layout_change()` の 2 行を、上の入口 1 回の呼び出しに替える。
  `False` のときは描き直さない（persist は今どおり）。
- `on_keyboard_layout_selected` と `add_external_keyboard_layout`: `self.reload_keyboard_layouts(refresh_window=False)` の後に入口を 1 回だけ呼ぶ。
- `delete_keyboard_layout`:
  - 選んでいるレイアウトを消すとき: `set_keyboard_layout_selection(..., persist=True, refresh=False)` にする。
    `changed` が偽なら、入口を 1 回呼んでから `return` する（今の「persist に失敗しても描き直す」を保つ）。
  - その後の末尾は `self.reload_keyboard_layouts(refresh_window=False)` + 入口 1 回にする（選んでいる / いないとも共通）。

### テスト（`tests/test_layout_controller_registration.py`・既存のテストの期待値の変更あり）

- 期待値を変える既存のテスト（`reload_keyboard_layouts.assert_called_once_with()` → `assert_called_once_with(refresh_window=False)`）:
  - `test_dropdown_selection_refreshes_after_reload`（166 行付近）
  - `test_external_layout_addition_refreshes_after_reload`（187 行付近）
  - `test_external_layout_deletion_refreshes_after_reload`（203 行付近）
  - `test_reload_and_control_sync_do_not_refresh_lists`（245 行の `sync_spy.assert_called_once_with()` → `assert_called_once_with(refresh_window=True)`・reload が受けた値を sync へ渡すため。一覧を描き直さない確かめは変えない・Codex の停止報告を受けてメインが追記 2026-12-10）
- **規則（メインの判断 2026-12-10・Codex の 2 回の停止報告を受けて）**: `on_keyboard_layout_selected` / `add_external_keyboard_layout` / `delete_keyboard_layout` を呼んだ後の
  `reload_keyboard_layouts.assert_called_once_with()` は、すべて `assert_called_once_with(refresh_window=False)` に替えてよい（止めずに直す）。該当 = `tests/test_layout_controller_registration.py` の 52・91・166・187・203・435 行 /
  `tests/test_layout_controller_scan_code.py` の 179 行。あわせて `tests/test_layout_controller_scan_code.py:159-161` の `reload_keyboard_layouts = Mock(side_effect=lambda: ...)` は
  キーワード引数を受けられるように `lambda **_kwargs: ...` にする（順序の確かめは変えない）
- 次の既存のテストは期待値を変えない想定（変わるなら止めて報告）: `test_set_selection_refreshes_*` 3 件（133-158 行付近）・
  `test_deleting_selected_layout_refreshes_when_persist_fails`（205-224 行付近・一覧 1 回・reload なし）
- 追加:
  - 選んでいるレイアウトの削除（persist 成功）で、`refresh_triggers` / `refresh_actions` が 1 回ずつ・`reload_keyboard_layouts` が `refresh_window=False` で 1 回・`refresh_keyboard_window` を直接呼ばない
  - `app.trigger_panel` が無いとき、`set_keyboard_layout_selection` で `refresh_keyboard_window` が 1 回
  - `sync_keyboard_layout_controls(refresh_window=False)` は `refresh_keyboard_window` を呼ばず、既定では 1 回呼ぶ
- 既存のテストの途中に差し込まず、クラスの末尾へ足す。`tests/test_layout_controller_scan_code.py`（`on_keyboard_layout_selected` を呼ぶ 166・176 行付近）が `reload_keyboard_layouts` の引数を確かめていれば同様に直す（確かめていなければ触らない）

### 締め（メインが実装の後に行う・文書作業）

- `instructions/common/codebase_map.md` の `LayoutController` の行へ `current_key_symbols`（task_01）を追従。描き直しの入口は必要なら 1 句
- `.claude_data/state/decisions_archive/95_key_symbols_minor_cleanups.md` の作成と `decisions.md` のアーカイブ索引への 1 行
- `instructions/phase/current.md` の完了記載（次採番の明記・完了フェーズのリンクは直近 3 件）
- `instructions/backlog/INDEX.md` の idea_73 の行を完了にして `INDEX_done.md` へ移す
- `/refactor_check`（メトリクスは verifier）

### 設計メモ / 制約

- `refresh_triggers` 自体と、その他の呼び出し元（トリガー / キーマップの編集など）は変えない（phase.md「含まない」）
- 選んでいるレイアウトの削除で、`set_keyboard_layout_selection` の中の `_release_held_inputs_before_layout_change`・`_refresh_active_layout`・persist の順序は変えない
- 実装エージェント = `codex-delegating-implementer`（既存のテストの期待値を変えるため・`agent_selection.md` の量の目安）

## 読むファイル

- `keyseq/presentation/controllers/layout_controller.py`（編集対象・全体）
- `keyseq/presentation/controllers/trigger_panel/trigger_panel_controller.py:200-262`（`refresh_triggers` の末尾の描き直しの確認のみ・変更しない）
- `tests/test_layout_controller_registration.py:95-260`（編集対象・`_controller` の作り方と既存の描き直しのテスト）
- `tests/test_layout_controller_scan_code.py:150-180`

## 含まない

- `refresh_triggers` の中のキーボードUIの描き直しを外すこと・他の呼び出し元の回数の見直し
- `app.py` の起動時・構成の読込の経路（`reload_keyboard_layouts()` の既定のまま）
- L2〜L4（task_01 で完了）

## 確認

- verifier が `.venv` の python で実行:
  - `python -m compileall -q keyseq`
  - `python -m unittest tests.test_layout_controller_registration tests.test_layout_controller_scan_code tests.test_layout_controller_physical_labels`（全 pass）
  - `python -m unittest discover -s tests`（失敗が既存の 39 件〔パス区切り・9 モジュール〕だけであること）
  - `python -m unittest tests_ui.test_key_hold_presentation tests_ui.test_config_io_characterization`（全 pass）
  - `python -m tests.smoke_app`（OK）

## 完了条件

- 上記確認 pass・**reviewer 採用**。フェーズ完了判定前のレビューは `deep-reviewer` と `codex-adversarial-reviewer`（`agent_selection.md`）。
- 実機目視（ユーザー）: レイアウトのドロップダウンの切替・外部レイアウトの追加・選んでいる外部レイアウトの削除の後に、キーボードUIと一覧が新しいレイアウトの表示になっていること。

## 追補（完了判定前レビューの反映・ユーザー判断「推奨どおりで進めて」2026-12-10）

deep-reviewer と codex-adversarial-reviewer の指摘から、次を追加で直す。実装 = `codex-implementer`（本体 1・テスト 2・既存の期待値の変更なし）。

### `keyseq/presentation/controllers/layout_controller.py` の `delete_keyboard_layout`

選んでいるレイアウトの削除で、保存（`persist_keyboard_layout_selection`。保存先の選択やエラーのダイアログを開きうる）の**前に**描き直す順序に戻す:

- 選んでいるレイアウトを消すとき: `self.set_keyboard_layout_selection(<代わり>, persist=True)`（`refresh` は既定の `True` = 描き直してから保存）。
  `changed` が偽なら `return`（描き直しは済んでいる）。真なら `self.reload_keyboard_layouts(refresh_window=False)` だけを呼び、**入口は呼ばない**（表示は代わりのレイアウトで描き直し済み。reload はドロップダウンの候補を直すため）。
- 選んでいないレイアウトを消すとき: 今どおり（保存 → 失敗なら `return` → `reload_keyboard_layouts(refresh_window=False)` → 入口 1 回）。
- 最後の「削除しました」の一時メッセージは両方で今どおり出す。

### テスト

- `tests/test_layout_controller_registration.py`（クラスの末尾へ追加・既存のテストの期待値は変えない）:
  選んでいるレイアウトの削除で、`refresh_triggers` が `persist_keyboard_layout_selection` より**先**に呼ばれる（呼ばれた順を 1 つのリストへ記録して確かめる）。
  保存が成功したときも失敗したときも、`refresh_triggers` / `refresh_actions` は 1 回ずつ。
- `tests_ui/test_key_hold_presentation.py` の `LayoutKeySymbolsPresentationTests` の末尾へ 1 件追加:
  `panel.refresh_triggers()` が `app.layout.refresh_keyboard_window` を 1 回呼ぶ
  （L1 はこの呼び出しにキーボードUIの描き直しを任せているため・`trigger_panel_controller.py:258` 付近）。

### 受容（直さない・decisions に記録）

- Codex 指摘 2: 起動中に登録済みのレイアウトの id を書き換え、その id の別のファイルを追加すると、読み直しで既存のファイルが採用され、追加の警告の名前が既存のファイルのドロップダウンの表示になる。同じ id のファイルが候補に出ないのは以前からの挙動。
- deep-reviewer 指摘 4（`refresh_triggers` が例外を出すとキーボードUIも描き直されない）・7（選んでいないレイアウトの削除で保存に失敗すると、ドロップダウンに消したレイアウトが残る〔以前から〕）。
