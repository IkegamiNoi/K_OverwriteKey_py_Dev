# テストの実行と書き方の罠

> **読むとき**: テストを書く・直す・流す前（verifier / Codex への依頼文を書くときを含む）。自動読込の対象外。
> 追記は該当節へ 1 件 1〜2 行。解消したものは消す。

## 実行

- **`tests_ui` と smoke を並行実行しない・tests_ui を同時に 2 本走らせない**（複数の verifier・reviewer の UI テストを含む。フックの取り合いで止まる）。
- **verifier に `taskkill` で python.exe を一括終了させない**（2026-10-04 に全 python が落ちた）。tests_ui は 260〜730 秒・タイムアウト 1800 秒・出力はファイルへ。
- 実行後に **`config/config.json` の mtime が変わっていない**・worktree ルートへ **`user/` / `quarantine/` /
- `keymap_set_history*.json` が生成されていない**ことを確認する。
- **tests_ui の flaky**（`get_hook_pause_count()` が `1 != 0` 等）が出たら、まず再実行・単体実行で切り分け、`decisions_archive/32` の対処（`wait_for_hook_pause_count`）を当てる。
- tests_ui の窓の大きさのテスト（`test_compact_window.py:298`・`test_pane_window_width_persistence.py:236,275` の `pending`）が負荷で落ちることがある。**tests_ui の App() は worktree の `config/config.json`（ユーザーの手元の設定・gitignore）を読む**ので結果が手元の設定に左右される。Codex は python を実行できずテスト修正が手探りになる → 失敗はメインがトレースを読んで原因を絞ってから委任する。
- **【罠・phase 40 で実証】verifier の失敗報告の「実際の値」は文字化けの書き写しで誤ることがある**（`呼び出し先` → `呼び出し元`）。期待値を直す前に `PYTHONIOENCODING=utf-8` で単体実行して原文を見る。

## 書き方

- **【罠・phase 51 / 104 で実証】新しい tests_ui は `tk.Tk()` をクラスで 1 つ共有する**（`setUpClass` / `tearDownClass`。テストごとに作り直すと後のモジュールのフォーカスが取れなくなり、Mac ではモジュールを通しで流すと Python が SIGTRAP〔exit 133〕で落ちて次の起動が「ウインドウを再度開きますか？」で止まる）。共有するなら各テストの後に登録したコマンド・`after` の予約・modal の数を片付ける。古い `test_quit_flow.py` などテストごとに作るものを手本にしない。
- **【罠・2026-12-14 実測】Mac の tests_ui で窓を開いて壊すテストは、後始末で共有の root の `update()` を 1 回呼ぶ**。呼ばないと壊した窓が画面に残って溜まり、マウスがその上にあると次の窓を壊すときに Tk 9.1 が SIGSEGV で落ちる（idea_92 ②）。
- **tests_ui で messagebox を差し替えるときは `keyseq.presentation.message_box`（`message_box_module`）の側**（`test_save_nearby_relocation_rows` の setUp は `_default_parent` を None にしている）。
- **【phase 91】Mock の app（`app.paths` が Mock）で保存の入口を通す既存テストは `app.paths.classify_save_destination.return_value = SaveDestinationKind(False, (), False)` を setUp に足す**（無いと本物の確認ダイアログを作って落ちる）。Codex（Luna 単独）は App を通す統合テストを書き切れないことがある → 骨組みを渡すか delegating。
- **【phase 78】tests_ui の fake root（素の `tk.Tk` + SimpleNamespace）で ActionDialog の hotkey の OK を呼ぶなら `root.validate_hotkey` を設定する**（`test_action_dialog_key_hold.py` / `labels.py` の setUp と同じ形。無いと AttributeError）。
- **【罠・phase 49 で実証】共有 App の tests_ui で `<Enter>` を送ったら後始末で `<Leave>` も送る**（乗せた状態が次のテストに漏れてツールチップが重複する）。**実機目視の手順はカーソル・窓の位置まで考えて書く**。
- **【罠・phase 48 で実証】遅延保存（after 500ms）を持つ部品は、書き込み回数を数えるテストに時間依存で混ざる**。テストでは先に `app.compact_window.cancel_save()`。
- **【罠・phase 28 task_05d で実証】「上限つきで N 回再試行」は実時間の待ちが無いと意味がない**。
  再試行は実時間の期限（deadline）で切り、待機中も `app.update()` を回す。
- **【傾向・phase 28 で実証】テストの「検出力」は変異検査で確かめる**（その仕様を壊すと**追加テストだけ**落ちるか）。
  `verifier` に頼むときは「**`git checkout --` / `git restore` / `git stash` を使わない**（未コミットの実装ごと巻き戻る）」を明示する。
- **【罠・phase 27 で実証】テストに `focus_force()` のような「通してしまう前処理」があると、実使用の不具合を隠す**。
- **【罠】フック再開は `<Destroy>` から `after(0)` で予約される**（`presentation/controllers/hook_controller.py:57`）。
  **`destroy()` の直後に `get_hook_pause_count()` を数えると 1 のまま**。**`app.update()` 1 回では負荷下で取りこぼす**ため、
  破棄後の解除は `tests_ui/hook_resume_wait.py` の `wait_for_hook_pause_count` で待ってから確かめる（phase 32）。
- **【罠・phase 27 で実証】`tests_ui` は実 `config/` を汚し得る**（`App()` を作るだけで起動時処理が走る）。
  **App を作る新規テストは `tests_ui/test_keymap_set_history_flow.py:17-34` の ExitStack 手法を踏襲する**。
- **【罠・重要】保存経路の例外は `messagebox.showerror` になり、テストではモーダルで永久ブロックする**。
- **【tests_ui の罠】`setUpClass` で App を共有する**。前後の変化で assert し、`addCleanup` で必ず元へ戻す。
- **【ダイアログ追加時・phase 33】静的検査は発見ベースで列挙不要**。ただし ①config_io に `grab_modal` を足したら
  `test_nested_modal_grab.py` の期待件数の辞書へ ②常に親の停止中にだけ開く子は `NESTED_CHILD_DIALOGS`（(ファイル名, クラス名)）へ
  ③T2（destroy override を残す）なら `T2_DIALOG_FILES` へ追加する（いずれも `tests_ui/test_dialog_teardown_flows.py` 等）。

## 実機で見る観点・probe

- **【傾向・phase 28 で実証】新しい状態分岐を足したら「押しっぱなし」「状態が残ったままの再開」を実機で見る**
  （自動テスト・レビュー・実機目視 A2 の単発押しでは退行 L3 が見えず、ユーザーの押しっぱなしで判明した）。
- **【罠・phase 54 で実証】合成入力の probe で NumLock を切り替えるなら VK（`keybd_event(0x90, ..., EXTENDEDKEY)`）**。スキャンコード入力（69）では切り替わらない。probe の後は元の状態へ戻す。**Codex の新規テストの Mock の戻り値・期待値の誤り**が 1 フェーズで 2 件出た（実装は正しい）＝失敗時はまずテストを疑い、実装の仕様と照合する
- **Mac の窓の不具合は実際の App で本物のクリック（Quartz の CGEventPost）を送る probe で実測する**（プログラムからの呼び出しでは再現しないことが多い）。
