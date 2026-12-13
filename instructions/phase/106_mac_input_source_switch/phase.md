# phase.md

## フェーズ名

macOS の記録中の入力ソースの切替で落ちないようにする（mac_input_source_switch）

## フェーズの目的

macOS で日本語入力のままキーを記録すると、入力ソースの切替の中で Python が二重に呼ばれてアプリごと落ちうる。切替をメインの実行待ちへ直接渡す形に変え、落ちる経路を無くす。
あわせて、編集の窓のテストが Tk の中で落ちる問題（テストの書き方）を直す。
**対象レイヤ = infrastructure（os_backend の macOS・口の追加は両 OS）と `main.py`・テスト。JSON スキーマ・domain / application / presentation は変えない。Windows の挙動は不変。**

- 起票元: [idea_92](../../backlog/idea_92_mac_native_crashes_on_capture_and_grid_editor.md)（着手はユーザー 2026-12-14）。
- 主入力（暫定仕様）: [76_mac_input_source_switch.md](../../history/76_mac_input_source_switch.md)（v0.2・ユーザー確定済）。
- モード: **暫定仕様先行モード**。番号対応: phase 106 / 暫定 76 / decisions 106。

## 確定（ユーザー 2026-12-14）

暫定 76 §2 が正（ここへ書き写さない）。

## スコープ

### 含む

- 入力ソースの切替の呼び方・切替待ちの扱い・終了時に戻す口（暫定 76 §3.1〜§3.4）
- テストの後始末と、テストが利用者の入力ソースを切り替えないようにすること（§3.5）
- Mac の実機目視・正本 `key_input.md` §7.4・§7.9 への昇格（§8）

### 含まない（後送り）

暫定 76 §7 が正。

## このフェーズで読むファイル

1. [暫定 76](../../history/76_mac_input_source_switch.md)（全体）
2. `keyseq/infrastructure/os_backend/macos/input_source.py`・`macos/ime_backend.py`・`contracts.py`（`ImeBackend`）・`windows/backend.py`（`WindowsImeBackend`）
3. `keyseq/presentation/key_capture_ime.py`（判断する側。変えない）・`main.py`
4. テスト: `tests/test_macos_ime_backend.py`・`tests/test_main_restart.py`・`tests/test_os_backend_contracts.py`・`tests_ui/test_grid_editor_window.py`

## タスク

- task_01: テストの側（②）= 編集の窓のテストの後始末・テストが入力ソースを切り替えないようにする補助と、記録を始めるテストでの利用（§3.5）。**本体より先に行う**（本体を先に変えると、テストの後に入力ソースが英字のまま残りうる）
- task_02: 本体（①）= 切替をメインの実行待ちへ渡す・切替待ち・終了時に戻す口とテスト（§3.1〜§3.4・§4）
- task_03: 実測と Mac の実機目視（§4「実物」・§6 の 1〜6・8）と結果の記録（目視はユーザー）
- task_04: 正本反映・フェーズの締め（§8・`codebase_map.md`・暫定 76 の凍結・`decisions_archive/106`・`current.md`・idea_92 の行を完了にして `backlog/INDEX_done.md` へ移す・`pitfalls/test_baseline.md` の該当行・`/refactor_check`・`/save_state` → `/save_handoff`）

## レビュー方針

- Python の関数を挟まずに渡していること・Python のコールバックの中から同期の切替を呼ぶ経路が残っていないこと（例外は終了時の口だけ）
- 入力ソースの参照の保持と解放の数・順番（キューの分と backend の分）
- 開始と終了の組み合わせで、英字のまま残る・元を取り違える経路が無いこと
- Windows の挙動が変わらないこと
