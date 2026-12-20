# 暫定仕様 82: 同じ設定のルートでの多重起動を止める（single_instance_per_config_root）

> 状態: **凍結（2026-12-20・正本反映済）**。正本が最新（`spec_detail/architecture.md` §3.6「多重起動を止める」・`data_schema.md` / `features.md` の受容の行）。本書は経緯記録として凍結（最終 v0.3・phase 117 の主入力）。完了判定のレビューで決めた変更（文言の置き場所・Export の受容・入口の一本化・言語の解決の共通の関数）は正本と [decisions_archive/117](../../.claude_data/state/decisions_archive/117_single_instance_per_config_root.md) が正。
> 起票元: [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md)（2026-11-26・phase 82 の Codex 敵対的レビュー）の案 A。ユーザー判断 2026-12-20。
> 番号対応: phase [117](../phase/117_single_instance_per_config_root/phase.md) / 暫定 82 / decisions 117。
> 版の経緯: v0.1 → 起票時 deep-reviewer「修正して採用」（H1・M1〜M3・L1〜L6 を反映。L7 は参考）= v0.2 → Codex 敵対的 needs-attention（4 件）をユーザー判断（推奨どおり）で反映（high 2 件 = 受容として明記・medium 2 件 = 反映）・Q1・Q2 を推奨どおり確定 = v0.3・ユーザー確定。

---

## §1 目的 / 背景

同じ設定のルートでアプリを 2 つ起動すると、片方の config.json の保存がもう片方の起動時点の内容で全体を書き直し、保存済みの値が消える（idea_70）。
アプリの用途では複数起動は要らないため、**同じ設定のルートで 2 つ目を起動したら知らせて終了する**。

### 現状監査（2026-12-20・codex-explorer の申告を主要点のみ実測で裏取り）

- 起動の流れ: `main.py:11-23` の `main()` が `App(first_launch_welcome=True)` を作り `mainloop()` → `finish_own_open_switch()` → 再起動の要求があれば `relaunch()`。
- 設定のルート: `keyseq/presentation/app.py:142-143` が `backend.app.app_data_root(bundled_root())` の下に `config/` を組み立てる。`app_data_root` は `windows/backend.py:126-127`（frozen = exe のフォルダ）・`macos/app_identity.py:18-21`（frozen = `~/Library/Application Support/K-KeyBridge`）。開発実行はどちらもリポジトリ直下。切り替える引数・環境変数は無い。
- 言語は `app.py:161-168` で起動設定を読んでから決まる（`ConfigPaths.resolve_startup_path()` = `config_paths.py:143-146`。`config/config.json` が無ければ旧 `settings/startup.json`。`load_startup_settings`・`resolve_language`。既定は `"en"` = `catalog.py:60-63`）。`ConfigService.load_startup` は読むだけで副作用が無い。
- 再起動（`app_relaunch.py:7-15`）は `subprocess.Popen` で新しいプロセスを起こし、古いプロセスはその後に終わる（**古いプロセスがまだ生きている間に新しいプロセスが起動する**）。
- 多重起動の制御・ファイルロック（`msvcrt` / `fcntl` / Mutex）は `keyseq/` に無い。
- テスト: `tests/test_main_restart.py:11-27` は `App` と `get_backend` を mock にして `main()` を呼ぶ。tests_ui は `App` を順に何度も作る（同時ではない）。smoke は `App()` を 1 回作る。
- 正本: `architecture.md` §3.6「OS 境界」（`AppIdentity`・設定のルート・再起動）。多重起動を定める節は無い。`data_schema.md:175` と `features.md:1065` に「受容: 同じ設定フォルダで 2 つ起動すると…（idea_70）」がある。

## §2 確定事項（ユーザー 2026-12-20）

- **案 A のみ**（同じ設定のルートでの多重起動を止める）。案 B（書く直前に読み直す）は行わない。
- **2 つ目は知らせて終了する**。既にある窓を前面へ出す処理は作らない。
- **ロックが取れなかったとき（§3.3-4）はロックなしで起動する**（ロックファイルだけの不調でアプリが使えなくなるのを避ける）。残る上書きは受容として受け入れ条件と正本に書く（Codex 指摘 1）。
- **言語切替の再起動の直後に別の起動が割り込んだ場合**、再起動したプロセスが「すでに起動しています」で終わることを受容する（動いているアプリは 1 つになるため。ロックの引き継ぎは作らない・Codex 指摘 2）。
- 知らせの文言は §3.4 の案で確定（Q1）。macOS のビルド後の `.app` で知らせがほとんど出ない見込みでよい（Q2・未実測）。

## §3 設計

### §3.1 ロックの単位と置き場所

- 単位は**設定のルート**（`app_data_root` の結果）。ルートが違えば別々に起動できる。
- ロックファイルは `<設定のルート>/config/instance.lock`（`config/` が無ければロックを取る処理が作る。初回起動の判定〔`first_launch.py:27-31`〕には影響しない）。中身は空でよく、**ファイルの有無ではなく OS の排他ロックで判定**する。ファイルは終了時に消さない（消すと別プロセスの取得と競合しうるため）。
- ロックは OS の機能で取る。プロセスが落ちても OS が外すので、異常終了の後に起動できなくなることはない（Windows は強制終了の直後に一瞬だけ「すでに起動しています」が出うる・受容）。
  - Windows: ファイルを開く・作る → `seek(0)` → `msvcrt.locking(fd, LK_NBLCK, 1)`（空のファイルでも先頭 1 バイトを範囲ロックできる）。解放も `seek(0)` の後に `LK_UNLCK`。
  - macOS: `fcntl.flock(fd, LOCK_EX | LOCK_NB)`（`lockf` は同じプロセスの 2 つ目を止めないので使わない）。
- ロックの fd は子プロセスへ継承されない（Python の既定・PEP 446）。

### §3.2 OS 境界

- `AppIdentity` に `acquire_instance_lock(lock_path: Path) -> InstanceLock` を足す（`windows/` と `macos/` に実装。`sys.platform` の分岐は増やさない）。
- 結果は 3 通り: **取れた** / **他が持っている** / **取れなかった**（他のプロセス以外の理由）。
- 型は `contracts.py` に置く: `InstanceLockStatus`（`ACQUIRED` / `HELD_ELSEWHERE` / `UNAVAILABLE`）と、解放の口 `release()` を持つ結果。`release()` は何度呼んでもよく（2 回目以降は何もしない）、失敗してもログに残して例外を投げない。取得も例外を投げず、`UNAVAILABLE` で返す。
- 見分け方:
  - Windows: 開く・作る・`seek` の段階の `OSError` = `UNAVAILABLE` / `msvcrt.locking` の `OSError` のうち **`errno.EACCES`（ロックの競合）だけ** = `HELD_ELSEWHERE`・それ以外の errno = `UNAVAILABLE`（原因をログに残す・Codex 指摘 3）。
  - macOS: 開く・作る段階の `OSError` = `UNAVAILABLE` / `flock` の `BlockingIOError` = `HELD_ELSEWHERE` / `flock` のそれ以外の `OSError` = `UNAVAILABLE`。

### §3.3 起動の流れ（`main.py`）

1. `apply_process_identity` の後、`App` を作る**前**にロックを取る（`App.__init__` には入れない。tests_ui が `App` を何度も作るため）。設定のルートの求め方は `App` と同じ関数を使う（同じ式を 2 か所に書かない）。ロックの結果は `main()` の最後まで持ち続ける（参照を落として GC で閉じられないように）。
2. **取れた** → 今までどおり起動。
3. **他が持っている** → 下の §3.4 の知らせを出して、`App` を作らずに終了する（終了コードは 0）。
4. **取れなかった** → ログに残して、ロックなしで今までどおり起動する（読み取り専用のフォルダなどで起動できなくなるのを避ける）。
5. 再起動の要求があれば、`relaunch()` の**前**にロックを解放する（再起動したプロセスが「他が持っている」と判定しないため）。それ以外は `mainloop()` を抜けた後の終了時に解放する（OS も外すので漏れても害はない）。

### §3.4 知らせ

- `messagebox.showinfo`（情報）。Tk ルートは自作しない（`tkinter.messagebox` が既定のルートを作って閉じる）。DPI の前提（`app.py:127-129`）は `main()` の最初の `get_backend()` で満たされる。
- 文言の言語は起動設定の言語（`App` と同じ読み先 = `resolve_startup_path()`。読めなければ既定の `en`）。言語を決める処理は `App` と共通の関数にまとめ、重複させない。**2 つ目は判定のための `config/` とロックファイルの作成のほかは何も書かない**（見本のコピー・起動設定の書き込みなどをしない。空の設定のルートで同時に初回起動した場合、負けた側も `config/` とロックファイルを作りうる・Codex 指摘 4）・読込失敗の警告も出さない。
- 文言（キー `app.already_running.title` / `.body`・ja / en / de）:
  - ja: 題「すでに起動しています」・本文「K-KeyBridge はすでに起動しています。\n起動中のウィンドウを使ってください。」
  - en: "Already running" / "K-KeyBridge is already running.\nPlease use the window that is already open."
  - de: "Bereits gestartet" / "K-KeyBridge wird bereits ausgeführt.\nBitte verwenden Sie das bereits geöffnete Fenster."

## §4 受け入れ条件

1. 同じ設定のルートで起動中に 2 つ目を起動すると、§3.4 の知らせが出て、2 つ目は窓を出さず、`config/` とロックファイルの作成のほかは設定のルートに何も書かずに終了する（§3.3-3・§3.4）。
2. 1 つ目を閉じた後（正常終了・強制終了とも）は、再び起動できる（§3.1）。
3. 言語の切り替えによる再起動で、新しいプロセスが知らせを出さずに起動する（§3.3-5。直後に別の起動が割り込んだ場合を除く・§2）。
4. ロックが取れなかった場合は、ロックなしで起動する（§3.3-4。このときは上書きが今までどおり起こりうる・受容）。
5. 単体テスト: 3 通りの結果ごとの `main()` の分岐・再起動の前の解放の順・OS ごとのロック（他のプロセス / 同じプロセスの 2 つ目のハンドルで「他が持っている」になる・競合でない失敗〔開く・作る段階の失敗、Windows の `EACCES` 以外の errno〕は「取れなかった」になる）。既存の `tests/test_main_restart.py` はロック取得の mock を足して通す（期待値の変わる箇所: `:35`・`:41`・`:52`）。
6. `sys.platform` の分岐が `get_backend()` 以外に増えない（既存の AST 検査が通る）。

## §5 スコープ外

- 案 B（config.json を書く直前の読み直し）。外部から config.json を書き換える場面は対象にしない。
- 既にある窓を前面へ出す・2 つ目から 1 つ目へ合図を送ること。
- 設定のルートを切り替える仕組みの追加。
- 受容（残る上書き）: ロックが取れなかったとき（§3.3-4）と、ロックを取らない旧版が同じ設定のルートで起動中のときは、今までどおり片方の書き込みがもう片方の値を消しうる。
- 受容: 言語切替の再起動の直後に別の起動が割り込むと、再起動したほうが「すでに起動しています」で終わる（親は気づかない・§2）。
- macOS で 2 回目の起動を OS が既存のアプリへ回したとき、窓が最小化されていると何も起きないように見える（OS の挙動・対象外）。

## §6 正本反映（フェーズ末昇格・予定）

- 正本: `architecture.md` §3.6（`AppIdentity` に `acquire_instance_lock`・起動の流れの多重起動の項）・`ui_terms.md`（知らせの文言）。`data_schema.md:175`・`features.md:1065` の「受容（idea_70）」行を、残る場面（ロックが取れなかったとき・旧版が起動中）だけに書き換える。ロックファイルは設定データではないので `data_schema.md` のスキーマは変えない（置き場所は §3.6 に書く）。
- 実装: `main.py`・`keyseq/infrastructure/os_backend/contracts.py`・`windows/`・`macos/` の `AppIdentity` 実装・設定のルートを求める関数（presentation）・`keyseq/shared/i18n/locales/{ja,en,de}.json`。
- テスト: `tests/test_main_restart.py` の期待値（ロック取得の mock を足す）・新しいロックのテスト。

## 関連

- [idea_70](../backlog/idea_70_config_overwrite_on_multiple_instances.md) / 正本 `architecture.md` §3.6 / 暫定 [62](62_scroll_direction_setting.md)（起票の契機）
