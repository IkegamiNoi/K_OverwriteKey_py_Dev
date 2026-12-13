# decisions_archive: phase 104 macOS の Cmd+Q と Dock の「終了」を終了の流れに乗せる

暫定仕様先行モード・presentation のみ・JSON スキーマ不変・Windows の挙動不変・起票元 = [idea_75](../../../instructions/backlog/idea_75_mac_cmd_q_dock_quit_skips_confirm.md)。主入力 = [暫定 75](../../../instructions/history/75_mac_quit_entry.md)（v0.6・凍結）。正本 = `features.md` §4.6「モーダルの間の終了」・§4.8「OS からの終了の要求」「OS のファイル選択の入口」「メニューの処理」。

要点: Mac の Cmd+Q・Dock の「終了」・ログアウトが、未保存の確認も後始末も通らずに終わっていた。`::tk::mac::Quit` を登録してメニューの「終了」と同じ口へ渡した。あわせて OS のファイル選択の呼び出しを 1 つの入口（`file_dialog.py`）にまとめ、開いている間の要求を捨てる。

## 判断の経緯（ユーザー 2026-12-13）

- **Q1** 口 = メニューの「終了」と同じ `defer_quit`（`request_quit` の直呼びは、実行中のメニューの処理の内側で破棄に至る恐れ）。
- **Q2** ログアウトでも確認を出す。キャンセルで中断されるのは許容。要求元は Tk から渡らないので見分けない（PyObjC での作り込みは不採用）。
- **Q3** 目視 = 開発実行と `.app`。**Q4** ファイル選択 = 案 B（presentation の入口 + 16 か所の書き換え。Tcl のコマンドを包む案 A は差分が小さいが、`message_box` と形を揃えるほうを選んだ）。
- **入口で判定する**（Codex）: 待ち行列に入れてから判定すると、`on_close` の中の保存の間に届いた要求がキャンセルの後に確認を開き直す。
- **登録は Tcl へ直接**（Codex）: tkinter の管理下だと `destroy` で消え、残った要求が Tk の既定の即時の終了になる。
- **許容した挙動**: 確認がもう一度出る場合 2 つ（閉じた後に呼ばれた要求・最初の確認の前に続けて届いた 2 つの要求）。キャンセルし直せば残り、データは失われない。
- 既存テストは呼び出し元のモジュール経由で差し替える 10 ファイルだけ移し、`tkinter.filedialog` を差し替える 10 ファイルは変えない（入口が呼ぶ時点で関数を引く）。

## 実装と検証

- task_01 = codex-delegating-implementer（Sol medium。**サブエージェントの起動なし**・自己申告）。別名の import で差し替えていた 1 ファイルの数え漏れはメインが直した。reviewer = 採用。
- task_02 = codex-implementer（Luna high）。新規テストを 2 回直した（補助関数の誤り / **Tk をテストごとに作り直して Mac で SIGTRAP** → クラスで共有）。後者はメインが罠のメモを読まずに `test_quit_flow` を手本に指定したのが原因。罠を `pitfalls/testing.md` の独立項目にした。reviewer = 採用。
- task_03 = 実機目視（Tk 9.1.0・`manual_check.md`）。期待どおり。ログアウトは「保存」「保存しない」で App が終わり続く。`.app` だけで見た項目があり、それで足りるとした（ユーザー）。
- 完了判定前のレビュー: deep-reviewer = 修正要（文書のみ・6 点）→ 4 点を反映・App の登録のテストを追加・1 点を別タスク化候補へ / codex-adversarial-reviewer = needs-attention（二重の要求 1 点）→ 許容（ユーザー）。反映分の reviewer = 採用。
- 検証（Mac）: compileall clean / tests 2610 OK（skip 35）/ 関係する tests_ui 9 モジュール OK / smoke OK。追加のテストは登録の 1 行を消すと落ちることを確認。**Windows では未実行**。
- `/refactor_check` = 不要（M1〜M6 該当なし。対象 16 ファイル。`file_dialog.py` と `message_box.py` の同型は 2 組で基準未満）。

## 残件

- Windows での全体テスト（ファイル選択の入口は両 OS で通る）。
- `osascript` の quit・再起動・システム終了の経路は実機で未確認。
- 流れを受け付けた後に開いたファイル選択は守られない（[deferred_tasks](../../../instructions/backlog/deferred_tasks.md)「終了の流れとファイル選択」）。
- Mac の `tests_ui.test_config_io_characterization_keymap_set_startup` は本フェーズの前から止まる（`pitfalls/test_baseline.md`）。
