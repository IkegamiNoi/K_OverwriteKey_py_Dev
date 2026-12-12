# phase.md

## フェーズ名

macOS の Cmd+Q と Dock の「終了」を終了の流れに乗せる（mac_quit_entry）

## フェーズの目的

macOS の Cmd+Q・Dock の「終了」（ログアウトの終了の要求を含む）が Tk の既定の終了で終わり、未保存の確認と `on_close` の後始末を通らない不具合を直す。
`::tk::mac::Quit` を登録してメニューの「終了」と同じ口へ揃え、OS のファイル選択の間の要求を捨てるためにファイル選択の入口を 1 つにまとめる。
**対象レイヤ = presentation のみ。JSON スキーマ・domain / application は変えない。Windows の挙動は不変**（ファイル選択の入口は両 OS で通るが数えるだけ）。

- 起票元: [idea_75](../../backlog/idea_75_mac_cmd_q_dock_quit_skips_confirm.md)（着手はユーザー 2026-12-13）。
- 主入力（暫定仕様）: [75_mac_quit_entry.md](../../history/75_mac_quit_entry.md)（v0.6・ユーザー確定済）。
- モード: **暫定仕様先行モード**。番号対応: phase 104 / 暫定 75 / decisions 104。

## 確定（ユーザー 2026-12-13）

暫定 75 §2 が正（ここへ書き写さない）。要点: 口はメニューの「終了」と同じ `defer_quit`（Q1）/ ログアウトでも確認を出す（Q2）/
目視は開発実行と `.app`（Q3）/ ファイル選択は presentation に入口を作り呼び出し元を書き換える（Q4 = 案 B）/ §3.4 のレビューの採否。

## スコープ

### 含む

- `::tk::mac::Quit` の登録と入口の判定（暫定 75 §3.1・§3.2）
- OS のファイル選択の入口と数・メニューの待ち行列の取り出しの判定（§3.4）
- テスト（§4）・Mac の実機目視と結果の記録（§3.3）
- 正本 `features.md` §4.6・§4.8 への昇格（§8）

### 含まない（後送り）

暫定 75 §7 が正（ログアウトの取り消しの OS への返答・初期化前の Cmd+Q・ファイル選択の間の ✕・Windows のシャットダウン・Apple メニューの他の項目）。

## このフェーズで読むファイル

1. [暫定 75](../../history/75_mac_quit_entry.md)（全体）
2. `instructions/common/spec_detail/features.md` §4.6「モーダルの間の終了」（1225〜1240 付近）・§4.8「メニューの処理」（1496〜1500 付近）
3. `keyseq/presentation/message_box.py`（入口の形の手本）・`keyseq/presentation/modal/`（数の置き場所）
4. `keyseq/presentation/controllers/quit_flow_controller.py`・`keyseq/presentation/views/menu_command_queue.py`
5. `keyseq/presentation/app.py`（405 付近の `protocol`・1011〜1072 の `on_close`）
6. テスト: `tests/test_message_box_imports.py`（禁止テストの手本）・`tests_ui/test_quit_flow.py`（aqua の偽装の例 443 付近）

## タスク

- task_01: OS のファイル選択の入口と数（新しい入口・modal の数・呼び出し元 9 ファイルの書き換え・既存テスト 10 ファイルの差し替え先・禁止テスト・入れ子のテスト）（§3.4・§4）
- task_02: `::tk::mac::Quit` の登録・入口の判定・待ち行列の取り出しの判定とテスト（§3.1・§3.2・§3.4 の待ち行列・§4。task_01 の数を使う）
- task_03: Mac の実機目視（開発実行と `.app`・暫定 75 §3.3 の 1〜7）と結果の記録（暫定 75 へ。ユーザーが目視）
- task_04: 正本反映・フェーズの締め（`features.md` §4.6・§4.8・`codebase_map.md`・暫定 75 の凍結・`decisions_archive/104`・`current.md`・idea_75 の行を完了にして `backlog/INDEX_done.md` へ移す・`/refactor_check`・`/save_state` → `/save_handoff`）。タスク定義は着手時に `/task_new` で起票する（task_01 に差し替え先を移す既存テスト 10 ファイルを列挙）

## レビュー方針

- 入口の判定の順（確定後の無操作 → 捨てる → 同じ口）と、`destroy` の後に例外を外へ出さないこと
- ファイル選択の数が `finally` で必ず戻ること・`is_modal_active` の意味を変えていないこと
- 呼び出し元の書き換えで、ファイル選択の引数・戻り値の扱いを変えていないこと（既存テストの検査の中身を変えていないこと）
- Windows の挙動が変わらないこと（登録しない・待ち行列は aqua のみ）
