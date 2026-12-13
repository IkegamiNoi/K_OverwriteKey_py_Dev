# idea_92_mac_native_crashes_on_capture_and_grid_editor.md

## 概要

**macOS でアプリごと落ちうる経路が 2 つある**。①日本語入力のままキーを記録し、終わって入力ソースを元へ戻すとき（Python の致命的エラー・SIGABRT）②カーソルグリッドの編集の窓を壊すとき（Tk の中の SIGSEGV）。
落ちると保存前の変更が失われる。テストの中でだけ確認しており、**実際のアプリでの再現は未確認**。

## 起票経緯（2026-12-13）

phase 105 task_01 のテストの実測（`tests_ui.test_grid_editor_window`）で見つかった。phase 105 の変更とは無関係（変更前のコードでも落ちる）。ユーザー承認で起票。

## 現状

- ① `keyseq/infrastructure/os_backend/macos/input_source.py` `select`（ctypes の `TISSelectInputSource`）← `ime_backend.py` `_restore_capture_source` ← `keyseq/presentation/key_capture_ime.py` `end`。
  - 呼んでいる間に macOS が描画を始め（CoreAnimation の commit → Tk の `updateLayer` → `Tcl_DoOneEvent`）、Tcl が Python のコールバックを呼んで `PyEval_RestoreThread: … the GIL is released` で落ちる（2 回中 2 回・入力ソースは日本語だったと見られる）。
  - 記録の始めに英字へ切り替えるとき（`set_own_open_status(…, False)`）も同じ `select` を通る。記録の全入口（トリガー・停止 / トグル・切替キー・hotkey・押下・解放・キーボードUI・グリッド）で起きうる。
- ② `keyseq/presentation/dialogs/grid_editor_window.py`（`overrideredirect` の窓）の `destroy` → `Tk_DestroyWindow` → `Tk_CoordsToWindow` の中（アドレス 0xdc）。
  - 同じプロセスで窓を何十回も開け閉めすると落ちる（落ちる位置は 33〜45 件目で、毎回変わる。循環 GC を止めても落ちる）。1 回の開け閉めで起きるかは未確認。
  - `mac_test_baseline.md` の「通しで流すと `test_grid_editor_window` の `destroy` で落ちる（単独では落ちない）」と同じ場所と見られる。今は単独でも落ちる。
- 実測の表と避け方 = `instructions/common/rules_detail/pitfalls/test_baseline.md`。環境 = Python 3.13.18 / Tcl・Tk 9.1.0（Homebrew）/ macOS 27。

## 提案（方向性・要設計）

- まず実際のアプリで再現を試す（日本語入力のまま記録と Esc を繰り返す / 編集の窓を開け閉めする）。
- ①: `select` を Python のコールバックの中から呼ばない形を探す（例: 描画や待ちのイベントが残っていないときに切り替える・別プロセスで切り替える・入力ソースを切り替えずに記録する）。
  `ctypes.PyDLL` で GIL を持ったまま呼ぶだけでは、tkinter が呼び戻しで GIL を取り直す作りのため直らない見込み（未確認）。
- ②: 最小の再現スクリプトで、`overrideredirect`・マウスの位置・`grab` のどれが関わるかを切り分ける。壊さずに隠して使い回す案もある。Tk 側の不具合なら版を上げて確かめる。

## 想定スコープ

- 含む: macOS の記録の入力ソースの切替・グリッドの編集の窓の閉じ方・テスト。影響レイヤ = infrastructure（macos）と presentation。
- 含まない: Windows の IME の切替。
- 仕様変更の見込み: ①の直し方によっては `key_input.md` §7.9「記録中の入力ソース」。

## 追記（2026-12-14・原因の調査。上の「現状」「提案」より、こちらが新しい）

### ① 入力ソースを戻すとき = **アプリの不具合・直し方の候補あり**

- 仕組み: 日本語入力（ことえり）への切替は、`TISSelectInputSource` が入力メソッドの返事を待つ間に run loop を回す → 描画 → `Tcl_DoOneEvent` → 残っていた Python のコールバック。呼んだ側は Python のコールバックの中で、`_tkinter` が Tcl に貸した実行権が無いため `PyEval_RestoreThread` の致命的エラーになる。
- 実測（`test_grid_editor_window`・入力ソースは日本語・②の影響を除いた状態）: 今の同期の呼び出し = **8 回中 8 回落ちる**。`dispatch_async_f` でメインキューに `TISSelectInputSource` を直接（Python を挟まず）渡す = **8 回中 0 回**。アプリの画面の操作での再現は未確認。
- 候補 = メインキューへ渡す。Tcl のイベント処理の中で動くので、途中で Python が呼ばれても正しく動く。設計が要る点: 切替が非同期になり直後に成否を確かめられない・記録の開始と終了が続いたときの順番・アプリの終了時に戻す処理が実行される前にプロセスが終わらないこと。

### ② 編集の窓を壊すとき = **テストの書き方が原因・アプリでは起きない見込み**

- 仕組み: Tk 9.1 は窓を壊すたびにマウスの下の窓を探す（`Tk_DestroyWindow` → `Tk_CoordsToWindow`）。壊した後も画面に残っている窓（`wmInfoPtr` が NULL）に当たると、確かめずに読んで落ちる。落ちるかどうかはマウスの位置で変わる。
- 窓が残るのは、画面の処理（イベント）を一度も進めずに開いて壊したとき。このテストは 47 件を処理なしで流すため、残った窓が 58 枚まで溜まる。テストごとに `root.update()` を 1 回呼ぶと、6 回中 6 回とも最後まで通る（入力ソースを切り替えない状態）。
- 本物の編集の窓を開いて閉じる操作（すぐ / 0.5 秒後・5 回ずつ）では、窓は残らなかった。直すのはテストだけでよい見込み。
