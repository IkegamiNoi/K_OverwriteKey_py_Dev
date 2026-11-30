# task_04b_menu_help_stops_capture

## 目的

macOS で、モーダルの間にメニューの「ガイド」「FAQ」からヘルプを開くとき、いちばん内側のダイアログの「?」と同じ前処理（`add_help_button` の `before_open`）を呼んでから開く（暫定 66 v0.7 §3.3）。
「?」では、キーの記録中にヘルプを開く前に記録を止めている。メニューからだと止まらず、次の 3 つが起きていた。ユーザー判断で直す（2026-11-30）。
- IME がオフのままになる。
- フックがキーを押さえたままヘルプへ移る。
- ダイアログに戻っても記録中のまま残る。

これはフェーズ完了判定前の Codex 敵対的レビューの指摘 1 にあたる。
変えるのは presentation 層だけで、domain / application・スキーマ・Windows の挙動は変えない。

## 対象範囲（presentation 限定・既存 2・テスト 2）

### `keyseq/presentation/help/help_button.py`

- `add_help_button` は、`before_open` が None でないとき、それを `dialog` に記録する。記録のしかたは、属性（例: `dialog._keyseq_help_before_open`）か、モジュールの小さな関数の組でよい。
- 公開の関数 `run_before_open(dialog) -> None` を足す。記録があれば呼び、無ければ何もしない。
- 「?」の `open_help` は今のまま動くこと（`before_open` を 1 回呼んでから開く）。

### `keyseq/presentation/views/menu_item_state.py`

- `open_help_during_modal` で、今ある「捨てる」判定をすべて通ったあと、`app.help.open(tab)` の直前に次を行う。
  - `inner = modal.innermost_modal()` が None でなければ、`help_button.run_before_open(inner)` を呼ぶ。
- 前処理が例外を出したら、ログを出して吸収し、ヘルプは開く。

### テスト

`tests/test_menu_item_state.py`（末尾に追加）:
- 許されたときは、いちばん内側の窓について `run_before_open` が `help.open` より前に 1 回呼ばれる。
- 捨てる条件のときは、`run_before_open` も呼ばれない。
- 前処理が例外を出しても `help.open` が呼ばれる。

`tests_ui/test_dialog_help_buttons.py`（末尾に追加）:
- `before_open` を渡した `add_help_button` のダイアログでは、`run_before_open(dialog)` を呼ぶと前処理が 1 回呼ばれる。
- 渡していないダイアログでは何も起きない。
- 既存の「?」のテスト（`:291`〜`:345` の記録の停止）の期待値は変えない。

### 設計メモ / 制約

- 前処理を持つのは、キーマップの編集・キーマップの切り替えの一括・トリガー・アクションのダイアログ（`before_open=` の 4 か所）。
- 呼ぶのはいちばん内側の窓だけ。
  - `help_follow` が偽の窓（グリッド編集）がいちばん内側のときは、今の判定で捨てられるので呼ばれない。
- `views` から `help` を import してよい（presentation の中）。
- 互換レイヤーは足さない。

## 読むファイル

- `instructions/history/66_mac_dialog_menubar.md` §3.3（v0.7 の追記）
- `keyseq/presentation/help/help_button.py`（全体）
- `keyseq/presentation/views/menu_item_state.py`（全体）
- `tests/test_menu_item_state.py`（末尾の `open_help_*` のテスト）
- `tests_ui/test_dialog_help_buttons.py:285-345`

## 含まない

- Windows の確認（ユーザー・task_04）
- 正本反映（task_05）
- 保留の指摘（Codex 2・3、deep 7・10）

## 確認

- verifier（Mac・`../../../.venv/bin/python`）で次を確かめる。
  - `-m compileall -q keyseq tests tests_ui` が clean。
  - `-m unittest discover -s tests` が全 pass。
- tests_ui はモジュールごとに別プロセスで流す（deep-reviewer の推奨 3 を含めて、広めに流す）。
  - 流すモジュール: `test_dialog_help_buttons`・`test_help_*`（全部）・`test_modal_*`（全部）・`test_quit_flow`・`test_minimize_grab_custody`・`test_dialog_teardown_flows`・`test_child_save_dialog`・`test_config_io_characterization`・`test_app_ui_flows`
  - 失敗が出たら、phase 87 の前（`fc966e0f`）と比べる。
- `git diff` に入るのは、対象範囲のファイルだけであること。

## 完了条件

- 上記の確認が pass し、**reviewer 採用**。
- 実機の目視はユーザーの任意（記録中に、メニューから「ガイド」を開き、ヘルプの絞り込み欄で日本語を打てる）。
