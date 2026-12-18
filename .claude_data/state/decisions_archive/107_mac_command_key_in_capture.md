# decisions_archive: phase 107 macOS のキーの記録中の Command 付きのキー

暫定仕様先行モード・presentation と macOS のイベントタップ・JSON スキーマ不変・Windows の挙動不変（コードの読み取りによる）・起票元 = [idea_93](../../../instructions/backlog/idea_93_mac_cmd_q_blocked_in_grid_editor.md)。主入力 = [暫定 77](../../../instructions/history/77_mac_command_key_in_capture.md)（凍結）。正本 = `features.md` §4.7「macOS の Command 付きのキー」・§4.8「OS からの終了の要求」・`key_input.md` §7.4「記録用のフック」。

要点: グリッドの編集の窓はグローバル grab（phase 86）のため Cmd+Q が `::tk::mac::Quit` に届かず、q が枠に入っていた。窓とパネルで `<Command-KeyPress>` を受けて Cmd+Q なら `::tk::mac::Quit` を呼び、Command 付きのキーは記録しない（Command を先に離した残りのリピートも時間で捨てる・`screen_grid/grid_editor_command_keys.py`）。記録用のフックはイベント自身の Command のフラグで、ホットキー以外の入口では Command 付きのキーを通す。ホットキーの記録中は OS からの終了の要求を捨て、`command+q` を記録できる。

## 判断と経緯

- 【暫定 77】起票時の deep-reviewer（修正して採用）と Codex 敵対的（確定は見送り）の指摘 → **修正して採用**（Command の判定は状態の問い合わせではなくイベント自身のフラグ・抑止した押下を「押下中」と別に持つ・入口の重なりは最後に始めた入口）。ユーザー確定 = Q1・Q2 とも案 A（2026-12-17）。
- 【task_01】実測（暫定 77 §5）。Command を先に離すと残ったリピートの前に毎回離しが届くため、離しではなく時間で見分ける形を **採用**（受容 = Cmd+W の直後の W が 1 回記録されない）。
  reviewer = 修正して採用。「フック経由では残ったリピートが記録される」は **除外**（通したキーは離しまで `_passing_through` に残り Tk へ通る）。
- 【task_02】実装 = codex-delegating-implementer（本体 7・テスト 6 ファイル。目安の試行: Luna の子 2 体が起動したことを rollout で確認）。reviewer = **採用**（必須の修正なし）。
  verifier（Mac）= compile / tests 2661・skip 36・失敗 0 / tests_ui 4 本（49・10・15・8）/ smoke とも pass。単独実行の失敗 1 件は変更前でも同じ（`pitfalls/test_baseline.md`）。
- 【task_03 の目視・2026-12-18】開発実行で M1〜M4 は期待どおり（.app は M1〔1・2・4〕・M2 で確認）。画面の切替の一覧を開いている間の Cmd+Q は効かない → ユーザー判断で **受容**（暫定 77 §2）。
  M5 = ホットキーの記録中の Cmd+Q は 1 回目は記録されたが、やり直すと開発実行・.app とも終了の流れへ進んだ（理由は不明）→ ユーザー判断で **このフェーズで直す**（暫定 77 v0.5 §3.3・task_02b）。
- 【task_02b】記録中の入口が Command 付きを受け取る間は `::tk::mac::Quit` を捨てる（受容 = その間は Dock の「終了」・ログアウトも捨てる）。実装 = codex-implementer。reviewer = **採用**。verifier = test_mac_quit_entry 9・tests 2661（skip 36）・smoke pass。
- 【完了前のレビュー・2026-12-18】deep-reviewer = 修正要（軽微）/ Codex 敵対的 = needs-attention 1 件。両方が挙げた「操作パネルの上で Cmd+Esc を押したまま Command を先に離すと、Esc のリピートが選択を外し窓を閉じる」（`grid_editor_panel.py:136` で事実確認）→ ユーザー判断「ここで直す」= task_02c。
  deep の「Cmd+H・Cmd+M は直さない旨が正本に無い」→ **修正して採用**（§4.8 へ 1 文）/「Windows で未実行」→ **記録だけ**（残件）/ §4.6 の受け付けから §4.8 の判定 2 への参照 → **保留** / 二重の要求・既定値の向き・keycode の一致 → **除外**。
- 【task_02c】`on_escape` の先頭で残ったリピートなら捨てる。実装 = codex-implementer。reviewer = **採用**。verifier = test_grid_editor_window 51・test_grid_editor_command_keys 8・tests 2661（skip 36）・smoke pass。
- 【/refactor_check】**不要**（verifier の計測: 8 ファイル +133/-6・M1〜M5 該当なし・M6 の候補〔Tk の state ビット 0x1/0x4/0x10〕は同じ意味の既存の定数が無い）。

## 残件

- Windows での自動テスト・目視は未実行（コードの上では不変。phase 104〜106 の残件「Windows での全体テスト」と一緒に行う）。
- M5 の 1 回目だけ Cmd+Q が終了せず記録された理由は不明（以後は再現せず・task_02b で記録中の要求を捨てるので影響は無い見込み）。
- 受容した挙動: 画面の切替の一覧を開いている間の Cmd+Q / ホットキーの記録中は Dock の「終了」・ログアウト等も捨てる / Cmd+W の直後の W が 1 回記録されない / 単キーの入口では Cmd+A → `a`・`jis_mac.json` の行のキーは Command 付きで記録されないことがある。
- 保留: `features.md` §4.6「モーダルの間の終了」の受け付けから §4.8 の判定 2 への参照。
- 目視していない場面: 実際のキーボードでの、q の行に `scan_code` がある利用者のレイアウトの長押し（試験用のレイアウトでの M3 は確認済み）。
