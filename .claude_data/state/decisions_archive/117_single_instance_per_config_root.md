# decisions_archive: phase 117 同じ設定のルートでの多重起動を止める

暫定仕様先行モード（暫定 [82](../../../instructions/history/82_single_instance_per_config_root.md)・最終 v0.3・凍結）・infrastructure の `os_backend`（`contracts.py`・`{windows,macos}/instance_lock.py`）+ presentation（`config_paths.py`・`startup_settings.py`・`already_running.py`・`app.py`）+ `main.py` + locales 3 言語 + テスト・config.json のスキーマは不変・起票元 = [idea_70](../../../instructions/backlog/idea_70_config_overwrite_on_multiple_instances.md) の案 A。
正本 = `architecture.md` §3.6「多重起動を止める」・`data_schema.md`（config.json の受容の行）・`features.md`（スクロールの反転の受容の行）。

要点: 同じ設定のルートで 2 つ目を起動したら「すでに起動しています」と知らせて終了する。`<設定のルート>/config/instance.lock` を OS の排他ロック（Windows = `msvcrt.locking`・macOS = `fcntl.flock`）で取り、結果は 3 通り（取れた / 他が持っている / 取れなかった = ロックなしで起動）。言語切替の再起動の前に解放する。起動の入口は `main.py` だけ。

## 判断と経緯

### 【起票】（2026-12-20）
- ユーザー判断: 案 A のみ（書く直前の読み直し = 案 B はしない）・2 つ目は知らせて終了（前面へ出す処理は作らない）。
- 起票時 deep-reviewer = 修正して採用（H1 = 正本の「受容（idea_70）」の 2 行との矛盾 / M1 = 結果の型 / M2 = 競合とそれ以外の見分け / M3 = 言語の読み先・L1〜L6）→ 推奨どおり v0.2。
- Codex 敵対的 = needs-attention（4 件）。ユーザー判断（推奨どおり）: high 2 件（ロックだけが取れない場合の上書き・言語切替の再起動への割り込み）= 受容として明記 / medium 2 件（Windows の EACCES 以外を競合にしない・同時の初回起動で負けた側も `config/` とロックファイルを作る）= 反映 → v0.3・ユーザー確定。
- `/phase_start` の整合確認（reviewer）= 採用（軽微 3 点を反映）。

### 【task_01】（2026-12-20）
- 両 OS の backend にまたがるため `codex-delegating-implementer`。**サブエージェントは使われなかった**（Codex の申告）。
- verifier: 境界の検査 2 件が失敗（presentation から `tkinter.messagebox` の直 import・`os_backend.contracts` の直 import）→ メインが import 2 行を直した。reviewer = 修正して採用（既存テストに足された不要な前段の呼び出し・import の並び）→ メインが直した。tests 2678 OK・smoke OK。2 重起動の実測で 2 つ目は知らせで止まる状態と整合（画面の目視は未確認）。

### 【task_02 の完了判定・task_01b】（2026-12-20）
- 正本反映: 文言は `ui_terms.md`（用語の表でダイアログ本文を持たない）ではなく `architecture.md` §3.6 に置いた（暫定 82 §6・phase.md の予定から変更・deep-reviewer は妥当と判断）。
- deep-reviewer = 完了可（条件あり・M1 = 言語の解決が App と共通の関数になっていない・L1〜L6）。Codex 敵対的 = needs-attention（high = macOS で Export の保存先にロックファイルを選ぶと置き換わってロックが効かなくなる / medium = `python -m keyseq.presentation.app` の直接起動がロックを通らない）。
- ユーザー判断: **A（Export でロックファイルを置き換える）= 受容**（利用者が特殊なファイルをわざと選んだ場合だけ・正本の受容に記載）/ **B（直接起動の入口を消す）・L3（例外時の解放のテスト）・C（deep M1 = `ConfigPaths.for_config_root` と `load_startup_language` を App と知らせで共用）= 直す** → task_01b（`codex-implementer`）。deep の L1・L2・L4・L6 は参考として見送り。
- task_01b の実測と reviewer は Claude の週の利用上限で一度止まり、解除後に再開した。verifier: tests 2683 OK・起動まわりの tests_ui 2 本・smoke OK。reviewer = 完了可。
- 全体テスト（Mac・task_01b の前）: compile clean / tests 2678 OK（skip 37）/ tests_ui 112 モジュール中 110 pass（`test_compact_keymap_height` 2・`test_config_io_characterization_keymap_set_startup` 1 = 既知）/ smoke OK。
- 【/refactor_check】**不要**（計測は verifier・PHASE_BASE = 55e2007a。M1 = 600 行超は `app.py` 1083 行〔正味 -8〕と locales 各 1025 行〔+2〕で +100 未満 / M2・M4・M5・M6 = 該当なし / M3 = 境界: `windows/instance_lock.py` と `macos/instance_lock.py` の `_close` と取得の前半が同型の 2 つ〔OS で分けるための形・3 個目なし〕。片方を直したらもう片方も直す関係にある）

## 残件

- 実機目視（Windows / macOS）: **2026-12-20 ユーザー確認済み（OK）**。確認した項目 = 起動中にもう 1 つ起動すると知らせが出て 2 つ目の窓が出ない・閉じた後（強制終了の後も）また起動できる・言語の切り替えの再起動で知らせが出ずに起き直る。macOS のビルド版（`.app`）での見え方。
- **済み（2026-12-21）**: Windows での全体テスト（`test_instance_lock` は Windows 側も skip なしで通過）。退行 2 件〔macOS の `instance_lock` の先頭の `import fcntl` で Windows の tests が errors 5・`app.py` が `load_startup_language` に変わり tests_ui の 17 ファイルの差し替えが errors 45〕を task_03 で修正（`codex-delegating-implementer`・Sol medium・サブエージェントなし / reviewer = 指摘なし / tests 2749・failures 既知 39 / tests_ui 1775・failures 既知 2 / smoke OK）。元の残件の記載: Windows での全体テスト（特に `tests/test_instance_lock.py` の Windows 側と、実際の競合が `EACCES` になること。ならないと 2 つ目が黙ってロックなしで起動する）。
- 受容した場面（ロックが取れない・旧版が起動中・言語切替の再起動への割り込み・Export でロックファイルを置き換える）は正本に記載。
